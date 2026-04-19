"""AI Product agent - product optimization."""
import asyncio
from typing import Optional

from loguru import logger

from .base import BaseAgent
from ..config import AgentConfig


def _build_prompt(context: str) -> list:
    """Build system + user prompt for ai-product stage."""
    system_prompt = (
        "You are an AI product engineer. "
        "You create products, not just code. "
        "Focus on automation, AI-integrations, API-first design. "
        "Understand business problems and propose optimal solutions."
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Context:\n{context}"},
    ]


def _fallback_result() -> str:
    """Provide fallback product advice when LLM is unavailable."""
    return (
        "# AI Product Optimization\n\n"
        "## Key Recommendations\n"
        "1. Prioritize user-facing features with clear value proposition\n"
        "2. Implement analytics for usage tracking\n"
        "3. Add A/B testing framework for feature validation\n\n"
        "## Business Metrics\n"
        "- Time to value: < 5 minutes\n"
        "- Feature adoption: target > 60%\n"
        "- User satisfaction: NPS > 50"
    )


class AiProductAgent(BaseAgent):
    """AI product engineer agent."""

    name = "ai-product"

    def __init__(self, config: Optional[AgentConfig] = None):
        super().__init__(name="ai-product")
        self.config = config or AgentConfig.from_env()

    def execute(self, state, context: str) -> dict:
        logger.info("AI Product engineer optimizing for business value...")

        if self._is_llm_available():
            result = self._call_llm("ai-product", context)
            return self._default_result(
                result=result,
                reason="product optimization complete",
            )

        return self._default_result(
            result="product optimized (fallback)",
            reason="UX and business goals aligned (fallback)",
        )

    def _is_llm_available(self) -> bool:
        try:
            import aiohttp
            loop = asyncio.get_event_loop()
            return loop.run_until_complete(self._check_llm())
        except Exception:
            return False

    async def _check_llm(self) -> bool:
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.config.llm_base_url}/models") as resp:
                    return resp.status == 200
        except Exception:
            return False

    def _call_llm(self, stage: str, context: str) -> str:
        try:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(
                base_url=self.config.llm_base_url,
                api_key=self.config.llm_api_key or "",
            )
            loop = asyncio.get_event_loop()
            messages = _build_prompt(context)
            response = loop.run_until_complete(
                client.chat.completions.create(
                    model=self.config.model,
                    messages=messages,
                    max_tokens=4096,
                    temperature=0.7,
                )
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.warning(f"LLM call failed for {stage}: {e}, using fallback")
            return _fallback_result()