import typer
from loguru import logger
from rich.console import Console
from agents.orchestrator.pipeline import Orchestrator
from agents.orchestrator.state import PipelineStage
from agents.agents.base import BaseAgent

app = typer.Typer(help="Autonomous Multi-Agent System")
console = Console()


def _register_default_agents(orch: Orchestrator):
    from agents.agents.others import (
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
    orch = Orchestrator(max_steps=25, budget=25000.0)
    _register_default_agents(orch)
    result = orch.run(task)
    console.print(f"[bold green]Done.[/bold green] Loops: {result['loop_count']}, Steps: {result['steps_used']}")
    if result.get("abort_reason"):
        console.print(f"[bold red]Interrupted:[/bold red] {result['abort_reason']}")
    if result.get("final_result"):
        console.print(f"[bold yellow]Result:[/bold yellow] {result['final_result']}")


@app.command()
def status():
    console.print("[bold cyan]Pipeline status:[/bold cyan]")
    console.print("  No persistent state in config-only mode")


@app.command()
def resume():
    console.print("[bold yellow]No checkpoint found.[/bold yellow]")


if __name__ == "__main__":
    app()
