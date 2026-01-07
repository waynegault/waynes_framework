#!/usr/bin/env python3

"""
Session Manager - Orchestrates all session components.

This module provides a modular SessionManager that orchestrates
specialized managers (DatabaseManager, BrowserManager, APIManager, etc.)
to provide a clean, maintainable architecture.
"""

import logging
import threading
import time
from enum import Enum
from typing import Any, Optional, TypeVar

from core.api_manager import APIManager
from core.browser_manager import BrowserManager
from core.database_manager import DatabaseManager
from core.error_handling import (
    error_context,
    graceful_degradation,
    timeout_protection,
)
from core.rate_limiter import AdaptiveRateLimiter

logger = logging.getLogger(__name__)

T = TypeVar("T")


class SessionLifecycleState(Enum):
    """Lifecycle states enforced by SessionManager."""

    UNINITIALIZED = "UNINITIALIZED"
    RECOVERING = "RECOVERING"
    READY = "READY"
    DEGRADED = "DEGRADED"


class SessionManager:
    """
    Orchestrates specialized managers for database, browser, and API operations.
    """

    def __init__(self, db_path: Optional[str] = None):
        logger.debug("Initializing SessionManager...")

        # Specialized managers
        self.db_manager = DatabaseManager(db_path=db_path)
        self.browser_manager = BrowserManager()
        self.api_manager = APIManager()
        self.rate_limiter = AdaptiveRateLimiter()

        # Session state
        self.session_ready: bool = False
        self.session_start_time: Optional[float] = None

        # Lifecycle state tracking
        self._state_lock = threading.Lock()
        self._state: SessionLifecycleState = SessionLifecycleState.UNINITIALIZED
        self._state_reason: str = "Session not initialized"
        self._state_changed_at: float = time.time()

        # Readiness caching
        self._last_readiness_check: Optional[float] = None

        # Health monitoring
        self.health_monitor: Any = None

    def _transition_state(self, target: SessionLifecycleState, reason: str) -> None:
        """Update lifecycle state with logging."""
        with self._state_lock:
            previous = self._state
            self._state = target
            self._state_reason = reason or previous.value
            self._state_changed_at = time.time()

            if target == SessionLifecycleState.READY:
                self.session_ready = True
            else:
                self.session_ready = False

        if previous != target:
            logger.debug(
                "Session lifecycle transition: %s -> %s (%s)",
                previous.value,
                target.value,
                reason,
            )

    def lifecycle_state(self) -> SessionLifecycleState:
        """Return the current lifecycle state."""
        with self._state_lock:
            return self._state

    @timeout_protection(timeout=60)
    @graceful_degradation(fallback_value=False)
    @error_context("ensure_session_ready")
    def ensure_session_ready(self, action_name: Optional[str] = None) -> bool:
        """
        Ensure the session is ready for operations.
        Initializes DB and Browser if needed.
        """
        start_time = time.time()

        # Check cached readiness
        if self._last_readiness_check is not None:
            time_since_check = time.time() - self._last_readiness_check
            if time_since_check < 60 and self.session_ready:
                return True

        readiness_reason = f"{action_name or 'unknown_action'} readiness validation"
        self._transition_state(SessionLifecycleState.RECOVERING, readiness_reason)

        # 1. Ensure Database is ready
        if not self.ensure_db_ready():
            self._transition_state(
                SessionLifecycleState.DEGRADED, "Database initialization failed"
            )
            return False

        # 2. Ensure Browser is ready if needed
        if self.browser_manager and self.browser_manager.browser_needed:
            if not self.browser_manager.ensure_driver_live(action_name):
                self._transition_state(
                    SessionLifecycleState.DEGRADED, "Browser initialization failed"
                )
                return False

        self._transition_state(SessionLifecycleState.READY, readiness_reason)
        self._last_readiness_check = time.time()
        self.session_ready = True

        logger.debug(
            f"Session readiness check completed in {time.time() - start_time:.3f}s"
        )
        return True

    def ensure_db_ready(self) -> bool:
        """Ensure the database layer is initialized."""
        if self.db_manager:
            return bool(self.db_manager.ensure_ready())
        return False

    def close(self) -> None:
        """Close all session components."""
        if self.browser_manager:
            self.browser_manager.close_browser()
        if self.db_manager:
            self.db_manager.close()
        self._transition_state(SessionLifecycleState.UNINITIALIZED, "Session closed")
