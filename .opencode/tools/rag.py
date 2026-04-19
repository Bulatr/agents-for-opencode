"""RAG tools for OpenCode agent."""

AGENTS_RAG_ENABLED = True
AGENTS_RAG_MODEL = "all-MiniLM-L6-v2"
AGENTS_RAG_COLLECTION = "agent_memory"
AGENTS_RAG_PERSIST_DIR = "./.chroma_db"


def _get_rag_components():
    """Lazy load RAG components."""
    try:
        from agents.rag.vector_store import ChromaVectorStore
        from agents.rag.embeddings import EmbeddingService
        return ChromaVectorStore, EmbeddingService
    except ImportError as e:
        raise ImportError(f"RAG not available: {e}")


def search_knowledge(query: str, top_k: int = 5) -> list:
    """Search knowledge base for relevant information.
    
    Args:
        query: Search query text
        top_k: Number of results to return (default: 5)
    
    Returns:
        List of relevant documents with similarity scores
    """
    ChromaVectorStore, _ = _get_rag_components()
    
    store = ChromaVectorStore(collection_name=AGENTS_RAG_COLLECTION)
    results = store.query(query, top_k=top_k)
    
    return [
        {
            "id": r["id"],
            "content": r["document"],
            "similarity": round(r["similarity"], 3),
            "metadata": r["metadata"]
        }
        for r in results
    ]


def add_knowledge(texts: list[str], metadata: list[dict] | None = None) -> dict:
    """Add documents to knowledge base.
    
    Args:
        texts: List of text documents to add
        metadata: Optional metadata for each document
    
    Returns:
        Dictionary with added document IDs
    """
    ChromaVectorStore, _ = _get_rag_components()
    
    store = ChromaVectorStore(collection_name=AGENTS_RAG_COLLECTION)
    ids = store.add(texts, metadata=metadata)
    
    return {"added": len(ids), "ids": ids}


def get_memory_stats() -> dict:
    """Get statistics about knowledge base.
    
    Returns:
        Dictionary with collection stats
    """
    ChromaVectorStore, _ = _get_rag_components()
    
    store = ChromaVectorStore(collection_name=AGENTS_RAG_COLLECTION)
    count = store.count()
    all_docs = store.get_all()
    
    return {
        "total_documents": count,
        "collection": AGENTS_RAG_COLLECTION,
        "documents": all_docs[:10]  # First 10 for preview
    }


# Tool definitions for OpenCode
TOOLS = [
    {
        "name": "search_knowledge",
        "description": "Search the knowledge base for relevant information using semantic search",
        "parameters": {
            "query": {"type": "string", "description": "Search query text"},
            "top_k": {"type": "integer", "description": "Number of results (default: 5)"}
        }
    },
    {
        "name": "add_knowledge",
        "description": "Add documents to the knowledge base for future retrieval",
        "parameters": {
            "texts": {"type": "array", "description": "List of text documents to add"},
            "metadata": {"type": "object", "description": "Optional metadata for documents"}
        }
    },
    {
        "name": "get_memory_stats",
        "description": "Get statistics about the knowledge base",
        "parameters": {}
    }
]