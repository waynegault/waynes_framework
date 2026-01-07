#!/usr/bin/env python3

"""
Comprehensive Testing Infrastructure & Quality Assurance Engine.

Provides standardized test suite management, performance monitoring,
and automated quality assessment.
"""

import logging
import time
import traceback
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any, Callable

logger = logging.getLogger(__name__)


class Colors:
    """ANSI color codes for terminal output."""

    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"
    GRAY = "\033[90m"
    BOLD = "\033[1m"
    UNDERLINE = "\033[4m"
    END = "\033[0m"
    RESET = "\033[0m"

    @staticmethod
    def colorize(text: str, color_code: str) -> str:
        return f"{color_code}{text}{Colors.END}"


class Icons:
    """Icons for consistent visual indicators."""

    PASS = "✅"
    FAIL = "❌"
    WARNING = "⚠️"
    INFO = "i"
    GEAR = "⚙️"
    ROCKET = "🚀"
    BUG = "🐛"
    CLOCK = "⏰"
    MAGNIFY = "🔍"


class TestSuite:
    """Standardized test suite with consistent formatting and reporting."""

    def __init__(self, suite_name: str, module_name: str) -> None:
        self.suite_name = suite_name
        self.module_name = module_name
        self.start_time = None
        self.tests_run = 0
        self.tests_passed = 0
        self.tests_failed = 0
        self.warnings = 0
        self.test_results: list[dict[str, Any]] = []

    def start_suite(self) -> None:
        """Initialize the test suite with formatted header."""
        self.start_time = time.time()
        print(f"\n{Colors.BOLD}{Colors.CYAN}{'=' * 60}{Colors.RESET}")
        print(
            f"{Colors.BOLD}{Colors.CYAN}{Icons.ROCKET} Testing: {self.suite_name}{Colors.RESET}"
        )
        print(f"{Colors.GRAY}Module: {self.module_name}{Colors.RESET}")
        print(f"{Colors.CYAN}{'=' * 60}{Colors.RESET}\n")

    def run_test(
        self,
        test_name: str,
        test_func: Callable[[], Any],
        test_summary: str = "",
        expected_outcome: str = "",
    ) -> bool:
        """Run a single test with standardized output."""
        self.tests_run += 1
        test_start = time.time()

        print(
            f"{Colors.BLUE}{Icons.GEAR} Test {self.tests_run}: {test_name}{Colors.RESET}"
        )
        if test_summary:
            print(f"Test: {test_summary}")

        try:
            test_func()
            duration = time.time() - test_start
            print(
                f"Conclusion: {Colors.GREEN}{Icons.PASS} PASSED ({duration:.3f}s){Colors.RESET}\n"
            )

            self.tests_passed += 1
            self.test_results.append(
                {"name": test_name, "status": "PASSED", "duration": duration}
            )
            return True

        except AssertionError as e:
            duration = time.time() - test_start
            print(f"Actual outcome: Assertion failed: {e}")
            traceback.print_exc()
            print(
                f"Conclusion: {Colors.RED}{Icons.FAIL} FAILED ({duration:.3f}s){Colors.RESET}\n"
            )

            self.tests_failed += 1
            self.test_results.append(
                {
                    "name": test_name,
                    "status": "FAILED",
                    "duration": duration,
                    "error": str(e),
                }
            )
            return False

        except Exception as e:
            duration = time.time() - test_start
            print(f"Actual outcome: Exception occurred: {type(e).__name__}: {e}")
            traceback.print_exc()
            print(
                f"Conclusion: {Colors.RED}{Icons.FAIL} FAILED ({duration:.3f}s){Colors.RESET}\n"
            )

            self.tests_failed += 1
            self.test_results.append(
                {
                    "name": test_name,
                    "status": "ERROR",
                    "duration": duration,
                    "error": f"{type(e).__name__}: {e}",
                }
            )
            return False

    def finish_suite(self) -> bool:
        """Complete the test suite and print summary."""
        total_duration = time.time() - self.start_time if self.start_time else 0

        print(f"\n{Colors.CYAN}{'=' * 60}{Colors.RESET}")
        print(
            f"{Colors.BOLD}{Colors.CYAN}{Icons.MAGNIFY} Test Summary: {self.suite_name}{Colors.RESET}"
        )
        print(f"{Colors.CYAN}{'=' * 60}{Colors.RESET}")

        if self.tests_failed == 0:
            status_color = Colors.GREEN
            status_icon = Icons.PASS
            status_text = "ALL TESTS PASSED"
        else:
            status_color = Colors.RED
            status_icon = Icons.FAIL
            status_text = "SOME TESTS FAILED"

        print(
            f"{status_color}{Icons.CLOCK} Duration: {total_duration:.3f}s{Colors.RESET}"
        )
        print(f"{status_color}{status_icon} Status: {status_text}{Colors.RESET}")
        print(f"{Colors.GREEN}{Icons.PASS} Passed: {self.tests_passed}{Colors.RESET}")
        print(f"{Colors.RED}{Icons.FAIL} Failed: {self.tests_failed}{Colors.RESET}")

        print(f"{Colors.CYAN}{'=' * 60}{Colors.RESET}\n")

        return self.tests_failed == 0


@contextmanager
def suppress_logging() -> Iterator[None]:
    """Context manager to suppress logging during tests."""
    logging.disable(logging.CRITICAL)
    try:
        yield
    finally:
        logging.disable(logging.NOTSET)


class MockLogger:
    """Reusable mock logger for testing."""

    def __init__(self) -> None:
        self.lines: list[str] = []
        self.messages: dict[str, list[str]] = {
            "debug": [],
            "info": [],
            "warning": [],
            "error": [],
            "critical": [],
        }

    def debug(self, msg: str, **_kwargs: Any) -> None:
        self.lines.append(msg)
        self.messages["debug"].append(msg)

    def info(self, msg: str, **_kwargs: Any) -> None:
        self.lines.append(msg)
        self.messages["info"].append(msg)

    def warning(self, msg: str, **_kwargs: Any) -> None:
        self.lines.append(msg)
        self.messages["warning"].append(msg)

    def error(self, msg: str, **_kwargs: Any) -> None:
        self.lines.append(msg)
        self.messages["error"].append(msg)

    def critical(self, msg: str, **_kwargs: Any) -> None:
        self.lines.append(msg)
        self.messages["critical"].append(msg)


@contextmanager
def mock_logger_context(
    module_globals: dict[str, Any], logger_name: str = "logger"
) -> Iterator[MockLogger]:
    """Context manager for temporarily replacing a module's logger with MockLogger."""
    original_logger = module_globals.get(logger_name)
    mock_logger = MockLogger()
    module_globals[logger_name] = mock_logger
    try:
        yield mock_logger
    finally:
        if original_logger:
            module_globals[logger_name] = original_logger
