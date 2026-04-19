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
        checkpoint_dir: str = "./.agents_checkpoint",
    ):
        self.state = PipelineState(
            max_steps=max_steps,
            budget_remaining=budget,
            max_loops=max_loops,
        )
        self._agents: dict[str, Any] = {}
        self._checkpoint_dir = checkpoint_dir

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

            self.state.task = initial_context
            self.state.stage_outputs[stage.value] = output
            self.state.save_checkpoint(self._checkpoint_dir)

            if action == LoopAction.APPROVE and stage == PipelineStage.REVIEWER:
                next_stage = LoopResolver.resolve(self.state, LoopAction.APPROVE, "review passed")
            elif action in LoopResolver.LOOP_MAP:
                next_stage = LoopResolver.resolve(self.state, action, reason)
            else:
                next_stage = LoopResolver.resolve(self.state, LoopAction.APPROVE, "auto-advance")

            if next_stage == PipelineStage.DONE:
                result["final_result"] = output
                break

            initial_context = output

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

    def resume(self, checkpoint_dir: str | None = None) -> Optional["Orchestrator"]:
        """Load state from checkpoint and return new orchestrator."""
        ckpt_dir = checkpoint_dir or self._checkpoint_dir
        checkpoint = PipelineState.load_checkpoint(ckpt_dir)
        if not checkpoint:
            return None
        orch = Orchestrator(
            max_steps=checkpoint.max_steps,
            budget=checkpoint.budget_remaining,
            max_loops=checkpoint.max_loops,
            checkpoint_dir=ckpt_dir,
        )
        orch.state = checkpoint
        for name, agent in self._agents.items():
            orch.register_agent(name, agent)
        return orch


class AsyncOrchestrator(Orchestrator):
    """Async version of Orchestrator for concurrent agent execution."""

    async def run_async(self, initial_context: str) -> dict:
        """Execute the full pipeline asynchronously."""
        logger.info(f"Async pipeline started. Budget: {self.state.budget_remaining}")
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

            output = await self._execute_agent_async(agent, initial_context)
            action, reason = self._parse_agent_feedback(output)

            self.state.task = initial_context
            self.state.stage_outputs[stage.value] = output
            self.state.save_checkpoint(self._checkpoint_dir)

            if action == LoopAction.APPROVE and stage == PipelineStage.REVIEWER:
                next_stage = LoopResolver.resolve(self.state, LoopAction.APPROVE, "review passed")
            elif action in LoopResolver.LOOP_MAP:
                next_stage = LoopResolver.resolve(self.state, action, reason)
            else:
                next_stage = LoopResolver.resolve(self.state, LoopAction.APPROVE, "auto-advance")

            if next_stage == PipelineStage.DONE:
                result["final_result"] = output
                break

            initial_context = output

        result["abort_reason"] = self.state.abort_reason
        result["loop_count"] = self.state.loop_count
        result["steps_used"] = self.state.steps_used
        result["budget_remaining"] = self.state.budget_remaining
        logger.info(f"Async pipeline ended.")
        return result

    async def _execute_agent_async(self, agent, context: str):
        """Execute agent asynchronously if it supports async execute."""
        import asyncio
        try:
            if hasattr(agent, 'execute_async'):
                return await agent.execute_async(self.state, context)
            loop = asyncio.get_event_loop()
            return loop.run_until_complete(agent.execute(self.state, context))
        except Exception as e:
            logger.error(f"Agent {agent.name} execution failed: {e}")
            return agent._default_result(result=None, reason=f"execution failed: {e}")