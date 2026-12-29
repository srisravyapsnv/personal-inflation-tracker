# Personal Inflation Tracker

A local grocery receipt workspace intended to grow into a personal price and inflation dashboard. Day 1 provides image upload, preprocessing and Tesseract text extraction. Structured receipts, storage, analytics and US CPI comparison are planned milestones.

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

Upload a PNG or JPEG up to 10 MB and select **Extract text**. The interface shows the original and prepared image and an editable text preview. Use a synthetic receipt when demonstrating the application. Text edits currently last for the active session and are not saved to a database.

## Tests

```bash
python -m pytest
```

The real OCR test runs when Tesseract is available and is skipped otherwise. Other tests exercise decoding, preprocessing and extraction error handling.

## Architecture

```text
Streamlit upload → image decoding → grayscale / threshold → Tesseract → text preview
```

The UI lives in `app.py`. Image preparation and OCR live in `src/inflation_tracker/ocr/` and can be tested independently. See [architecture notes](docs/architecture.md).

## Data handling and limitations

OCR runs on the machine hosting Streamlit. This milestone does not persist receipts or provide accounts. Image quality, handwriting, skew and complex receipt layouts can reduce accuracy. The preview may contain errors and should be checked against the receipt. The application is intended for local use.

## Roadmap

1. Foundation and OCR
2. Structured extraction, editable review and SQLite history
3. Unit-normalized prices, fixed-basket inflation and official US CPI
4. Dashboard, filters and CSV export
5. Testing, documentation and release preparation
