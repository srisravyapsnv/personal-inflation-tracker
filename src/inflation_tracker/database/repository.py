"""SQLite persistence for reviewed receipts."""

import hashlib
import json
import sqlite3
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Iterator, Protocol

from inflation_tracker.models.receipt import GroceryItem, Receipt


class DuplicateReceiptError(ValueError):
    """A receipt with the same reviewed contents already exists."""


class ReceiptRepository(Protocol):
    """Storage interface used by the receipt workspace."""

    def save(self, receipt: Receipt) -> int: ...
    def list_receipts(self) -> list[tuple[int, Receipt]]: ...


def fingerprint(receipt: Receipt) -> str:
    """Identify equivalent reviewed receipts regardless of item order."""
    items = sorted(
        (item.name.strip().casefold(), str(item.quantity.normalize()),
         item.unit.strip().casefold(), str(item.total.normalize()))
        for item in receipt.items
    )
    contents = [receipt.store.strip().casefold(), receipt.purchased_on.isoformat(), items]
    return hashlib.sha256(json.dumps(contents, ensure_ascii=False).encode()).hexdigest()


class SQLiteReceiptRepository:
    """Store receipts and their line items in a local SQLite database."""

    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS receipts (
                    id INTEGER PRIMARY KEY,
                    store TEXT NOT NULL,
                    purchased_on TEXT NOT NULL,
                    fingerprint TEXT NOT NULL UNIQUE
                );
                CREATE TABLE IF NOT EXISTS items (
                    id INTEGER PRIMARY KEY,
                    receipt_id INTEGER NOT NULL REFERENCES receipts(id) ON DELETE CASCADE,
                    name TEXT NOT NULL,
                    quantity TEXT NOT NULL,
                    unit TEXT NOT NULL,
                    total TEXT NOT NULL,
                    category TEXT NOT NULL
                );
            """)
            with connection:
                yield connection
        finally:
            connection.close()

    def save(self, receipt: Receipt) -> int:
        """Save a receipt and its items atomically, rejecting duplicates."""
        digest = fingerprint(receipt)
        with self._connection() as connection:
            try:
                cursor = connection.execute(
                    "INSERT INTO receipts (store, purchased_on, fingerprint) VALUES (?, ?, ?)",
                    (receipt.store.strip(), receipt.purchased_on.isoformat(), digest),
                )
            except sqlite3.IntegrityError as exc:
                raise DuplicateReceiptError("A matching receipt is already saved.") from exc
            receipt_id = cursor.lastrowid
            assert receipt_id is not None
            connection.executemany(
                "INSERT INTO items (receipt_id, name, quantity, unit, total, category) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                [(receipt_id, item.name.strip(), str(item.quantity), item.unit.strip(),
                  str(item.total), item.category.strip()) for item in receipt.items],
            )
            return receipt_id

    def list_receipts(self) -> list[tuple[int, Receipt]]:
        """Return stored receipts newest purchase date first."""
        with self._connection() as connection:
            result = []
            for row in connection.execute("SELECT * FROM receipts ORDER BY purchased_on DESC, id DESC"):
                items = tuple(
                    GroceryItem(item["name"], Decimal(item["quantity"]), item["unit"],
                                Decimal(item["total"]), item["category"])
                    for item in connection.execute(
                        "SELECT * FROM items WHERE receipt_id = ? ORDER BY id", (row["id"],)
                    )
                )
                result.append((row["id"], Receipt(row["store"], date.fromisoformat(row["purchased_on"]), items)))
            return result
