"""Summary renderer — displays the agent's structured conclusion as a Rich Panel."""
from rich.markdown import Markdown
from rich.panel import Panel
from ui.display import console  # single shared Console instance — never create a new one

def render_summary(raw_text: str):
    """Render the agent's structured markdown conclusion as a Rich Panel."""
    console.print()
    console.rule("[bold]Investigation Complete[/bold]")
    console.print(Panel(
        Markdown(raw_text),
        title="[bold blue]Root Cause Analysis[/bold blue]",
        border_style="blue",
        padding=(1, 2),
    ))
