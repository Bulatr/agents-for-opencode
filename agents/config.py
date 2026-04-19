"""Agent configuration and settings."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


@dataclass
class AgentConfig:
    """Configuration for all agents in the pipeline."""

    # LLM settings
    llm_base_url: str = "http://192.168.0.110:1234/v1"
    llm_api_key: str = ""
    model: str = "qwen/qwen3.6-35b-a3b"
    fallback_model: str = "qwen/qwen3.5-9b"
    temperature: float = 0.3
    max_tokens: int = 16_384
    timeout: int = 120

    # Pipeline settings
    max_steps: int = 25
    budget: float = 25_000.0
    auto_apply: bool = True

    # Agent-specific overrides
    architect: dict = field(default_factory=dict)
    planner: dict = field(default_factory=dict)
    developer: dict = field(default_factory=dict)
    reviewer: dict = field(default_factory=dict)
    writer: dict = field(default_factory=dict)
    devops: dict = field(default_factory=dict)

    # Logging
    log_level: str = "INFO"
    log_file: str | None = None

    @classmethod
    def from_env(cls) -> AgentConfig:
        """Load config from environment variables."""
        import os

        return cls(
            llm_base_url=os.getenv("LM_STUDIO_BASE_URL", "http://192.168.0.110:1234/v1"),
            llm_api_key=os.getenv("AUTO_AGENT_LM_STUDIO_API_KEY", ""),
            model=os.getenv("AGENT_MODEL", "qwen/qwen3.6-35b-a3b"),
            fallback_model=os.getenv("AGENT_FALLBACK_MODEL", "qwen/qwen3.5-9b"),
            temperature=float(os.getenv("AGENT_TEMPERATURE", "0.3")),
            max_tokens=int(os.getenv("AGENT_MAX_TOKENS", "16384")),
            timeout=int(os.getenv("AGENT_TIMEOUT", "120")),
            max_steps=int(os.getenv("AGENT_MAX_STEPS", "25")),
            budget=float(os.getenv("AGENT_BUDGET", "25000.0")),
            auto_apply=os.getenv("AUTO_AGENT_AUTO_APPLY", "true").lower() == "true",
            log_level=os.getenv("AGENT_LOG_LEVEL", "INFO"),
        )

    @classmethod
    def default(cls) -> AgentConfig:
        """Return default config."""
        return cls()
