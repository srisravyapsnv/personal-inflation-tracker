"""Conservative parsing of common receipt text layouts."""

import re
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal

from inflation_tracker.models.receipt import GroceryItem

DATE_PATTERN = re.compile(r"\b(\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4})\b")
PRICE_PATTERN = re.compile(r"^(?P<name>.+?)\s+\$?\s*(?P<price>\d+\.\d{2})\s*$")
QUANTITY_PATTERN = re.compile(
    r"^(?P<name>.+?)\s+(?P<qty>\d+(?:\.\d+)?)\s*[xX×]\s*\$?\s*"
    r"(?P<unit_price>\d+\.\d{2})\s+\$?\s*(?P<total>\d+\.\d{2})$"
)
MULTIPACK_PATTERN = re.compile(
    r"^(?P<name>.+?)\s+(?P<qty>\d+(?:\.\d+)?)\s*[xX×]\s*\$?\s*"
    r"(?P<unit_price>\d+\.\d{2})$"
)
WEIGHT_PATTERN = re.compile(
    r"^(?P<name>.+?)\s+(?P<qty>\d+(?:\.\d+)?)\s*(?P<unit>kg|g|lb|oz|l|ml)\s+"
    r"\$?\s*(?P<unit_price>\d+\.\d{2})\s+\$?\s*(?P<total>\d+\.\d{2})$", re.I
)
SUMMARY_PATTERN = re.compile(
    r"^(?:sub\s*total|grand\s*total|total|tax|vat|cash|change|credit|debit|"
    r"balance|amount\s*due|payment|discount|savings|visa|mastercard)\b", re.I
)


@dataclass(frozen=True)
class ReceiptDraft:
    """Best-effort extraction. Missing values require user review."""

    store: str
    purchased_on: date | None
    items: tuple[GroceryItem, ...]
    unparsed_lines: tuple[str, ...]


def parse_receipt(text: str) -> ReceiptDraft:
    """Parse US-style dates and lines ending in a decimal price."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    store = ""
    purchased_on = None
    items = []
    unparsed = []
    for line in lines:
        date_match = DATE_PATTERN.search(line)
        if date_match:
            for fmt in ("%Y-%m-%d", "%m/%d/%Y"):
                try:
                    purchased_on = purchased_on or datetime.strptime(date_match.group(), fmt).date()
                    break
                except ValueError:
                    continue
            continue
        if SUMMARY_PATTERN.match(line):
            continue
        weight_match = WEIGHT_PATTERN.match(line)
        quantity_match = QUANTITY_PATTERN.match(line)
        multipack_match = MULTIPACK_PATTERN.match(line)
        price_match = PRICE_PATTERN.match(line)
        if weight_match:
            try:
                items.append(GroceryItem(weight_match["name"].strip(), Decimal(weight_match["qty"]),
                                         weight_match["unit"].lower(), Decimal(weight_match["total"])))
            except ValueError:
                unparsed.append(line)
        elif multipack_match:
            quantity = Decimal(multipack_match["qty"])
            total = (quantity * Decimal(multipack_match["unit_price"])).quantize(Decimal("0.01"))
            try:
                items.append(GroceryItem(multipack_match["name"].strip(), quantity, "each", total))
            except ValueError:
                unparsed.append(line)
        elif quantity_match or price_match:
            match = quantity_match or price_match
            assert match is not None
            name = match["name"].strip()
            quantity = Decimal(quantity_match["qty"]) if quantity_match else Decimal(1)
            total = Decimal(quantity_match["total"] if quantity_match else match["price"])
            try:
                items.append(GroceryItem(name, quantity, "each", total))
            except ValueError:
                unparsed.append(line)
        elif not store and any(char.isalpha() for char in line):
            store = line
        else:
            unparsed.append(line)
    return ReceiptDraft(store, purchased_on, tuple(items), tuple(unparsed))
