import typer
import json
import asyncio
from loguru import logger
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from agents.orchestrator.pipeline import Orchestrator
from agents.orchestrator.state import PipelineStage
from agents.agents.base import BaseAgent

app = typer.Typer(help="Autonomous Multi-Agent System")
console = Console()

CHECKPOINT_DIR = "./.agents_checkpoint"


def _register_default_agents(orch: Orchestrator):
    from agents.agents import (
        ArchitectAgent, PlannerAgent, DeveloperAgent,
        WriterAgent, DevOpsAgent, AiProductAgent,
    )
    from agents.agents.reviewer import ReviewerAgent

    agents = {
        "architect": ArchitectAgent(),
        "planner": PlannerAgent(),
        "developer": DeveloperAgent(),
        "reviewer": ReviewerAgent(),
        "writer": WriterAgent(),
        "devops": DevOpsAgent(),
        "ai-product": AiProductAgent(),
    }
    for name, agent in agents.items():
        orch.register_agent(name, agent)


@app.command()
def run(task: str = typer.Argument(..., help="Task description")):
    console.print(f"[bold blue]Running task:[/bold blue] {task}")
    orch = Orchestrator(max_steps=25, budget=25000.0, checkpoint_dir=CHECKPOINT_DIR)
    _register_default_agents(orch)
    result = orch.run(task)
    console.print(f"\n[bold green]Done.[/bold green]")
    console.print(f"  Loops: {result['loop_count']}")
    console.print(f"  Steps: {result['steps_used']}")
    console.print(f"  Budget remaining: {result['budget_remaining']:.1f}")
    if result.get("abort_reason"):
        console.print(f"\n[bold red]Interrupted:[/bold red] {result['abort_reason']}")
    if result.get("final_result"):
        console.print(f"\n[bold yellow]Final result:[/bold yellow]")
        console.print(Panel(result['final_result'], border_style="yellow", padding=(1, 2)))


@app.command()
def status():
    """Show pipeline checkpoint status."""
    import os
    checkpoint_path = os.path.join(CHECKPOINT_DIR, "checkpoint.json")

    if not os.path.exists(checkpoint_path):
        console.print("[yellow]No checkpoint found. Pipeline not running.[/yellow]")
        return

    with open(checkpoint_path) as f:
        data = json.load(f)

    console.print("[bold cyan]Pipeline Status[/bold cyan]")
    console.print(f"  Current stage: [bold]{data['current_stage']}[/bold]")
    console.print(f"  Loops: {data['loop_count']}/{data['max_loops']}")
    console.print(f"  Steps: {data['steps_used']}/{data['max_steps']}")
    console.print(f"  Budget remaining: {data['budget_remaining']:.1f}")
    console.print(f"  Task: {data.get('task', 'N/A')}")
    if data.get('abort_reason'):
        console.print(f"  [bold red]Aborted:[/bold red] {data['abort_reason']}")
    else:
        console.print(f"  [bold green]Active[/bold green]")

    # Show loop history
    if data.get('loop_history'):
        console.print(f"\n[bold cyan]Loop history:[/bold cyan]")
        for loop in data['loop_history']:
            console.print(f"  [yellow]#{loop['loop_num']}[/yellow] {loop['from']} → {loop['to']}: {loop['reason']}")


@app.command()
def resume():
    """Resume pipeline from last checkpoint."""
    orch = Orchestrator(max_steps=25, budget=25000.0, checkpoint_dir=CHECKPOINT_DIR)
    resumed = orch.resume()
    if not resumed:
        console.print("[yellow]No checkpoint found. Nothing to resume.[/yellow]")
        return

    console.print("[bold green]Resuming from checkpoint...[/bold green]")
    _register_default_agents(resumed)

    result = resumed.run(resumed.state.task)
    console.print(f"\n[bold green]Resume complete.[/bold green]")
    console.print(f"  Loops: {result['loop_count']}")
    console.print(f"  Steps: {result['steps_used']}")
    console.print(f"  Budget remaining: {result['budget_remaining']:.1f}")
    if result.get("abort_reason"):
        console.print(f"  [bold red]Interrupted:[/bold red] {result['abort_reason']}")
    if result.get("final_result"):
        console.print(f"\n[bold yellow]Final result:[/bold yellow]")
        console.print(Panel(result['final_result'], border_style="yellow", padding=(1, 2)))


@app.command()
def api(host: str = typer.Option("0.0.0.0", "--host", "-h", help="Host to bind"),
      port: int = typer.Option(8080, "--port", "-p", help="Port to listen on")):
    """Start the OpenCode API mode server."""
    from fastapi import FastAPI, HTTPException
    from fastapi.responses import JSONResponse
    from pydantic import BaseModel
    import uvicorn

    class TaskRequest(BaseModel):
        task: str
        max_steps: int = 25
        budget: float = 25000.0
        max_loops: int = 5

    app_server = FastAPI(title="Multi-Agent System API")

    @app_server.post("/run")
    async def run_task(req: TaskRequest):
        orch = Orchestrator(
            max_steps=req.max_steps,
            budget=req.budget,
            max_loops=req.max_loops,
            checkpoint_dir=CHECKPOINT_DIR,
        )
        _register_default_agents(orch)
        result = orch.run(req.task)
        return JSONResponse(content=result)

    @app_server.get("/status")
    async def get_status():
        import os
        checkpoint_path = os.path.join(CHECKPOINT_DIR, "checkpoint.json")
        if not os.path.exists(checkpoint_path):
            return {"status": "idle"}
        with open(checkpoint_path) as f:
            data = json.load(f)
        return {
            "status": "running" if not data.get("abort_reason") else "aborted",
            "current_stage": data["current_stage"],
            "loop_count": data["loop_count"],
            "steps_used": data["steps_used"],
            "budget_remaining": data["budget_remaining"],
        }

    @app_server.post("/resume")
    async def resume_task():
        import os
        checkpoint_path = os.path.join(CHECKPOINT_DIR, "checkpoint.json")
        if not os.path.exists(checkpoint_path):
            raise HTTPException(status_code=404, detail="No checkpoint found")
        orch = Orchestrator(max_steps=25, budget=25000.0, checkpoint_dir=CHECKPOINT_DIR)
        resumed = orch.resume()
        if not resumed:
            raise HTTPException(status_code=404, detail="Failed to load checkpoint")
        _register_default_agents(resumed)
        result = resumed.run(resumed.state.task)
        return JSONResponse(content=result)

    console.print(f"[bold green]Starting API server on {host}:{port}[/bold green]")
    console.print("[yellow]Endpoints: POST /run, GET /status, POST /resume[/yellow]")
    uvicorn.run(app_server, host=host, port=port)


@app.command()
def tools(agent_name: str = typer.Argument(..., help="Agent to list tools for")):
    """List available tools for an agent."""
    from agents.agents import (
        ArchitectAgent, PlannerAgent, DeveloperAgent,
        WriterAgent, DevOpsAgent, AiProductAgent,
    )
    from agents.agents.reviewer import ReviewerAgent

    agent_map = {
        "architect": ArchitectAgent,
        "planner": PlannerAgent,
        "developer": DeveloperAgent,
        "reviewer": ReviewerAgent,
        "writer": WriterAgent,
        "devops": DevOpsAgent,
        "ai-product": AiProductAgent,
    }

    if agent_name not in agent_map:
        console.print(f"[red]Unknown agent: {agent_name}[/red]")
        return

    agent = agent_map[agent_name]()
    tools = agent.get_tools()

    if not tools:
        console.print(f"[yellow]No tools for {agent_name}[/yellow]")
        return

    table = Table(title=f"Tools for {agent_name}")
    table.add_column("Name", style="cyan")
    table.add_column("Description", style="white")
    table.add_column("Params", style="green")
    for tool in tools:
        table.add_row(
            tool.get("name", ""),
            tool.get("description", ""),
            ", ".join(tool.get("parameters", {}).keys()) if tool.get("parameters") else "-",
        )
    console.print(table)


if __name__ == "__main__":
    app()
