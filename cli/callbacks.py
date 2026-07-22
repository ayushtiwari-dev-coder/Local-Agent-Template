# cli/callbacks.py
import sys
import json
import random
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax

console = Console()

# Observability stats tracker
_api_request_counter = 0
_tool_execution_counter = 0
_spinner = None

THINKING_PHRASES = [
    "Agent is swirling...",
    "Agent is exploring...",
    "Analyzing workspace vectors...",
    "Synthesizing context...",
    "Mapping logic pathways...",
    "Evaluating tool parameters...",
]


def reset_execution_counters() -> None:
    """Resets tracking counters for a brand new conversation turn."""
    global _api_request_counter, _tool_execution_counter
    _api_request_counter = 0
    _tool_execution_counter = 0


def _stop_spinner():
    """Helper to safely stop the spinner before printing UI elements."""
    global _spinner
    if _spinner is not None:
        _spinner.stop()
        _spinner = None


def cli_status_callback(message: str) -> None:
    """Renders progress feedback, API transitions, and tool-run outputs generically."""
    global _api_request_counter, _tool_execution_counter, _spinner

    if "Generating thoughts" in message:
        _api_request_counter += 1
        phrase = random.choice(THINKING_PHRASES)
        if _spinner is None:
            _spinner = console.status(
                f"[bold cyan]⚙️ {phrase}[/bold cyan]", spinner="dots"
            )
            _spinner.start()
        else:
            _spinner.update(f"[bold cyan]⚙️ {phrase}[/bold cyan]")
    elif "Executing tool" in message:
        _stop_spinner()
        _tool_execution_counter += 1
        try:
            parts = message.split("with arguments:\n")
            tool_name = parts[0].replace("Executing tool ", "").strip("' ")
            tool_args_str = parts[1] if len(parts) > 1 else "{}"

            # Format tool arguments cleanly into a JSON panel
            try:
                parsed_args = json.loads(tool_args_str)
                formatted_json = json.dumps(parsed_args, indent=2)
                syntax = Syntax(
                    formatted_json, "json", theme="monokai", word_wrap=True
                )
            except Exception:
                syntax = Syntax(
                    tool_args_str, "python", theme="monokai", word_wrap=True
                )

            console.print(
                Panel(
                    syntax,
                    title=f"[bold yellow]🔧 Executing: {tool_name}[/bold yellow]",
                    border_style="yellow",
                    expand=False,
                )
            )
        except Exception:
            console.print(f"[dim yellow]{message}[/dim yellow]")
    elif "finished with status" in message:
        pass  # Silently acknowledge completion to keep UI clean
    else:
        _stop_spinner()
        console.print(f"[dim]System Status: {message}[/dim]")


def cli_stream_callback(text_chunk: str):
    """Streams tokens to the terminal in real-time."""
    _stop_spinner()
    sys.stdout.write(text_chunk)
    sys.stdout.flush()


def cli_approval_callback(
    tool_name: str, tool_args: dict, conversation_id: int
) -> bool:
    """Generic CLI approval prompt formatted safely for any tool requiring approval."""
    _stop_spinner()
    console.print("\n")
    args_str = json.dumps(tool_args, indent=2)
    syntax = Syntax(args_str, "json", theme="monokai", word_wrap=True)
    console.print(
        Panel(
            syntax,
            title=f"[bold red]🚨 SECURITY GUARD: APPROVAL REQUIRED FOR `{tool_name}` 🚨[/bold red]",
            border_style="red",
            expand=False,
        )
    )
    console.print("[bold white]Allow this action? (y/N)[/bold white]")
    choice = input(" > ").strip().lower()
    return choice == "y"