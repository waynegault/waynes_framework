#!/usr/bin/env python3

"""
Browser Manager - Handles all browser/WebDriver operations.

Provides a clean separation of concerns for browser management,
including initialization, session validation, and cleanup.
"""

import logging
import sys
import time
from typing import Any, Optional

from browser.chromedriver import init_webdvr

logger = logging.getLogger(__name__)


class BrowserManager:
    """Manages browser/WebDriver operations and state."""

    def __init__(self) -> None:
        """Initialize the BrowserManager."""
        self.driver: Any = None
        self.driver_live: bool = False
        self.browser_needed: bool = False
        self.session_start_time: Optional[float] = None

        logger.debug("BrowserManager initialized")

    def start_browser(
        self, headless: bool = False, user_data_dir: Optional[str] = None
    ) -> bool:
        """
        Start the browser session.

        Args:
            headless: Whether to run in headless mode.
            user_data_dir: Optional path to user data directory.

        Returns:
            bool: True if browser started successfully, False otherwise
        """
        try:
            if self.is_session_valid():
                logger.debug("Browser already running and valid")
                return True

            logger.debug("Initializing browser...")
            self.driver = init_webdvr(headless=headless, user_data_dir=user_data_dir)

            if not self.driver:
                logger.error("WebDriver initialization failed.")
                return False

            self.driver_live = True
            self.browser_needed = True
            self.session_start_time = time.time()

            logger.info("Browser initialized successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to start browser: {e}")
            self.close_browser()
            return False

    def close_browser(self) -> None:
        """Close the browser and cleanup resources."""
        if self.driver:
            try:
                self.driver.quit()
            except Exception as e:
                logger.warning(f"Error quitting WebDriver: {e}")

        self.driver = None
        self.driver_live = False
        self.browser_needed = False
        self.session_start_time = None

        logger.debug("Browser session closed")

    def is_session_valid(self) -> bool:
        """
        Check if the current browser session is valid.

        Returns:
            bool: True if session is valid, False otherwise
        """
        if not self.driver or not self.driver_live:
            return False

        try:
            # Try a simple operation to check if driver is responsive
            _ = self.driver.current_url
            return True
        except Exception as e:
            logger.debug(f"Browser session invalid: {e}")
            self.driver_live = False
            return False

    def minimize_window(self) -> None:
        """Minimize the browser window."""
        if self.driver:
            try:
                self.driver.minimize_window()
                logger.debug("Browser window minimized")
            except Exception as e:
                logger.warning(f"Failed to minimize browser window: {e}")

    def restore_terminal_focus(self) -> None:
        """Force focus back to the console window on Windows."""
        if sys.platform != "win32":
            return

        try:
            import ctypes

            kernel32 = ctypes.windll.kernel32
            user32 = ctypes.windll.user32
            hwnd = kernel32.GetConsoleWindow()
            if hwnd:
                user32.SetForegroundWindow(hwnd)
        except Exception as e:
            logger.debug(f"Unable to restore terminal focus: {e}")

    def ensure_driver_live(self, action_name: Optional[str] = None) -> bool:
        """
        Ensure the browser driver is initialized and responsive.

        This method checks if a driver exists and is valid. If not,
        it attempts to start a new browser session.

        Args:
            action_name: Optional name of the action requiring the driver.

        Returns:
            bool: True if driver is live and ready, False otherwise.
        """
        if self.is_session_valid():
            logger.debug(f"Driver already live for action: {action_name or 'unknown'}")
            return True

        logger.info(f"Starting browser for action: {action_name or 'unknown'}")
        return self.start_browser()
