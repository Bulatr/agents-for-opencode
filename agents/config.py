from pydantic import BaseModel, Field
from typing import Optional


class LmStudioConfig(BaseModel):
    base_url: str = "http://192.168.0.110:1234/v1"
    api_key: Optional[str] = None
    model: str = "qwen/qwen3.6-35b-a3b"


class OpenCodeConfig(BaseModel):
    cli_mode: bool = True
    api_url: Optional[str] = None
    api_key: Optional[str] = None


class TestSpriteConfig(BaseModel):
    enabled: bool = True
    api_key: Optional[str] = None


class RAGConfig(BaseModel):
    vector_store_path: str = "./data/chroma"
    embedding_model: str = "all-MiniLM-L6-v2"
    graph_rag_enabled: bool = False


class MemoryConfig(BaseModel):
    context_window: int = 4096
    vector_db_path: str = "./data/vector_memory"


class OrchestratorConfig(BaseModel):
    max_steps: int = 25
    budget: float = 25000.0
    max_loops: int = 5
    auto_apply: bool = True


class AppConfig(BaseModel):
    lm_studio: LmStudioConfig = Field(default_factory=LmStudioConfig)
    opencode: OpenCodeConfig = Field(default_factory=OpenCodeConfig)
    testsprite: TestSpriteConfig = Field(default_factory=TestSpriteConfig)
    rag: RAGConfig = Field(default_factory=RAGConfig)
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    orchestrator: OrchestratorConfig = Field(default_factory=OrchestratorConfig)

    @classmethod
    def from_env(cls) -> "AppConfig":
        import os
        return cls(
            lm_studio=LmStudioConfig(
                api_key=os.getenv("AUTO_AGENT_LM_STUDIO_API_KEY"),
            )
        )
