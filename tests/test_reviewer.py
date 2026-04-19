from agents.agents.reviewer import ReviewerAgent, ReviewFinding, MCPTestSpriteClient
from agents.orchestrator.state import PipelineState, LoopAction


def test_reviewer_approves_clean_code():
    """Clean code without issues should be approved."""
    reviewer = ReviewerAgent()
    state = PipelineState()
    context = """
x = 1
y = x + 1
print(y)
    """
    result = reviewer.execute(state, context)
    assert result["loop_action"] == LoopAction.APPROVE.value
    assert result["reason"] == "no critical or high severity issues"


def test_reviewer_detects_ellipsis():
    """Code with ellipsis should be rejected (incomplete impl)."""
    reviewer = ReviewerAgent()
    state = PipelineState()
    context = """
def process(data):
    ...
    """
    result = reviewer.execute(state, context)
    assert result["loop_action"] == LoopAction.RETURN_TO_DEVELOPER.value
    assert any(f["category"] == "incomplete" for f in result["findings"])


def test_reviewer_detects_hardcoded_passwords():
    """Hardcoded credentials should be critical rejection."""
    reviewer = ReviewerAgent()
    state = PipelineState()
    context = """
password = "my_secret_123"
api_key = "sk-abc123"
    """
    result = reviewer.execute(state, context)
    assert result["loop_action"] == LoopAction.RETURN_TO_DEVELOPER.value
    assert any(f["severity"] == "critical" for f in result["findings"])
    assert any(f["category"] == "security" for f in result["findings"])


def test_reviewer_detects_exec_eval():
    """exec/eval usage should be critical rejection."""
    reviewer = ReviewerAgent()
    state = PipelineState()
    context = """
result = eval(user_input)
exec(dynamic_code)
    """
    result = reviewer.execute(state, context)
    assert result["loop_action"] == LoopAction.RETURN_TO_DEVELOPER.value
    assert any(f["severity"] == "critical" for f in result["findings"])


def test_reviewer_pass_after_two_loops():
    """After 2+ loops, high severity issues trigger rejection instead of feedback."""
    reviewer = ReviewerAgent()
    state = PipelineState()
    state.loop_count = 2
    context = """
def foo():
    pass
    """
    result = reviewer.execute(state, context)
    # 'pass' is medium severity, not high — should still be approved
    assert result["loop_action"] == LoopAction.APPROVE.value


def test_reviewer_findings_structure():
    """ReviewFinding objects should serialize correctly."""
    finding = ReviewFinding(
        category="test_failure",
        severity="high",
        description="Test failed",
        suggestion="Fix the test",
        file_path="test_foo.py",
        line_number=42,
    )
    d = finding.to_dict()
    assert d["category"] == "test_failure"
    assert d["severity"] == "high"
    assert d["description"] == "Test failed"
    assert d["suggestion"] == "Fix the test"
    assert d["file_path"] == "test_foo.py"
    assert d["line_number"] == 42


def test_mcp_testsprite_client_disabled():
    """MCPTestSpriteClient should be disabled without API key."""
    client = MCPTestSpriteClient(api_key=None, enabled=True)
    assert client.enabled is False

    client2 = MCPTestSpriteClient(api_key="test-key", enabled=False)
    assert client2.enabled is False

    client3 = MCPTestSpriteClient(api_key="test-key", enabled=True)
    assert client3.enabled is True


def test_mcp_testsprite_fallback_analysis():
    """Fallback analysis should detect code structure."""
    client = MCPTestSpriteClient(api_key="test-key", enabled=True)
    result = client.findings if hasattr(client, 'findings') else []

    import asyncio
    analysis = asyncio.run(client._fallback_analysis("def foo(): pass"))
    assert analysis["status"] == "fallback"
    assert isinstance(analysis["warnings"], list)


def test_reviewer_star_import_detection():
    """Star imports should be detected as high severity."""
    reviewer = ReviewerAgent()
    state = PipelineState()
    context = "from os import *"
    result = reviewer.execute(state, context)
    assert any(f["severity"] == "high" for f in result["findings"])
    assert any(f["category"] == "style" for f in result["findings"])


def test_reviewer_global_detection():
    """Global variable usage should be detected."""
    reviewer = ReviewerAgent()
    state = PipelineState()
    context = "x = 1\ndef foo():\n    global x\n    x += 1"
    result = reviewer.execute(state, context)
    assert any(f["category"] == "design" for f in result["findings"])
