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
- REST API for document ingest and ask
- Text chunking + keyword retrieval (baseline RAG)
- Async background processing after upload
- Modular ML model structure for OCR / embeddings next

## Architecture
```mermaid
flowchart TD
    UI[React UI] --> API[FastAPI Service]
    API --> W[Workers / background tasks]
    API --> STORE[In-memory doc store]
    W --> MODELS[OCR + Embedding Models]
    INFRA[Docker / Compose] -.-> API
    INFRA -.-> W
```

## Setup

### API
```bash
pip install -r api/requirements.txt
uvicorn api.src.main:app --reload --app-dir .
```

API docs: http://127.0.0.1:8000/docs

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
- Add PDF layout parsing / OCR
- Add multi-language OCR
- Swap keyword retrieval for embeddings + vector DB
