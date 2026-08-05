"""OCR helpers for document text extraction."""

from .extractor import (
    IMAGE_EXTENSIONS,
    OCR_EXTENSIONS,
    PDF_EXTENSIONS,
    TEXT_EXTENSIONS,
    OcrError,
    OcrResult,
    extract_text_from_bytes,
)

__all__ = [
    "IMAGE_EXTENSIONS",
    "OCR_EXTENSIONS",
    "PDF_EXTENSIONS",
    "TEXT_EXTENSIONS",
    "OcrError",
    "OcrResult",
    "extract_text_from_bytes",
]
