#!/usr/bin/env python3

"""
Database Manager - Handles all database-related operations.

Provides a clean separation of concerns for database management,
including connection pooling, performance monitoring, and batch operations.
"""

import contextlib
import logging
import time
from collections.abc import Generator
from pathlib import Path
from typing import Any, Optional, TypedDict, cast

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

logger = logging.getLogger(__name__)


class ConnectionStats(TypedDict):
    total_connections: int
    active_connections: int
    failed_connections: int
    query_count: int
    slow_queries: int
    total_query_time: float
    avg_query_time: float
    pool_overflows: int


class DatabaseManager:
    """
    Enhanced Database Manager with connection pooling and optimization.

    Features:
    - Connection health monitoring
    - Query performance tracking
    - Batch processing capabilities
    - Connection pooling via SQLAlchemy
    """

    def __init__(self, db_path: Optional[str] = None):
        """
        Initialize the DatabaseManager.

        Args:
            db_path: Path to the database file.
        """
        self.db_path = db_path or "data/app.db"
        self.engine = None
        self.Session: Optional[sessionmaker[Session]] = None
        self._db_ready: bool = False

        # Performance monitoring
        self._connection_stats: ConnectionStats = {
            "total_connections": 0,
            "active_connections": 0,
            "failed_connections": 0,
            "query_count": 0,
            "slow_queries": 0,
            "total_query_time": 0.0,
            "avg_query_time": 0.0,
            "pool_overflows": 0,
        }

        self._slow_query_threshold = 1.0  # 1 second threshold for slow queries
        self._base_pool_size = 10
        self._max_pool_size = 20

        logger.debug(f"DatabaseManager initialized with path: {self.db_path}")

    def _update_connection_stats(
        self, operation: str, success: bool = True, query_time: float = 0.0
    ):
        """Update connection and query statistics."""
        if operation == "connection":
            self._connection_stats["total_connections"] += 1
            if not success:
                self._connection_stats["failed_connections"] += 1
        elif operation == "query":
            self._connection_stats["query_count"] += 1
            self._connection_stats["total_query_time"] += query_time

            if query_time > self._slow_query_threshold:
                self._connection_stats["slow_queries"] += 1

            if self._connection_stats["query_count"] > 0:
                self._connection_stats["avg_query_time"] = (
                    self._connection_stats["total_query_time"]
                    / self._connection_stats["query_count"]
                )
        elif operation == "overflow":
            self._connection_stats["pool_overflows"] += 1

    def get_performance_stats(self) -> dict[str, Any]:
        """Get database performance statistics."""
        return cast(dict[str, Any], self._connection_stats.copy())

    @contextlib.contextmanager
    def batch_operation_context(
        self, batch_size: int = 1000
    ) -> Generator[tuple[Session, Any, Any], None, None]:
        """
        Context manager for efficient batch operations.

        Args:
            batch_size: Number of operations to batch before committing

        Yields:
            Tuple of (session, add_to_batch_func, commit_batch_func)
        """
        if not self.Session:
            raise RuntimeError("Database not initialized. Call ensure_ready() first.")

        session = self.Session()
        batch_counter = 0

        try:
            logger.debug(f"Starting batch operation with batch size: {batch_size}")

            def commit_batch() -> None:
                nonlocal batch_counter
                if batch_counter > 0:
                    session.commit()
                    logger.debug(f"Committed batch of {batch_counter} operations")
                    batch_counter = 0

            def add_to_batch() -> None:
                nonlocal batch_counter
                batch_counter += 1
                if batch_counter >= batch_size:
                    commit_batch()

            yield session, add_to_batch, commit_batch
            commit_batch()

        except Exception as e:
            session.rollback()
            logger.error(f"Batch operation failed, rolled back: {e}")
            raise
        finally:
            session.close()

    def execute_query_with_timing(
        self, session: Session, query: str, params: Optional[dict[str, Any]] = None
    ) -> Any:
        """Execute a query with performance timing."""
        start_time = time.time()
        try:
            sql_query = text(query)
            result = (
                session.execute(sql_query, params)
                if params
                else session.execute(sql_query)
            )
            query_time = time.time() - start_time
            self._update_connection_stats("query", success=True, query_time=query_time)

            if query_time > self._slow_query_threshold:
                logger.warning(f"Slow query detected: {query_time:.3f}s")

            return result
        except Exception as e:
            query_time = time.time() - start_time
            self._update_connection_stats("query", success=False, query_time=query_time)
            logger.error(f"Query failed after {query_time:.3f}s: {e}")
            raise

    def ensure_ready(self) -> bool:
        """Ensures the database connection is ready."""
        if self._db_ready and self.engine:
            return True

        try:
            db_file = Path(self.db_path)
            db_file.parent.mkdir(parents=True, exist_ok=True)

            connection_url = f"sqlite:///{self.db_path}"
            self.engine = create_engine(
                connection_url,
                pool_size=self._base_pool_size,
                max_overflow=self._max_pool_size - self._base_pool_size,
                pool_timeout=30,
                pool_pre_ping=True,
            )
            self.Session = sessionmaker(bind=self.engine)
            self._db_ready = True
            logger.info(f"Database initialized at {self.db_path}")
            return True
        except Exception as e:
            logger.critical(f"Database initialization failed: {e}")
            self._db_ready = False
            return False

    def close(self) -> None:
        """Close the database engine."""
        if self.engine:
            self.engine.dispose()
            self.engine = None
            self.Session = None
            self._db_ready = False
            logger.debug("Database engine disposed")
