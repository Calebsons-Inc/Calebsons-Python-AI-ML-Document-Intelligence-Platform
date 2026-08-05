from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

TEXT_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".log", ".html", ".htm"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp", ".gif"}
PDF_EXTENSIONS = {".pdf"}
OCR_EXTENSIONS = TEXT_EXTENSIONS | IMAGE_EXTENSIONS | PDF_EXTENSIONS

# If a PDF's embedded text is shorter than this, try image OCR on pages.
PDF_TEXT_MIN_CHARS = 40


@dataclass(slots=True)
class OcrResult:
    text: str
    engine: str
    page_count: int = 1
    confidence_note: str | None = None


class OcrError(Exception):
    """Raised when text cannot be extracted from a document."""


def _decode_text_bytes(data: bytes) -> str:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = data.decode("latin-1", errors="ignore")
    return text.strip()


def _require_tesseract():
    try:
        import pytesseract
        from PIL import Image  # noqa: F401
    except ImportError as exc:
        raise OcrError(
            "OCR dependencies missing. Install workers requirements "
            "(pytesseract, Pillow)."
        ) from exc
    return pytesseract


def _ocr_image_bytes(data: bytes, *, lang: str = "eng") -> OcrResult:
    pytesseract = _require_tesseract()
    from PIL import Image

    image = Image.open(BytesIO(data))
    if image.mode not in ("RGB", "L"):
        image = image.convert("RGB")
    text = pytesseract.image_to_string(image, lang=lang).strip()
    if not text:
        raise OcrError("Tesseract found no readable text in the image.")
    return OcrResult(text=text, engine="tesseract", page_count=1)


def _extract_pdf_embedded_text(data: bytes) -> tuple[str, int]:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise OcrError("PDF support requires pypdf. Install workers requirements.") from exc

    reader = PdfReader(BytesIO(data))
    pages: list[str] = []
    for page in reader.pages:
        pages.append((page.extract_text() or "").strip())
    text = "\n\n".join(p for p in pages if p).strip()
    return text, len(reader.pages)


def _ocr_pdf_pages(data: bytes, *, lang: str = "eng", max_pages: int = 10) -> OcrResult:
    pytesseract = _require_tesseract()
    try:
        from pdf2image import convert_from_bytes
    except ImportError as exc:
        raise OcrError(
            "Scanned PDF OCR requires pdf2image (and Poppler)."
        ) from exc

    try:
        images = convert_from_bytes(data, dpi=200, first_page=1, last_page=max_pages)
    except Exception as exc:  # noqa: BLE001
        raise OcrError(f"Could not render PDF pages for OCR: {exc}") from exc

    parts: list[str] = []
    for image in images:
        part = pytesseract.image_to_string(image, lang=lang).strip()
        if part:
            parts.append(part)

    text = "\n\n".join(parts).strip()
    if not text:
        raise OcrError("Tesseract found no readable text in the PDF pages.")
    return OcrResult(
        text=text,
        engine="tesseract+pdf2image",
        page_count=len(images),
        confidence_note="Rendered PDF pages and ran OCR",
    )


def extract_text_from_bytes(
    filename: str,
    data: bytes,
    *,
    lang: str = "eng",
) -> OcrResult:
    """Extract plain text from upload bytes using the best available engine."""
    if not data:
        raise OcrError("Empty file.")

    suffix = Path(filename).suffix.lower()
    if suffix not in OCR_EXTENSIONS:
        raise OcrError(
            f"Unsupported file type '{suffix}'. "
            f"Supported: {', '.join(sorted(OCR_EXTENSIONS))}"
        )

    if suffix in TEXT_EXTENSIONS:
        text = _decode_text_bytes(data)
        if not text:
            raise OcrError("File is empty or has no readable text.")
        return OcrResult(text=text, engine="plaintext", page_count=1)

    if suffix in IMAGE_EXTENSIONS:
        return _ocr_image_bytes(data, lang=lang)

    # PDF
    embedded, page_count = _extract_pdf_embedded_text(data)
    if len(embedded) >= PDF_TEXT_MIN_CHARS:
        return OcrResult(
            text=embedded,
            engine="pypdf",
            page_count=page_count,
            confidence_note="Used embedded PDF text layer",
        )

    # Likely a scanned PDF — fall back to page OCR.
    try:
        return _ocr_pdf_pages(data, lang=lang)
    except OcrError:
        if embedded:
            return OcrResult(
                text=embedded,
                engine="pypdf",
                page_count=page_count,
                confidence_note="Sparse embedded text; page OCR unavailable",
            )
        raise
