"""Streamlit receipt review and history views."""

from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
import sqlite3

import pandas as pd
import streamlit as st

from inflation_tracker.database.repository import DuplicateReceiptError, SQLiteReceiptRepository
from inflation_tracker.models.receipt import GroceryItem, Receipt
from inflation_tracker.parsing.receipt_parser import ReceiptDraft

DATABASE_PATH = Path(__file__).resolve().parents[2] / "data" / "receipts.sqlite3"
COLUMNS = ["name", "quantity", "unit", "total", "category"]


def review_receipt(draft: ReceiptDraft, draft_id: str) -> None:
    """Collect reviewed fields and save only after explicit submission."""
    st.subheader("Review receipt")
    st.caption("Confirm the store, date, quantities, units and USD line totals before saving.")
    if draft.unparsed_lines:
        with st.expander("Unparsed lines"):
            st.write("\n".join(draft.unparsed_lines))
    rows = [
        {"name": item.name, "quantity": float(item.quantity), "unit": item.unit,
         "total": float(item.total), "category": item.category}
        for item in draft.items
    ]
    frame = pd.DataFrame(rows, columns=COLUMNS).astype(
        {"name": "string", "quantity": "float64", "unit": "string",
         "total": "float64", "category": "string"}
    )
    with st.form(f"review_{draft_id}"):
        store = st.text_input("Store", value=draft.store)
        purchased_on = st.date_input("Purchase date", value=draft.purchased_on or date.today())
        edited = st.data_editor(
            frame, num_rows="dynamic", use_container_width=True,
            column_config={
                "quantity": st.column_config.NumberColumn("Quantity", min_value=0.001, format="%.3f"),
                "total": st.column_config.NumberColumn("Line total (USD)", min_value=0.01, format="%.2f"),
                "unit": st.column_config.TextColumn("Unit"),
            },
            key=f"items_{draft_id}",
        )
        confirmed = st.checkbox("I have checked these receipt details")
        submitted = st.form_submit_button("Save receipt", type="primary")
    if submitted:
        if not confirmed:
            st.error("Confirm the receipt details before saving.")
            return
        try:
            items = tuple(
                GroceryItem(
                    name="" if pd.isna(row["name"]) else str(row["name"]).strip(),
                    quantity=Decimal(str(row["quantity"])),
                    unit="" if pd.isna(row["unit"]) else str(row["unit"]).strip(),
                    total=Decimal(str(row["total"])),
                    category="Uncategorized" if pd.isna(row["category"]) else str(row["category"]).strip() or "Uncategorized",
                )
                for _, row in edited.iterrows()
            )
            receipt = Receipt(store.strip(), purchased_on, items)
            receipt_id = SQLiteReceiptRepository(DATABASE_PATH).save(receipt)
            st.success(f"Receipt {receipt_id} saved.")
        except DuplicateReceiptError as exc:
            st.warning(str(exc))
        except (ValueError, InvalidOperation) as exc:
            st.error(f"Check the receipt fields: {exc}")
        except sqlite3.Error:
            st.error("The receipt could not be saved to the local database.")


def receipt_history() -> None:
    """Display reviewed receipts stored on this machine."""
    st.subheader("Receipt history")
    if not DATABASE_PATH.exists():
        st.info("No receipts saved yet.")
        return
    try:
        receipts = SQLiteReceiptRepository(DATABASE_PATH).list_receipts()
    except sqlite3.Error:
        st.error("The local receipt history could not be loaded.")
        return
    if not receipts:
        st.info("No receipts saved yet.")
    for receipt_id, receipt in receipts:
        with st.expander(f"{receipt.purchased_on.isoformat()} · {receipt.store} · Receipt {receipt_id}"):
            st.dataframe(pd.DataFrame([
                {"Item": item.name, "Quantity": str(item.quantity), "Unit": item.unit,
                 "Line total": str(item.total), "Category": item.category}
                for item in receipt.items
            ]), use_container_width=True)
            st.caption(f"Items total: {sum(item.total for item in receipt.items):.2f}")
