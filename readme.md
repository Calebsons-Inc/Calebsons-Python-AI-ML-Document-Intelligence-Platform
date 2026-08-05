# Calebsons Python AI/ML — Document Intelligence Platform

## Overview
A production-shaped AI system for extracting, embedding, and understanding documents. Includes OCR pipelines (roadmap), vector search, RAG workflows, FastAPI services, distributed background workers, and a React workspace UI.

## Tech Stack
- Python / FastAPI
- React + Vite (frontend)
- PyTorch / TensorFlow (models — roadmap)
- OCR (Tesseract or PaddleOCR — roadmap)
- Vector DB (pgvector / Pinecone — roadmap)
- Celery / Redis Queue (roadmap)
- Docker

## Features
- Modern UI: upload, library status, grounded Q&A with citations
- REST API for document ingest, status, and ask
- OCR worker job (Tesseract / pypdf) for text, images, and PDFs
- Embedding module + in-memory vector store for semantic retrieval
- Async background processing after upload
- Modular ML model structure (optional sentence-transformers)

## Architecture
```mermaid
flowchart TD
    UI[React UI] --> API[FastAPI Service]
    API --> OCR[OCR Worker]
    API --> EMB[Embed Worker]
    OCR --> MODELS_OCR[models/ocr]
    EMB --> MODELS_EMB[models/embeddings]
    EMB --> VDB[In-memory vector store]
    API --> STORE[Doc metadata store]
    API --> VDB
```

## Setup

### System deps (OCR)
```bash
brew install tesseract poppler
```

### API
```bash
pip install -r api/requirements.txt
uvicorn api.src.main:app --reload --app-dir .
```

API docs: http://127.0.0.1:8000/docs

Optional neural embeddings:
```bash
pip install sentence-transformers
export CALEBSONS_EMBEDDING_BACKEND=sentence-transformers
```

### UI
```bash
cd frontend
npm install
npm run dev
```

UI: http://localhost:5173

## Deployment
- Docker Compose
- Optional: Kubernetes or ECS

## Roadmap
- Add LLM fine-tuning
- Add PDF layout parsing
- Add multi-language OCR
- Swap in-memory vectors for pgvector / Pinecone
- Queue OCR/embed via Celery/Redis
