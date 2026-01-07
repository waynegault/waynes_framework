#!/usr/bin/env python3

"""
ChromeDriver Management - Handles browser automation initialization.
"""

import logging
from typing import Any, Optional

try:
    import undetected_chromedriver as uc
except ImportError:
    uc = None

logger = logging.getLogger(__name__)


def init_webdvr(
    headless: bool = False, user_data_dir: Optional[str] = None
) -> Optional[Any]:
    """
    Initialize a Chrome WebDriver instance using undetected_chromedriver.

    Args:
        headless: Whether to run in headless mode.
        user_data_dir: Optional path to user data directory.

    Returns:
        WebDriver instance or None if initialization fails.
    """
    if uc is None:
        logger.error(
            "undetected_chromedriver not installed. Browser automation unavailable."
        )
        return None

    try:
        options = uc.ChromeOptions()
        if headless:
            options.add_argument("--headless")

        if user_data_dir:
            options.add_argument(f"--user-data-dir={user_data_dir}")

        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")

        logger.debug("Initializing undetected_chromedriver...")
        driver = uc.Chrome(options=options)

        # Set a reasonable window size
        driver.set_window_size(1280, 1024)

        return driver
    except Exception as e:
        logger.error(f"Failed to initialize WebDriver: {e}")
        return None
