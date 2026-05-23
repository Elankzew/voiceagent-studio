"""Lightweight project codemap.

Builds a one-page summary of the project that fits in a model context.
TreeSitter-based code parsing is planned; for the alpha we walk the file
tree and list paths plus a snippet of each file's first non-blank lines.
"""

from __future__ import annotations

from pathlib import Path

# Reasonable defaults; users can override via .voiceagentignore later.
_IGNORE_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    "target",
}
_IGNORE_SUFFIXES = {".pyc", ".pyo", ".so", ".dylib", ".dll", ".exe"}
_MAX_FILES = 80
_HEAD_LINES = 8


def build_codemap(root: Path) -> str:
    """Produce a textual project summary suitable for the planner prompt."""
    root = root.resolve()
    files: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if any(part in _IGNORE_DIRS for part in path.parts):
            continue
        if path.suffix in _IGNORE_SUFFIXES:
            continue
        files.append(path)
        if len(files) >= _MAX_FILES:
            break

    files.sort(key=lambda p: p.relative_to(root).as_posix())

    lines: list[str] = [f"Project root: {root}"]
    for f in files:
        rel = f.relative_to(root).as_posix()
        lines.append(f"--- {rel} ---")
        try:
            head: list[str] = []
            with f.open("r", encoding="utf-8", errors="replace") as fp:
                for raw in fp:
                    if not head and not raw.strip():
                        continue
                    head.append(raw.rstrip())
                    if len(head) >= _HEAD_LINES:
                        break
            lines.extend(head)
        except OSError:
            lines.append("(unreadable)")
    return "\n".join(lines)
