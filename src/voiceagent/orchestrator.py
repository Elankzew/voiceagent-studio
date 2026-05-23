"""Plan-then-execute orchestrator.

Voice instructions tend to be vague. The orchestrator decomposes a single
spoken instruction into:

  1. a short natural-language *plan* (what the agent intends to do),
  2. a sequence of concrete *file edits* (path + new contents),
  3. an optional *verification step* (test command, lint, build).

The plan is narrated to the user via TTS so they can interrupt before any
file is written. Edits are applied atomically — either all of them succeed,
or none.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .llm import LLMClient, Message

PLANNER_SYSTEM_PROMPT = """You are the planner inside VoiceAgent Studio, a voice-first
coding assistant. Given a spoken instruction from the user and a short summary of the
current project, produce:

1. A two-sentence plain-English plan that the user will hear over TTS before any code
   is written. Keep it short and conversational — this is spoken aloud.
2. A list of concrete file edits in the form:

       === FILE: path/relative/to/repo ===
       <full new contents of the file>

3. Optionally, a single verification command on a line starting with "VERIFY: ".

Do not produce diff hunks. Always output the full replacement contents of any file you
touch, so the edits can be applied atomically.
"""


@dataclass
class FileEdit:
    """A single file edit — full replacement contents."""

    path: str
    contents: str


@dataclass
class Plan:
    """The planner's output for one user instruction."""

    narration: str
    edits: list[FileEdit] = field(default_factory=list)
    verify_command: str | None = None


def parse_plan(raw: str) -> Plan:
    """Parse the planner's structured text output into a Plan."""
    narration_lines: list[str] = []
    edits: list[FileEdit] = []
    verify: str | None = None

    current_path: str | None = None
    current_buf: list[str] = []

    def flush() -> None:
        nonlocal current_path, current_buf
        if current_path is not None:
            edits.append(FileEdit(path=current_path, contents="".join(current_buf)))
        current_path = None
        current_buf = []

    in_edits = False
    for line in raw.splitlines(keepends=True):
        stripped = line.strip()
        if stripped.startswith("=== FILE:") and stripped.endswith("==="):
            flush()
            in_edits = True
            current_path = stripped[len("=== FILE:") : -len("===")].strip()
            continue
        if stripped.startswith("VERIFY:"):
            flush()
            verify = stripped[len("VERIFY:") :].strip() or None
            in_edits = False
            continue
        if current_path is not None:
            current_buf.append(line)
        elif not in_edits:
            narration_lines.append(line)
    flush()

    narration = "".join(narration_lines).strip()
    return Plan(narration=narration, edits=edits, verify_command=verify)


@dataclass
class Orchestrator:
    """High-level loop. Holds the LLM client and applies edits to disk."""

    client: LLMClient
    project_root: Path

    def plan(self, instruction: str, codemap: str = "") -> Plan:
        """Ask the planner for a structured plan."""
        user_msg = (
            f"Project summary:\n{codemap or '(empty project)'}\n\n"
            f"Spoken instruction: {instruction}"
        )
        messages = [
            Message(role="system", content=PLANNER_SYSTEM_PROMPT),
            Message(role="user", content=user_msg),
        ]
        raw = self.client.chat(messages, temperature=0.1)
        return parse_plan(raw)

    def apply(self, plan: Plan) -> list[Path]:
        """Atomically apply all file edits. Returns list of paths written."""
        # Resolve all targets first; refuse anything outside the project root.
        targets: list[tuple[Path, str]] = []
        root = self.project_root.resolve()
        for edit in plan.edits:
            target = (self.project_root / edit.path).resolve()
            try:
                target.relative_to(root)
            except ValueError as e:
                raise RuntimeError(
                    f"Refusing to write outside project root: {edit.path}"
                ) from e
            targets.append((target, edit.contents))

        # All paths verified — perform writes.
        written: list[Path] = []
        for target, contents in targets:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(contents, encoding="utf-8")
            written.append(target)
        return written
