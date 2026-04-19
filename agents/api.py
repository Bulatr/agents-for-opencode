"""FastAPI server for agents pipeline."""
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from pydantic import BaseModel
from pydantic_settings import BaseSettings

from .config import AgentConfig
from .orchestrator.pipeline import Orchestrator


class Settings(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8000
    api_keys: str = ""
    log_level: str = "INFO"

    class Config:
        env_prefix = "AUTO_AGENT_"


settings = Settings()
runs_store: dict[str, dict] = {}


class RunRequest(BaseModel):
    task: str
    config: Optional[dict] = None


class RunResponse(BaseModel):
    run_id: str
    status: str


class ResumeRequest(BaseModel):
    run_id: str


class AgentInfo(BaseModel):
    name: str
    description: str
    tools: list[str]


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting agents API server...")
    yield
    logger.info("Shutting down agents API server...")


app = FastAPI(
    title="Agents API",
    description="Multi-agent AI development system API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def verify_token(request: Request) -> bool:
    auth_header = request.headers.get("Authorization", "")
    if not auth_header:
        if not settings.api_keys:
            return True
        return False

    if auth_header.startswith("Bearer "):
        token = auth_header[7:]
        valid_keys = settings.api_keys.split(",") if settings.api_keys else ["local"]
        return token in valid_keys

    return False


@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info(f"{request.method} {request.url.path}")
    response = await call_next(request)
    return response


@app.post("/run", response_model=RunResponse, status_code=status.HTTP_202_ACCEPTED)
async def run_pipeline(request: Request, run_req: RunRequest):
    if not verify_token(request):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")

    run_id = str(uuid.uuid4())[:8]
    runs_store[run_id] = {
        "run_id": run_id,
        "task": run_req.task,
        "status": "started",
        "progress": 0,
        "created_at": datetime.utcnow().isoformat(),
        "artifacts": {},
        "config": run_req.config or {},
    }

    try:
        config = AgentConfig.from_env()
        orchestrator = Orchestrator(
            max_steps=config.max_steps,
            budget=config.budget,
        )

        result = orchestrator.run(run_req.task)

        runs_store[run_id].update({
            "status": "completed",
            "progress": 100,
            "result": result,
        })
        return RunResponse(run_id=run_id, status="completed")

    except Exception as e:
        logger.error(f"Run failed: {e}")
        runs_store[run_id]["status"] = "failed"
        runs_store[run_id]["error"] = str(e)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/status/{run_id}")
async def get_status(run_id: str):
    if not runs_store.get(run_id):
        raise HTTPException(status_code=404, detail="Run not found")

    run = runs_store[run_id]
    return {
        "run_id": run_id,
        "status": run.get("status"),
        "progress": run.get("progress"),
        "artifacts": run.get("artifacts", {}),
    }


@app.post("/resume", response_model=RunResponse)
async def resume_pipeline(request: Request, resume_req: ResumeRequest):
    if not verify_token(request):
        raise HTTPException(status_code=401, detail="Invalid or missing API key")

    run_id = resume_req.run_id

    if not runs_store.get(run_id):
        raise HTTPException(status_code=404, detail="Run not found")

    run = runs_store[run_id]

    if run["status"] not in ["failed", "stopped"]:
        raise HTTPException(status_code=400, detail="Can only resume failed or stopped runs")

    try:
        config = AgentConfig.from_env()
        orchestrator = Orchestrator(config=config)

        result = await orchestrator.resume(run_id)

        runs_store[run_id].update({
            "status": "completed",
            "progress": 100,
            "result": result,
        })
        return RunResponse(run_id=run_id, status="completed")

    except Exception as e:
        logger.error(f"Resume failed: {e}")
        runs_store[run_id]["status"] = "failed"
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/agents", response_model=dict)
async def list_agents():
    agents = [
        AgentInfo(
            name="architect",
            description="Designs system architecture",
            tools=["design_architecture"],
        ),
        AgentInfo(
            name="planner",
            description="Creates implementation roadmap",
            tools=["create_plan"],
        ),
        AgentInfo(
            name="developer",
            description="Implements code",
            tools=["write_code", "execute_task"],
        ),
        AgentInfo(
            name="reviewer",
            description="Reviews and validates code",
            tools=["static_analysis", "run_tests"],
        ),
        AgentInfo(
            name="writer",
            description="Generates documentation",
            tools=["generate_docs"],
        ),
        AgentInfo(
            name="devops",
            description="Creates infrastructure",
            tools=["dockerfile", "ci_cd"],
        ),
    ]
    return {"agents": [a.model_dump() for a in agents]}


@app.get("/")
async def root():
    return {
        "service": "Agents API",
        "version": "0.1.0",
        "docs": "/docs",
    }


def start_server():
    import uvicorn
    uvicorn.run(app, host=settings.host, port=settings.port, log_level=settings.log_level.lower())


if __name__ == "__main__":
    start_server()