"""Long-term memory backed by vector store."""

from typing import Optional
from loguru import logger

from ..rag.vector_store import ChromaVectorStore, CHROMA_AVAILABLE
from ..rag.embeddings import EmbeddingService
from .context import AgentMemory


class VectorMemory:
    """Long-term memory using vector embeddings for semantic retrieval."""

    def __init__(
        self,
        embedding_service: Optional[EmbeddingService] = None,
        vector_store: Optional[ChromaVectorStore] = None,
        collection_name: str = "long_term_memory",
    ):
        if not CHROMA_AVAILABLE:
            raise ImportError("chromadb is required. Install with: pip install chromadb")

        self._embedder = embedding_service or EmbeddingService()
        self._store = vector_store or ChromaVectorStore(collection_name=collection_name)
        self._agent_memories: dict[str, AgentMemory] = {}

    def store(self, agent_name: str, content: str, category: str = "general", metadata: Optional[dict] = None) -> dict:
        """Store a memory entry for an agent with vector indexing."""
        meta = metadata or {}
        meta["agent"] = agent_name
        meta["category"] = category
        meta["timestamp"] = str(__import__("time").time())

        try:
            embedding = self._embedder.encode(content)
            ids = self._store.add(
                texts=[content],
                metadata=[meta],
            )
        except Exception as e:
            logger.warning(f"Failed to encode/store memory: {e}")
            return {"error": str(e)}

        if agent_name not in self._agent_memories:
            self._agent_memories[agent_name] = AgentMemory(agent_name=agent_name)

        self._agent_memories[agent_name].add(content, category=category)

        return {"id": ids[0], "agent": agent_name, "category": category}

    def retrieve(
        self,
        query: str,
        agent_name: Optional[str] = None,
        category: Optional[str] = None,
        top_k: int = 5,
        min_similarity: float = 0.3,
    ) -> list[dict]:
        """Retrieve memories by semantic similarity."""
        where = {}
        if agent_name:
            where["agent"] = agent_name
        if category:
            where["$and"] = [{"agent": agent_name} if agent_name else {}, {"category": category}] if agent_name else {"category": category}

        results = self._store.query(query, top_k=top_k, where=where if not agent_name or category else None)

        filtered = []
        for r in results:
            if r["similarity"] >= min_similarity:
                filtered.append({
                    "id": r["id"],
                    "content": r["document"],
                    "similarity": r["similarity"],
                    "metadata": r["metadata"],
                })
        return filtered

    def retrieve_short_term(self, agent_name: str, category: Optional[str] = None, top_n: int = 10) -> list[dict]:
        """Retrieve short-term memory for a specific agent."""
        if agent_name not in self._agent_memories:
            return []
        entries = self._agent_memories[agent_name].retrieve(category=category, top_n=top_n)
        return [
            {
                "content": e.content,
                "category": e.category,
                "priority": e.priority,
                "age_seconds": e.age,
                "is_short_term": True,
            }
            for e in entries
        ]

    def forget(self, agent_name: str, category: Optional[str] = None) -> int:
        """Clear memories for an agent, optionally by category."""
        if agent_name not in self._agent_memories:
            return 0

        if category:
            count = self._agent_memories[agent_name].clear_category(category)
        else:
            count = self._agent_memories[agent_name].size()
            self._agent_memories[agent_name].clear()

        if not category:
            del self._agent_memories[agent_name]

        return count

    def get_summary(self, agent_name: Optional[str] = None) -> dict:
        """Get a summary of stored memories."""
        total_vectors = self._store.count()
        agent_counts = {}

        if agent_name:
            if agent_name in self._agent_memories:
                agent_counts[agent_name] = self._agent_memories[agent_name].size()
        else:
            for name, mem in self._agent_memories.items():
                agent_counts[name] = mem.size()

        return {
            "total_vectors": total_vectors,
            "agents_tracked": list(agent_counts.keys()),
            "agent_counts": agent_counts,
        }

    def clear_all(self) -> None:
        self._store.clear()
        self._agent_memories.clear()
