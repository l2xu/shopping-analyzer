"""Tests for reading stored receipts again with initial --refresh."""

import json
from pathlib import Path

import pytest

from config import LidlConfig
from workflows import collector


def receipt(receipt_id, total_price):
    return {
        "id": receipt_id,
        "purchase_date": "2026.05.01",
        "total_price": total_price,
        "items": [{"name": "Milch"}],
    }


def stored_totals(path):
    return {r["id"]: r["total_price"] for r in json.loads(Path(path).read_text())}


@pytest.fixture
def receipts_file(tmp_path, monkeypatch):
    """A receipts file with one receipt the account still lists and one it does not."""
    path = tmp_path / "lidl_receipts.json"
    path.write_text(json.dumps([receipt("old", "1,00"), receipt("gone", "2,00")]))

    monkeypatch.setattr(LidlConfig, "RECEIPTS_JSON_FILE", str(path))
    monkeypatch.setattr(LidlConfig, "REQUEST_DELAY", 0)
    monkeypatch.setattr(collector, "collect_all_receipt_ids", lambda session: ["old", "new"])
    monkeypatch.setattr(
        collector,
        "get_receipt_details_and_html",
        lambda session, receipt_id: receipt(receipt_id, "9,99"),
    )
    return path


def test_initial_skips_stored_receipts(receipts_file):
    processed, skipped, _ = collector.process_all_tickets(session=None)

    assert (processed, skipped) == (1, 0)
    assert stored_totals(receipts_file) == {"old": "1,00", "gone": "2,00", "new": "9,99"}
    assert not Path(str(receipts_file) + ".bak").exists()


def test_refresh_replaces_stored_receipts_and_keeps_unlisted(receipts_file):
    processed, skipped, _ = collector.process_all_tickets(session=None, refresh=True)

    assert (processed, skipped) == (2, 0)
    assert stored_totals(receipts_file) == {"old": "9,99", "gone": "2,00", "new": "9,99"}


def test_refresh_makes_backup_of_previous_file(receipts_file):
    collector.process_all_tickets(session=None, refresh=True)

    backup = Path(str(receipts_file) + ".bak")
    assert stored_totals(backup) == {"old": "1,00", "gone": "2,00"}


def test_refresh_keeps_stored_receipt_when_download_fails(receipts_file, monkeypatch):
    monkeypatch.setattr(collector, "get_receipt_details_and_html", lambda session, receipt_id: None)

    processed, skipped, _ = collector.process_all_tickets(session=None, refresh=True)

    assert (processed, skipped) == (0, 2)
    assert stored_totals(receipts_file) == {"old": "1,00", "gone": "2,00"}
