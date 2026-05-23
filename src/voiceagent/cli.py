"""voiceagent CLI entrypoint."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import click
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm

from . import __version__
from .codemap import build_codemap
from .llm import LLMClient
from .orchestrator import Orchestrator

console = Console()


def _run_instruction(instruction: str, project: Path, *, auto_apply: bool) -> int:
    """Plan and (optionally) apply a single instruction. Returns shell exit code."""
    console.print(
        Panel(instruction, title="[bold cyan]Instruction[/bold cyan]", border_style="cyan")
    )

    codemap = build_codemap(project)
    with LLMClient() as client:
        orch = Orchestrator(client=client, project_root=project)
        with console.status("[bold green]Planning..."):
            plan = orch.plan(instruction, codemap=codemap)

    console.print(Panel(plan.narration or "(no narration)", title="[bold]Plan[/bold]"))

    if not plan.edits:
        console.print("[yellow]Planner produced no file edits. Nothing to apply.[/yellow]")
        return 0

    console.print(f"[bold]File edits ({len(plan.edits)}):[/bold]")
    for edit in plan.edits:
        console.print(f"  • {edit.path}  ({len(edit.contents)} chars)")

    if not auto_apply:
        if not Confirm.ask("Apply these edits?", default=False):
            console.print("[yellow]Aborted by user.[/yellow]")
            return 1

    written = orch.apply(plan)
    console.print(f"[green]Wrote {len(written)} files.[/green]")

    if plan.verify_command:
        console.print(
            Panel(plan.verify_command, title="[bold]Verify[/bold]", border_style="magenta")
        )
        if auto_apply or Confirm.ask("Run verify command?", default=True):
            result = subprocess.run(plan.verify_command, shell=True, cwd=str(project))
            return result.returncode
    return 0


@click.group(invoke_without_command=True)
@click.version_option(__version__, prog_name="voiceagent")
@click.pass_context
def main(ctx: click.Context) -> None:
    """VoiceAgent Studio — voice-first AI coding assistant."""
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@main.command()
@click.argument("instruction", nargs=-1, required=True)
@click.option(
    "--project",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=Path.cwd(),
    show_default=True,
    help="Project root directory.",
)
@click.option(
    "-y",
    "--yes",
    "auto_apply",
    is_flag=True,
    default=False,
    help="Apply edits without asking for confirmation.",
)
def run(instruction: tuple[str, ...], project: Path, auto_apply: bool) -> None:
    """Run a single text-mode instruction (no microphone needed)."""
    code = _run_instruction(" ".join(instruction), project, auto_apply=auto_apply)
    sys.exit(code)


@main.command()
@click.option(
    "--project",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=Path.cwd(),
    show_default=True,
)
def listen(project: Path) -> None:
    """Start an interactive voice session.

    The voice loop (Whisper STT + MiMo TTS) lands in v0.2. For now this command
    falls back to a text REPL so the planner is still usable end to end.
    """
    console.print(
        "[yellow]Voice mode lands in v0.2. Falling back to text REPL.[/yellow]"
    )
    console.print("Type your instruction. Empty line to quit.\n")
    while True:
        try:
            line = console.input("[bold cyan]> [/bold cyan]").strip()
        except (EOFError, KeyboardInterrupt):
            console.print()
            return
        if not line:
            return
        _run_instruction(line, project, auto_apply=False)


if __name__ == "__main__":
    main()
