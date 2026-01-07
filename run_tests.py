#!/usr/bin/env python3

"""
Test Runner - Comprehensive test suite for Wayne's Framework.

This script tests every function in every module of the framework,
providing detailed output and summary statistics.
"""

import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

from testing.test_framework import TestSuite, suppress_logging


# =============================================================================
# SESSION MANAGER TESTS
# =============================================================================
def run_session_manager_tests() -> bool:
    """Run comprehensive tests for SessionManager."""
    suite = TestSuite("SessionManager Tests", "core/session_manager.py")
    suite.start_suite()

    # Test 1: Initialization
    def test_init():
        from core.session_manager import SessionManager, SessionLifecycleState

        sm = SessionManager()
        assert sm.lifecycle_state() == SessionLifecycleState.UNINITIALIZED
        assert sm.session_ready is False
        assert sm.db_manager is not None
        assert sm.browser_manager is not None
        assert sm.api_manager is not None
        assert sm.rate_limiter is not None
        sm.close()

    suite.run_test("Initialization", test_init, "Verify all managers are initialized")

    # Test 2: lifecycle_state
    def test_lifecycle_state():
        from core.session_manager import SessionManager, SessionLifecycleState

        sm = SessionManager()
        state = sm.lifecycle_state()
        assert isinstance(state, SessionLifecycleState)
        assert state == SessionLifecycleState.UNINITIALIZED
        sm.close()

    suite.run_test(
        "lifecycle_state", test_lifecycle_state, "Verify lifecycle state getter"
    )

    # Test 3: _transition_state
    def test_transition_state():
        from core.session_manager import SessionManager, SessionLifecycleState

        sm = SessionManager()
        sm._transition_state(SessionLifecycleState.READY, "Test transition")
        assert sm.lifecycle_state() == SessionLifecycleState.READY
        assert sm.session_ready is True
        sm._transition_state(SessionLifecycleState.DEGRADED, "Test degraded")
        assert sm.lifecycle_state() == SessionLifecycleState.DEGRADED
        assert sm.session_ready is False
        sm.close()

    suite.run_test(
        "_transition_state", test_transition_state, "Verify state transitions"
    )

    # Test 4: ensure_db_ready
    def test_ensure_db_ready():
        from core.session_manager import SessionManager

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "test.db")
            sm = SessionManager(db_path=db_path)
            result = sm.ensure_db_ready()
            assert result is True
            sm.close()

    suite.run_test(
        "ensure_db_ready", test_ensure_db_ready, "Verify database initialization"
    )

    # Test 5: ensure_session_ready
    def test_ensure_session_ready():
        from core.session_manager import SessionManager, SessionLifecycleState

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "test.db")
            sm = SessionManager(db_path=db_path)
            result = sm.ensure_session_ready("test_action")
            assert result is True
            assert sm.lifecycle_state() == SessionLifecycleState.READY
            sm.close()

    suite.run_test(
        "ensure_session_ready",
        test_ensure_session_ready,
        "Verify full session readiness",
    )

    # Test 6: close
    def test_close():
        from core.session_manager import SessionManager, SessionLifecycleState

        sm = SessionManager()
        sm.close()
        assert sm.lifecycle_state() == SessionLifecycleState.UNINITIALIZED

    suite.run_test("close", test_close, "Verify session cleanup")

    return suite.finish_suite()


# =============================================================================
# DATABASE MANAGER TESTS
# =============================================================================
def run_database_manager_tests() -> bool:
    """Run comprehensive tests for DatabaseManager."""
    suite = TestSuite("DatabaseManager Tests", "core/database_manager.py")
    suite.start_suite()

    # Test 1: Initialization
    def test_init():
        from core.database_manager import DatabaseManager

        dm = DatabaseManager(db_path="data/test.db")
        assert dm.db_path == "data/test.db"
        assert dm._db_ready is False
        assert dm.engine is None
        dm.close()

    suite.run_test("Initialization", test_init, "Verify default initialization")

    # Test 2: Default db_path
    def test_default_path():
        from core.database_manager import DatabaseManager

        dm = DatabaseManager()
        assert dm.db_path == "data/app.db"
        dm.close()

    suite.run_test("Default Path", test_default_path, "Verify default database path")

    # Test 3: ensure_ready
    def test_ensure_ready():
        from core.database_manager import DatabaseManager

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "test.db")
            dm = DatabaseManager(db_path=db_path)
            result = dm.ensure_ready()
            assert result is True
            assert dm._db_ready is True
            assert dm.engine is not None
            assert dm.Session is not None
            dm.close()

    suite.run_test("ensure_ready", test_ensure_ready, "Verify database engine creation")

    # Test 4: get_performance_stats
    def test_get_performance_stats():
        from core.database_manager import DatabaseManager

        dm = DatabaseManager()
        stats = dm.get_performance_stats()
        assert isinstance(stats, dict)
        assert "total_connections" in stats
        assert "query_count" in stats
        assert "slow_queries" in stats
        dm.close()

    suite.run_test(
        "get_performance_stats", test_get_performance_stats, "Verify stats retrieval"
    )

    # Test 5: _update_connection_stats
    def test_update_connection_stats():
        from core.database_manager import DatabaseManager

        dm = DatabaseManager()
        dm._update_connection_stats("connection", success=True)
        assert dm._connection_stats["total_connections"] == 1
        dm._update_connection_stats("connection", success=False)
        assert dm._connection_stats["failed_connections"] == 1
        dm._update_connection_stats("query", success=True, query_time=0.5)
        assert dm._connection_stats["query_count"] == 1
        dm._update_connection_stats("query", success=True, query_time=2.0)  # Slow query
        assert dm._connection_stats["slow_queries"] == 1
        dm._update_connection_stats("overflow")
        assert dm._connection_stats["pool_overflows"] == 1
        dm.close()

    suite.run_test(
        "_update_connection_stats", test_update_connection_stats, "Verify stats updates"
    )

    # Test 6: batch_operation_context
    def test_batch_operation_context():
        from core.database_manager import DatabaseManager

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "test.db")
            dm = DatabaseManager(db_path=db_path)
            dm.ensure_ready()
            with dm.batch_operation_context(batch_size=10) as (
                session,
                add_to_batch,
                commit_batch,
            ):
                assert session is not None
                assert callable(add_to_batch)
                assert callable(commit_batch)
            dm.close()

    suite.run_test(
        "batch_operation_context",
        test_batch_operation_context,
        "Verify batch context manager",
    )

    # Test 7: execute_query_with_timing
    def test_execute_query_with_timing():
        from core.database_manager import DatabaseManager
        import gc

        db_path = str(Path(tempfile.gettempdir()) / "test_query_timing.db")
        dm = DatabaseManager(db_path=db_path)
        dm.ensure_ready()
        session = dm.Session()
        result = dm.execute_query_with_timing(session, "SELECT 1")
        assert result is not None
        assert dm._connection_stats["query_count"] == 1
        session.close()
        dm.close()
        gc.collect()  # Force garbage collection to release file handles
        # Clean up the test file
        try:
            Path(db_path).unlink(missing_ok=True)
        except PermissionError:
            pass  # File may still be locked on Windows

    suite.run_test(
        "execute_query_with_timing",
        test_execute_query_with_timing,
        "Verify timed query execution",
    )

    # Test 8: close
    def test_close():
        from core.database_manager import DatabaseManager

        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = str(Path(tmpdir) / "test.db")
            dm = DatabaseManager(db_path=db_path)
            dm.ensure_ready()
            dm.close()
            assert dm.engine is None
            assert dm.Session is None
            assert dm._db_ready is False

    suite.run_test("close", test_close, "Verify cleanup on close")

    return suite.finish_suite()


# =============================================================================
# BROWSER MANAGER TESTS
# =============================================================================
def run_browser_manager_tests() -> bool:
    """Run comprehensive tests for BrowserManager."""
    suite = TestSuite("BrowserManager Tests", "core/browser_manager.py")
    suite.start_suite()

    # Test 1: Initialization
    def test_init():
        from core.browser_manager import BrowserManager

        bm = BrowserManager()
        assert bm.driver is None
        assert bm.driver_live is False
        assert bm.browser_needed is False
        assert bm.session_start_time is None

    suite.run_test("Initialization", test_init, "Verify default state")

    # Test 2: is_session_valid with no driver
    def test_is_session_valid_no_driver():
        from core.browser_manager import BrowserManager

        bm = BrowserManager()
        assert bm.is_session_valid() is False

    suite.run_test(
        "is_session_valid (no driver)",
        test_is_session_valid_no_driver,
        "Verify False when no driver",
    )

    # Test 3: close_browser
    def test_close_browser():
        from core.browser_manager import BrowserManager

        bm = BrowserManager()
        bm.driver = MagicMock()
        bm.driver_live = True
        bm.browser_needed = True
        bm.session_start_time = time.time()
        bm.close_browser()
        assert bm.driver is None
        assert bm.driver_live is False
        assert bm.browser_needed is False
        assert bm.session_start_time is None

    suite.run_test("close_browser", test_close_browser, "Verify browser cleanup")

    # Test 4: minimize_window with no driver
    def test_minimize_window_no_driver():
        from core.browser_manager import BrowserManager

        bm = BrowserManager()
        bm.minimize_window()  # Should not raise

    suite.run_test(
        "minimize_window (no driver)",
        test_minimize_window_no_driver,
        "Verify no error without driver",
    )

    # Test 5: restore_terminal_focus
    def test_restore_terminal_focus():
        from core.browser_manager import BrowserManager

        bm = BrowserManager()
        bm.restore_terminal_focus()  # Should not raise

    suite.run_test(
        "restore_terminal_focus",
        test_restore_terminal_focus,
        "Verify terminal focus restoration",
    )

    # Test 6: ensure_driver_live (returns False when browser can't start)
    def test_ensure_driver_live():
        from core.browser_manager import BrowserManager

        bm = BrowserManager()
        # Without actual chromedriver, this should return False
        with patch("core.browser_manager.init_webdvr", return_value=None):
            result = bm.ensure_driver_live("test_action")
            assert result is False

    suite.run_test(
        "ensure_driver_live",
        test_ensure_driver_live,
        "Verify driver initialization attempt",
    )

    # Test 7: start_browser with mock
    def test_start_browser_mock():
        from core.browser_manager import BrowserManager

        bm = BrowserManager()
        mock_driver = MagicMock()
        with patch("core.browser_manager.init_webdvr", return_value=mock_driver):
            result = bm.start_browser()
            assert result is True
            assert bm.driver_live is True
            assert bm.browser_needed is True
        bm.close_browser()

    suite.run_test(
        "start_browser (mocked)",
        test_start_browser_mock,
        "Verify browser start with mock",
    )

    return suite.finish_suite()


# =============================================================================
# API MANAGER TESTS
# =============================================================================
def run_api_manager_tests() -> bool:
    """Run comprehensive tests for APIManager."""
    suite = TestSuite("APIManager Tests", "core/api_manager.py")
    suite.start_suite()

    # Test 1: Initialization
    def test_init():
        from core.api_manager import APIManager

        am = APIManager()
        assert am._requests_session is not None

    suite.run_test("Initialization", test_init, "Verify session is created")

    # Test 2: RequestConfig defaults
    def test_request_config_defaults():
        from core.api_manager import RequestConfig, RetryPolicy

        config = RequestConfig(url="https://example.com")
        assert config.method == "GET"
        assert config.retry_policy == RetryPolicy.STANDARD
        assert config.max_retries == 3
        assert config.apply_rate_limiting is True

    suite.run_test(
        "RequestConfig defaults",
        test_request_config_defaults,
        "Verify default config values",
    )

    # Test 3: RequestConfig with NONE policy
    def test_request_config_none_policy():
        from core.api_manager import RequestConfig, RetryPolicy

        config = RequestConfig(url="https://example.com", retry_policy=RetryPolicy.NONE)
        assert config.max_retries == 0

    suite.run_test(
        "RequestConfig NONE policy",
        test_request_config_none_policy,
        "Verify NONE policy sets max_retries=0",
    )

    # Test 4: RequestConfig with RESILIENT policy
    def test_request_config_resilient():
        from core.api_manager import RequestConfig, RetryPolicy

        config = RequestConfig(
            url="https://example.com", retry_policy=RetryPolicy.RESILIENT
        )
        assert config.max_retries == 5
        assert config.initial_delay == 2.0

    suite.run_test(
        "RequestConfig RESILIENT",
        test_request_config_resilient,
        "Verify RESILIENT policy settings",
    )

    # Test 5: RequestResult defaults
    def test_request_result_defaults():
        from core.api_manager import RequestResult

        result = RequestResult()
        assert result.success is False
        assert result.data is None
        assert result.attempts == 1

    suite.run_test(
        "RequestResult defaults",
        test_request_result_defaults,
        "Verify default result values",
    )

    # Test 6: request method with mock
    def test_request_mock():
        from core.api_manager import APIManager, RequestConfig
        from unittest.mock import MagicMock

        am = APIManager()
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"success": True}

        with patch.object(am._requests_session, "request", return_value=mock_response):
            result = am.request(RequestConfig(url="https://example.com"))
            assert result.success is True
            assert result.data == {"success": True}
            assert result.status_code == 200

    suite.run_test(
        "request (mocked)", test_request_mock, "Verify request handling with mock"
    )

    return suite.finish_suite()


# =============================================================================
# ACTION REGISTRY TESTS
# =============================================================================
def run_action_registry_tests() -> bool:
    """Run comprehensive tests for ActionRegistry."""
    suite = TestSuite("ActionRegistry Tests", "core/action_registry.py")
    suite.start_suite()

    # Test 1: Initialization
    def test_init():
        from core.action_registry import ActionRegistry

        registry = ActionRegistry()
        assert registry._actions == {}
        assert registry._initialized is False

    suite.run_test("Initialization", test_init, "Verify empty initialization")

    # Test 2: register
    def test_register():
        from core.action_registry import (
            ActionRegistry,
            ActionMetadata,
            ActionCategory,
            ActionRequirement,
        )

        registry = ActionRegistry()
        action = ActionMetadata(
            id="test1",
            name="Test",
            description="Test action",
            category=ActionCategory.UTILITY,
            browser_requirement=ActionRequirement.NONE,
        )
        registry.register(action)
        assert "test1" in registry._actions

    suite.run_test("register", test_register, "Verify action registration")

    # Test 3: register duplicate raises error
    def test_register_duplicate():
        from core.action_registry import (
            ActionRegistry,
            ActionMetadata,
            ActionCategory,
            ActionRequirement,
        )

        registry = ActionRegistry()
        action = ActionMetadata(
            id="dup",
            name="Test",
            description="Test",
            category=ActionCategory.UTILITY,
            browser_requirement=ActionRequirement.NONE,
        )
        registry.register(action)
        try:
            registry.register(action)
            assert False, "Should have raised ValueError"
        except ValueError:
            pass

    suite.run_test(
        "register duplicate",
        test_register_duplicate,
        "Verify duplicate registration raises error",
    )

    # Test 4: get_action
    def test_get_action():
        from core.action_registry import (
            ActionRegistry,
            ActionMetadata,
            ActionCategory,
            ActionRequirement,
        )

        registry = ActionRegistry()
        action = ActionMetadata(
            id="get_test",
            name="Get Test",
            description="Test",
            category=ActionCategory.UTILITY,
            browser_requirement=ActionRequirement.NONE,
        )
        registry.register(action)
        retrieved = registry.get_action("get_test")
        assert retrieved is not None
        assert retrieved.name == "Get Test"
        assert registry.get_action("nonexistent") is None

    suite.run_test("get_action", test_get_action, "Verify action retrieval")

    # Test 5: get_all_actions
    def test_get_all_actions():
        from core.action_registry import (
            ActionRegistry,
            ActionMetadata,
            ActionCategory,
            ActionRequirement,
        )

        registry = ActionRegistry()
        for i in range(3):
            registry.register(
                ActionMetadata(
                    id=f"all_{i}",
                    name=f"Test {i}",
                    description="Test",
                    category=ActionCategory.UTILITY,
                    browser_requirement=ActionRequirement.NONE,
                )
            )
        all_actions = registry.get_all_actions()
        assert len(all_actions) == 3
        assert isinstance(all_actions, dict)

    suite.run_test(
        "get_all_actions", test_get_all_actions, "Verify all actions retrieval"
    )

    # Test 6: get_menu_actions
    def test_get_menu_actions():
        from core.action_registry import (
            ActionRegistry,
            ActionMetadata,
            ActionCategory,
            ActionRequirement,
        )

        registry = ActionRegistry()
        registry.register(
            ActionMetadata(
                id="menu1",
                name="Menu 1",
                description="Test",
                menu_order=1,
                category=ActionCategory.UTILITY,
                browser_requirement=ActionRequirement.NONE,
            )
        )
        registry.register(
            ActionMetadata(
                id="menu2",
                name="Menu 2",
                description="Test",
                menu_order=2,
                category=ActionCategory.UTILITY,
                browser_requirement=ActionRequirement.NONE,
            )
        )
        menu_actions = registry.get_menu_actions()
        assert len(menu_actions) == 2
        assert menu_actions[0].id == "menu1"  # Should be sorted by menu_order

    suite.run_test(
        "get_menu_actions", test_get_menu_actions, "Verify menu actions retrieval"
    )

    # Test 7: get_test_actions and get_meta_actions
    def test_get_special_actions():
        from core.action_registry import (
            ActionRegistry,
            ActionMetadata,
            ActionCategory,
            ActionRequirement,
        )

        registry = ActionRegistry()
        registry.register(
            ActionMetadata(
                id="test_action",
                name="Test Action",
                description="Test",
                category=ActionCategory.UTILITY,
                browser_requirement=ActionRequirement.NONE,
                is_test_action=True,
            )
        )
        registry.register(
            ActionMetadata(
                id="meta_action",
                name="Meta Action",
                description="Test",
                category=ActionCategory.UTILITY,
                browser_requirement=ActionRequirement.NONE,
                is_meta_action=True,
            )
        )
        test_actions = registry.get_test_actions()
        meta_actions = registry.get_meta_actions()
        assert len(test_actions) == 1
        assert len(meta_actions) == 1

    suite.run_test(
        "get_test/meta_actions",
        test_get_special_actions,
        "Verify special action retrieval",
    )

    # Test 8: set_action_function
    def test_set_action_function():
        from core.action_registry import (
            ActionRegistry,
            ActionMetadata,
            ActionCategory,
            ActionRequirement,
        )

        registry = ActionRegistry()
        registry.register(
            ActionMetadata(
                id="func_test",
                name="Func Test",
                description="Test",
                category=ActionCategory.UTILITY,
                browser_requirement=ActionRequirement.NONE,
            )
        )

        def my_func():
            return "test"

        registry.set_action_function("func_test", my_func)
        action = registry.get_action("func_test")
        assert action is not None
        assert action.function == my_func

    suite.run_test(
        "set_action_function", test_set_action_function, "Verify function assignment"
    )

    # Test 9: initialize_default_actions
    def test_initialize_default_actions():
        from core.action_registry import ActionRegistry

        registry = ActionRegistry()
        registry.initialize_default_actions()
        assert registry._initialized is True
        assert registry.get_action("q") is not None  # Exit action

    suite.run_test(
        "initialize_default_actions",
        test_initialize_default_actions,
        "Verify default actions",
    )

    # Test 10: Global registry functions
    def test_global_registry():
        from core.action_registry import get_action_registry, get_action

        registry = get_action_registry()
        assert registry is not None
        action = get_action("q")
        assert action is not None

    suite.run_test(
        "global registry", test_global_registry, "Verify global registry functions"
    )

    return suite.finish_suite()


# =============================================================================
# RATE LIMITER TESTS
# =============================================================================
def run_rate_limiter_tests() -> bool:
    """Run comprehensive tests for AdaptiveRateLimiter."""
    suite = TestSuite("RateLimiter Tests", "core/rate_limiter.py")
    suite.start_suite()

    # Test 1: Initialization
    def test_init():
        from core.rate_limiter import AdaptiveRateLimiter

        rl = AdaptiveRateLimiter(initial_fill_rate=10.0)
        assert rl.fill_rate == 10.0
        assert rl.capacity == 20.0
        assert rl.min_fill_rate == 0.1
        assert rl.max_fill_rate == 5.0

    suite.run_test("Initialization", test_init, "Verify initialization parameters")

    # Test 2: Validation errors
    def test_validation_errors():
        from core.rate_limiter import AdaptiveRateLimiter

        try:
            AdaptiveRateLimiter(initial_fill_rate=-1)
            assert False, "Should raise ValueError"
        except ValueError:
            pass

        try:
            AdaptiveRateLimiter(capacity=0)
            assert False, "Should raise ValueError"
        except ValueError:
            pass

        try:
            AdaptiveRateLimiter(min_fill_rate=10, max_fill_rate=5)
            assert False, "Should raise ValueError"
        except ValueError:
            pass

    suite.run_test(
        "Validation errors", test_validation_errors, "Verify parameter validation"
    )

    # Test 3: get_metrics
    def test_get_metrics():
        from core.rate_limiter import AdaptiveRateLimiter, RateLimiterMetrics

        rl = AdaptiveRateLimiter()
        metrics = rl.get_metrics()
        assert isinstance(metrics, RateLimiterMetrics)
        assert metrics.total_requests == 0

    suite.run_test("get_metrics", test_get_metrics, "Verify metrics retrieval")

    # Test 4: wait
    def test_wait():
        from core.rate_limiter import AdaptiveRateLimiter

        rl = AdaptiveRateLimiter(initial_fill_rate=100.0)  # Fast rate for testing
        wait_time = rl.wait("test_endpoint")
        assert wait_time >= 0
        metrics = rl.get_metrics()
        assert metrics.total_requests == 1

    suite.run_test("wait", test_wait, "Verify wait function")

    # Test 5: on_success
    def test_on_success():
        from core.rate_limiter import AdaptiveRateLimiter

        rl = AdaptiveRateLimiter(success_threshold=2)
        rl.wait("test")
        rl.on_success("test")
        rl.on_success("test")  # Second success should trigger rate increase

    suite.run_test("on_success", test_on_success, "Verify success handling")

    # Test 6: on_429_error
    def test_on_429_error():
        from core.rate_limiter import AdaptiveRateLimiter

        rl = AdaptiveRateLimiter()
        rl.wait("test")
        initial_metrics = rl.get_metrics()
        rl.on_429_error("test")
        metrics = rl.get_metrics()
        assert metrics.error_429_count == initial_metrics.error_429_count + 1
        assert metrics.rate_decreases == initial_metrics.rate_decreases + 1

    suite.run_test("on_429_error", test_on_429_error, "Verify 429 error handling")

    # Test 7: _get_or_create_endpoint_state
    def test_get_or_create_endpoint_state():
        from core.rate_limiter import AdaptiveRateLimiter

        rl = AdaptiveRateLimiter()
        state = rl._get_or_create_endpoint_state("new_endpoint")
        assert state is not None
        assert state.total_requests == 0
        # Getting same endpoint should return same state
        state2 = rl._get_or_create_endpoint_state("new_endpoint")
        assert state is state2

    suite.run_test(
        "_get_or_create_endpoint_state",
        test_get_or_create_endpoint_state,
        "Verify endpoint state creation",
    )

    return suite.finish_suite()


# =============================================================================
# ERROR HANDLING TESTS
# =============================================================================
def run_error_handling_tests() -> bool:
    """Run comprehensive tests for error handling infrastructure."""
    suite = TestSuite("Error Handling Tests", "core/error_handling.py")
    suite.start_suite()

    # Test 1: CircuitBreaker initialization
    def test_circuit_breaker_init():
        from core.error_handling import CircuitBreaker, CircuitState

        cb = CircuitBreaker("test_service")
        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 0
        assert cb.success_count == 0

    suite.run_test(
        "CircuitBreaker init", test_circuit_breaker_init, "Verify initial state"
    )

    # Test 2: CircuitBreaker record_failure
    def test_circuit_breaker_failure():
        from core.error_handling import CircuitBreaker, CircuitState

        cb = CircuitBreaker("test")
        for _ in range(5):
            cb.record_failure()
        assert cb.state == CircuitState.OPEN
        assert cb.failure_count == 5

    suite.run_test(
        "CircuitBreaker failures",
        test_circuit_breaker_failure,
        "Verify failure tracking",
    )

    # Test 3: CircuitBreaker reset
    def test_circuit_breaker_reset():
        from core.error_handling import CircuitBreaker, CircuitState

        cb = CircuitBreaker("test")
        cb.record_failure()
        cb.reset()
        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 0

    suite.run_test(
        "CircuitBreaker reset", test_circuit_breaker_reset, "Verify reset functionality"
    )

    # Test 4: CircuitBreaker get_stats
    def test_circuit_breaker_stats():
        from core.error_handling import CircuitBreaker

        cb = CircuitBreaker("stats_test")
        cb.record_failure()
        stats = cb.get_stats()
        assert stats["name"] == "stats_test"
        assert stats["failure_count"] == 1
        assert "state" in stats

    suite.run_test(
        "CircuitBreaker get_stats", test_circuit_breaker_stats, "Verify stats retrieval"
    )

    # Test 5: Error hierarchy
    def test_error_hierarchy():
        from core.error_handling import (
            FrameworkError,
            RetryableError,
            FatalError,
            NetworkTimeoutError,
            DatabaseConnectionError,
            DataValidationError,
            APIRateLimitError,
        )

        assert issubclass(RetryableError, FrameworkError)
        assert issubclass(FatalError, FrameworkError)
        assert issubclass(NetworkTimeoutError, RetryableError)
        assert issubclass(DatabaseConnectionError, RetryableError)
        assert issubclass(DataValidationError, FatalError)
        assert issubclass(APIRateLimitError, RetryableError)

    suite.run_test(
        "Error hierarchy", test_error_hierarchy, "Verify exception class hierarchy"
    )

    # Test 6: graceful_degradation decorator
    def test_graceful_degradation():
        from core.error_handling import graceful_degradation

        @graceful_degradation(fallback_value="fallback")
        def failing_func():
            raise ValueError("Test")

        result = failing_func()
        assert result == "fallback"

    suite.run_test(
        "graceful_degradation", test_graceful_degradation, "Verify fallback on error"
    )

    # Test 7: graceful_degradation with fallback_func
    def test_graceful_degradation_func():
        from core.error_handling import graceful_degradation

        def fallback():
            return "from_func"

        @graceful_degradation(fallback_func=fallback)
        def failing_func():
            raise ValueError("Test")

        result = failing_func()
        assert result == "from_func"

    suite.run_test(
        "graceful_degradation (func)",
        test_graceful_degradation_func,
        "Verify fallback function",
    )

    # Test 8: AppError
    def test_app_error():
        from core.error_handling import AppError, ErrorCategory, ErrorSeverity

        error = AppError(
            "Test error", category=ErrorCategory.DATABASE, severity=ErrorSeverity.HIGH
        )
        assert error.message == "Test error"
        assert error.category == ErrorCategory.DATABASE
        error_dict = error.to_dict()
        assert "message" in error_dict
        assert "category" in error_dict

    suite.run_test("AppError", test_app_error, "Verify AppError creation")

    # Test 9: handle_error function
    def test_handle_error():
        from core.error_handling import handle_error, AppError

        error = ValueError("Test error")
        result = handle_error(error)
        assert isinstance(result, AppError)

    suite.run_test("handle_error", test_handle_error, "Verify error handling")

    # Test 10: ErrorHandlerRegistry
    def test_error_handler_registry():
        from core.error_handling import ErrorHandlerRegistry, AppError

        registry = ErrorHandlerRegistry()
        error = ValueError("Test error")
        result = registry.handle_error(error)
        assert isinstance(result, AppError)

    suite.run_test(
        "ErrorHandlerRegistry", test_error_handler_registry, "Verify registry handling"
    )

    # Test 11: execute_safely
    def test_execute_safely():
        from core.error_handling import execute_safely

        def failing():
            raise ValueError("Test")

        result = execute_safely(failing, default_return="default")
        assert result == "default"

        def success():
            return "success"

        result = execute_safely(success)
        assert result == "success"

    suite.run_test("execute_safely", test_execute_safely, "Verify safe execution")

    # Test 12: safe_execute decorator
    def test_safe_execute_decorator():
        from core.error_handling import safe_execute

        @safe_execute(default_return="default", log_errors=False)
        def failing():
            raise ValueError("Test")

        result = failing()
        assert result == "default"

    suite.run_test(
        "safe_execute decorator", test_safe_execute_decorator, "Verify decorator"
    )

    # Test 13: ErrorRecoveryManager
    def test_error_recovery_manager():
        from core.error_handling import ErrorRecoveryManager

        manager = ErrorRecoveryManager()
        cb = manager.get_circuit_breaker("test_service")
        assert cb is not None
        health = manager.get_health_status()
        assert "test_service" in health

    suite.run_test(
        "ErrorRecoveryManager", test_error_recovery_manager, "Verify manager functions"
    )

    # Test 14: RecoveryContext
    def test_recovery_context():
        from core.error_handling import RecoveryContext, RecoveryStrategy

        ctx = RecoveryContext(
            operation_name="test_op",
            max_attempts=3,
            recovery_strategy=RecoveryStrategy.EXPONENTIAL_BACKOFF,
        )
        assert ctx.should_retry() is True
        ctx.add_error(ValueError("Test"))
        assert len(ctx.error_history) == 1
        delay = ctx.get_backoff_delay()
        assert delay >= 1.0

    suite.run_test("RecoveryContext", test_recovery_context, "Verify recovery context")

    # Test 15: EnhancedErrorRecovery
    def test_enhanced_error_recovery():
        from core.error_handling import EnhancedErrorRecovery

        recovery = EnhancedErrorRecovery()
        stats = recovery.get_recovery_stats("test_op")
        assert stats["total_attempts"] == 0
        recovery.update_stats("test_op", success=True)
        stats = recovery.get_recovery_stats("test_op")
        assert stats["successful_recoveries"] == 1

    suite.run_test(
        "EnhancedErrorRecovery", test_enhanced_error_recovery, "Verify recovery stats"
    )

    return suite.finish_suite()


# =============================================================================
# CONFIG TESTS
# =============================================================================
def run_config_tests() -> bool:
    """Run comprehensive tests for configuration module."""
    suite = TestSuite("Configuration Tests", "config/*")
    suite.start_suite()

    # Test 1: ConfigSchema defaults
    def test_config_schema_defaults():
        from config.config_schema import ConfigSchema

        config = ConfigSchema()
        assert config.app_name == "WaynesFramework"
        assert config.debug is False

    suite.run_test(
        "ConfigSchema defaults", test_config_schema_defaults, "Verify default values"
    )

    # Test 2: RetryChannelConfig
    def test_retry_channel_config():
        from config.config_schema import RetryChannelConfig

        config = RetryChannelConfig()
        assert config.max_attempts == 3
        assert config.initial_delay_seconds == 1.0
        assert config.max_delay_seconds == 60.0
        assert config.backoff_factor == 2.0
        assert config.jitter_seconds == 0.5

    suite.run_test(
        "RetryChannelConfig",
        test_retry_channel_config,
        "Verify retry channel defaults",
    )

    # Test 3: RetryPoliciesConfig
    def test_retry_policies_config():
        from config.config_schema import RetryPoliciesConfig

        config = RetryPoliciesConfig()
        assert config.api is not None
        assert config.selenium is not None
        assert config.database is not None
        # Check selenium has different defaults
        assert config.selenium.max_attempts == 5
        assert config.selenium.initial_delay_seconds == 2.0

    suite.run_test(
        "RetryPoliciesConfig",
        test_retry_policies_config,
        "Verify retry policies structure",
    )

    # Test 4: ConfigSchema with nested configs
    def test_config_schema_nested():
        from config.config_schema import ConfigSchema

        config = ConfigSchema()
        assert config.retry_policies is not None
        assert config.retry_policies.api is not None
        assert config.retry_policies.selenium is not None
        assert config.retry_policies.database is not None

    suite.run_test(
        "ConfigSchema nested", test_config_schema_nested, "Verify nested config objects"
    )

    # Test 5: Global config_schema instance
    def test_global_config_schema():
        from config.config_schema import config_schema

        assert config_schema is not None
        assert config_schema.app_name == "WaynesFramework"

    suite.run_test(
        "Global config_schema", test_global_config_schema, "Verify global instance"
    )

    return suite.finish_suite()


# =============================================================================
# MAIN FUNCTION
# =============================================================================
def main() -> int:
    """Run all test suites."""
    print("\n" + "=" * 70)
    print("🧪 Wayne's Framework - Comprehensive Test Suite")
    print("=" * 70)

    all_passed = True

    with suppress_logging():
        # Core module tests
        all_passed &= run_session_manager_tests()
        all_passed &= run_database_manager_tests()
        all_passed &= run_browser_manager_tests()
        all_passed &= run_api_manager_tests()
        all_passed &= run_action_registry_tests()
        all_passed &= run_rate_limiter_tests()
        all_passed &= run_error_handling_tests()

        # Config tests
        all_passed &= run_config_tests()

    print("\n" + "=" * 70)
    if all_passed:
        print("✅ ALL TEST SUITES PASSED")
    else:
        print("❌ SOME TEST SUITES FAILED")
    print("=" * 70 + "\n")

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
