"""AgentBuilder CLI — build and run CrewAI agents from the terminal.

Commands:
  agentbuilder create   Generate a new agent from a natural language prompt
  agentbuilder run      Run an agent from library or file
  agentbuilder list     List all agents in the library
  agentbuilder show     Display an agent's configuration
  agentbuilder edit     Open an agent config in your editor
  agentbuilder import   Import an agent YAML file into the library
  agentbuilder delete   Remove an agent from the library
  agentbuilder tools    List available tools
  agentbuilder config   Manage API keys and settings
  agentbuilder init     Interactive first-time setup
"""

import os
import subprocess
import sys
from pathlib import Path

import click
import yaml
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.prompt import Confirm, Prompt
from rich.syntax import Syntax
from rich.table import Table

from . import __version__
from .config import (
    AGENTS_DIR,
    CONFIG_FILE,
    get_api_key,
    load_config,
    save_config,
    set_api_key,
    ensure_dirs,
    AGENTBUILDER_DIR,
)
from .generator import BACKENDS, DEFAULT_BACKEND, generate_yaml
from .library import delete_agent, get_agent_path, import_agent, list_agents, save_agent
from .runner import run_agent
from .schema import VALID_TOOLS, validate_yaml_file, validate_yaml_string
from .tools_registry import TOOL_DESCRIPTIONS, TOOL_REQUIREMENTS

console = Console()
err_console = Console(stderr=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _die(message: str) -> None:
    err_console.print(f"[red]Error:[/red] {message}")
    sys.exit(1)


def _run_agent_interactively(agent_name: str, config, task_input: str, verbose: bool) -> None:
    console.print(
        f"\n[bold blue]Running[/bold blue] [cyan]{agent_name}[/cyan]"
    )
    console.print(f"[dim]Task:[/dim] {task_input}\n")

    try:
        result = run_agent(agent_name, config, task_input, verbose=verbose)
    except Exception as exc:
        _die(str(exc))

    console.print(
        Panel(
            str(result),
            title="[bold green]Result[/bold green]",
            border_style="green",
            padding=(1, 2),
        )
    )


# ---------------------------------------------------------------------------
# Root group
# ---------------------------------------------------------------------------

@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.version_option(__version__, "-V", "--version")
def cli() -> None:
    """AgentBuilder — build and run CrewAI agents from the terminal."""


# ---------------------------------------------------------------------------
# create
# ---------------------------------------------------------------------------

@cli.command()
@click.argument("prompt")
@click.option(
    "--backend", "-b",
    default=DEFAULT_BACKEND,
    type=click.Choice(BACKENDS),
    show_default=True,
    help="LLM backend used to generate the agent.",
)
@click.option(
    "--output", "-o",
    default=None,
    metavar="FILE",
    help="Save YAML directly to this file path.",
)
@click.option(
    "--save", "-s",
    is_flag=True,
    help="Save to the agent library after generation.",
)
@click.option(
    "--run", "-r",
    is_flag=True,
    help="Run the agent immediately after generation.",
)
@click.option(
    "--task", "-t",
    default=None,
    help="Task input when using --run.",
)
@click.option(
    "--no-interactive",
    is_flag=True,
    help="Skip the interactive action prompt.",
)
def create(prompt: str, backend: str, output: str, save: bool, run: bool, task: str, no_interactive: bool) -> None:
    """Generate a new agent YAML from a natural language description.

    PROMPT is a plain-English description of the agent you want to create.

    Examples:\n
      agentbuilder create "a stock market analyst"\n
      agentbuilder create "a Python code reviewer" --save\n
      agentbuilder create "a travel planner" --run --task "Plan a trip to Tokyo"
    """
    console.print(
        f"\n[bold]Generating agent[/bold] with [yellow]{backend}[/yellow] backend...\n"
    )

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        progress.add_task("Calling LLM...", total=None)
        try:
            yaml_content = generate_yaml(prompt, backend=backend)
        except Exception as exc:
            _die(str(exc))

    # Validate (warn but don't abort — LLM output may still be useful)
    try:
        agent_name, config = validate_yaml_string(yaml_content)
        validation_status = "[green]valid[/green]"
    except Exception as exc:
        agent_name = "agent"
        config = None
        validation_status = f"[yellow]warning: {exc}[/yellow]"

    console.print(
        Panel(
            Syntax(yaml_content, "yaml", theme="monokai", word_wrap=True),
            title=f"[bold green]{agent_name}[/bold green]  {validation_status}",
            border_style="green",
            padding=(1, 2),
        )
    )

    # Interactive flow when no flags given
    if not no_interactive and not output and not save and not run:
        action = Prompt.ask(
            "\nWhat would you like to do?",
            choices=["save", "run", "file", "discard"],
            default="save",
        )
        if action == "save":
            save = True
        elif action == "run":
            run = True
        elif action == "file":
            output = Prompt.ask("Output file path", default=f"{agent_name}.yaml")
        # "discard" → do nothing

    if save:
        path = save_agent(yaml_content, agent_name)
        console.print(f"[green]Saved to library:[/green] {path}")

    if output:
        Path(output).write_text(yaml_content, encoding="utf-8")
        console.print(f"[green]Saved to file:[/green] {output}")

    if run:
        if config is None:
            _die("Cannot run — generated YAML failed validation.")
        if not task:
            task = Prompt.ask("Enter task input")
        _run_agent_interactively(agent_name, config, task, verbose=True)


# ---------------------------------------------------------------------------
# run
# ---------------------------------------------------------------------------

@cli.command()
@click.argument("agent")
@click.option("--task", "-t", required=True, help="Task description or query for the agent.")
@click.option("--verbose/--no-verbose", default=True, show_default=True)
def run(agent: str, task: str, verbose: bool) -> None:
    """Run an agent by library name or YAML file path.

    AGENT can be:\n
      - An agent name from the library (e.g. stock_analyst)\n
      - A path to a YAML file (e.g. ./my_agent.yaml)

    Examples:\n
      agentbuilder run stock_analyst --task "Analyze NVDA"\n
      agentbuilder run ./my_agent.yaml --task "What is the latest AI news?"
    """
    path = get_agent_path(agent)
    if path is None:
        _die(
            f"Agent '{agent}' not found.\n"
            "Use [bold]agentbuilder list[/bold] to see available agents."
        )

    try:
        agent_name, config = validate_yaml_file(str(path))
    except Exception as exc:
        _die(f"Invalid agent config: {exc}")

    _run_agent_interactively(agent_name, config, task, verbose)


# ---------------------------------------------------------------------------
# list
# ---------------------------------------------------------------------------

@cli.command(name="list")
def list_cmd() -> None:
    """List all agents in the library."""
    agents = list_agents()

    if not agents:
        console.print("[yellow]No agents in library.[/yellow]")
        console.print(f"Library: [dim]{AGENTS_DIR}[/dim]")
        console.print(
            "\nCreate your first agent:\n"
            '  [bold]agentbuilder create "describe your agent"[/bold]'
        )
        return

    table = Table(
        title=f"Agent Library  [dim]({AGENTS_DIR})[/dim]",
        show_header=True,
        header_style="bold blue",
        show_lines=False,
        padding=(0, 1),
    )
    table.add_column("Name", style="cyan", no_wrap=True)
    table.add_column("Role", style="white", max_width=35)
    table.add_column("LLM", style="yellow", no_wrap=True)
    table.add_column("Tools", style="dim", max_width=40)
    table.add_column("File", style="dim", no_wrap=True)

    for a in agents:
        tools_str = ", ".join(a["tools"]) if a["tools"] else "-"
        table.add_row(
            a["name"],
            a["role"][:34],
            a["llm"],
            tools_str,
            a["file"],
        )

    console.print(table)


# ---------------------------------------------------------------------------
# show
# ---------------------------------------------------------------------------

@cli.command()
@click.argument("agent")
def show(agent: str) -> None:
    """Display an agent's full configuration.

    AGENT can be a library name or file path.
    """
    path = get_agent_path(agent)
    if path is None:
        _die(f"Agent '{agent}' not found.")

    content = Path(path).read_text(encoding="utf-8")

    try:
        agent_name, _ = validate_yaml_file(str(path))
        status = "[green]Valid[/green]"
    except Exception as exc:
        agent_name = agent
        status = f"[yellow]Warning: {exc}[/yellow]"

    console.print(
        Panel(
            Syntax(content, "yaml", theme="monokai", line_numbers=True, word_wrap=True),
            title=f"[bold]{agent_name}[/bold]  {status}",
            subtitle=f"[dim]{path}[/dim]",
            border_style="blue",
            padding=(1, 2),
        )
    )


# ---------------------------------------------------------------------------
# edit
# ---------------------------------------------------------------------------

@cli.command()
@click.argument("agent")
def edit(agent: str) -> None:
    """Open an agent config in your default editor ($EDITOR).

    AGENT can be a library name or file path.
    """
    path = get_agent_path(agent)
    if path is None:
        _die(f"Agent '{agent}' not found.")

    editor = os.environ.get(
        "EDITOR",
        "notepad" if sys.platform == "win32" else "nano",
    )
    console.print(f"Opening [cyan]{path}[/cyan] in [yellow]{editor}[/yellow]...")
    subprocess.run([editor, str(path)], check=False)


# ---------------------------------------------------------------------------
# import
# ---------------------------------------------------------------------------

@cli.command(name="import")
@click.argument("file", type=click.Path(exists=True))
def import_cmd(file: str) -> None:
    """Import an external YAML file into the agent library.

    FILE is the path to a valid agent YAML file.
    """
    try:
        dest = import_agent(file)
        console.print(f"[green]Imported:[/green] {dest}")
    except Exception as exc:
        _die(str(exc))


# ---------------------------------------------------------------------------
# delete
# ---------------------------------------------------------------------------

@cli.command()
@click.argument("agent")
@click.option("--yes", "-y", is_flag=True, help="Skip confirmation prompt.")
def delete(agent: str, yes: bool) -> None:
    """Delete an agent from the library.

    AGENT is the agent name or filename stem.
    """
    if not yes and not Confirm.ask(f"Delete agent '[cyan]{agent}[/cyan]'?"):
        console.print("Aborted.")
        return

    if delete_agent(agent):
        console.print(f"[green]Deleted:[/green] {agent}")
    else:
        _die(f"Agent '{agent}' not found in library.")


# ---------------------------------------------------------------------------
# tools
# ---------------------------------------------------------------------------

@cli.command()
def tools() -> None:
    """List all available tools and their requirements."""
    table = Table(
        title="Available Tools",
        show_header=True,
        header_style="bold blue",
        padding=(0, 1),
    )
    table.add_column("Tool", style="cyan", no_wrap=True)
    table.add_column("Description", style="white")
    table.add_column("Requires", style="yellow")

    for tool_name, description in TOOL_DESCRIPTIONS.items():
        req = TOOL_REQUIREMENTS.get(tool_name, "")
        table.add_row(tool_name, description, req)

    console.print(table)
    console.print(
        "\nUse tool names in your agent YAML under the [bold]tools:[/bold] key."
    )


# ---------------------------------------------------------------------------
# config group
# ---------------------------------------------------------------------------

@cli.group()
def config() -> None:
    """Manage API keys and AgentBuilder settings."""


@config.command(name="set")
@click.argument("key")
@click.argument("value")
def config_set(key: str, value: str) -> None:
    """Set a configuration value.

    KEY examples: xai_api_key, anthropic_api_key, openai_api_key, serper_api_key
    """
    _KEY_MAP = {
        "xai_api_key": "xai",
        "anthropic_api_key": "anthropic",
        "openai_api_key": "openai",
        "serper_api_key": "serper",
    }
    provider = _KEY_MAP.get(key, key)
    set_api_key(provider, value)
    console.print(f"[green]Set:[/green] {key}")


@config.command(name="show")
def config_show() -> None:
    """Show the current configuration."""
    cfg = load_config()
    api_keys = cfg.get("api_keys", {})

    table = Table(
        title="Configuration",
        show_header=True,
        header_style="bold blue",
        padding=(0, 1),
    )
    table.add_column("Key", style="cyan")
    table.add_column("Value", style="yellow")
    table.add_column("Status")

    all_providers = ["anthropic", "xai", "openai", "serper"]
    for provider in all_providers:
        val = api_keys.get(provider) or ""
        masked = f"...{val[-4:]}" if len(val) >= 4 else ("set" if val else "")
        status = "[green]Set[/green]" if val else "[red]Not set[/red]"
        table.add_row(f"{provider}_api_key", masked, status)

    console.print(table)
    console.print(f"\n[dim]Config file: {CONFIG_FILE}[/dim]")
    console.print(f"[dim]Agent library: {AGENTS_DIR}[/dim]")


# ---------------------------------------------------------------------------
# init
# ---------------------------------------------------------------------------

@cli.command()
def init() -> None:
    """Interactive first-time setup — configure API keys and create library."""
    ensure_dirs()

    console.print(
        Panel(
            "[bold blue]AgentBuilder Setup[/bold blue]\n\n"
            "Press Enter to skip any key you don't want to set now.\n"
            "Keys are stored in [dim]~/.agentbuilder/config.toml[/dim]",
            border_style="blue",
            padding=(1, 2),
        )
    )
    console.print(f"\n[dim]Config: {CONFIG_FILE}[/dim]")
    console.print(f"[dim]Library: {AGENTS_DIR}[/dim]\n")

    cfg = load_config()
    api_keys = cfg.get("api_keys", {})

    providers = [
        ("anthropic", "Anthropic Claude API key [bold](recommended for generation)[/bold]"),
        ("xai", "xAI Grok API key"),
        ("openai", "OpenAI API key"),
        ("serper", "Serper API key (enables SerperDevTool web search)"),
    ]

    for provider, label in providers:
        current = api_keys.get(provider, "")
        hint = f"[dim][...{current[-4:]} already set][/dim]" if current else "[dim][not set][/dim]"
        console.print(f"{label} {hint}")
        value = Prompt.ask("  Key", default="", password=True)
        if value:
            api_keys[provider] = value

    cfg["api_keys"] = api_keys
    save_config(cfg)

    console.print(
        "\n[green]Setup complete![/green]\n\n"
        "Get started:\n"
        '  [bold]agentbuilder create "a researcher agent for AI news"[/bold]\n'
        "  [bold]agentbuilder list[/bold]\n"
        "  [bold]agentbuilder --help[/bold]"
    )
