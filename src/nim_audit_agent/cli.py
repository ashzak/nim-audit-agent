"""CLI interface for nim-audit-agent."""

from __future__ import annotations

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt

app = typer.Typer(
    name="nim-audit-agent",
    help="AI-powered agent for NVIDIA NIM container auditing",
    no_args_is_help=True,
)
console = Console()


def provider_callback(value: str) -> str:
    """Validate provider option."""
    valid = ["anthropic", "openai", "ollama", "none"]
    if value.lower() not in valid:
        raise typer.BadParameter(f"Must be one of: {', '.join(valid)}")
    return value.lower()


@app.command()
def ask(
    query: str = typer.Argument(..., help="Query about NIM containers"),
    provider: str = typer.Option(
        "ollama",
        "--provider", "-p",
        help="LLM provider (anthropic, openai, ollama, none)",
        callback=provider_callback,
    ),
    model: str | None = typer.Option(
        None,
        "--model", "-m",
        help="Model name (uses provider default if not specified)",
    ),
) -> None:
    """Ask a one-shot question about NIM containers.

    Examples:
        nim-audit-agent ask "Analyze nvcr.io/nim/meta/llama3:latest"
        nim-audit-agent ask "Compare v1.0 to v1.1" --provider ollama
        nim-audit-agent ask "Check A100 compatibility" --provider none
    """
    from nim_audit_agent import NimAuditAgent

    provider_display = f"{provider}" + (f" ({model})" if model else "")
    with console.status(f"[bold blue]Analyzing with {provider_display}..."):
        agent = NimAuditAgent(provider=provider, model=model)
        report = agent.query(query)

    console.print(Markdown(report))


@app.command()
def chat(
    provider: str = typer.Option(
        "ollama",
        "--provider", "-p",
        help="LLM provider (anthropic, openai, ollama, none)",
        callback=provider_callback,
    ),
    model: str | None = typer.Option(
        None,
        "--model", "-m",
        help="Model name",
    ),
) -> None:
    """Start an interactive chat session.

    Examples:
        nim-audit-agent chat
        nim-audit-agent chat --provider anthropic
        nim-audit-agent chat --provider ollama --model llama3.3
    """
    from nim_audit_agent import NimAuditAgent

    provider_display = f"{provider}" + (f" ({model})" if model else "")
    console.print(Panel(
        f"[bold]NIM Audit Agent[/bold]\n"
        f"Provider: {provider_display}\n"
        f"Ask questions about NVIDIA NIM containers.\n"
        f"Type 'quit' or 'exit' to end the session.",
        title="Welcome",
        border_style="blue",
    ))

    agent = NimAuditAgent(provider=provider, model=model)

    while True:
        try:
            query = Prompt.ask("\n[bold cyan]You[/bold cyan]")
        except (KeyboardInterrupt, EOFError):
            break

        if query.lower() in ("quit", "exit", "q"):
            break

        if not query.strip():
            continue

        with console.status("[bold blue]Analyzing..."):
            try:
                report = agent.query(query)
                console.print("\n[bold green]Agent[/bold green]")
                console.print(Markdown(report))
            except Exception as e:
                console.print(f"[red]Error: {e}[/red]")

    console.print("\n[dim]Goodbye![/dim]")


@app.command()
def tools() -> None:
    """List available tools."""
    from nim_audit_agent.tools import create_default_registry

    registry = create_default_registry()

    console.print("[bold]Available Tools[/bold]\n")
    for tool in registry.list_tools():
        defn = tool.get_definition()
        console.print(f"[cyan]{defn.name}[/cyan]")
        console.print(f"  {defn.description}")
        console.print("  Parameters:")
        for p in defn.parameters:
            req = "" if p.required else " (optional)"
            console.print(f"    - {p.name}: {p.type}{req}")
        console.print()


@app.command("pr-comment")
def pr_comment(
    old: str = typer.Option(..., "--old", help="Old image reference"),
    new: str = typer.Option(..., "--new", help="New image reference"),
    gpu: str | None = typer.Option(None, "--gpu", help="GPU model to check compatibility"),
    provider: str = typer.Option(
        "ollama",
        "--provider", "-p",
        help="LLM provider (anthropic, openai, ollama, none)",
        callback=provider_callback,
    ),
    model: str | None = typer.Option(
        None,
        "--model", "-m",
        help="Model name",
    ),
    output: str | None = typer.Option(None, "--output", "-o", help="Output file"),
) -> None:
    """Generate a PR comment for a NIM upgrade.

    Examples:
        nim-audit-agent pr-comment --old v1.0 --new v1.1
        nim-audit-agent pr-comment --old v1.0 --new v1.1 --gpu A100
    """
    from nim_audit_agent import NimAuditAgent

    query = f"Compare {old} to {new}"
    if gpu:
        query += f" for deployment on {gpu} GPUs"
    query += ". Generate a concise PR review comment suitable for GitHub."

    with console.status("[bold blue]Generating PR comment..."):
        agent = NimAuditAgent(provider=provider, model=model)
        report = agent.query(query)

    if output:
        with open(output, "w") as f:
            f.write(report)
        console.print(f"[green]Written to {output}[/green]")
    else:
        console.print(Markdown(report))


@app.command()
def run(
    tool_name: str = typer.Argument(..., help="Tool name to run"),
    image: str | None = typer.Option(None, "--image", "-i", help="Image reference"),
    old_image: str | None = typer.Option(None, "--old", help="Old image (for diff)"),
    new_image: str | None = typer.Option(None, "--new", help="New image (for diff)"),
    gpu: str | None = typer.Option(None, "--gpu", "-g", help="GPU model"),
    env_file: str | None = typer.Option(None, "--env-file", "-e", help="Env file path"),
    variable: str | None = typer.Option(None, "--var", "-v", help="Variable name"),
) -> None:
    """Run a specific tool directly (no AI).

    Examples:
        nim-audit-agent run gpu_compat --image nvcr.io/nim/llama3:latest --gpu A100
        nim-audit-agent run diff_images --old v1.0 --new v1.1
        nim-audit-agent run env_describe --var NIM_MAX_BATCH_SIZE
    """
    from nim_audit_agent.tools import create_default_registry

    registry = create_default_registry()
    tool = registry.get(tool_name)

    if not tool:
        console.print(f"[red]Unknown tool: {tool_name}[/red]")
        console.print("Available tools:", ", ".join(t.name for t in registry.list_tools()))
        raise typer.Exit(1)

    # Build args based on tool
    args: dict = {}
    if image:
        args["image"] = image
    if old_image:
        args["old_image"] = old_image
    if new_image:
        args["new_image"] = new_image
    if gpu:
        args["gpu"] = gpu
    if env_file:
        args["env_file"] = env_file
    if variable:
        args["variable"] = variable

    with console.status(f"[bold blue]Running {tool_name}..."):
        facts = tool.execute(**args)

    console.print(f"[bold]Results from {tool_name}[/bold]\n")
    for fact in facts:
        severity_colors = {
            "critical": "red",
            "high": "red",
            "medium": "yellow",
            "low": "blue",
            "info": "dim",
        }
        color = severity_colors.get(fact.severity.value, "white")
        console.print(f"[{color}][{fact.severity.value.upper():8}][/{color}] {fact.title}")
        console.print(f"  {fact.detail}")
        if fact.data:
            for k, v in list(fact.data.items())[:3]:
                console.print(f"    {k}: {v}")
        console.print()


@app.command()
def providers() -> None:
    """Show available LLM providers."""
    console.print("[bold]Available LLM Providers[/bold]\n")

    providers_info = [
        ("anthropic", "Claude (Sonnet 4)", "Requires ANTHROPIC_API_KEY"),
        ("openai", "GPT-4o", "Requires OPENAI_API_KEY"),
        ("ollama", "Local models (llama3.3, etc)", "Free, runs locally"),
        ("none", "No AI", "Direct tool execution, template reports"),
    ]

    for name, desc, note in providers_info:
        console.print(f"[cyan]{name}[/cyan]")
        console.print(f"  {desc}")
        console.print(f"  [dim]{note}[/dim]")
        console.print()

    # Check what's available
    console.print("[bold]Status:[/bold]")

    # Check Anthropic
    import os
    if os.getenv("ANTHROPIC_API_KEY"):
        console.print("  [green]✓[/green] anthropic (API key set)")
    else:
        console.print("  [yellow]○[/yellow] anthropic (no API key)")

    # Check OpenAI
    if os.getenv("OPENAI_API_KEY"):
        console.print("  [green]✓[/green] openai (API key set)")
    else:
        console.print("  [yellow]○[/yellow] openai (no API key)")

    # Check Ollama
    try:
        import httpx
        resp = httpx.get("http://localhost:11434/api/tags", timeout=2.0)
        if resp.status_code == 200:
            models = [m["name"] for m in resp.json().get("models", [])]
            console.print(f"  [green]✓[/green] ollama ({len(models)} models: {', '.join(models[:3])}...)")
        else:
            console.print("  [yellow]○[/yellow] ollama (not responding)")
    except Exception:
        console.print("  [yellow]○[/yellow] ollama (not running)")

    console.print("  [green]✓[/green] none (always available)")


if __name__ == "__main__":
    app()
