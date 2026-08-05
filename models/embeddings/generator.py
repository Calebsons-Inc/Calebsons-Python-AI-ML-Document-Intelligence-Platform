from __future__ import annotations

import hashlib
import math
import os
import re
from functools import lru_cache
from pathlib import Path

DEFAULT_DIM = 384
_TOKEN_RE = re.compile(r"[a-zA-Z0-9']+")


def _load_dotenv() -> None:
    """Load python/.env into os.environ if present (no python-dotenv required)."""
    env_path = Path(__file__).resolve().parents[2] / ".env"
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip("'").strip('"')
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv()


class EmbeddingError(Exception):
    """Raised when embeddings cannot be generated."""


def embedding_dim() -> int:
    return DEFAULT_DIM


def embedding_backend() -> str:
    forced = os.getenv("CALEBSONS_EMBEDDING_BACKEND", "").strip().lower()
    if forced in {"hash", "sentence-transformers", "st"}:
        return "sentence-transformers" if forced in {"sentence-transformers", "st"} else "hash"
    try:
        import sentence_transformers  # noqa: F401

        return "sentence-transformers"
    except ImportError:
        return "hash"


def _l2_normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0:
        return vec
    return [v / norm for v in vec]


def _hash_token(token: str, dim: int) -> int:
    digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, "little") % dim


def _hash_embed_one(text: str, dim: int = DEFAULT_DIM) -> list[float]:
    vec = [0.0] * dim
    tokens = [t.lower() for t in _TOKEN_RE.findall(text) if len(t) > 1]
    if not tokens:
        return vec

    for token in tokens:
        idx = _hash_token(token, dim)
        sign = 1.0 if (_hash_token(token + "#", dim) % 2 == 0) else -1.0
        vec[idx] += sign

    # Light bigram signal for phrase-ish matching.
    for left, right in zip(tokens, tokens[1:]):
        gram = f"{left}_{right}"
        idx = _hash_token(gram, dim)
        sign = 1.0 if (_hash_token(gram + "#", dim) % 2 == 0) else -1.0
        vec[idx] += 0.5 * sign

    return _l2_normalize(vec)


@lru_cache(maxsize=1)
def _sentence_model():
    from sentence_transformers import SentenceTransformer

    model_name = os.getenv(
        "CALEBSONS_EMBEDDING_MODEL",
        "sentence-transformers/all-MiniLM-L6-v2",
    )
    return SentenceTransformer(model_name)


def _st_embed(texts: list[str]) -> list[list[float]]:
    model = _sentence_model()
    vectors = model.encode(texts, normalize_embeddings=True)
    return [list(map(float, row)) for row in vectors]


def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    Day 5 — turn text chunks into embedding vectors.

    Default backend is deterministic feature hashing (no model download).
    Set CALEBSONS_EMBEDDING_BACKEND=sentence-transformers and install
    sentence-transformers for neural embeddings.
    """
    if not texts:
        return []

    cleaned = [t.strip() if t else "" for t in texts]
    backend = embedding_backend()

    if backend == "sentence-transformers":
        try:
            return _st_embed(cleaned)
        except Exception:
            # Fall back so ingest still succeeds locally.
            return [_hash_embed_one(t) for t in cleaned]

    return [_hash_embed_one(t) for t in cleaned]


def embed_text(text: str) -> list[float]:
    return embed_texts([text])[0]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))
