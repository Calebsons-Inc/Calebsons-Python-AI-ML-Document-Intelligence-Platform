from __future__ import annotations

import re
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Literal

from .vector_store import vector_store

Status = Literal["queued", "processing", "ready", "failed"]


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Document:
    id: str
    filename: str
    content_type: str
    size_bytes: int
    status: Status
    created_at: str
    updated_at: str
    text: str = ""
    preview: str = ""
    word_count: int = 0
    error: str | None = None
    chunks: list[str] = field(default_factory=list)
    raw_bytes: bytes = b""
    ocr_engine: str | None = None
    embedding_count: int = 0
    embedding_backend: str | None = None


@dataclass
class AnswerCitation:
    document_id: str
    filename: str
    chunk_index: int
    excerpt: str
    score: float


class DocumentStore:
    def __init__(self) -> None:
        self._docs: dict[str, Document] = {}
        self._lock = threading.Lock()

    def create(
        self,
        *,
        filename: str,
        content_type: str,
        size_bytes: int,
        raw_bytes: bytes = b"",
        raw_text: str = "",
    ) -> Document:
        doc_id = str(uuid.uuid4())
        now = _utc_now()
        doc = Document(
            id=doc_id,
            filename=filename,
            content_type=content_type,
            size_bytes=size_bytes,
            status="queued",
            created_at=now,
            updated_at=now,
            text=raw_text,
            raw_bytes=raw_bytes,
        )
        with self._lock:
            self._docs[doc_id] = doc
        return doc

    def get(self, doc_id: str) -> Document | None:
        with self._lock:
            return self._docs.get(doc_id)

    def list(self) -> list[Document]:
        with self._lock:
            return sorted(
                self._docs.values(),
                key=lambda d: d.created_at,
                reverse=True,
            )

    def update(self, doc_id: str, **fields: object) -> Document | None:
        with self._lock:
            doc = self._docs.get(doc_id)
            if doc is None:
                return None
            for key, value in fields.items():
                setattr(doc, key, value)
            doc.updated_at = _utc_now()
            return doc

    def delete(self, doc_id: str) -> bool:
        with self._lock:
            removed = self._docs.pop(doc_id, None) is not None
        if removed:
            vector_store.delete_document(doc_id)
        return removed


STOPWORDS = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "but",
    "if",
    "in",
    "on",
    "at",
    "to",
    "for",
    "of",
    "is",
    "are",
    "was",
    "were",
    "be",
    "been",
    "being",
    "am",
    "do",
    "does",
    "did",
    "doing",
    "have",
    "has",
    "had",
    "having",
    "i",
    "me",
    "my",
    "we",
    "our",
    "you",
    "your",
    "he",
    "she",
    "it",
    "they",
    "them",
    "his",
    "her",
    "their",
    "this",
    "that",
    "these",
    "those",
    "what",
    "which",
    "who",
    "whom",
    "where",
    "when",
    "why",
    "how",
    "can",
    "could",
    "should",
    "would",
    "will",
    "just",
    "about",
    "with",
    "from",
    "into",
    "over",
    "under",
    "than",
    "then",
    "there",
    "here",
    "also",
    "any",
    "all",
    "some",
    "such",
    "tell",
    "please",
    "give",
    "show",
    "find",
    "get",
    "list",
}


def chunk_text(text: str, size: int = 400, overlap: int = 60) -> list[str]:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(cleaned):
        end = min(start + size, len(cleaned))
        chunks.append(cleaned[start:end])
        if end >= len(cleaned):
            break
        start = max(end - overlap, start + 1)
    return chunks


def query_tokens(query: str) -> set[str]:
    tokens = {t.lower() for t in re.findall(r"[a-zA-Z0-9']+", query) if len(t) > 2}
    content = {t for t in tokens if t not in STOPWORDS}
    return content or tokens


def score_chunk(query: str, chunk: str) -> float:
    q_tokens = query_tokens(query)
    if not q_tokens:
        return 0.0
    c_lower = chunk.lower()
    c_tokens = [t.lower() for t in re.findall(r"[a-zA-Z0-9']+", chunk)]
    if not c_tokens:
        return 0.0

    unique_hits = 0
    for token in q_tokens:
        if token in c_tokens or token in c_lower:
            unique_hits += 1

    if unique_hits == 0:
        return 0.0

    hits = sum(1 for t in c_tokens if t in q_tokens)
    return (hits / len(c_tokens)) + (unique_hits / len(q_tokens))


def answer_question(store: DocumentStore, question: str, document_id: str | None = None) -> dict:
    docs = store.list()
    if document_id:
        docs = [d for d in docs if d.id == document_id]
    ready = [d for d in docs if d.status == "ready" and d.chunks]

    if not ready:
        return {
            "answer": "No ready documents yet. Upload a file and wait until processing finishes.",
            "citations": [],
        }

    # Prefer vector similarity (Days 5–6), fall back to keyword overlap.
    vector_hits = vector_store.search(question, top_k=4, document_id=document_id)
    scored: list[tuple[float, Document, int, str]] = []
    doc_by_id = {d.id: d for d in ready}

    for hit in vector_hits:
        doc = doc_by_id.get(hit.document_id)
        if doc is None:
            continue
        scored.append((hit.score, doc, hit.chunk_index, hit.chunk))

    used_fallback = False
    retrieval = "vector"

    if not scored:
        retrieval = "keyword"
        for doc in ready:
            for idx, chunk in enumerate(doc.chunks):
                score = score_chunk(question, chunk)
                if score > 0:
                    scored.append((score, doc, idx, chunk))
        scored.sort(key=lambda item: item[0], reverse=True)
        scored = scored[:4]

    if not scored:
        used_fallback = True
        retrieval = "fallback"
        scored = [(0.01, ready[0], 0, ready[0].chunks[0])]

    citations = [
        AnswerCitation(
            document_id=doc.id,
            filename=doc.filename,
            chunk_index=idx,
            excerpt=chunk[:280] + ("…" if len(chunk) > 280 else ""),
            score=round(score, 3),
        )
        for score, doc, idx, chunk in scored
    ]

    best = scored[0][3]
    if used_fallback:
        answer = (
            "No strong matches for that wording — here's the start of "
            f"{citations[0].filename}: {best[:500]}"
            + ("…" if len(best) > 500 else "")
        )
    else:
        answer = (
            f"Based on {citations[0].filename}: {best[:500]}"
            + ("…" if len(best) > 500 else "")
        )
    return {
        "answer": answer,
        "citations": [
            {
                "document_id": c.document_id,
                "filename": c.filename,
                "chunk_index": c.chunk_index,
                "excerpt": c.excerpt,
                "score": c.score,
            }
            for c in citations
        ],
        "retrieval": retrieval,
    }


store = DocumentStore()
