# API

FastAPI service for document upload, status, and grounded Q&A.

```bash
pip install -r requirements.txt
# from python/ root:
uvicorn api.src.main:app --reload --app-dir .
```

## Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | Liveness + doc counts |
| GET | `/documents` | List library |
| GET | `/documents/{id}` | Document detail |
| POST | `/documents/upload` | Upload file (multipart) |
| DELETE | `/documents/{id}` | Remove document |
| POST | `/ask` | Question + optional `document_id` |

Accepted uploads: `.txt`, `.md`, `.csv`, `.json`, `.log`, `.html` (5 MB max). Processing runs in a background task and marks docs `ready` with searchable chunks.
