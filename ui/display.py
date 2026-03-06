"""Rich display layer — per-step terminal output for the investigation agent."""
import time
from rich.console import Console
from rich.panel import Panel

console = Console()

def make_on_tool_call():
    """Returns a callback suitable for run_agent's on_tool_call= parameter."""
    def on_tool_call(tool_name: str, inputs: dict, result: dict):
        _print_step(tool_name, inputs, result)
        time.sleep(0.5)  # UX-05: visible pause between steps
    return on_tool_call

def show_spinner(message: str = "Investigating..."):
    """Context manager: shows a spinner while waiting for an API call."""
    return console.status(f"[dim]{message}[/dim]")

def _print_step(tool_name: str, inputs: dict, result: dict):
    service = inputs.get("service_name", "")
    summary = _summarize_result(tool_name, result)
    anomaly = _is_anomalous(result)
    value_color = "red" if anomaly else "green"
    label = f"[service]{service}[/service]" if service else ""
    console.print(
        f"  [blue]tool:[/blue] [bold]{tool_name}[/bold]"
        + (f"({service})" if service else "")
        + f"  [dim]→[/dim]  [{value_color}]{summary}[/{value_color}]"
    )

def _is_anomalous(result: dict) -> bool:
    if result.get("status") == "degraded":
        return True
    if result.get("is_breaching"):
        return True
    if "error" in result:
        return True
    return False

def _summarize_result(tool_name: str, result: dict) -> str:
    """One-line human-readable summary of a tool result."""
    if "error" in result:
        return f"error: {result['error']}"
    if "status" in result:
        latency = result.get("p99_ms", "?")
        errors = result.get("error_rate", "?")
        return f"status={result['status']}, p99={latency}ms, errors={errors}"
    if "entries" in result:
        entries = result["entries"]
        first_msg = entries[0].get("msg", "") if entries else ""
        return f"{len(entries)} entries — {first_msg[:60]}"
    if "datapoints" in result:
        return f"current={result.get('current', '?')}, breaching={result.get('is_breaching', '?')}"
    if "deployments" in result:
        deps = result["deployments"]
        if deps:
            return f"{len(deps)} deployments — latest: {deps[0].get('version', '?')}"
        return "no deployments"
    if "alerts" in result:
        return f"{len(result['alerts'])} alerts"
    return str(result)[:80]
