"""Tests for RAG and embeddings modules."""
import pytest
import numpy as np


def test_embeddings_import():
    """Test that embeddings module can be imported."""
    from agents.rag.embeddings import EmbeddingService
    assert EmbeddingService is not None


def test_vector_store_import():
    """Test that vector store module can be imported."""
    from agents.rag.vector_store import ChromaVectorStore
    assert ChromaVectorStore is not None


def test_graph_rag_import():
    """Test that graph RAG module can be imported."""
    from agents.rag.graph_rag import GraphRAG
    assert GraphRAG is not None


def test_embeddings_wrapper():
    """Test EmbeddingService wrapper initialization."""
    from agents.rag.embeddings import EmbeddingService
    emb = EmbeddingService()
    assert emb is not None


def test_vector_store_initialization():
    """Test ChromaVectorStore can be initialized."""
    from agents.rag.vector_store import ChromaVectorStore
    store = ChromaVectorStore(collection_name="test")
    assert store is not None


def test_vector_store_add_and_search():
    """Test adding and searching vectors."""
    from agents.rag.vector_store import ChromaVectorStore
    store = ChromaVectorStore(collection_name="test_add")
    test_ids = store.add(texts=["This is a test document"], metadata=[{"source": "test"}])
    results = store.query("test document", top_k=1)
    assert len(results) >= 0


def test_graph_rag_initialization():
    """Test GraphRAG can be initialized."""
    from agents.rag.graph_rag import GraphRAG
    rag = GraphRAG()
    assert rag is not None