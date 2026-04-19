from ..orchestrator.state import PipelineState, LoopAction
from loguru import logger


class BaseAgent:
    """Base class for all agents in the pipeline."""

    name: str = "base"

    def execute(self, state: PipelineState, context: str) -> dict:
        raise NotImplementedError

    def _default_result(
        self,
        result: str = "",
        loop_action: str = LoopAction.APPROVE.value,
        reason: str = "",
        artifacts: list = None,
        next_steps: list = None,
    ) -> dict:
        return {
            "agent": self.name,
            "result": result,
            "loop_action": loop_action,
            "reason": reason,
            "artifacts": artifacts or [],
            "next_steps": next_steps or [],
        }
