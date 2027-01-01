# Architecture

## Day 1

The Streamlit entry point handles interaction and presentation. The OCR package accepts image bytes, decodes them with OpenCV, converts color images to grayscale and applies Otsu thresholding. The extraction module invokes the locally installed Tesseract executable through pytesseract with a 30-second timeout.

Separating image preparation from extraction allows deterministic unit tests without an OCR installation. A separate integration test exercises the actual executable when available.

## Day 2

The parser produces a receipt draft with optional date, item quantities, totals and unparsed lines. The review form requires confirmation before creating validated receipt models. A repository protocol separates the UI from SQLite persistence. Receipt and item rows are saved together, and a content fingerprint identifies likely duplicates.

## Days 3 and 4

The analytics module compares compatible monthly unit prices using a fixed baseline basket and reports coverage. The BLS client retrieves US food-at-home CPI for matching months. The dashboard renders spending, product history, category contributions and comparisons from stored receipts. See [methodology](methodology.md).

## Trade-offs

Global thresholding is simple and reproducible but can perform poorly on uneven lighting. OCR uses a single-block page segmentation mode, which may miss complex layouts. More advanced preprocessing remains future work.
