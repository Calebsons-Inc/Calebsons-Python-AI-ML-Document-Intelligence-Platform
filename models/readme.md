# Models

ML / extraction modules used by API and workers.

## OCR (`models/ocr`)

`extract_text_from_bytes(filename, data)` returns an `OcrResult` with plain text and the engine used (`plaintext`, `pypdf`, `tesseract`, or `tesseract+pdf2image`).

## Embeddings (`models/embeddings`) — Day 5

`embed_texts(chunks)` returns L2-normalized vectors (default dim 384).

- Default backend: deterministic feature hashing (no model download)
- Optional: install `sentence-transformers` and set  
  `CALEBSONS_EMBEDDING_BACKEND=sentence-transformers`
