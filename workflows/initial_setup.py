"""Initial setup workflow for extracting all historical receipt data."""

from typing import Optional

from auth import setup_and_test_session
from storage import sort_receipts_by_date
from .collector import process_all_tickets


def initial_setup(browser: Optional[str] = None, refresh: bool = False) -> bool:
    """
    Extract all historical receipt data using the API.

    Args:
        browser: Browser key from LidlConfig.SUPPORTED_BROWSERS (e.g. 'firefox').
                 If None, prompts user interactively.
        refresh: If True, read stored receipts again and replace them, e.g.
                 after a parser fix. A backup of the receipts file is made first.

    Returns:
        bool: True if successful, False otherwise
    """
    if refresh:
        print("=== NEU EINLESEN: Lade alle Kassenbons neu ===")
    else:
        print("=== INITIAL SETUP: Extrahiere alle Kassenbons ===")

    # Setup session with browser selection, cookie extraction, and API testing
    session = setup_and_test_session(browser)
    if not session:
        return False

    # Process all tickets
    processed_count, skipped_count, total_pages = process_all_tickets(
        session, refresh=refresh
    )

    # Final sort
    total_receipts = sort_receipts_by_date()
    print(f"Alle Kassenbons nach Datum sortiert.")

    if refresh:
        print("\n=== NEU EINLESEN ABGESCHLOSSEN ===")
        print(f"Verarbeitete Seiten: {total_pages}")
        print(f"Kassenbons neu eingelesen: {processed_count}")
    else:
        print("\n=== INITIAL SETUP ABGESCHLOSSEN ===")
        print(f"Verarbeitete Seiten: {total_pages}")
        print(f"Neue Kassenbons extrahiert: {processed_count}")
    print(f"Übersprungene Kassenbons: {skipped_count}")
    print(f"Gesamte Kassenbons in Datei: {total_receipts}")

    return True
