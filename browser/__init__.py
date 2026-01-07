"""
Browser Automation Package.

This package provides browser automation utilities using undetected_chromedriver
for stealth browser automation that avoids common detection mechanisms.
"""

from browser.chromedriver import init_webdvr

__all__ = [
    "init_webdvr",
]

