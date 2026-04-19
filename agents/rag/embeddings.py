"""Embedding generation with SentenceTransformers and caching."""

import hashlib
import json
import time
from pathlib import Path
from typing import Optional

import os

try:
    from sentence_transformers import SentenceTransformer

    EMBEDDING_AVAILABLE = True
except ImportError:
    EMBEDDING_AVAILABLE = False


class EmbeddingCache:
    """Disk-based cache for embeddings to avoid redundant API/model calls."""

    def __init__(self, cache_dir: Optional[str] = None):
        self.cache_dir = Path(cache_dir or os.getenv("AGENTS_EMBEDDING_CACHE_DIR", "./.embedding_cache"))
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._memory_cache: dict[str, list[float]] = {}
        self._cache_ttl: dict[str, float] = {}
        self._ttl_seconds = 3600

    def _cache_key(self, text: str, model_name: str) -> str:
        raw = f"{model_name}:{text}"
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def get(self, text: str, model_name: str) -> Optional[list[float]]:
        key = self._cache_key(text, model_name)
        if key in self._memory_cache:
            if time.time() - self._cache_ttl.get(key, 0) < self._ttl_seconds:
                return self._memory_cache[key]
            else:
                del self._memory_cache[key]
                self._cache_ttl.pop(key, None)

        cache_file = self.cache_dir / f"{key}.json"
        if cache_file.exists():
            try:
                data = json.loads(cache_file.read_text())
                self._memory_cache[key] = data["embedding"]
                self._cache_ttl[key] = time.time()
                return data["embedding"]
            except (json.JSONDecodeError, KeyError):
                pass
        return None

    def set(self, text: str, model_name: str, embedding: list[float]) -> None:
        key = self._cache_key(text, model_name)
        self._memory_cache[key] = embedding
        self._cache_ttl[key] = time.time()

        cache_file = self.cache_dir / f"{key}.json"
        cache_file.write_text(json.dumps({"embedding": embedding}))

    def clear(self) -> None:
        self._memory_cache.clear()
        self._cache_ttl.clear()
        for f in self.cache_dir.glob("*.json"):
            f.unlink()


class EmbeddingService:
    """Manages embedding generation with caching support."""

    def __init__(self, model_name: Optional[str] = None, cache_enabled: bool = True):
        if not EMBEDDING_AVAILABLE:
            raise ImportError(
                "sentence-transformers is required. "
                "Install with: pip install sentence-transformers"
            )

        self.model_name = model_name or os.getenv("AGENTS_EMBEDDING_MODEL", "all-MiniLM-L6-v2")
        self._model = SentenceTransformer(self.model_name)
        self._cache = EmbeddingCache() if cache_enabled else None

    def encode(self, text: str) -> list[float]:
        """Generate embedding for a single text."""
        if self._cache:
            cached = self._cache.get(text, self.model_name)
            if cached is not None:
                return cached

        embedding = self._model.encode(text, normalize_embeddings=True).tolist()

        if self._cache:
            self._cache.set(text, self.model_name, embedding)

        return embedding

    def encode_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        results = []
        uncached = []
        uncached_indices = []

        for i, text in enumerate(texts):
            if self._cache:
                cached = self._cache.get(text, self.model_name)
                if cached is not None:
                    results.append(cached)
                    continue
            uncached_indices.append(i)
            uncached.append(text)

        if uncached:
            embeddings = self._model.encode(uncached, normalize_embeddings=True)
            for i, (idx, emb) in enumerate(zip(uncached_indices, embeddings.tolist())):
                results.append(emb)
                if self._cache:
                    self._cache.set(uncached[i], self.model_name, emb)

        return results

    @property
    def dimension(self) -> int:
        return self._model.get_sentence_embedding_dimension()
