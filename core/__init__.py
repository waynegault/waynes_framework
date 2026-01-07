"""
Core Framework Components.

This package contains the essential building blocks of Wayne's Framework:
- SessionManager: Central orchestrator for all components
- DatabaseManager: SQLAlchemy-based database operations
- BrowserManager: WebDriver lifecycle management
- APIManager: Unified HTTP request interface
- ActionRegistry: Action metadata and registration system
- RateLimiter: Adaptive token-bucket rate limiting
- ErrorHandling: Comprehensive error recovery infrastructure
"""

from core.action_registry import (
    ActionCategory,
    ActionMetadata,
    ActionRegistry,
    ActionRequirement,
    get_action,
    get_action_registry,
    register_action,
)
from core.api_manager import APIManager, RequestConfig, RequestResult, RetryPolicy
from core.browser_manager import BrowserManager
from core.database_manager import DatabaseManager
from core.error_handling import (
    AppError,
    CircuitBreaker,
    ErrorCategory,
    ErrorSeverity,
    FrameworkError,
    RetryableError,
    FatalError,
    error_handler,
    graceful_degradation,
    handle_error,
    retry_on_failure,
    safe_execute,
    timeout_protection,
    with_enhanced_recovery,
)
from core.rate_limiter import AdaptiveRateLimiter, RateLimiterMetrics
from core.session_manager import SessionLifecycleState, SessionManager

__all__ = [
    # Session Management
    "SessionManager",
    "SessionLifecycleState",
    # Database
    "DatabaseManager",
    # Browser
    "BrowserManager",
    # API
    "APIManager",
    "RequestConfig",
    "RequestResult",
    "RetryPolicy",
    # Actions
    "ActionRegistry",
    "ActionMetadata",
    "ActionCategory",
    "ActionRequirement",
    "register_action",
    "get_action",
    "get_action_registry",
    # Rate Limiting
    "AdaptiveRateLimiter",
    "RateLimiterMetrics",
    # Error Handling
    "AppError",
    "CircuitBreaker",
    "ErrorCategory",
    "ErrorSeverity",
    "FrameworkError",
    "RetryableError",
    "FatalError",
    "error_handler",
    "graceful_degradation",
    "handle_error",
    "retry_on_failure",
    "safe_execute",
    "timeout_protection",
    "with_enhanced_recovery",
]

