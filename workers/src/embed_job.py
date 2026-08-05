from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
import sys

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from models.embeddings import embed_texts, embedding_backend, embedding_dim


@dataclass(slots=True)
class EmbedJob:
    document_id: str
    chunks: list[str]


def run_embed_job(job: EmbedJob) -> dict[str, object]:
    """
    Day 6 — embed document chunks for vector storage.

    Returns vectors the API/vector store can persist.
    """
    if not job.chunks:
        return {
            "document_id": job.document_id,
            "status": "failed",
            "error": "No chunks to embed",
            "processed_at": datetime.now(timezone.utc).isoformat(),
        }

    vectors = embed_texts(job.chunks)
    return {
        "document_id": job.document_id,
        "status": "embed_complete",
        "embeddings": vectors,
        "embedding_count": len(vectors),
        "dim": embedding_dim(),
        "backend": embedding_backend(),
        "processed_at": datetime.now(timezone.utc).isoformat(),
    }


if __name__ == "__main__":
    sample = EmbedJob(
        document_id="doc-embed-001",
        chunks=[
            "Calebsons document intelligence embeds text for semantic search.",
            "OCR extracts words; embeddings capture meaning across chunks.",
        ],
    )
    result = run_embed_job(sample)
    print(
        {
            "status": result["status"],
            "backend": result["backend"],
            "dim": result["dim"],
            "embedding_count": result["embedding_count"],
            "sample_dims": len(result["embeddings"][0]),  # type: ignore[index]
        }
    )
