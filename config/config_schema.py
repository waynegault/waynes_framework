#!/usr/bin/env python3

"""
Configuration Schema for the Framework.
"""

from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class RetryChannelConfig:
    """Configuration for a specific retry channel."""

    max_attempts: int = 3
    initial_delay_seconds: float = 1.0
    backoff_factor: float = 2.0
    max_delay_seconds: float = 60.0
    jitter_seconds: float = 0.5


@dataclass
class RetryPoliciesConfig:
    """Configuration for all retry policies."""

    api: RetryChannelConfig = field(default_factory=RetryChannelConfig)
    selenium: RetryChannelConfig = field(
        default_factory=lambda: RetryChannelConfig(
            max_attempts=5, initial_delay_seconds=2.0, max_delay_seconds=120.0
        )
    )
    database: RetryChannelConfig = field(
        default_factory=lambda: RetryChannelConfig(
            max_attempts=3, initial_delay_seconds=1.0, max_delay_seconds=30.0
        )
    )


@dataclass
class ConfigSchema:
    """Root configuration schema."""

    app_name: str = "WaynesFramework"
    debug: bool = False
    retry_policies: RetryPoliciesConfig = field(default_factory=RetryPoliciesConfig)


# Global instance
config_schema = ConfigSchema()
