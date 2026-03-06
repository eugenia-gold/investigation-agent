"""Grafana Investigation Agent — CLI entry point."""
from dotenv import load_dotenv

load_dotenv()  # must be called before any import that reads env vars

import click
from agent.loop import run_agent
from ui.display import make_on_tool_call, console
from ui.summary import render_summary


@click.command()
@click.argument("query")
def investigate(query: str):
    """Investigate a production incident using the AI agent."""
    console.print(f"\n[bold]Investigating:[/bold] {query}\n")
    on_tool_call = make_on_tool_call()
    conclusion = run_agent(query, on_tool_call=on_tool_call)
    render_summary(conclusion)


if __name__ == "__main__":
    investigate()
