"""Tests for structured receipt extraction and local persistence."""

from datetime import date
from decimal import Decimal

import pytest

from inflation_tracker.database.repository import DuplicateReceiptError, SQLiteReceiptRepository
from inflation_tracker.models.receipt import GroceryItem, Receipt
from inflation_tracker.parsing.receipt_parser import parse_receipt


def test_parse_receipt():
    draft = parse_receipt(
        "Market House\n12/10/2026\nMILK 2 x 3.50 7.00\n"
        "BANANAS 1.25 lb 0.99 1.24\nBREAD 2.80\nSUBTOTAL 11.04\nTAX 0.50\nTOTAL 11.54"
    )
    assert draft.store == "Market House"
    assert draft.purchased_on == date(2026, 12, 10)
    assert [item.name for item in draft.items] == ["MILK", "BANANAS", "BREAD"]
    assert draft.items[0].unit_price == Decimal("3.50")
    assert draft.items[1].unit == "lb"
    assert draft.items[1].quantity == Decimal("1.25")


def test_missing_and_invalid_fields_are_reviewable():
    draft = parse_receipt("Market\n02/31/2026\nMILK 0.00\n???\nBREAD")
    assert draft.purchased_on is None
    assert not draft.items
    assert "MILK 0.00" in draft.unparsed_lines
    assert "BREAD" in draft.unparsed_lines


@pytest.mark.parametrize("quantity,total", [("0", "1"), ("-1", "1"), ("1", "0"), ("NaN", "1"), ("1", "Infinity")])
def test_invalid_item_values(quantity, total):
    with pytest.raises(ValueError):
        GroceryItem("Milk", Decimal(quantity), "each", Decimal(total))


def test_receipt_requires_store_and_items():
    with pytest.raises(ValueError):
        Receipt("", date.today(), ())
    with pytest.raises(ValueError):
        Receipt("Market", date.today(), ())


def test_persistence_and_duplicate_detection(tmp_path):
    repository = SQLiteReceiptRepository(tmp_path / "receipts.sqlite3")
    milk = GroceryItem("Milk", Decimal("2"), "each", Decimal("7.00"), "Dairy")
    bread = GroceryItem("Bread", Decimal("1"), "each", Decimal("2.80"), "Bakery")
    receipt = Receipt("Market", date(2026, 12, 10), (milk, bread))
    assert repository.list_receipts() == []
    receipt_id = repository.save(receipt)
    assert repository.list_receipts() == [(receipt_id, receipt)]
    with pytest.raises(DuplicateReceiptError):
        repository.save(Receipt("market", receipt.purchased_on, (bread, milk)))
    assert len(repository.list_receipts()) == 1


def test_same_items_different_date_are_distinct(tmp_path):
    repository = SQLiteReceiptRepository(tmp_path / "receipts.sqlite3")
    items = (GroceryItem("Eggs", Decimal(1), "each", Decimal("4.00")),)
    repository.save(Receipt("Market", date(2026, 12, 1), items))
    repository.save(Receipt("Market", date(2026, 12, 2), items))
    assert [r.purchased_on.day for _, r in repository.list_receipts()] == [2, 1]


def test_parsed_receipt_can_be_saved_and_reloaded(tmp_path):
    draft = parse_receipt("Market\n2026-12-10\nEGGS 2 x 4.25\nTOTAL 8.50")
    assert draft.purchased_on is not None
    receipt = Receipt(draft.store, draft.purchased_on, draft.items)
    repository = SQLiteReceiptRepository(tmp_path / "receipts.sqlite3")
    receipt_id = repository.save(receipt)
    assert repository.list_receipts() == [(receipt_id, receipt)]
    assert receipt.items[0].total == Decimal("8.50")
