"""Tests for totals and savings of a receipt (parsing/receipt_parser.py, info_extractor.py)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from parsing.receipt_parser import parse_receipt_html


def article(number, art_id, name, unit_price, total, quantity=None):
    qty_attr = f' data-art-quantity="{quantity}"' if quantity else ""
    return (
        f'<span class="article" id="purchase_list_line_{number}" data-art-id="{art_id}"'
        f' data-art-description="{name}" data-unit-price="{unit_price}"{qty_attr}>'
        f"{name}                {total} A</span>"
    )


def discount(number, label, amount):
    return f'<span class="discount" id="purchase_list_line_{number}">     {label}             -{amount}</span>'


def box(title, amount):
    return f"¦   {title}   ¦\n¦   {amount} EUR gespart   ¦\n"


def receipt(lines, boxes=""):
    return (
        f'<span class="purchase_list">{chr(10).join(lines)}\n</span>'
        f'<span class="vat_info">{boxes}</span>'
    )


def parse(html, total_amount=0.0):
    return parse_receipt_html(html, "r1", "2026.06.01", total_amount, "Lidl")


def test_only_rabatt_percent_lines_are_sticker_discounts():
    result = parse(receipt([
        article(1, "0001", "Quarkbällchen", "1,49", "1,49"),
        discount(2, "RABATT 30%", "0,45"),
        article(3, "0002", "Haferflocken zart", "0,69", "2,07", "3"),
        discount(4, "Rabatt Haferflocken", "0,15"),
        article(5, "0003", "Waschmittel", "5,79", "5,79"),
        discount(6, "Aktionsrabatt", "0,14"),
    ]))
    assert result["sticker_discount_amount"] == 0.45
    assert result["sticker_discount_pct"] == [30]
    # Every discount line is a regular saving, the sticker one included
    assert result["saved_amount"] == "0,74"


def test_lidl_plus_savings_come_from_the_lidl_plus_box():
    # Since 05/2026 there is an extra box with the sum of all discounts
    html = receipt(
        [article(1, "0001", "Frischkäse", "1,59", "1,59"), discount(2, "Lidl Plus Rabatt", "1,59"),
         article(3, "0002", "Streuselkuchen", "1,99", "1,99"), discount(4, "RABATT 30%", "0,60")],
        box("Gesamter Preisvorteil", "2,19") + box("Mit Lidl Plus", "1,59"),
    )
    assert parse(html)["lidlplus_saved_amount"] == "1,59"


def test_total_discount_box_alone_is_not_lidl_plus_savings():
    html = receipt(
        [article(1, "0001", "Quarkbällchen", "1,49", "1,49"), discount(2, "RABATT 30%", "0,45")],
        box("Gesamter Preisvorteil", "0,45"),
    )
    assert parse(html)["lidlplus_saved_amount"] is None


def test_total_price_is_the_amount_paid_from_the_api():
    html = receipt(
        [article(1, "0001", "Quarkbällchen", "1,49", "1,49"), discount(2, "RABATT 30%", "0,45")],
        box("Gesamter Preisvorteil", "0,45"),
    )
    assert parse(html, total_amount=1.04)["total_price"] == "1,04"


def test_return_lowers_the_total():
    # Issue #34: the return line has a negative price and a negative quantity
    html = receipt(
        [article(1, "0001", "Banane Fair Bio", "1,99", "1,28", "0,644"),
         article(2, "0002", "SodastreamCO2-Zylin.", "19,55", "19,55"),
         article(3, "0003", "RETOURE Sodaw.", "-14,00", "-14,00", "-1")],
        box("Mit Lidl Plus", "0,13"),
    )
    result = parse(html)  # no amount from the API: computed from items and savings
    assert result["total_price_no_saving"] == "6,83"
    assert result["total_price"] == "6,70"
