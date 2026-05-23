# Contributing to VoiceAgent Studio

Thanks for considering a contribution. VoiceAgent is in alpha — the public
API surface is small but unstable. Please open an issue before starting any
non-trivial work so we can align on direction.

## Local dev setup

```bash
git clone https://github.com/Elankzew/voiceagent-studio.git
cd voiceagent-studio
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

## Style

- `black` for formatting, `ruff` for linting (configured in `pyproject.toml`)
- Type hints everywhere — this codebase is small enough that `mypy --strict`
  remains a goal
- Tests required for new features; bug fixes need a regression test

## Pull requests

- Fork, branch, PR. Keep PRs focused — one concern per PR.
- Include a short description of *why* the change is needed, not just what.
- Link the related issue if there is one.

## License

By contributing, you agree your work is released under the MIT License.
