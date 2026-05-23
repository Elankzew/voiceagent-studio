"""Tests for the codemap builder."""

from pathlib import Path

from voiceagent.codemap import build_codemap


def test_codemap_lists_project_files(tmp_path: Path) -> None:
    (tmp_path / "main.py").write_text("def main():\n    print('hi')\n")
    (tmp_path / "README.md").write_text("# project\n")
    out = build_codemap(tmp_path)
    assert "main.py" in out
    assert "README.md" in out
    assert "def main()" in out


def test_codemap_skips_ignored_dirs(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "keep.py").write_text("# keep\n")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "bad.js").write_text("// noise\n")
    out = build_codemap(tmp_path)
    assert "keep.py" in out
    assert "bad.js" not in out
