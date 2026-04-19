"""Tests for agent implementations with LLM fallback."""
from agents.agents import (
    ArchitectAgent,
    PlannerAgent,
    DeveloperAgent,
    WriterAgent,
    DevOpsAgent,
    AiProductAgent,
)
from agents.orchestrator.state import PipelineState, LoopAction
from agents.config import AgentConfig


def _make_state() -> PipelineState:
    return PipelineState()


def test_architect_agent_fallback():
    """ArchitectAgent should return fallback result when LLM unavailable."""
    agent = ArchitectAgent()
    state = _make_state()
    result = agent.execute(state, "Build a task management app")
    assert result["loop_action"] == LoopAction.APPROVE.value
    assert result["agent"] == "architect"
    assert "architecture" in result["result"].lower()


def test_planner_agent_fallback():
    """PlannerAgent should return fallback result when LLM unavailable."""
    agent = PlannerAgent()
    state = _make_state()
    result = agent.execute(state, "Architecture for task app")
    assert result["loop_action"] == LoopAction.APPROVE.value
    assert result["agent"] == "planner"
    assert "roadmap" in result["result"].lower() or "plan" in result["result"].lower()


def test_developer_agent_fallback():
    """DeveloperAgent should return code in fallback result."""
    agent = DeveloperAgent()
    state = _make_state()
    result = agent.execute(state, "Implementation plan")
    assert result["loop_action"] == LoopAction.APPROVE.value
    assert result["agent"] == "developer"
    assert "code" in result["result"].lower()


def test_writer_agent_fallback():
    """WriterAgent should return documentation in fallback result."""
    agent = WriterAgent()
    state = _make_state()
    result = agent.execute(state, "Project completed")
    assert result["loop_action"] == LoopAction.APPROVE.value
    assert result["agent"] == "writer"
    assert "documentation" in result["result"].lower()


def test_devops_agent_fallback():
    """DevOpsAgent should return infrastructure config in fallback."""
    agent = DevOpsAgent()
    state = _make_state()
    result = agent.execute(state, "Project ready for deploy")
    assert result["loop_action"] == LoopAction.APPROVE.value
    assert result["agent"] == "devops"
    assert "infra" in result["result"].lower() or "deploy" in result["result"].lower() or "docker" in result["result"].lower()


def test_ai_product_agent_fallback():
    """AiProductAgent should return product optimization advice."""
    agent = AiProductAgent()
    state = _make_state()
    result = agent.execute(state, "Feature set completed")
    assert result["loop_action"] == LoopAction.APPROVE.value
    assert result["agent"] == "ai-product"
    assert "product" in result["result"].lower()


def test_agent_names():
    """All agents should have correct name attribute."""
    assert ArchitectAgent().name == "architect"
    assert PlannerAgent().name == "planner"
    assert DeveloperAgent().name == "developer"
    assert WriterAgent().name == "writer"
    assert DevOpsAgent().name == "devops"
    assert AiProductAgent().name == "ai-product"


def test_architect_with_config():
    """ArchitectAgent should accept config."""
    config = AgentConfig.from_env()
    agent = ArchitectAgent(config=config)
    state = _make_state()
    result = agent.execute(state, "Build a blog platform")
    assert result["loop_action"] == LoopAction.APPROVE.value
