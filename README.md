# Personal Inflation Tracker

A local grocery receipt workspace intended to grow into a personal price and inflation dashboard. The application combines local receipt processing with monthly grocery analytics and an official US CPI comparison.

## Requirements

- Python 3.10 or newer
- Tesseract OCR with English language data installed on your PATH

On macOS, install Tesseract with `brew install tesseract`. On Debian or Ubuntu, use `sudo apt install tesseract-ocr`. Confirm the executable with `tesseract --version`.

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m streamlit run app.py
```

Upload a PNG or JPEG up to 10 MB and select **Extract text**. The interface shows the original and prepared image and an editable text preview. Use a synthetic receipt when demonstrating the application. Edit the extracted text, select **Prepare receipt review**, and confirm the store, purchase date and item details before saving. Use **Enter receipt manually** for receipts without OCR. Saved receipts appear in **History**.

## Dashboard

Open **Dashboard** after saving receipts in at least two different months. Select baseline and comparison months to view spending, matched product price changes, category contributions and personal inflation. Export the selected receipt rows as CSV. The dashboard retrieves US food-at-home CPI only when you select **Fetch US CPI**.

BLS public requests work without a registration key within applicable limits. If you have a BLS registration key, set the `BLS_API_KEY` environment variable before starting Streamlit. See [methodology](docs/methodology.md) for formulas, coverage and limitations and the [BLS API documentation](https://www.bls.gov/developers/api_signature_v2.htm) for API details.

## Tests

```bash
python -m pytest
```

The real OCR test runs when Tesseract is available and is skipped otherwise. Other tests exercise decoding, preprocessing and extraction error handling.

## Architecture

```text
Streamlit upload → image decoding → grayscale / threshold → Tesseract
    → editable text → receipt parser → review → SQLite → history
```

The entry point is `app.py`. Receipt and dashboard views live in separate modules. OCR, parsing, storage, analytics and BLS integration are independently testable packages. See [architecture notes](docs/architecture.md).

## Data handling and limitations

OCR runs on the machine hosting Streamlit. Reviewed receipts are stored in `data/receipts.sqlite3` on the host machine. The application has no accounts and is intended for a single local user. Image quality, handwriting, skew and complex receipt layouts can reduce accuracy. The preview may contain errors and should be checked against the receipt. The application is intended for local use.

## Roadmap

1. Foundation and OCR
2. Structured extraction, editable review and SQLite history
3. Unit-normalized prices, fixed-basket inflation and official US CPI (implemented)
4. Dashboard, filters and CSV export (implemented)
5. Testing, documentation and release preparation

## Receipt parsing and storage

The parser recognizes decimal line totals, common quantity formats and weights in kg, g, lb, oz, l and ml. It recognizes ISO and US month/day/year dates. A plain price line defaults to one item. Missing dates default to today in the review form and must be checked. The current workflow assumes USD and decimal points. Complex layouts, discounts and tax allocation require manual review.

The database stores reviewed line totals and quantities as decimal text. Duplicate detection compares store, date and item contents, ignoring item order and category. Two genuine purchases with identical contents on the same date can therefore be flagged as duplicates.
