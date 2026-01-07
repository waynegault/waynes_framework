#!/usr/bin/env python3

"""
Test Runner - Executes all framework tests.

This script runs the complete test suite for Wayne's Framework,
providing detailed output and summary statistics.
"""

import sys
from testing.test_framework import TestSuite, suppress_logging


def run_core_tests() -> bool:
    """Run tests for core framework components."""
    suite = TestSuite("Core Framework Tests", "core/*")
    suite.start_suite()

    # Test SessionManager initialization
    def test_session_manager_init():
        from core.session_manager import SessionManager, SessionLifecycleState

        sm = SessionManager()
        assert sm.lifecycle_state() == SessionLifecycleState.UNINITIALIZED
        assert sm.session_ready is False
        sm.close()

    suite.run_test(
        "SessionManager Initialization",
        test_session_manager_init,
        "Verify SessionManager initializes in UNINITIALIZED state",
    )

    # Test DatabaseManager initialization
    def test_database_manager_init():
        from core.database_manager import DatabaseManager

        dm = DatabaseManager(db_path="data/test.db")
        assert dm.db_path == "data/test.db"
        assert dm._db_ready is False
        dm.close()

    suite.run_test(
        "DatabaseManager Initialization",
        test_database_manager_init,
        "Verify DatabaseManager initializes correctly",
    )

    # Test BrowserManager initialization
    def test_browser_manager_init():
        from core.browser_manager import BrowserManager

        bm = BrowserManager()
        assert bm.driver is None
        assert bm.driver_live is False
        assert bm.browser_needed is False

    suite.run_test(
        "BrowserManager Initialization",
        test_browser_manager_init,
        "Verify BrowserManager initializes correctly",
    )

    # Test APIManager initialization
    def test_api_manager_init():
        from core.api_manager import APIManager

        am = APIManager()
        assert am._requests_session is not None

    suite.run_test(
        "APIManager Initialization",
        test_api_manager_init,
        "Verify APIManager initializes with a requests session",
    )

    # Test ActionRegistry
    def test_action_registry():
        from core.action_registry import (
            ActionRegistry,
            ActionMetadata,
            ActionCategory,
            ActionRequirement,
        )

        registry = ActionRegistry()
        action = ActionMetadata(
            id="test1",
            name="Test Action",
            description="A test action",
            category=ActionCategory.UTILITY,
            browser_requirement=ActionRequirement.NONE,
        )
        registry.register(action)
        retrieved = registry.get_action("test1")
        assert retrieved is not None
        assert retrieved.name == "Test Action"

    suite.run_test(
        "ActionRegistry Registration",
        test_action_registry,
        "Verify actions can be registered and retrieved",
    )

    # Test RateLimiter
    def test_rate_limiter():
        from core.rate_limiter import AdaptiveRateLimiter

        rl = AdaptiveRateLimiter(initial_fill_rate=10.0)
        assert rl.fill_rate == 10.0
        metrics = rl.get_metrics()
        assert metrics.total_requests == 0

    suite.run_test(
        "AdaptiveRateLimiter Initialization",
        test_rate_limiter,
        "Verify rate limiter initializes with correct settings",
    )

    return suite.finish_suite()


def run_error_handling_tests() -> bool:
    """Run tests for error handling infrastructure."""
    suite = TestSuite("Error Handling Tests", "core/error_handling.py")
    suite.start_suite()

    # Test CircuitBreaker
    def test_circuit_breaker():
        from core.error_handling import CircuitBreaker, CircuitState

        cb = CircuitBreaker("test_service")
        assert cb.state == CircuitState.CLOSED
        assert cb.failure_count == 0

    suite.run_test(
        "CircuitBreaker Initialization",
        test_circuit_breaker,
        "Verify circuit breaker starts in CLOSED state",
    )

    # Test error hierarchy
    def test_error_hierarchy():
        from core.error_handling import (
            FrameworkError,
            RetryableError,
            FatalError,
            NetworkTimeoutError,
        )

        assert issubclass(RetryableError, FrameworkError)
        assert issubclass(FatalError, FrameworkError)
        assert issubclass(NetworkTimeoutError, RetryableError)

    suite.run_test(
        "Error Hierarchy",
        test_error_hierarchy,
        "Verify exception class hierarchy is correct",
    )

    # Test graceful degradation decorator
    def test_graceful_degradation():
        from core.error_handling import graceful_degradation

        @graceful_degradation(fallback_value="fallback")
        def failing_function():
            raise ValueError("Test error")

        result = failing_function()
        assert result == "fallback"

    suite.run_test(
        "Graceful Degradation Decorator",
        test_graceful_degradation,
        "Verify fallback value is returned on error",
    )

    return suite.finish_suite()


def run_config_tests() -> bool:
    """Run tests for configuration module."""
    suite = TestSuite("Configuration Tests", "config/*")
    suite.start_suite()

    def test_config_schema():
        from config.config_schema import ConfigSchema, RetryPoliciesConfig

        config = ConfigSchema()
        assert config.app_name == "WaynesFramework"
        assert config.debug is False
        assert isinstance(config.retry_policies, RetryPoliciesConfig)

    suite.run_test(
        "ConfigSchema Defaults",
        test_config_schema,
        "Verify default configuration values",
    )

    return suite.finish_suite()


def main() -> int:
    """Run all test suites."""
    print("\n" + "=" * 60)
    print("🧪 Wayne's Framework - Test Suite")
    print("=" * 60)

    all_passed = True

    with suppress_logging():
        all_passed &= run_core_tests()
        all_passed &= run_error_handling_tests()
        all_passed &= run_config_tests()

    print("\n" + "=" * 60)
    if all_passed:
        print("✅ ALL TEST SUITES PASSED")
    else:
        print("❌ SOME TEST SUITES FAILED")
    print("=" * 60 + "\n")

    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())

