"""Streamlit entry point for the receipt workspace."""

import hashlib
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent / "src"))

from inflation_tracker.dashboard_ui import dashboard
from inflation_tracker.ocr.extraction import ExtractionError, extract_text
from inflation_tracker.ocr.preprocessing import ImageError, decode_image, preprocess_image
from inflation_tracker.parsing.receipt_parser import ReceiptDraft, parse_receipt
from inflation_tracker.receipt_ui import receipt_history, review_receipt

st.set_page_config(page_title="Personal Inflation Tracker", layout="wide")

st.markdown(
    """<style>
    .stApp { background: #f3f1e9; color: #292e29; font-family: system-ui, sans-serif; }
    [data-testid="stHeader"] { background: #f3f1e9; }
    [data-testid="stFileUploaderDropzone"] { background: #e9e7dc; border-radius: 3px; }
    .eyebrow { color: #56644a; font-size: .82rem; font-weight: 700; letter-spacing: .12em; }
    </style>""",
    unsafe_allow_html=True,
)
st.markdown('<div class="eyebrow">PERSONAL FINANCE / RECEIPT WORKSPACE</div>', unsafe_allow_html=True)
st.title("Personal Inflation Tracker")
st.write("Track grocery prices and compare your personal basket with US CPI.")
st.divider()
overview, workspace, history = st.tabs(["Dashboard", "Receipt workspace", "History"])
with overview:
    dashboard()
with workspace:
    st.subheader("Upload a receipt")
    st.caption("Choose a clear PNG or JPEG image, up to 10 MB. Processing runs locally.")
    upload = st.file_uploader("Receipt image", type=["png", "jpg", "jpeg"])
    if upload is None:
        st.info("Upload a receipt to preview its extracted text.")
    else:
        try:
            data = upload.getvalue()
            receipt_id = hashlib.sha256(data).hexdigest()
            if st.session_state.get("active_receipt") != receipt_id:
                st.session_state["active_receipt"] = receipt_id
                st.session_state.pop("review_draft", None)
            image = decode_image(data)
            prepared = preprocess_image(image)
            left, right = st.columns(2)
            with left:
                st.image(image, channels="BGR", caption="Original receipt", use_container_width=True)
            with right:
                st.image(prepared, caption="OCR preparation", use_container_width=True)
            if st.button("Extract text", type="primary"):
                with st.spinner("Reading receipt"):
                    result = extract_text(prepared)
                st.session_state["ocr_result"] = (receipt_id, result)
            saved = st.session_state.get("ocr_result")
            if saved and saved[0] == receipt_id:
                if saved[1]:
                    st.subheader("Extracted text")
                    st.text_area("Receipt text", value=saved[1], height=250, key=f"text_{receipt_id}")
                else:
                    st.warning("No text was detected. Try a sharper, well-lit image.")
        except (ImageError, ExtractionError) as exc:
            st.error(str(exc))

        saved = st.session_state.get("ocr_result")
        if saved and saved[0] == receipt_id and saved[1]:
            text = st.session_state.get(f"text_{receipt_id}", saved[1])
            if st.button("Prepare receipt review"):
                st.session_state["review_draft"] = parse_receipt(text)
                st.session_state["review_id"] = hashlib.sha256(text.encode()).hexdigest()

    if st.button("Enter receipt manually"):
        st.session_state["review_draft"] = ReceiptDraft("", None, (), ())
        st.session_state["review_id"] = "manual"

    draft = st.session_state.get("review_draft")
    if draft is not None:
        review_receipt(draft, st.session_state["review_id"])

with history:
    receipt_history()
