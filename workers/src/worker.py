from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import sys

# Allow `python workers/src/worker.py` and API imports from repo root.
_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from models.ocr import OcrError, extract_text_from_bytes


@dataclass(slots=True)
class OcrJob:
    document_id: str
    filename: str
    data: bytes
    content_type: str = "application/octet-stream"
    lang: str = "eng"


def run_ocr_job(job: OcrJob) -> dict[str, object]:
    """
    Day 3 — OCR worker job.

    Takes uploaded file bytes and returns extracted plain text plus metadata.
    """
    try:
        result = extract_text_from_bytes(job.filename, job.data, lang=job.lang)
    except OcrError as exc:
        return {
            "document_id": job.document_id,
            "status": "failed",
            "error": str(exc),
            "processed_at": datetime.now(timezone.utc).isoformat(),
        }

    words = [w for w in result.text.split() if w]
    preview = " ".join(words[:24])
    return {
        "document_id": job.document_id,
        "status": "ocr_complete",
        "text": result.text,
        "word_count": len(words),
        "preview": preview + ("…" if len(words) > 24 else ""),
        "engine": result.engine,
        "page_count": result.page_count,
        "confidence_note": result.confidence_note,
        "content_type": job.content_type,
        "processed_at": datetime.now(timezone.utc).isoformat(),
    }


# Back-compat alias used by earlier stub demos.
DocumentJob = OcrJob


def process_document(job: OcrJob) -> dict[str, object]:
    return run_ocr_job(job)


if __name__ == "__main__":
    sample = OcrJob(
        document_id="doc-001",
        filename="sample.txt",
        data=b"Calebsons document intelligence OCR worker extracted this sample file.",
        content_type="text/plain",
    )
    print(run_ocr_job(sample))
