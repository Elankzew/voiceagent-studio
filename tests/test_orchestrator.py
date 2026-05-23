"""Tests for the plan parser."""

from voiceagent.orchestrator import parse_plan


def test_parses_narration_only() -> None:
    raw = "I'll add a hello world script."
    plan = parse_plan(raw)
    assert plan.narration == "I'll add a hello world script."
    assert plan.edits == []
    assert plan.verify_command is None


def test_parses_single_edit() -> None:
    raw = (
        "I'll create hello.py.\n"
        "=== FILE: hello.py ===\n"
        "print('hi')\n"
    )
    plan = parse_plan(raw)
    assert "hello.py" in plan.narration or plan.narration.startswith("I'll")
    assert len(plan.edits) == 1
    assert plan.edits[0].path == "hello.py"
    assert plan.edits[0].contents == "print('hi')\n"


def test_parses_multiple_edits_and_verify() -> None:
    raw = (
        "Adding two files and a quick check.\n"
        "=== FILE: a.txt ===\n"
        "alpha\n"
        "=== FILE: b.txt ===\n"
        "beta\n"
        "VERIFY: pytest -q\n"
    )
    plan = parse_plan(raw)
    assert len(plan.edits) == 2
    assert plan.edits[0].path == "a.txt"
    assert plan.edits[0].contents == "alpha\n"
    assert plan.edits[1].path == "b.txt"
    assert plan.edits[1].contents == "beta\n"
    assert plan.verify_command == "pytest -q"
