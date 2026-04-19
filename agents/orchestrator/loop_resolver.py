from typing import Optional
from loguru import logger
from .state import PipelineState, PipelineStage, LoopAction


class LoopResolver:
    """Determines next stage based on reviewer feedback."""

    LOOP_MAP = {
        LoopAction.RETURN_TO_DEVELOPER: PipelineStage.DEVELOPER,
        LoopAction.RETURN_TO_ARCHITECT: PipelineStage.ARCHITECT,
        LoopAction.RETURN_TO_PLANNER: PipelineStage.PLANNER,
    }

    @classmethod
    def resolve(cls, state: PipelineState, action: LoopAction, reason: str) -> Optional[PipelineStage]:
        if action == LoopAction.APPROVE:
            return cls._advance(state)
        if action == LoopAction.ABORT:
            state.abort_reason = reason
            return None

        target = cls.LOOP_MAP.get(action)
        if not target:
            logger.warning(f"Unknown loop action: {action}, defaulting to advance")
            return cls._advance(state)

        logger.info(f"Loop: {state.current_stage.value} -> {target.value} ({reason})")
        kept = state.record_loop(state.current_stage, target, reason)
        if not kept:
            logger.error(f"Loop aborted: {state.abort_reason}")
            return None
        return target

    @classmethod
    def _advance(cls, state: PipelineState) -> PipelineStage:
        # Pipeline order: architect -> planner -> developer -> reviewer -> writer -> devops -> DONE
        order = [
            PipelineStage.ARCHITECT,
            PipelineStage.PLANNER,
            PipelineStage.DEVELOPER,
            PipelineStage.REVIEWER,
            PipelineStage.WRITER,
            PipelineStage.DEVOPS,
            PipelineStage.DONE,
        ]
        if state.current_stage == PipelineStage.DONE:
            return PipelineStage.DONE
        idx = order.index(state.current_stage)
        next_idx = idx + 1
        if next_idx >= len(order):
            state.current_stage = PipelineStage.DONE
            return PipelineStage.DONE
        next_stage = order[next_idx]
        state.current_stage = next_stage
        logger.info(f"Advance: {state.current_stage.value}")
        return next_stage
