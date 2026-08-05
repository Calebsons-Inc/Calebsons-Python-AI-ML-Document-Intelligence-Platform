# Workers

Background jobs for document processing.

## OCR job (Day 3)

`workers/src/worker.py` → `run_ocr_job(OcrJob)`

## Embed job (Day 6)

`workers/src/embed_job.py` → `run_embed_job(EmbedJob)`  
Embeds OCR chunks via `models/embeddings` for the in-memory vector store.

### Setup

```bash
brew install tesseract poppler
pip install -r workers/requirements.txt
```

### Try it

```bash
# from python/
python workers/src/worker.py
python workers/src/embed_job.py
```
