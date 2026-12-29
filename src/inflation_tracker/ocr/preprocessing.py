"""Decode and prepare receipt images for local OCR."""

import cv2
import numpy as np
from numpy.typing import NDArray

Image = NDArray[np.uint8]
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


class ImageError(ValueError):
    """An uploaded image could not be processed."""


def decode_image(data: bytes) -> Image:
    """Decode a PNG or JPEG upload into an OpenCV color image."""
    if not data:
        raise ImageError("The uploaded file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ImageError("The image exceeds the 10 MB limit.")
    if not (data.startswith(b"\x89PNG\r\n\x1a\n") or data.startswith(b"\xff\xd8\xff")):
        raise ImageError("Please upload a PNG or JPEG image.")
    image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)
    if image is None:
        raise ImageError("The image could not be decoded. Try another file.")
    return image


def preprocess_image(image: Image) -> Image:
    """Convert a receipt to a high-contrast grayscale image for Tesseract."""
    if image.size == 0 or image.ndim != 3 or image.shape[2] != 3:
        raise ImageError("Expected a non-empty color image.")
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    # Otsu selects a threshold from the image histogram.
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    return binary
