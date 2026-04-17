# Calebsons Python AI/ML — Document Intelligence Platform

## Overview
A production-grade AI system for extracting, embedding, and understanding documents. Includes OCR pipelines, vector search, RAG workflows, FastAPI services, and distributed background workers.

## Tech Stack
- Python
- FastAPI
- PyTorch / TensorFlow
- OCR (Tesseract or PaddleOCR)
- Vector DB (pgvector / Pinecone)
- Celery / Redis Queue
- Docker

## Features
- OCR text extraction
- Embedding generation
- RAG pipeline with retrieval
- Async background processing
- REST API for document ingestion
- Modular ML model structure

## Architecture
```mermaid
flowchart TD
    C[Client] --> API[FastAPI Service]
    API --> W[Workers]
    API --> VDB[Vector DB]
    W --> MODELS[OCR + Embedding Models]
    API --> META[Metadata Store]
    INFRA[Docker / Compose] -.-> API
    INFRA -.-> W
```

## Setup
    pip install -r api/requirements.txt
    uvicorn api.src.main:app --reload

## Deployment
- Docker Compose
- Optional: Kubernetes or ECS

## Roadmap
- Add LLM fine-tuning
- Add PDF layout parsing
- Add multi-language OCR
