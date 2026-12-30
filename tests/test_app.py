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
