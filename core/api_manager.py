#!/usr/bin/env python3

"""
API Manager - Handles API interactions and rate limiting.

Provides a unified interface for making API requests with built-in
rate limiting, retry logic, and session management.
"""

import logging
import time
from dataclasses import dataclass
from enum import Enum
from typing import Any, Optional

import requests
from requests import Response as RequestsResponse
from requests.adapters import HTTPAdapter

logger = logging.getLogger(__name__)


class RetryPolicy(Enum):
    """Predefined retry policies for different operation types."""

    NONE = "none"
    STANDARD = "standard"
    RESILIENT = "resilient"


@dataclass
class RequestConfig:
    """Configuration for API requests."""

    url: str
    method: str = "GET"
    data: Optional[dict[str, Any]] = None
    json_data: Optional[dict[str, Any]] = None
    headers: Optional[dict[str, str]] = None
    timeout: tuple[int, int] = (30, 90)
    retry_policy: RetryPolicy = RetryPolicy.STANDARD
    max_retries: int = 3
    initial_delay: float = 1.0
    backoff_factor: float = 2.0
    apply_rate_limiting: bool = True
    endpoint_label: Optional[str] = None
    api_description: str = "API Request"

    def __post_init__(self) -> None:
        if self.retry_policy == RetryPolicy.NONE:
            self.max_retries = 0
        elif self.retry_policy == RetryPolicy.RESILIENT:
            self.max_retries = 5
            self.initial_delay = 2.0


@dataclass
class RequestResult:
    """Result of an API request."""

    data: Any = None
    response: Optional[RequestsResponse] = None
    success: bool = False
    status_code: Optional[int] = None
    error: Optional[str] = None
    attempts: int = 1
    duration_seconds: float = 0.0


class APIManager:
    """Manages API interactions and session state."""

    def __init__(self) -> None:
        """Initialize the APIManager."""
        self._requests_session = requests.Session()
        self._setup_requests_session()
        logger.debug("APIManager initialized")

    def _setup_requests_session(self) -> None:
        """Configure the requests session with connection pooling."""
        adapter = HTTPAdapter(
            pool_connections=20,
            pool_maxsize=50,
        )
        self._requests_session.mount("http://", adapter)
        self._requests_session.mount("https://", adapter)

    def request(self, config: RequestConfig, rate_limiter: Any = None) -> RequestResult:
        """
        Execute a unified API request with rate limiting and retries.

        Args:
            config: Request configuration.
            rate_limiter: Optional rate limiter instance.

        Returns:
            RequestResult object.
        """
        endpoint_label = config.endpoint_label or config.url
        result = RequestResult()
        start_time = time.time()

        for attempt in range(1, config.max_retries + 2):
            result.attempts = attempt

            # Apply rate limiting
            if config.apply_rate_limiting and rate_limiter:
                rate_limiter.wait(endpoint_label)

            try:
                response = self._requests_session.request(
                    method=config.method.upper(),
                    url=config.url,
                    headers=config.headers,
                    data=config.data,
                    json=config.json_data,
                    timeout=config.timeout,
                )

                result.response = response
                result.status_code = response.status_code

                if 200 <= response.status_code < 300:
                    result.success = True
                    try:
                        result.data = response.json()
                    except ValueError:
                        result.data = response.text
                    break

                # Handle retriable errors
                if response.status_code in {429, 500, 502, 503, 504}:
                    if attempt <= config.max_retries:
                        delay = config.initial_delay * (
                            config.backoff_factor ** (attempt - 1)
                        )
                        logger.warning(
                            f"API error {response.status_code}. Retrying in {delay:.2f}s..."
                        )
                        time.sleep(delay)
                        continue

                result.error = f"HTTP {response.status_code}: {response.text}"
                break

            except Exception as e:
                result.error = str(e)
                if attempt <= config.max_retries:
                    delay = config.initial_delay * (
                        config.backoff_factor ** (attempt - 1)
                    )
                    logger.warning(f"Request failed: {e}. Retrying in {delay:.2f}s...")
                    time.sleep(delay)
                    continue
                break

        result.duration_seconds = time.time() - start_time
        return result
