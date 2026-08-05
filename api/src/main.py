from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from models.ocr import OCR_EXTENSIONS
from workers.src.embed_job import EmbedJob, run_embed_job
from workers.src.worker import OcrJob, run_ocr_job

from .store import answer_question, chunk_text, store
from .vector_store import vector_store

app = FastAPI(
    title="Calebsons Document Intelligence API",
    description="Upload documents, track processing, and ask grounded questions.",
    version="0.3.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ALLOWED_EXTENSIONS = OCR_EXTENSIONS
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    document_id: str | None = None


def document_payload(doc) -> dict:
    return {
        "id": doc.id,
        "filename": doc.filename,
        "content_type": doc.content_type,
        "size_bytes": doc.size_bytes,
        "status": doc.status,
        "created_at": doc.created_at,
        "updated_at": doc.updated_at,
        "preview": doc.preview,
        "word_count": doc.word_count,
        "error": doc.error,
        "chunk_count": len(doc.chunks),
        "ocr_engine": doc.ocr_engine,
        "embedding_count": doc.embedding_count,
        "embedding_backend": doc.embedding_backend,
    }


def status_payload(doc) -> dict:
    stage = {
        "queued": "waiting_for_worker",
        "processing": "ocr_and_embeddings",
        "ready": "searchable",
        "failed": "failed",
    }.get(doc.status, doc.status)
    return {
        "id": doc.id,
        "filename": doc.filename,
        "status": doc.status,
        "stage": stage,
        "created_at": doc.created_at,
        "updated_at": doc.updated_at,
        "chunk_count": len(doc.chunks),
        "embedding_count": doc.embedding_count,
        "ocr_engine": doc.ocr_engine,
        "embedding_backend": doc.embedding_backend,
        "error": doc.error,
    }


def validate_upload(filename: str, data: bytes) -> None:
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Unsupported file type '{suffix}'. "
                f"Use: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
            ),
        )
    if not data:
        raise HTTPException(status_code=400, detail="Empty upload")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=400, detail="File exceeds 10 MB limit")


async def process_document(doc_id: str) -> None:
    """OCR → chunk → embed → vector store (Days 3–6)."""
    store.update(doc_id, status="processing")
    await asyncio.sleep(0.15)

    doc = store.get(doc_id)
    if doc is None:
        return

    try:
        ocr = await asyncio.to_thread(
            run_ocr_job,
            OcrJob(
                document_id=doc.id,
                filename=doc.filename,
                data=doc.raw_bytes,
                content_type=doc.content_type,
            ),
        )

        if ocr.get("status") != "ocr_complete":
            store.update(
                doc_id,
                status="failed",
                error=str(ocr.get("error") or "OCR failed"),
            )
            return

        text = str(ocr.get("text") or "")
        chunks = chunk_text(text)
        if not chunks:
            store.update(
                doc_id,
                status="failed",
                error="Could not build searchable chunks from OCR output.",
            )
            return

        embed = await asyncio.to_thread(
            run_embed_job,
            EmbedJob(document_id=doc.id, chunks=chunks),
        )
        if embed.get("status") != "embed_complete":
            store.update(
                doc_id,
                status="failed",
                error=str(embed.get("error") or "Embedding failed"),
            )
            return

        embeddings = embed["embeddings"]  # type: ignore[assignment]
        vector_store.upsert_document(
            document_id=doc.id,
            filename=doc.filename,
            chunks=chunks,
            embeddings=embeddings,  # type: ignore[arg-type]
        )

        store.update(
            doc_id,
            status="ready",
            text=text,
            word_count=int(ocr.get("word_count") or 0),
            preview=str(ocr.get("preview") or ""),
            chunks=chunks,
            ocr_engine=str(ocr.get("engine") or ""),
            embedding_count=int(embed.get("embedding_count") or 0),
            embedding_backend=str(embed.get("backend") or ""),
            error=None,
            raw_bytes=b"",
        )
    except Exception as exc:  # noqa: BLE001 — surface as failed job
        store.update(doc_id, status="failed", error=str(exc))


@app.get("/health")
def health():
    docs = store.list()
    return {
        "status": "ok",
        "documents": len(docs),
        "ready": sum(1 for d in docs if d.status == "ready"),
        "vectors": sum(d.embedding_count for d in docs),
    }


@app.get("/documents")
def list_documents():
    return {"documents": [document_payload(d) for d in store.list()]}


@app.get("/documents/{doc_id}/status")
def get_document_status(doc_id: str):
    """Day 7 — processing status for a single document."""
    doc = store.get(doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return status_payload(doc)


@app.get("/documents/{doc_id}")
def get_document(doc_id: str):
    doc = store.get(doc_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="Document not found")
    payload = document_payload(doc)
    if doc.status == "ready":
        payload["text"] = doc.text[:8000]
    return payload


@app.post("/documents/upload")
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    data = await file.read()
    validate_upload(file.filename, data)

    doc = store.create(
        filename=file.filename,
        content_type=file.content_type or "application/octet-stream",
        size_bytes=len(data),
        raw_bytes=data,
    )
    background_tasks.add_task(process_document, doc.id)
    return document_payload(doc)


@app.delete("/documents/{doc_id}")
def delete_document(doc_id: str):
    if not store.delete(doc_id):
        raise HTTPException(status_code=404, detail="Document not found")
    return {"ok": True}


@app.post("/ask")
def ask(body: AskRequest):
    if body.document_id and store.get(body.document_id) is None:
        raise HTTPException(status_code=404, detail="Document not found")
    result = answer_question(store, body.question.strip(), body.document_id)
    return {
        "question": body.question.strip(),
        "answer": result["answer"],
        "citations": result["citations"],
        "retrieval": result.get("retrieval"),
    }


@app.get("/")
def root():
    return {
        "service": "Calebsons Document Intelligence",
        "docs": "/docs",
        "health": "/health",
    }
