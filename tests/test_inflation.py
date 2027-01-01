"""Tests for comparable monthly prices and fixed-basket inflation."""

from datetime import date
from decimal import Decimal as D

import pytest

from inflation_tracker.analytics.inflation import (
    calculate_inflation, monthly_prices, monthly_spending, normalize_unit,
)
from inflation_tracker.models.receipt import GroceryItem, Receipt


def item(name, qty, unit, total, category="Food"):
    return GroceryItem(name, D(qty), unit, D(total), category)


def test_normalizes_compatible_units():
    assert normalize_unit("g", D(500)) == ("kg", D("0.500"))
    assert normalize_unit("lb", D(1)) == ("kg", D("0.45359237"))
    assert normalize_unit("bunch", D(1)) is None


def test_fixed_basket_uses_unit_prices_not_changed_quantities():
    receipts = [
        Receipt("A", date(2026, 1, 3), (item("Milk", "1", "l", "4", "Dairy"),)),
        Receipt("A", date(2026, 1, 20), (item(" milk ", "1000", "ml", "6", "Dairy"),)),
        Receipt("B", date(2026, 2, 1), (item("MILK", "4", "l", "24", "Dairy"),)),
    ]
    prices = monthly_prices(receipts)
    result = calculate_inflation(prices["2026-01"], prices["2026-02"])
    assert result.products[0].base_price == D(5)
    assert result.change_pct == D(20)
    assert result.coverage_pct == D(100)
    assert result.categories()["Dairy"] == (D(20), D(20))
    assert monthly_spending(receipts) == {"2026-01": D(10), "2026-02": D(24)}


def test_missing_products_and_incompatible_units_reduce_coverage():
    receipts = [
        Receipt("A", date(2026, 1, 1), (
            item("Rice", "1", "kg", "6"), item("Milk", "1", "l", "4"),
            item("Herbs", "1", "bunch", "10"),
        )),
        Receipt("A", date(2026, 2, 1), (
            item("Rice", "1000", "g", "9"), item("Milk", "1", "each", "8"),
        )),
    ]
    prices = monthly_prices(receipts)
    result = calculate_inflation(prices["2026-01"], prices["2026-02"], D(20))
    assert result.change_pct == D(50)
    assert result.coverage_pct == D(30)
    assert len(result.products) == 1
    assert calculate_inflation(prices["2026-01"], {}).change_pct is None


def test_category_contributions_sum_to_overall():
    prices = monthly_prices([
        Receipt("A", date(2026, 1, 1), (item("Rice", "2", "kg", "10", "Grains"),
                                       item("Milk", "1", "l", "10", "Dairy"))),
        Receipt("A", date(2026, 2, 1), (item("Rice", "1", "kg", "6", "Grains"),
                                       item("Milk", "1", "l", "9", "Dairy"))),
    ])
    result = calculate_inflation(prices["2026-01"], prices["2026-02"])
    assert result.change_pct == D(5)
    assert sum(v[1] for v in result.categories().values()) == D(5)


def test_empty_and_unsupported_data():
    assert monthly_prices([]) == {}
    assert monthly_spending([]) == {}
    assert calculate_inflation({}, {}).change_pct is None
