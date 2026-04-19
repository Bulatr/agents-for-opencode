from agents.orchestrator.pipeline import Orchestrator
from agents.orchestrator.state import PipelineStage, LoopAction
from agents.agents.reviewer import ReviewerAgent


def test_reviewer_approves():
    reviewer = ReviewerAgent()
    from agents.orchestrator.state import PipelineState
    state = PipelineState()
    result = reviewer.execute(state, "x = 1\ny = x + 1\nprint(y)")
    assert result["loop_action"] == LoopAction.APPROVE.value


def test_orchestrator_registers_agent():
    orch = Orchestrator(max_steps=10, budget=1000.0)

    class FakeAgent:
        def execute(self, state, context):
            return {"loop_action": "approve", "reason": "fake", "result": "done"}

    orch.register_agent("test", FakeAgent())
    assert "test" in orch._agents


def test_orchestrator_runs_with_loop():
    orch = Orchestrator(max_steps=20, budget=5000.0)

    call_count = 0

    class LoopingReviewer(ReviewerAgent):
        def execute(self, state, context):
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                return {
                    "loop_action": LoopAction.RETURN_TO_DEVELOPER.value,
                    "reason": f"issue {call_count}",
                    "result": f"fail {call_count}",
                    "findings": [f"issue {call_count}"],
                    "artifacts": [],
                    "next_steps": [f"fix {call_count}"],
                }
            return {
                "loop_action": LoopAction.APPROVE.value,
                "reason": "fixed",
                "result": "approved",
                "findings": [],
            }

    class FakeDev:
        def execute(self, state, context):
            return {"loop_action": "approve", "reason": "done", "result": "dev done"}

    orch.register_agent("reviewer", LoopingReviewer())
    orch.register_agent("developer", FakeDev())

    result = orch.run("test task")
    assert result["loop_count"] == 2
    assert result["steps_used"] > 2
