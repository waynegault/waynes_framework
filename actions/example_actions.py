#!/usr/bin/env python3

"""
Example Actions - Demonstrates how to create and register actions.

This module provides example actions that showcase the framework's
capabilities and serve as templates for custom action development.
"""

import logging
from typing import TYPE_CHECKING

from core.action_registry import (
    ActionCategory,
    ActionMetadata,
    ActionRequirement,
    register_action,
)

if TYPE_CHECKING:
    from core.session_manager import SessionManager

logger = logging.getLogger(__name__)


def hello_world_action(session_manager: "SessionManager") -> bool:
    """
    Simple hello world action.

    Args:
        session_manager: The session manager instance.

    Returns:
        bool: Always returns True.
    """
    print("\n🌍 Hello from Wayne's Framework!")
    print("   This is a simple example action.")
    print(f"   Session state: {session_manager.lifecycle_state().value}")
    return True


def database_test_action(session_manager: "SessionManager") -> bool:
    """
    Test database connectivity.

    Args:
        session_manager: The session manager instance.

    Returns:
        bool: True if database is accessible, False otherwise.
    """
    print("\n🗄️  Testing database connectivity...")

    if session_manager.ensure_db_ready():
        stats = session_manager.db_manager.get_performance_stats()
        print(f"   ✅ Database is ready!")
        print(f"   📊 Total queries: {stats.get('query_count', 0)}")
        print(f"   ⚡ Avg query time: {stats.get('avg_query_time', 0):.4f}s")
        return True
    else:
        print("   ❌ Database connection failed!")
        return False


def rate_limiter_demo_action(session_manager: "SessionManager") -> bool:
    """
    Demonstrate rate limiter functionality.

    Args:
        session_manager: The session manager instance.

    Returns:
        bool: Always returns True.
    """
    print("\n⏱️  Rate Limiter Demo")

    rate_limiter = session_manager.rate_limiter
    if not rate_limiter:
        print("   ⚠️  Rate limiter not configured")
        return True

    print("   Simulating 5 API calls...")
    for i in range(5):
        wait_time = rate_limiter.wait("demo_endpoint")
        rate_limiter.on_success("demo_endpoint")
        print(f"   Call {i+1}: waited {wait_time:.3f}s")

    metrics = rate_limiter.get_metrics()
    print(f"\n   📊 Rate Limiter Metrics:")
    print(f"      Total requests: {metrics.total_requests}")
    print(f"      Total wait time: {metrics.total_wait_time:.3f}s")
    print(f"      Rate increases: {metrics.rate_increases}")

    return True


def show_session_info_action(session_manager: "SessionManager") -> bool:
    """
    Display current session information.

    Args:
        session_manager: The session manager instance.

    Returns:
        bool: Always returns True.
    """
    print("\n📋 Session Information")
    print(f"   State: {session_manager.lifecycle_state().value}")
    print(f"   Session Ready: {session_manager.session_ready}")
    print(f"   Database Ready: {session_manager.db_manager._db_ready}")
    print(f"   Browser Needed: {session_manager.browser_manager.browser_needed}")
    print(f"   Browser Live: {session_manager.browser_manager.driver_live}")
    return True


# Register all example actions
def register_example_actions() -> None:
    """Register all example actions with the global registry."""

    register_action(
        ActionMetadata(
            id="1",
            name="Hello World",
            description="Simple hello world demonstration",
            category=ActionCategory.UTILITY,
            browser_requirement=ActionRequirement.NONE,
            function=hello_world_action,
            menu_order=1,
        )
    )

    register_action(
        ActionMetadata(
            id="2",
            name="Test Database",
            description="Test database connectivity",
            category=ActionCategory.DATABASE,
            browser_requirement=ActionRequirement.NONE,
            function=database_test_action,
            menu_order=2,
        )
    )

    register_action(
        ActionMetadata(
            id="3",
            name="Rate Limiter Demo",
            description="Demonstrate adaptive rate limiting",
            category=ActionCategory.UTILITY,
            browser_requirement=ActionRequirement.NONE,
            function=rate_limiter_demo_action,
            menu_order=3,
        )
    )

    register_action(
        ActionMetadata(
            id="4",
            name="Session Info",
            description="Display current session information",
            category=ActionCategory.UTILITY,
            browser_requirement=ActionRequirement.NONE,
            function=show_session_info_action,
            menu_order=4,
        )
    )


# Auto-register when module is imported
register_example_actions()

