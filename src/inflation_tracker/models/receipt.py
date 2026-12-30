"""Structured grocery receipts used by parsing, review and storage."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class GroceryItem:
    """A purchased item with a line total in the receipt's currency."""

    name: str
    quantity: Decimal
    unit: str
    total: Decimal
    category: str = "Uncategorized"

    def __post_init__(self) -> None:
        if not self.name.strip() or not self.unit.strip() or not self.category.strip():
            raise ValueError("Item name, unit and category are required.")
        if not self.quantity.is_finite() or self.quantity <= 0:
            raise ValueError("Quantity must be a positive number.")
        if not self.total.is_finite() or self.total <= 0:
            raise ValueError("Line total must be a positive number.")

    @property
    def unit_price(self) -> Decimal:
        """Return the price per purchased unit."""
        return self.total / self.quantity


@dataclass(frozen=True)
class Receipt:
    """A reviewed receipt ready for storage."""

    store: str
    purchased_on: date
    items: tuple[GroceryItem, ...]

    def __post_init__(self) -> None:
        if not self.store.strip():
            raise ValueError("Store name is required.")
        if not isinstance(self.purchased_on, date):
            raise ValueError("Purchase date is required.")
        if not self.items:
            raise ValueError("Add at least one item.")
