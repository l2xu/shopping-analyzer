"""Receipt repository for CRUD operations."""

from datetime import datetime
from typing import Dict, Any, Optional

from .file_manager import load_existing_receipts, save_receipts_to_json

# Formats purchase_date has been stored in: "%Y.%m.%d" since the move to the
# Lidl API (10/2025), "%d.%m.%Y %H:%M" in the first, web scraping version.
# Files from users who updated in between contain both.
PURCHASE_DATE_FORMATS = ("%Y.%m.%d", "%d.%m.%Y %H:%M", "%d.%m.%Y")


def parse_purchase_date(date_str: Optional[str]) -> Optional[datetime]:
    """Parse a stored purchase_date in any of the formats used so far."""
    if not date_str:
        return None
    for fmt in PURCHASE_DATE_FORMATS:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    return None


def add_receipt_to_json(receipt_data: Dict[str, Any], verbose: bool = True) -> None:
    """Add or update a single receipt in the JSON file immediately."""
    existing_ids, existing_receipts = load_existing_receipts()

    # Check if receipt already exists and update it
    receipt_updated = False
    for i, existing_receipt in enumerate(existing_receipts):
        # Check both 'id' and 'url' fields for compatibility
        existing_key = existing_receipt.get("id") or existing_receipt.get("url", "")
        new_key = receipt_data.get("id") or receipt_data.get("url", "")

        if existing_key == new_key:
            existing_receipts[i] = receipt_data
            receipt_updated = True
            break

    # If not found, add as new receipt
    if not receipt_updated:
        existing_receipts.append(receipt_data)

    save_receipts_to_json(existing_receipts)

    if verbose:
        action = "aktualisiert" if receipt_updated else "hinzugefügt"
        print(
            f"Kassenbon {action}: {receipt_data['purchase_date']} - {receipt_data['total_price']}"
        )


def sort_receipts_by_date() -> int:
    """Sort all receipts in the JSON file by date (newest first)."""
    _, receipts = load_existing_receipts()

    def get_date_key(receipt):
        return parse_purchase_date(receipt.get("purchase_date")) or datetime.min

    sorted_receipts = sorted(receipts, key=get_date_key, reverse=True)
    save_receipts_to_json(sorted_receipts)
    return len(sorted_receipts)
