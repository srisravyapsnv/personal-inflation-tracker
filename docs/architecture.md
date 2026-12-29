# Architecture

## Day 1

The Streamlit entry point handles interaction and presentation. The OCR package accepts image bytes, decodes them with OpenCV, converts color images to grayscale and applies Otsu thresholding. The extraction module invokes the locally installed Tesseract executable through pytesseract with a 30-second timeout.

Separating image preparation from extraction allows deterministic unit tests without an OCR installation. A separate integration test exercises the actual executable when available.

## Planned boundaries

Receipt parsing and validation will produce structured records for user review. A repository interface will isolate SQLite persistence. Analytics will compare compatible unit prices using a fixed baseline basket and disclose missing observations. The BLS integration will supply explicitly labeled US CPI observations for comparable periods. These components are planned and are not implemented in Day 1.

## Trade-offs

Global thresholding is simple and reproducible but can perform poorly on uneven lighting. OCR uses a single-block page segmentation mode, which may miss complex layouts. Manual review and improved preprocessing are future work.
