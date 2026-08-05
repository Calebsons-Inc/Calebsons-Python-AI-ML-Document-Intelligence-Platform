from __future__ import annotations

import threading
from dataclasses import dataclass

from models.embeddings import cosine_similarity, embed_text


@dataclass(slots=True)
class VectorHit:
    document_id: str
    filename: str
    chunk_index: int
    chunk: str
    score: float


@dataclass(slots=True)
class VectorRecord:
    document_id: str
    filename: str
    chunk_index: int
    chunk: str
    embedding: list[float]


class InMemoryVectorStore:
    """Local stand-in for pgvector / Pinecone until Compose lands."""

    def __init__(self) -> None:
        self._records: list[VectorRecord] = []
        self._lock = threading.Lock()

    def upsert_document(
        self,
        *,
        document_id: str,
        filename: str,
        chunks: list[str],
        embeddings: list[list[float]],
    ) -> int:
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings length must match")

        with self._lock:
            self._records = [r for r in self._records if r.document_id != document_id]
            for idx, (chunk, emb) in enumerate(zip(chunks, embeddings)):
                self._records.append(
                    VectorRecord(
                        document_id=document_id,
                        filename=filename,
                        chunk_index=idx,
                        chunk=chunk,
                        embedding=emb,
                    )
                )
            return len(chunks)

    def delete_document(self, document_id: str) -> int:
        with self._lock:
            before = len(self._records)
            self._records = [r for r in self._records if r.document_id != document_id]
            return before - len(self._records)

    def count_for(self, document_id: str) -> int:
        with self._lock:
            return sum(1 for r in self._records if r.document_id == document_id)

    def search(
        self,
        query: str,
        *,
        top_k: int = 4,
        document_id: str | None = None,
        min_score: float = 0.08,
    ) -> list[VectorHit]:
        query_vec = embed_text(query)
        with self._lock:
            candidates = self._records
            if document_id:
                candidates = [r for r in candidates if r.document_id == document_id]

            scored: list[VectorHit] = []
            for rec in candidates:
                score = cosine_similarity(query_vec, rec.embedding)
                if score >= min_score:
                    scored.append(
                        VectorHit(
                            document_id=rec.document_id,
                            filename=rec.filename,
                            chunk_index=rec.chunk_index,
                            chunk=rec.chunk,
                            score=score,
                        )
                    )

        scored.sort(key=lambda h: h.score, reverse=True)
        return scored[:top_k]


vector_store = InMemoryVectorStore()
