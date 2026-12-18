"""Configuration constants for Lidl API integration."""

import sys
from typing import Dict


class LidlConfig:
    """Configuration constants for Lidl API integration."""

    # File paths
    RECEIPTS_JSON_FILE = "lidl_receipts.json"

    # Country settings (can be changed via set_country)
    COUNTRY = "de"

    # Request settings
    DEFAULT_TIMEOUT = 15
    REQUEST_DELAY = 0.5
    PAGES_TO_CHECK = 3

    # Browsers the Lidl login cookies can be read from. The keys are the
    # names of the matching browser_cookie3 functions.
    SUPPORTED_BROWSERS = {
        "firefox": "Firefox",
        "chrome": "Chrome",
        "chromium": "Chromium",
        "edge": "Edge",
        "brave": "Brave",
        "safari": "Safari",
    }
    MACOS_ONLY_BROWSERS = {"safari"}

    # API settings
    DEFAULT_PAGE_SIZE = 10

    @classmethod
    def get_available_browsers(cls) -> Dict[str, str]:
        """Get the supported browsers that exist on this operating system."""
        return {
            key: name
            for key, name in cls.SUPPORTED_BROWSERS.items()
            if sys.platform == "darwin" or key not in cls.MACOS_ONLY_BROWSERS
        }

    @classmethod
    def get_base_url(cls) -> str:
        """Get the base URL for the current country."""
        return f"https://www.lidl.{cls.COUNTRY}"

    @classmethod
    def get_tickets_url(cls) -> str:
        """Get the tickets API URL."""
        return f"{cls.get_base_url()}/mre/api/v1/tickets"

    @classmethod
    def get_receipt_url(cls, receipt_id: str) -> str:
        """Get the receipt API URL for a specific receipt."""
        return f"{cls.get_base_url()}/mre/api/v1/tickets/{receipt_id}"

    @classmethod
    def get_country_code(cls) -> str:
        """Get the country code in uppercase (e.g., 'DE', 'BG')."""
        return cls.COUNTRY.upper()

    @classmethod
    def get_language_code(cls) -> str:
        """Get the language code (e.g., 'de-DE', 'bg-BG')."""
        return f"{cls.COUNTRY}-{cls.COUNTRY.upper()}"

    @classmethod
    def get_cookie_domain(cls) -> str:
        """Get the domain for cookie extraction (e.g., 'lidl.de', 'lidl.bg')."""
        return f"lidl.{cls.COUNTRY}"

    @classmethod
    def set_country(cls, country: str) -> None:
        """
        Set the country and update all derived settings.

        Args:
            country: Two-letter country code (e.g., 'de', 'bg', 'nl')
        """
        cls.COUNTRY = country.lower()
