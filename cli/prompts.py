"""User input and selection prompts."""

from typing import Optional

from config import LidlConfig


def select_browser() -> Optional[str]:
    """
    Let the user pick the browser in which they are logged in to Lidl Plus.

    Returns:
        str: Browser key from LidlConfig.SUPPORTED_BROWSERS, or None if cancelled
    """
    browsers = list(LidlConfig.get_available_browsers().items())

    print("\n=== Browser-Auswahl ===")
    print(
        f"In welchem Browser bist du auf {LidlConfig.get_base_url()} "
        "bei Lidl Plus angemeldet?"
    )
    for number, (_, name) in enumerate(browsers, start=1):
        print(f"{number}. {name}")

    while True:
        try:
            choice = input(f"\nWähle einen Browser (1-{len(browsers)}): ").strip()
        except KeyboardInterrupt:
            print("\n\nBrowser-Auswahl abgebrochen.")
            return None

        if choice.isdigit() and 1 <= int(choice) <= len(browsers):
            return browsers[int(choice) - 1][0]
        print(f"Ungültige Eingabe. Bitte wähle eine Zahl von 1 bis {len(browsers)}.")
