"""Smoke test for the initial Streamlit workspace."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_receipt_workspace_loads():
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py").run(timeout=20)
    assert not app.exception
    assert app.title[0].value == "Personal Inflation Tracker"
    assert len(app.get("file_uploader")) == 1


def test_manual_review_opens():
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py").run(timeout=20)
    next(button for button in app.button if button.label == "Enter receipt manually").click().run(timeout=20)
    assert not app.exception
    assert any(field.label == "Store" for field in app.text_input)
    assert any(field.label == "Purchase date" for field in app.date_input)


def test_dashboard_with_saved_receipts(tmp_path, monkeypatch):
    from datetime import date
    from decimal import Decimal

    from inflation_tracker import dashboard_ui, receipt_ui
    from inflation_tracker.database.repository import SQLiteReceiptRepository
    from inflation_tracker.models.receipt import GroceryItem, Receipt

    path = tmp_path / "receipts.sqlite3"
    repository = SQLiteReceiptRepository(path)
    for month, price in [(1, "4.00"), (2, "5.00")]:
        repository.save(Receipt("Example Market", date(2026, month, 1), (
            GroceryItem("Milk", Decimal(1), "l", Decimal(price), "Dairy"),
        )))
    monkeypatch.setattr(dashboard_ui, "DATABASE_PATH", path)
    monkeypatch.setattr(receipt_ui, "DATABASE_PATH", path)
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py").run(timeout=20)
    assert not app.exception
    assert any(metric.label == "Personal grocery inflation" and metric.value == "+25.00%"
               for metric in app.metric)


def test_dashboard_fetches_cpi_for_selected_months(tmp_path, monkeypatch):
    from datetime import date
    from decimal import Decimal

    from inflation_tracker import dashboard_ui, receipt_ui
    from inflation_tracker.database.repository import SQLiteReceiptRepository
    from inflation_tracker.integrations.bls import BLSClient
    from inflation_tracker.models.receipt import GroceryItem, Receipt

    path = tmp_path / "receipts.sqlite3"
    repository = SQLiteReceiptRepository(path)
    for month, price in [(1, "4"), (2, "5")]:
        repository.save(Receipt("Example", date(2026, month, 1), (
            GroceryItem("Milk", Decimal(1), "l", Decimal(price)),
        )))
    monkeypatch.setattr(dashboard_ui, "DATABASE_PATH", path)
    monkeypatch.setattr(receipt_ui, "DATABASE_PATH", path)
    monkeypatch.setattr(BLSClient, "fetch", lambda self, first, last: {
        "2026-01": Decimal(100), "2026-02": Decimal(102),
    })
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / "app.py").run(timeout=20)
    next(button for button in app.button if button.label == "Fetch US CPI").click().run(timeout=20)
    assert not app.exception
    assert any(metric.label == "US food-at-home CPI change" and metric.value == "+2.00%"
               for metric in app.metric)
