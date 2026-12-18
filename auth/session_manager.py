"""Session management and API connection testing."""

import json
from typing import Optional
import requests

from config import LidlConfig
from cli.prompts import select_browser
from .browser_auth import extract_browser_cookies


def setup_and_test_session(browser: Optional[str] = None) -> Optional[requests.Session]:
    """
    Common setup logic for both initial_setup and update_data.
    Handles browser selection, cookie extraction, and API testing.

    Args:
        browser: Browser key from LidlConfig.SUPPORTED_BROWSERS (e.g. 'firefox').
                 If None, prompts user interactively.

    Returns:
        requests.Session: Authenticated session if successful, None otherwise
    """
    # Use provided browser or prompt user interactively
    if browser is None:
        browser = select_browser()
        if browser is None:
            return None

    session = extract_browser_cookies(browser)
    if not session:
        return None

    # Test API connection
    if not test_api_connection(session):
        return None

    return session


def test_api_connection(session: requests.Session) -> bool:
    """
    Test if the API connection with extracted cookies works.

    Args:
        session: requests.Session with authentication cookies

    Returns:
        bool: True if connection works, False otherwise
    """
    print("Teste API-Verbindung...")

    try:
        # Test the tickets API endpoint
        response = session.get(
            f"{LidlConfig.get_tickets_url()}?country={LidlConfig.get_country_code()}&page=1",
            timeout=LidlConfig.DEFAULT_TIMEOUT,
        )
        response.raise_for_status()

        data = response.json()
        if "items" in data and len(data["items"]) > 0:
            print(
                f"✓ API-Verbindung erfolgreich! {data['totalCount']} Kassenbons gefunden"
            )
            return True
        else:
            print("⚠ API-Antwort enthält keine Kassenbons")
            return False

    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 401:
            print("✗ API-Verbindung fehlgeschlagen: Nicht autorisiert (401)")
            print(
                "Bitte stelle sicher, dass du in deinem Browser bei Lidl angemeldet bist."
            )
            print(
                f"Öffne {LidlConfig.get_base_url()} im Browser und melde dich an, bevor du das Programm ausführst."
            )
        else:
            print(f"✗ API-Verbindungsfehler ({e.response.status_code}): {e}")
        return False
    except requests.exceptions.RequestException as e:
        print(f"✗ API-Verbindungsfehler: {e}")
        return False
    except json.JSONDecodeError as e:
        print(f"✗ JSON-Decodierungsfehler: {e}")
        return False
