"""Extract receipt items from HTML content."""

import re
from typing import List, Dict, Any
from bs4 import BeautifulSoup, Tag


def _normalize(text: str) -> str:
    """Collapse whitespace so printed text and attributes can be compared."""
    return " ".join(text.split())


def _split_run(run: List[List[Tag]], description: str) -> List[List[Tag]]:
    """
    Split consecutive lines of the same article into one span list per item.

    A line that shows the article name starts an item. Other lines, such as
    the weight line of a kg article ("0,340 kg x 1,29 EUR/kg"), belong to
    that item: in German receipts they follow the name line, in Bulgarian
    receipts ("0,248 x 3,55") they come before it.
    """
    name = _normalize(description)

    def is_name_line(line: List[Tag]) -> bool:
        return name in _normalize("".join(span.get_text() for span in line))

    if sum(is_name_line(line) for line in run) <= 1:
        return [[span for line in run for span in line]]

    details_first = not is_name_line(run[0])
    groups: List[List[Tag]] = []
    pending: List[Tag] = []
    for line in run:
        if is_name_line(line):
            groups.append(pending + line)
            pending = []
        elif groups and not details_first:
            groups[-1].extend(line)
        else:
            pending.extend(line)
    if pending:
        groups[-1].extend(pending)
    return groups


def _group_spans_into_items(article_spans: List[Tag]) -> List[List[Tag]]:
    """
    Group the article spans of a receipt into one span list per purchased item.

    Every printed line has its own id (purchase_list_line_N). The same
    article can be on several lines, e.g. "Spaghetti 0,79 x 2" followed by
    "Spaghetti 0,79", or "Pfand 0,25" twice. Each of those lines is a
    purchase of its own and must not be merged.

    Without line ids all spans of an article form one item.
    """
    spans = [
        span
        for span in article_spans
        if span.get("data-art-id") and span.get("data-art-description")
    ]

    def key(span: Tag):
        return (span.get("data-art-id"), span.get("data-art-description"))

    if not any(span.get("id") for span in spans):
        by_article: Dict[Any, List[Tag]] = {}
        for span in spans:
            by_article.setdefault(key(span), []).append(span)
        return list(by_article.values())

    # Printed lines in receipt order: (article, [spans])
    lines: List[Any] = []
    for span in spans:
        if lines and lines[-1][0] == key(span) and lines[-1][1][-1].get("id") == span.get("id"):
            lines[-1][1].append(span)
        else:
            lines.append((key(span), [span]))

    # Consecutive lines of the same article form a run, which may hold several items
    groups: List[List[Tag]] = []
    run: List[List[Tag]] = []
    for index, (article, line) in enumerate(lines):
        run.append(line)
        is_last = index == len(lines) - 1
        if is_last or lines[index + 1][0] != article:
            groups.extend(_split_run(run, article[1]))
            run = []
    return groups


def extract_receipt_items_from_html(soup: BeautifulSoup) -> List[Dict[str, Any]]:
    """Extract items from receipt using the exact logic from the provided code snippet."""
    items = []
    try:
        # Find all article spans (they contain data-art-* attributes)
        article_spans = soup.find_all("span", class_="article")

        if not article_spans:
            print(f"Keine Artikel-Spans gefunden")
            return items

        # Process each purchased item
        for spans in _group_spans_into_items(article_spans):
            try:
                # Get the first span (should contain all the data attributes)
                main_span = spans[0]

                # Extract item details from data attributes
                art_description = main_span.get("data-art-description", "")
                art_quantity = main_span.get("data-art-quantity", "1")
                unit_price = main_span.get("data-unit-price", "")

                if not art_description or not unit_price:
                    continue

                # Extract total price from span text - look for the bold price
                total_price_text = unit_price  # Default to unit price
                for span in spans:
                    # Check if this span has the css_bold class (indicating it's the total price)
                    span_class = span.get("class", [])
                    if "css_bold" in span_class:
                        span_text = span.get_text().strip()
                        # Look for price pattern (digits,digits)
                        if re.match(r"^\d+,\d+$", span_text):
                            # Check if this is likely the total price (not unit price)
                            try:
                                price_val = float(span_text.replace(",", "."))
                                unit_val = float(unit_price.replace(",", "."))
                                qty_val = float(art_quantity.replace(",", "."))

                                # If this matches the expected total, use it
                                expected_total = unit_val * qty_val
                                if abs(price_val - expected_total) < 0.01:
                                    total_price_text = span_text
                                    break
                            except (ValueError, AttributeError):
                                pass

                # Determine unit (kg or stk).
                # Primary signal: a non-integer quantity (e.g. "0,7", "1,4") means
                # the item is priced per kg.  Whole-number quantities with a trailing
                # ",0" (e.g. "2,0" for 2 pieces) must remain stk.
                unit = "stk"
                try:
                    qty_float = float(art_quantity.replace(",", "."))
                    if qty_float != int(qty_float):
                        unit = "kg"
                except (ValueError, AttributeError):
                    pass
                # Fallback: scan span text for "kg" or "кг" markers
                if unit == "stk":
                    for span in spans:
                        span_text = span.get_text()
                        if "kg" in span_text or "кг" in span_text or "КГ" in span_text:
                            unit = "kg"
                            break

                # For kg items, try to extract precise weight from visible text.
                # The data-art-quantity attribute is truncated to 1 decimal by Lidl's
                # server, while the visible receipt text has full precision.
                # Two known formats:
                #   "0,248 kg"  / "0,248 кг"  (unit label after quantity)
                #   "0,248 x 3,55"            (qty x unit_price, Lidl Bulgaria)
                # Skip if the API already provides 3+ decimal digits.
                api_decimal = re.search(r"[,\.](\d+)", art_quantity)
                api_has_precise = api_decimal and len(api_decimal.group(1)) >= 3
                if unit == "kg" and not api_has_precise:
                    for span in spans:
                        span_text = span.get_text()
                        weight_match = (
                            re.search(r"(\d+[,\.]\d{2,})\s*(?:kg|кг|КГ)", span_text)
                            or re.search(r"(\d+[,\.]\d{2,})\s*x\s*\d", span_text)
                        )
                        if weight_match:
                            text_qty_str = weight_match.group(1)
                            try:
                                text_val = float(text_qty_str.replace(",", "."))
                                api_val = float(art_quantity.replace(",", "."))
                                if abs(text_val - api_val) >= 0.1:
                                    print(
                                        f"Warnung: Sichtbarer Text-Gewichtswert '{text_qty_str}' "
                                        f"weicht erheblich vom API-Wert '{art_quantity}' ab "
                                        f"— API-Wert wird verwendet"
                                    )
                                else:
                                    art_quantity = text_qty_str
                            except (ValueError, AttributeError):
                                art_quantity = text_qty_str
                            break

                # Convert values for calculation
                try:
                    quantity = float(art_quantity.replace(",", "."))
                except (ValueError, AttributeError):
                    quantity = 1.0

                try:
                    price = float(unit_price.replace(",", "."))
                except (ValueError, AttributeError):
                    price = 0.0

                items.append(
                    {
                        # Lidl's article number: identifies a product across
                        # receipts, even when its printed name differs
                        "art_id": main_span.get("data-art-id"),
                        "name": art_description,
                        "price": unit_price,
                        "quantity": art_quantity,
                        "unit": unit,
                    }
                )

            except Exception as e:
                print(f"Fehler beim Extrahieren eines Artikels: {e}")

    except Exception as e:
        print(f"Artikel nicht gefunden: {e}")

    return items
