# API

FastAPI service for document upload, OCR, embeddings, status, and grounded Q&A.

```bash
pip install -r requirements.txt
# from python/ root:
uvicorn api.src.main:app --reload --app-dir .
```

## Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Liveness + doc/vector counts |
| GET | `/documents` | List library |
| GET | `/documents/{id}` | Document detail |
| GET | `/documents/{id}/status` | Day 7 processing status |
| POST | `/documents/upload` | Upload file (multipart) |
| DELETE | `/documents/{id}` | Remove document + vectors |
| POST | `/ask` | Question + optional `document_id` |

Pipeline after upload: OCR → chunk → embed → in-memory vector store → `ready`.
Ask prefers vector similarity, then keyword fallback.
