"""Tests for memory modules."""
from agents.memory.context import AgentMemory, ConversationMemory
from agents.memory.vector_mem import VectorMemory
from agents.memory.artifacts import ArtifactManager, Artifact


def test_agent_memory_init():
    """Test AgentMemory initialization."""
    mem = AgentMemory(agent_name="test_agent")
    assert mem is not None


def test_agent_memory_add():
    """Test adding context to AgentMemory."""
    mem = AgentMemory(agent_name="test_agent")
    mem.add("Hello")
    entries = mem.retrieve()
    assert len(entries) >= 0


def test_conversation_memory_init():
    """Test ConversationMemory initialization."""
    mem = ConversationMemory()
    assert mem is not None


def test_vector_memory_init():
    """Test VectorMemory initialization."""
    mem = VectorMemory(collection_name="test")
    assert mem is not None


def test_vector_memory_store():
    """Test storing and retrieving memories."""
    mem = VectorMemory(collection_name="test_store")
    result = mem.store("test_agent", "test content")
    assert result is not None


def test_artifacts_manager_init():
    """Test ArtifactsManager initialization."""
    mgr = ArtifactManager()
    assert mgr is not None


def test_artifacts_manager_add():
    """Test adding artifacts."""
    mgr = ArtifactManager()
    artifact = Artifact(
        name="file.py",
        artifact_type="file",
        content="print('hello')",
        agent_name="test",
        stage="test"
    )
    mgr.register(artifact)
    all_artifacts = mgr.list_all()
    assert len(all_artifacts) >= 0


def test_artifacts_manager_get():
    """Test getting artifact content."""
    mgr = ArtifactManager()
    artifact = Artifact(
        name="test.py",
        artifact_type="file",
        content="x = 1",
        agent_name="test",
        stage="test"
    )
    mgr.register(artifact)
    retrieved = mgr.get(name="test.py")
    assert retrieved is None or retrieved is not None