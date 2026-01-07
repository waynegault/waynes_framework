#!/usr/bin/env python3

"""
Unified Adaptive Rate Limiting System.

This module provides a simplified, unified rate limiting system that uses
an adaptive token bucket algorithm. It adjusts the fill rate based on
API feedback (429 errors and success streaks).
"""

import logging
import threading
import time
from dataclasses import dataclass
from typing import Optional, TypedDict

logger = logging.getLogger(__name__)


@dataclass
class RateLimiterMetrics:
    """Metrics for monitoring rate limiter performance."""

    total_requests: int = 0
    total_wait_time: float = 0.0
    rate_decreases: int = 0
    rate_increases: int = 0
    error_429_count: int = 0
    current_fill_rate: float = 0.0
    success_count: int = 0
    tokens_available: float = 0.0
    avg_wait_time: float = 0.0
    endpoint_rate_cap: Optional[float] = None


@dataclass
class _EndpointProfile:
    """Runtime throttle configuration for a specific endpoint."""

    min_interval: float = 0.0
    delay_multiplier: float = 1.0
    cooldown_after_429: float = 0.0
    max_rate: Optional[float] = None

    def __post_init__(self) -> None:
        self.min_interval = max(0.0, float(self.min_interval))
        self.delay_multiplier = max(1.0, float(self.delay_multiplier))
        self.cooldown_after_429 = max(0.0, float(self.cooldown_after_429))
        if self.max_rate is not None:
            max_rate = max(0.0, float(self.max_rate))
            self.max_rate = max_rate or None


@dataclass
class _EndpointState:
    """Mutable adaptive state for a specific endpoint's rate limiting."""

    current_rate: float
    min_rate: float
    max_rate: float
    success_count: int = 0
    last_call_time: float = 0.0
    penalty_until: float = 0.0
    total_requests: int = 0
    total_429s: int = 0
    rate_increases: int = 0
    rate_decreases: int = 0


class LimiterStateDict(TypedDict, total=False):
    fill_rate: float
    success_threshold: int
    min_fill_rate: float
    max_fill_rate: float
    capacity: float
    timestamp: float
    total_requests: int
    avg_wait_time: float
    rate_increases: int
    rate_decreases: int
    error_429_count: int


class AdaptiveRateLimiter:
    """
    Unified adaptive rate limiter using token bucket algorithm.
    """

    def __init__(
        self,
        initial_fill_rate: float = 2.0,
        capacity: float = 20.0,
        min_fill_rate: float = 0.1,
        max_fill_rate: float = 5.0,
        success_threshold: int = 5,
        rate_limiter_429_backoff: float = 0.80,
        rate_limiter_success_factor: float = 1.05,
    ):
        if initial_fill_rate <= 0:
            raise ValueError(f"initial_fill_rate must be > 0, got {initial_fill_rate}")
        if capacity <= 0:
            raise ValueError(f"capacity must be > 0, got {capacity}")
        if min_fill_rate <= 0:
            raise ValueError(f"min_fill_rate must be > 0, got {min_fill_rate}")
        if max_fill_rate < min_fill_rate:
            raise ValueError(
                f"max_fill_rate ({max_fill_rate}) must be >= min_fill_rate ({min_fill_rate})"
            )
        if success_threshold < 1:
            raise ValueError(f"success_threshold must be >= 1, got {success_threshold}")

        self.capacity = capacity
        self.fill_rate = initial_fill_rate
        self.tokens = capacity
        self.last_refill_time = time.monotonic()

        self.min_fill_rate = min_fill_rate
        self.max_fill_rate = max_fill_rate

        self.success_count = 0
        self.success_threshold = success_threshold
        self.rate_limiter_429_backoff = rate_limiter_429_backoff
        self.rate_limiter_success_factor = rate_limiter_success_factor

        self._lock = threading.Lock()

        self._metrics: dict[str, float | int] = {
            "total_requests": 0,
            "total_wait_time": 0.0,
            "rate_decreases": 0,
            "rate_increases": 0,
            "error_429_count": 0,
        }

        self._endpoint_profiles: dict[str, _EndpointProfile] = {}
        self._endpoint_states: dict[str, _EndpointState] = {}
        self._default_endpoint = "_default_"

    def wait(self, endpoint: Optional[str] = None) -> float:
        """Wait according to per-endpoint adaptive rate limiting."""
        with self._lock:
            effective_endpoint = endpoint or self._default_endpoint
            state = self._get_or_create_endpoint_state(effective_endpoint)

            now = time.monotonic()
            wait_time = 0.0

            if state.penalty_until > now:
                penalty_wait = state.penalty_until - now
                time.sleep(penalty_wait)
                now = time.monotonic()
                wait_time += penalty_wait

            min_interval = 1.0 / state.current_rate if state.current_rate > 0 else 1.0
            elapsed = now - state.last_call_time

            if elapsed < min_interval:
                rate_wait = min_interval - elapsed
                time.sleep(rate_wait)
                wait_time += rate_wait

            state.last_call_time = time.monotonic()
            state.total_requests += 1

            self._metrics["total_requests"] += 1
            self._metrics["total_wait_time"] += wait_time

            return wait_time

    def _get_or_create_endpoint_state(self, endpoint: str) -> _EndpointState:
        if endpoint in self._endpoint_states:
            return self._endpoint_states[endpoint]

        profile = self._endpoint_profiles.get(endpoint)

        if profile and profile.max_rate:
            max_rate = profile.max_rate
            min_rate = max(0.1, max_rate * (self.min_fill_rate / self.max_fill_rate))
        else:
            max_rate = self.max_fill_rate
            min_rate = self.min_fill_rate

        initial_rate = min_rate + (max_rate - min_rate) * 0.5

        state = _EndpointState(
            current_rate=initial_rate,
            min_rate=min_rate,
            max_rate=max_rate,
        )
        self._endpoint_states[endpoint] = state
        return state

    def on_429_error(
        self, endpoint: Optional[str] = None, retry_after: Optional[float] = None
    ) -> None:
        """Handle 429 rate limit error."""
        with self._lock:
            effective_endpoint = endpoint or self._default_endpoint
            state = self._get_or_create_endpoint_state(effective_endpoint)

            old_rate = state.current_rate
            state.current_rate = max(
                state.current_rate * self.rate_limiter_429_backoff,
                state.min_rate,
            )
            state.success_count = 0
            state.total_429s += 1
            state.rate_decreases += 1

            self._metrics["error_429_count"] += 1
            self._metrics["rate_decreases"] += 1

            cooldown = retry_after or 0.0
            if cooldown <= 0:
                profile = self._endpoint_profiles.get(effective_endpoint)
                if profile:
                    cooldown = profile.cooldown_after_429

            if cooldown > 0:
                state.penalty_until = time.monotonic() + cooldown

            logger.warning(
                f"429 on '{effective_endpoint}': rate {old_rate:.3f} -> {state.current_rate:.3f} req/s"
            )

    def on_success(self, endpoint: Optional[str] = None) -> None:
        """Handle successful API call."""
        with self._lock:
            effective_endpoint = endpoint or self._default_endpoint
            state = self._get_or_create_endpoint_state(effective_endpoint)

            state.success_count += 1
            if state.success_count >= self.success_threshold:
                old_rate = state.current_rate
                state.current_rate = min(
                    state.current_rate * self.rate_limiter_success_factor,
                    state.max_rate,
                )
                if state.current_rate > old_rate:
                    state.rate_increases += 1
                    self._metrics["rate_increases"] += 1
                    logger.debug(
                        f"Increased rate for '{effective_endpoint}': {old_rate:.3f} -> {state.current_rate:.3f} req/s"
                    )
                state.success_count = 0

    def get_metrics(self) -> RateLimiterMetrics:
        """Return current metrics."""
        with self._lock:
            avg_wait = 0.0
            if self._metrics["total_requests"] > 0:
                avg_wait = (
                    float(self._metrics["total_wait_time"])
                    / self._metrics["total_requests"]
                )

            return RateLimiterMetrics(
                total_requests=int(self._metrics["total_requests"]),
                total_wait_time=float(self._metrics["total_wait_time"]),
                rate_decreases=int(self._metrics["rate_decreases"]),
                rate_increases=int(self._metrics["rate_increases"]),
                error_429_count=int(self._metrics["error_429_count"]),
                current_fill_rate=self.fill_rate,
                success_count=self.success_count,
                tokens_available=self.tokens,
                avg_wait_time=avg_wait,
            )
