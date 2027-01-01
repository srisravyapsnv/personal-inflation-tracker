"""Monthly price tracking and fixed-basket personal inflation."""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal
from typing import Iterable

from inflation_tracker.models.receipt import Receipt

# Factors convert quantities into the canonical unit.
UNITS = {
    "each": ("each", Decimal("1")),
    "ea": ("each", Decimal("1")),
    "kg": ("kg", Decimal("1")),
    "g": ("kg", Decimal("0.001")),
    "lb": ("kg", Decimal("0.45359237")),
    "oz": ("kg", Decimal("0.028349523125")),
    "l": ("l", Decimal("1")),
    "ml": ("l", Decimal("0.001")),
}
ProductKey = tuple[str, str]
Snapshot = dict[ProductKey, "Observation"]


@dataclass(frozen=True)
class Observation:
    """Aggregated monthly purchases of one compatible product."""

    name: str
    category: str
    quantity: Decimal
    spending: Decimal

    @property
    def price(self) -> Decimal:
        return self.spending / self.quantity


@dataclass(frozen=True)
class ProductChange:
    name: str
    unit: str
    category: str
    base_price: Decimal
    current_price: Decimal
    base_cost: Decimal
    current_cost: Decimal

    @property
    def change_pct(self) -> Decimal:
        return (self.current_price / self.base_price - 1) * 100


@dataclass(frozen=True)
class InflationResult:
    products: tuple[ProductChange, ...]
    coverage_pct: Decimal

    @property
    def change_pct(self) -> Decimal | None:
        if not self.products:
            return None
        base = sum(p.base_cost for p in self.products)
        current = sum(p.current_cost for p in self.products)
        return (current / base - 1) * 100

    def categories(self) -> dict[str, tuple[Decimal, Decimal]]:
        """Map category to its inflation and contribution in percentage points."""
        totals: dict[str, list[Decimal]] = defaultdict(lambda: [Decimal(0), Decimal(0)])
        for product in self.products:
            totals[product.category][0] += product.base_cost
            totals[product.category][1] += product.current_cost
        basket_base = sum((v[0] for v in totals.values()), Decimal(0))
        return {
            category: ((current / base - 1) * 100, (current - base) / basket_base * 100)
            for category, (base, current) in totals.items()
        }


def normalize_unit(unit: str, quantity: Decimal) -> tuple[str, Decimal] | None:
    """Convert supported units; unknown units cannot be compared."""
    conversion = UNITS.get(unit.strip().casefold())
    if conversion is None:
        return None
    canonical, factor = conversion
    return canonical, quantity * factor


def monthly_prices(receipts: Iterable[Receipt]) -> dict[str, Snapshot]:
    """Compute quantity-weighted unit prices by month and product."""
    grouped: dict[str, Snapshot] = {}
    for receipt in receipts:
        month = receipt.purchased_on.strftime("%Y-%m")
        snapshot = grouped.setdefault(month, {})
        for item in receipt.items:
            normalized = normalize_unit(item.unit, item.quantity)
            if normalized is None:
                continue
            unit, quantity = normalized
            name = " ".join(item.name.split()).casefold()
            key = (name, unit)
            previous = snapshot.get(key)
            snapshot[key] = Observation(
                previous.name if previous else item.name,
                previous.category if previous else item.category,
                quantity + (previous.quantity if previous else 0),
                item.total + (previous.spending if previous else 0),
            )
    return grouped


def calculate_inflation(
    base: Snapshot, current: Snapshot, baseline_spending: Decimal | None = None
) -> InflationResult:
    """Price the baseline quantities using matched current unit prices."""
    if not base:
        return InflationResult((), Decimal(0))
    products = tuple(
        ProductChange(
            observation.name, key[1], observation.category, observation.price,
            current[key].price, observation.spending, observation.quantity * current[key].price,
        )
        for key, observation in sorted(base.items())
        if key in current
    )
    base_spend = baseline_spending if baseline_spending is not None else sum(
        item.spending for item in base.values()
    )
    if base_spend <= 0:
        return InflationResult((), Decimal(0))
    matched_spend = sum((p.base_cost for p in products), Decimal(0))
    return InflationResult(products, matched_spend / base_spend * 100)


def monthly_spending(receipts: Iterable[Receipt]) -> dict[str, Decimal]:
    """Sum actual spending, including items with unsupported units."""
    totals: dict[str, Decimal] = defaultdict(Decimal)
    for receipt in receipts:
        totals[receipt.purchased_on.strftime("%Y-%m")] += sum(item.total for item in receipt.items)
    return dict(sorted(totals.items()))
