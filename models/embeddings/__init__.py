"""Text embedding generation for document chunks."""

from .generator import (
    EmbeddingError,
    cosine_similarity,
    embed_text,
    embed_texts,
    embedding_backend,
    embedding_dim,
)

__all__ = [
    "EmbeddingError",
    "cosine_similarity",
    "embed_text",
    "embed_texts",
    "embedding_backend",
    "embedding_dim",
]
