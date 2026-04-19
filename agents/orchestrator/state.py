from enum import Enum
from typing import Optional
from pydantic import BaseModel


class PipelineStage(str, Enum):
    ARCHITECT = "architect"
    PLANNER = "planner"
    DEVELOPER = "developer"
    REVIEWER = "reviewer"
    WRITER = "writer"
    DEVOPS = "devops"
    DONE = "done"


class LoopAction(str, Enum):
    """Action that reviewer can return to send task back."""
    APPROVE = "approve"
    RETURN_TO_DEVELOPER = "return_to_developer"
    RETURN_TO_ARCHITECT = "return_to_architect"
    RETURN_TO_PLANNER = "return_to_planner"
    ABORT = "abort"


class PipelineState(BaseModel):
    """Tracks current position, loop count, and budget."""
    current_stage: PipelineStage = PipelineStage.ARCHITECT
    loop_count: int = 0
    max_loops: int = 5
    budget_remaining: float = 25000.0
    max_steps: int = 25
    steps_used: int = 0
    loop_history: list[dict] = []
    abort_reason: Optional[str] = None

    def step(self) -> bool:
        """Advance one step. Returns False if pipeline should stop."""
        self.steps_used += 1
        if self.steps_used >= self.max_steps:
            self.abort_reason = "max_steps exceeded"
            return False
        return True

    def record_loop(self, from_stage: PipelineStage, to_stage: PipelineStage, reason: str):
        self.loop_count += 1
        self.loop_history.append({
            "from": from_stage.value,
            "to": to_stage.value,
            "reason": reason,
            "loop_num": self.loop_count,
        })
        if self.loop_count >= self.max_loops:
            self.abort_reason = f"max_loops ({self.max_loops}) exceeded"
            return False
        return True

    def should_abort(self) -> bool:
        return self.abort_reason is not None
