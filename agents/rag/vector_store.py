"""ChromaDB vector store integration for RAG."""

import json
import uuid
from pathlib import Path
from typing import Optional, Any


def _get_default_persist_dir() -> str:
    """Get default persist directory from environment or default."""
    import os
    return os.getenv("AGENTS_RAG_PERSIST_DIR", "./.chroma_db")

try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings

    CHROMA_AVAILABLE = True
except ImportError:
    CHROMA_AVAILABLE = False


class ChromaVectorStore:
    """Vector store backed by ChromaDB with file persistence."""

    def __init__(self, collection_name: str = "agent_memory", persist_dir: Optional[str] = None):
        if not CHROMA_AVAILABLE:
            raise ImportError("chromadb is required. Install with: pip install chromadb")

        self.collection_name = collection_name
        self.persist_dir = persist_dir or _get_default_persist_dir()

        Path(self.persist_dir).mkdir(parents=True, exist_ok=True)

        self._client = chromadb.PersistentClient(path=self.persist_dir)
        self._collection = self._client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def add(self, texts: list[str], metadata: Optional[list[dict]] = None, ids: Optional[list[str]] = None) -> list[str]:
        """Add texts to the vector store. Returns generated IDs."""
        if ids is None:
            ids = [str(uuid.uuid4()) for _ in texts]

        if metadata is None:
            metadata = [{"source": "agent"}] * len(texts)

        self._collection.upsert(documents=texts, metadatas=metadata, ids=ids)
        return ids

    def query(self, query_text: str, top_k: int = 5, where: Optional[dict] = None) -> list[dict]:
        """Query the vector store for similar texts."""
        results = self._collection.query(
            query_texts=[query_text],
            n_results=min(top_k, self._collection.count()),
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        records = []
        for i in range(len(results["ids"][0])):
            records.append({
                "id": results["ids"][0][i],
                "document": results["documents"][0][i],
                "metadata": results["metadatas"][0][i] or {},
                "distance": results["distances"][0][i],
                "similarity": 1.0 - results["distances"][0][i],
            })
        return records

    def delete(self, ids: list[str]) -> None:
        """Delete documents by IDs."""
        if ids:
            self._collection.delete(ids=ids)

    def count(self) -> int:
        """Return number of documents in the collection."""
        return self._collection.count()

    def get_all(self) -> list[dict]:
        """Retrieve all stored documents."""
        count = self._collection.count()
        if count == 0:
            return []
        results = self._collection.get(include=["documents", "metadatas"])
        records = []
        for i in range(len(results["ids"])):
            records.append({
                "id": results["ids"][i],
                "document": results["documents"][i],
                "metadata": results["metadatas"][i] or {},
            })
        return records

    def clear(self) -> None:
        """Remove all documents from the collection."""
        self._client.delete_collection(self.collection_name)
        self._collection = self._client.create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"},
        )
