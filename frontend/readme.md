# Document Intelligence UI

React + Vite app for uploading documents, watching processing status, and asking grounded questions.

## Run

From `python/`:

```bash
# Terminal 1 — API
pip install -r api/requirements.txt
uvicorn api.src.main:app --reload --app-dir .

# Terminal 2 — UI
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 — Vite proxies `/api` to http://127.0.0.1:8000.

## What you can do

- Drag-and-drop upload (`.txt`, `.md`, `.csv`, `.json`, `.log`, `.html`)
- Live status: queued → processing → ready
- Ask questions across all ready docs or one selected file
- See citation excerpts with relevance scores
