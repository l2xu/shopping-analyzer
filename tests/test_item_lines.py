"""Tests for splitting receipt lines into items (parsing/items_extractor.py).

Real receipts give every printed line an id (purchase_list_line_N), and all
spans of a line carry the article's data-art-* attributes.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bs4 import BeautifulSoup

from parsing.items_extractor import extract_receipt_items_from_html


def line(number, art_id, description, unit_price, texts, quantity=None):
    """Build the spans of one printed receipt line."""
    qty_attr = f' data-art-quantity="{quantity}"' if quantity else ""
    return "".join(
        f'<span class="article" id="purchase_list_line_{number}" data-art-id="{art_id}"'
        f' data-art-description="{description}" data-unit-price="{unit_price}"{qty_attr}>'
        f"{text}</span>"
        for text in texts
    )


def items_of(*lines):
    soup = BeautifulSoup(f'<span class="purchase_list">{"".join(lines)}</span>', "html.parser")
    return [(i["name"], i["quantity"], i["unit"]) for i in extract_receipt_items_from_html(soup)]


def test_repeated_article_on_consecutive_lines_gives_separate_items():
    items = items_of(
        line(1, "0006062", "Spaghetti", "0,79", ["Spaghetti", "  0,79 x   2", "    1,58 A"], "2"),
        line(2, "0006062", "Spaghetti", "0,79", ["Spaghetti", "           0,79 A"]),
    )
    assert items == [("Spaghetti", "2", "stk"), ("Spaghetti", "1", "stk")]


def test_repeated_article_on_separate_lines_gives_separate_items():
    items = items_of(
        line(1, "0008076", "Bio Kurk. Shot", "1,19", ["Bio Kurk. Shot", "   1,19 B"]),
        line(2, "0004300", "Pfand 0,25 EM", "0,25", ["Pfand 0,25 EM", "   0,25 B"]),
        line(3, "0008089", "Bio Ingwer Shot", "1,19", ["Bio Ingwer Shot", "   1,19 B"]),
        line(4, "0004300", "Pfand 0,25 EM", "0,25", ["Pfand 0,25 EM", "   0,25 B"]),
    )
    assert [name for name, _, _ in items].count("Pfand 0,25 EM") == 2
    assert len(items) == 4


def test_weight_line_after_name_line_belongs_to_the_item():
    items = items_of(
        line(1, "0082345", "Zucchini", "1,29", ["Zucchini", "   0,44 A"], "0,34"),
        line(2, "0082345", "Zucchini", "1,29", ["  0,340 kg x 1,29   EUR/kg"], "0,34"),
    )
    assert items == [("Zucchini", "0,340", "kg")]


def test_weight_line_before_name_line_belongs_to_the_item():
    # Lidl Bulgaria prints the weight line first; two weighings of one article
    items = items_of(
        line(1, "0082440", "ДОМАТИ РОМА", "3,55", ["0,248 x 3,55"], "0,2"),
        line(2, "0082440", "ДОМАТИ РОМА", "3,55", ["ДОМАТИ РОМА", "   0,88 B"], "0,2"),
        line(3, "0082440", "ДОМАТИ РОМА", "3,55", ["0,512 x 3,55"], "0,5"),
        line(4, "0082440", "ДОМАТИ РОМА", "3,55", ["ДОМАТИ РОМА", "   1,82 B"], "0,5"),
    )
    assert items == [("ДОМАТИ РОМА", "0,248", "kg"), ("ДОМАТИ РОМА", "0,512", "kg")]


def test_art_id_is_stored():
    soup = BeautifulSoup(
        line(1, "0028948", "Kichererbsen", "0,59", ["Kichererbsen", "   0,59 A"]),
        "html.parser",
    )
    assert extract_receipt_items_from_html(soup)[0]["art_id"] == "0028948"
