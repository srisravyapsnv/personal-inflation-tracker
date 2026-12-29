"""Local text extraction using Tesseract."""

import pytesseract

from .preprocessing import Image


class ExtractionError(RuntimeError):
    """The OCR engine could not complete extraction."""


def extract_text(image: Image) -> str:
    """Extract text from a prepared image using the local Tesseract executable."""
    try:
        return pytesseract.image_to_string(image, config="--psm 6", timeout=30).strip()
    except pytesseract.TesseractNotFoundError as exc:
        raise ExtractionError("Tesseract is unavailable. Install it and ensure it is on PATH.") from exc
    except (pytesseract.TesseractError, RuntimeError) as exc:
        raise ExtractionError("Text extraction failed or timed out. Try a clearer image.") from exc
