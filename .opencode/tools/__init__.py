"""RAG tools for OpenCode - Auto-loaded tools."""

from .rag import (
    search_knowledge,
    add_knowledge,
    get_memory_stats,
    AGENTS_RAG_ENABLED,
    AGENTS_RAG_MODEL,
    TOOLS,
)

__all__ = [
    "search_knowledge",
    "add_knowledge", 
    "get_memory_stats",
    "AGENTS_RAG_ENABLED",
    "AGENTS_RAG_MODEL",
    "TOOLS",
]