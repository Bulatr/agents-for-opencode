from .base import BaseAgent
from ..orchestrator.state import PipelineState, PipelineStage, LoopAction
from loguru import logger


class ArchitectAgent(BaseAgent):
    name = "architect"

    def execute(self, state: PipelineState, context: str) -> dict:
        logger.info(f"Architect designing system for: {context[:100]}...")
        return self._default_result(
            result="architecture defined",
            reason="architecture ready",
        )


class PlannerAgent(BaseAgent):
    name = "planner"

    def execute(self, state: PipelineState, context: str) -> dict:
        logger.info(f"Planner creating roadmap from architecture...")
        return self._default_result(
            result="roadmap created",
            reason="plan ready",
        )


class DeveloperAgent(BaseAgent):
    name = "developer"

    def execute(self, state: PipelineState, context: str) -> dict:
        logger.info(f"Developer implementing from plan (loop #{state.loop_count})...")
        return self._default_result(
            result="code written",
            reason="implementation complete",
        )


class WriterAgent(BaseAgent):
    name = "writer"

    def execute(self, state: PipelineState, context: str) -> dict:
        logger.info("Writer documenting results...")
        return self._default_result(
            result="documentation written",
            reason="docs complete",
        )


class DevOpsAgent(BaseAgent):
    name = "devops"

    def execute(self, state: PipelineState, context: str) -> dict:
        logger.info("DevOps setting up infrastructure...")
        return self._default_result(
            result="infrastructure ready",
            reason="deploy config complete",
        )


class AiProductAgent(BaseAgent):
    name = "ai-product"

    def execute(self, state: PipelineState, context: str) -> dict:
        logger.info("AI Product engineer optimizing for business value...")
        return self._default_result(
            result="product optimized",
            reason="UX and business goals aligned",
        )
