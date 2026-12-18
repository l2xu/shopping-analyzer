"""Read the Lidl login cookies from a locally installed browser."""

from typing import Optional

import browser_cookie3
import requests

from config import LidlConfig


def extract_browser_cookies(browser: str) -> Optional[requests.Session]:
    """
    Read the Lidl login cookies from the given browser.

    The user has to be logged in to Lidl Plus on the Lidl website in that
    browser. The cookies are only kept in memory, never written to disk.

    Args:
        browser: Browser key from LidlConfig.SUPPORTED_BROWSERS (e.g. 'firefox', 'safari')

    Returns:
        requests.Session: Session with the Lidl cookies, or None on error
    """
    browsers = LidlConfig.get_available_browsers()
    if browser not in browsers:
        print(f"✗ Browser wird nicht unterstützt: {browser}")
        print(f"Verfügbar: {', '.join(browsers.values())}")
        return None

    browser_name = browsers[browser]
    cookie_domain = LidlConfig.get_cookie_domain()
    print(f"Lese Cookies für {cookie_domain} aus {browser_name}...")

    try:
        # browser_cookie3 has one loader function per browser, named like our keys
        cookies = getattr(browser_cookie3, browser)(domain_name=cookie_domain)
    except PermissionError:
        print(f"✗ macOS erlaubt keinen Zugriff auf die {browser_name}-Cookies.")
        print("Gib deinem Terminal (bzw. VS Code) unter Systemeinstellungen →")
        print("Datenschutz & Sicherheit → Festplattenvollzugriff die Berechtigung")
        print("und starte das Terminal danach neu.")
        return None
    except browser_cookie3.BrowserCookieError as e:
        if "key for cookie decryption" in str(e):
            print(f"✗ {browser_name}-Cookies konnten nicht entschlüsselt werden.")
            print("Unter macOS fragt der Schlüsselbund nach deinem Passwort: bitte mit")
            print("„Erlauben“ bestätigen. Klappt es weiter nicht, nimm Firefox oder Safari.")
        else:
            print(f"✗ Keine Cookies von {browser_name} gefunden: {e}")
            print(f"Ist {browser_name} installiert und wurde schon einmal geöffnet?")
        return None
    except Exception as e:
        print(f"✗ Fehler beim Lesen der Cookies aus {browser_name}: {e}")
        return None

    session = requests.Session()
    for cookie in cookies:
        session.cookies.set_cookie(
            requests.cookies.create_cookie(
                domain=cookie.domain,
                name=cookie.name,
                value=cookie.value,
                secure=cookie.secure,
                path=cookie.path,
            )
        )

    if not session.cookies:
        print(f"✗ Keine Lidl-Cookies in {browser_name} gefunden.")
        print(
            f"Bitte melde dich in {browser_name} auf {LidlConfig.get_base_url()} "
            "bei Lidl Plus an und starte das Programm dann erneut."
        )
        return None

    print(f"✓ {len(session.cookies)} Cookies aus {browser_name} gelesen")
    return session
