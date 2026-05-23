# VoiceAgent Studio

> Voice-first AI coding assistant. Speak your intent, ship working code.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

VoiceAgent Studio is an open-source, voice-first coding agent that turns natural spoken instructions into multi-file code changes. While Claude Code and Cursor have made AI-assisted coding mainstream, they still require constant typing. VoiceAgent eliminates that friction.

## Why voice-first?

- **Faster iteration:** speaking is 3-4x faster than typing for most engineers
- **Accessibility:** RSI sufferers, visually impaired devs, mobile-only contexts
- **Mid-task interruption:** redirect the agent verbally without breaking flow
- **Audio loop closure:** hear the agent's reasoning and approve/reject mid-stream

## Quick start

```bash
# Install
pip install voiceagent-studio

# Configure your model provider (any OpenAI-compatible endpoint)
export VOICEAGENT_API_KEY="your-mimo-api-key"
export VOICEAGENT_API_BASE="https://api.xiaomimimo.com/v1"
export VOICEAGENT_MODEL="mimo-v2.5-pro"

# Run interactive voice session
voiceagent listen

# Or pipe text directly (no microphone needed)
voiceagent run "add JWT auth to the user service and write tests"
```

## Architecture

```
┌─────────────┐    ┌──────────────┐    ┌───────────────┐
│  Mic / STT  │───▶│  Orchestrator│───▶│  Reasoning    │
│  (Whisper)  │    │   (planner)  │    │  Model (MiMo) │
└─────────────┘    └──────┬───────┘    └───────┬───────┘
                          │                    │
                          ▼                    ▼
                   ┌──────────────┐    ┌───────────────┐
                   │  TreeSitter  │    │  File Editor  │
                   │  (codemap)   │    │  (multi-file) │
                   └──────────────┘    └───────────────┘
                          │
                          ▼
                   ┌──────────────┐
                   │  TTS Output  │
                   │  (feedback)  │
                   └──────────────┘
```

## Features

- **Voice input** via local Whisper or any STT API
- **Multi-file editing** with TreeSitter-aware code understanding
- **Plan-then-execute** loop with explicit checkpoints
- **TTS feedback** so you can listen instead of read
- **Provider-agnostic** — any OpenAI-compatible endpoint (MiMo, OpenAI, vLLM, Ollama)
- **Project memory** via local vector store
- **Editor integration** — VSCode and Neovim plugins (planned)

## Why MiMo V2.5-Pro

VoiceAgent's planner needs three things from the underlying model:

1. **Long-context multi-step reasoning** — voice instructions are vague, the planner has to decompose them into concrete file edits across the project
2. **Fast, affordable inference** — voice is interactive; latency above 2s breaks the flow
3. **Strong code generation in non-English contexts** — many target users are not native English speakers

MiMo V2.5-Pro hits all three. The companion MiMo TTS model also closes the audio loop in the same provider, eliminating cross-vendor latency.

## Roadmap

- [x] CLI scaffold + provider-agnostic LLM client
- [x] Text-mode interactive loop
- [ ] Whisper STT integration
- [ ] MiMo TTS integration
- [ ] TreeSitter codemap
- [ ] Multi-file diff applier
- [ ] VSCode plugin
- [ ] Neovim plugin
- [ ] ProductHunt launch (target: June 2026)

## Contributing

PRs welcome. See [CONTRIBUTING.md](./CONTRIBUTING.md).

## License

MIT — see [LICENSE](./LICENSE).
