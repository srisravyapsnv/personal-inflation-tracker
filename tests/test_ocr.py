"""Tests for receipt decoding, preparation and local OCR."""
import shutil

import cv2
import numpy as np
import pytest
import pytesseract

from inflation_tracker.ocr.extraction import ExtractionError, extract_text
from inflation_tracker.ocr.preprocessing import (
    MAX_UPLOAD_BYTES, ImageError, decode_image, preprocess_image,
)


@pytest.fixture
def receipt_image():
    image = np.full((180, 700, 3), 255, dtype=np.uint8)
    cv2.putText(image, "MILK 3.50", (25, 100), cv2.FONT_HERSHEY_SIMPLEX,
                2, (0, 0, 0), 3, cv2.LINE_AA)
    return image


@pytest.mark.parametrize("extension", [".png", ".jpg"])
def test_decode_supported_formats(receipt_image, extension):
    ok, encoded = cv2.imencode(extension, receipt_image)
    assert ok
    decoded = decode_image(encoded.tobytes())
    assert decoded.shape == receipt_image.shape


@pytest.mark.parametrize("data", [b"", b"not an image", b"\x89PNG\r\n\x1a\ninvalid"])
def test_invalid_images(data):
    with pytest.raises(ImageError):
        decode_image(data)


def test_upload_limit():
    with pytest.raises(ImageError, match="10 MB"):
        decode_image(b"x" * (MAX_UPLOAD_BYTES + 1))


def test_preprocessing(receipt_image):
    prepared = preprocess_image(receipt_image)
    assert prepared.shape == receipt_image.shape[:2]
    assert prepared.dtype == np.uint8
    assert set(np.unique(prepared)) <= {0, 255}


def test_empty_image():
    with pytest.raises(ImageError):
        preprocess_image(np.empty((0, 0, 3), dtype=np.uint8))


def test_extraction_error(monkeypatch, receipt_image):
    def fail(*args, **kwargs):
        raise pytesseract.TesseractNotFoundError()
    monkeypatch.setattr(pytesseract, "image_to_string", fail)
    with pytest.raises(ExtractionError, match="unavailable"):
        extract_text(receipt_image)


def test_extraction_timeout(monkeypatch, receipt_image):
    def fail(*args, **kwargs):
        raise RuntimeError("timeout")
    monkeypatch.setattr(pytesseract, "image_to_string", fail)
    with pytest.raises(ExtractionError, match="timed out"):
        extract_text(receipt_image)


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="Tesseract not installed")
def test_real_tesseract(receipt_image):
    assert "MILK" in extract_text(preprocess_image(receipt_image)).upper()
