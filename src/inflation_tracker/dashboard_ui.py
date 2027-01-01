"""Interactive views for monthly grocery analytics."""

import sqlite3

import pandas as pd
import streamlit as st

from inflation_tracker.analytics.inflation import calculate_inflation, monthly_prices, monthly_spending
from inflation_tracker.database.repository import SQLiteReceiptRepository
from inflation_tracker.integrations.bls import BLSError, BLSClient, compare_cpi
from inflation_tracker.receipt_ui import DATABASE_PATH


@st.cache_resource
def bls_client() -> BLSClient:
    return BLSClient()


def dashboard() -> None:
    """Render analytics from saved local receipts."""
    st.subheader("Grocery analytics")
    st.caption("Monthly price comparisons use reviewed purchases in USD.")
    if not DATABASE_PATH.exists():
        st.info("Save a receipt in the receipt workspace to start your history.")
        return
    try:
        receipts = [receipt for _, receipt in SQLiteReceiptRepository(DATABASE_PATH).list_receipts()]
    except sqlite3.Error:
        st.error("The local receipt history could not be loaded.")
        return
    if not receipts:
        st.info("Save a receipt in the receipt workspace to start your history.")
        return

    prices = monthly_prices(receipts)
    months = sorted(prices)
    left, right = st.columns(2)
    start = left.selectbox("Baseline month", months, index=0)
    end_options = [month for month in months if month >= start]
    end = right.selectbox("Comparison month", end_options, index=len(end_options) - 1)
    selected = [month for month in months if start <= month <= end]
    spending = monthly_spending(receipts)
    st.subheader("Grocery spending")
    spend_frame = pd.DataFrame(
        {"Month": selected, "Spending (USD)": [float(spending[m]) for m in selected]}
    ).set_index("Month")
    if len(selected) == 1:
        st.metric("Recorded spending", f"${spending[start]:,.2f}")
    else:
        st.line_chart(spend_frame)

    rows = []
    for receipt in receipts:
        month = receipt.purchased_on.strftime("%Y-%m")
        if start <= month <= end:
            rows.extend({
                "date": receipt.purchased_on.isoformat(), "store": receipt.store,
                "item": item.name, "quantity": str(item.quantity), "unit": item.unit,
                "line_total_usd": str(item.total), "category": item.category,
            } for item in receipt.items)
    st.download_button("Export selected receipts (CSV)", pd.DataFrame(rows).to_csv(index=False),
                       file_name="grocery-receipts.csv", mime="text/csv")

    if start == end:
        st.info("Choose two different months with purchases to calculate inflation.")
        return
    result = calculate_inflation(prices[start], prices[end], spending[start])
    change = result.change_pct
    if change is None:
        st.info("No comparable products were found in these months.")
    else:
        a, b = st.columns(2)
        a.metric("Personal grocery inflation", f"{change:+.2f}%")
        b.metric("Baseline spending covered", f"{result.coverage_pct:.1f}%")
        st.caption("Fixed baseline quantities, priced using matched monthly unit prices. "
                   "Unmatched products and unsupported units are excluded.")
        st.subheader("Product price changes")
        product_frame = pd.DataFrame([
            {"Product": p.name, "Unit": p.unit, "Category": p.category,
             "Baseline price (USD)": float(p.base_price),
             "Comparison price (USD)": float(p.current_price), "Change (%)": float(p.change_pct)}
            for p in result.products
        ])
        st.dataframe(product_frame, hide_index=True, use_container_width=True)
        st.subheader("Category contributions")
        category_frame = pd.DataFrame([
            {"Category": category, "Inflation (%)": float(values[0]),
             "Contribution (pp)": float(values[1])}
            for category, values in sorted(result.categories().items())
        ]).set_index("Category")
        st.bar_chart(category_frame[["Contribution (pp)"]])
        st.dataframe(category_frame, use_container_width=True)

    st.subheader("Product price history")
    keys = sorted({key for month in selected for key in prices[month]})
    if keys:
        key = st.selectbox("Product and normalized unit", keys, format_func=lambda k: f"{k[0]} / {k[1]}")
        history = [{"Month": month, "Unit price (USD)": float(prices[month][key].price)}
                   for month in selected if key in prices[month]]
        if len(history) > 1:
            st.line_chart(pd.DataFrame(history).set_index("Month"))
        else:
            st.caption("Only one monthly observation is available for this product.")
            st.dataframe(pd.DataFrame(history), hide_index=True)
    else:
        st.caption("No supported product units were recorded.")

    st.subheader("US CPI comparison")
    st.caption("Bureau of Labor Statistics, CPI-U, US city average, food at home, "
               "not seasonally adjusted (CUUR0000SAF11).")
    st.markdown("[BLS series documentation](https://www.bls.gov/cpi/tables/relative-importance/weight-update-comparison-2026.htm)")
    period = (start, end)
    if st.button("Fetch US CPI"):
        try:
            with st.spinner("Retrieving BLS observations"):
                values = bls_client().fetch(int(start[:4]), int(end[:4]))
            st.session_state["cpi_data"] = (period, values)
        except (BLSError, ValueError) as exc:
            st.error(str(exc))
    saved = st.session_state.get("cpi_data")
    if saved and saved[0] == period:
        cpi = compare_cpi(saved[1], start, end)
        if cpi is None:
            st.info("BLS has not supplied both selected months. No CPI change is shown.")
        else:
            st.metric("US food-at-home CPI change", f"{cpi.change_pct:+.2f}%")
            st.caption(f"Observation period {start} to {end}. The national basket differs from your purchases.")
            if change is not None:
                chart = pd.DataFrame({"Change (%)": [float(change), float(cpi.change_pct)]},
                                     index=["Personal basket", "US food at home"])
                st.bar_chart(chart)

    st.subheader("Personal inflation over time")
    trend = []
    for month in selected[1:]:
        monthly = calculate_inflation(prices[start], prices[month], spending[start])
        if monthly.change_pct is not None:
            trend.append({"Month": month, "Change (%)": float(monthly.change_pct),
                          "Coverage (%)": float(monthly.coverage_pct)})
    if trend:
        baseline_coverage = calculate_inflation(prices[start], prices[start], spending[start]).coverage_pct
        trend_frame = pd.DataFrame([{"Month": start, "Change (%)": 0.0,
                                     "Coverage (%)": float(baseline_coverage)}] + trend)
        st.line_chart(trend_frame.set_index("Month")[["Change (%)"]])
        st.caption("Each month uses the products matched to the baseline. Coverage may vary.")
        st.dataframe(trend_frame, hide_index=True, use_container_width=True)
