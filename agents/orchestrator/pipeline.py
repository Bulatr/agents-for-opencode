from typing import Optional, Any
from loguru import logger
from .state import PipelineState, PipelineStage, LoopAction
from .loop_resolver import LoopResolver


class Orchestrator:
    """Manages the agent pipeline with loop-back support for reviewer."""

    def __init__(
        self,
        max_steps: int = 25,
        budget: float = 25000.0,
        max_loops: int = 5,
    ):
        self.state = PipelineState(
            max_steps=max_steps,
            budget_remaining=budget,
            max_loops=max_loops,
        )
        self._agents: dict[str, Any] = {}

    def register_agent(self, name: str, agent: Any):
        self._agents[name] = agent

    def run(self, initial_context: str) -> dict:
        """Execute the full pipeline. Returns final result."""
        logger.info(f"Pipeline started. Budget: {self.state.budget_remaining}, Steps left: {self.state.max_steps - self.state.steps_used}")
        result = {"final_result": None, "interrupted": False, "abort_reason": None}

        while not self.state.should_abort():
            stage = self.state.current_stage
            logger.info(f"=== Stage: {stage.value} ===")

            if not self.state.step():
                result["interrupted"] = True
                result["abort_reason"] = self.state.abort_reason
                break

            agent_name = stage.value
            agent = self._agents.get(agent_name)
            if not agent:
                logger.warning(f"Agent '{agent_name}' not registered, skipping")
                next_stage = LoopResolver.resolve(self.state, LoopAction.APPROVE, "agent not registered")
                if next_stage == PipelineStage.DONE:
                    break
                continue

            output = agent.execute(self.state, initial_context)
            action, reason = self._parse_agent_feedback(output)

            if action == LoopAction.APPROVE and stage == PipelineStage.REVIEWER:
                # Reviewer approved — move to writer
                next_stage = LoopResolver.resolve(self.state, LoopAction.APPROVE, "review passed")
            elif action in LoopResolver.LOOP_MAP:
                # Loop-back: reviewer sends back to developer/architect/planner
                next_stage = LoopResolver.resolve(self.state, action, reason)
            else:
                next_stage = LoopResolver.resolve(self.state, LoopAction.APPROVE, "auto-advance")

            if next_stage == PipelineStage.DONE:
                result["final_result"] = output
                break

            initial_context = output  # pass output as context for next stage

        result["abort_reason"] = self.state.abort_reason
        result["loop_count"] = self.state.loop_count
        result["steps_used"] = self.state.steps_used
        result["budget_remaining"] = self.state.budget_remaining
        logger.info(f"Pipeline ended. Loops: {result['loop_count']}, Steps: {result['steps_used']}, Budget left: {result['budget_remaining']}")
        return result

    def _parse_agent_feedback(self, output) -> tuple:
        """Extract LoopAction and reason from agent output."""
        if isinstance(output, dict):
            action_str = output.get("loop_action", "approve")
            reason = output.get("reason", "")
            try:
                action = LoopAction(action_str)
            except ValueError:
                action = LoopAction.APPROVE
            return action, reason
        return LoopAction.APPROVE, ""
