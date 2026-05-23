"""LLM client — provider-agnostic, OpenAI-compatible.

Works with any endpoint that speaks the OpenAI Chat Completions API:
- Xiaomi MiMo (api.xiaomimimo.com)
- OpenAI
- vLLM, Ollama, LM Studio
- OpenRouter, Together, Fireworks, etc.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Iterator

import httpx


@dataclass
class Message:
    """A single chat message."""

    role: str  # "system" | "user" | "assistant"
    content: str

    def to_dict(self) -> dict:
        return {"role": self.role, "content": self.content}


@dataclass
class LLMConfig:
    """Configuration for the LLM client.

    Reads sensible defaults from environment variables so users can configure
    once and forget:

        VOICEAGENT_API_KEY    — bearer token for the model provider
        VOICEAGENT_API_BASE   — base URL (default: MiMo)
        VOICEAGENT_MODEL      — model name (default: mimo-v2.5-pro)
    """

    api_key: str
    api_base: str = "https://api.xiaomimimo.com/v1"
    model: str = "mimo-v2.5-pro"
    timeout: float = 60.0

    @classmethod
    def from_env(cls) -> "LLMConfig":
        api_key = os.environ.get("VOICEAGENT_API_KEY", "")
        if not api_key:
            raise RuntimeError(
                "VOICEAGENT_API_KEY is not set. Export your model provider key "
                "before running voiceagent."
            )
        return cls(
            api_key=api_key,
            api_base=os.environ.get("VOICEAGENT_API_BASE", cls.api_base),
            model=os.environ.get("VOICEAGENT_MODEL", cls.model),
        )


class LLMClient:
    """Minimal OpenAI-compatible chat client.

    Uses streaming SSE under the hood so the orchestrator can narrate
    intermediate reasoning to the user via TTS while the model is still
    generating.
    """

    def __init__(self, config: LLMConfig | None = None) -> None:
        self.config = config or LLMConfig.from_env()
        self._client = httpx.Client(timeout=self.config.timeout)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "LLMClient":
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def chat(
        self,
        messages: list[Message],
        *,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> str:
        """Run a non-streaming chat completion. Returns the assistant text."""
        payload: dict = {
            "model": self.config.model,
            "messages": [m.to_dict() for m in messages],
            "temperature": temperature,
            "stream": False,
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens

        resp = self._client.post(
            f"{self.config.api_base.rstrip('/')}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
            },
            json=payload,
        )
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    def stream(
        self,
        messages: list[Message],
        *,
        temperature: float = 0.2,
    ) -> Iterator[str]:
        """Stream a chat completion. Yields content deltas as they arrive."""
        payload = {
            "model": self.config.model,
            "messages": [m.to_dict() for m in messages],
            "temperature": temperature,
            "stream": True,
        }
        with self._client.stream(
            "POST",
            f"{self.config.api_base.rstrip('/')}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
                "Accept": "text/event-stream",
            },
            json=payload,
        ) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line or not line.startswith("data: "):
                    continue
                chunk = line[len("data: ") :]
                if chunk.strip() == "[DONE]":
                    break
                try:
                    import json

                    obj = json.loads(chunk)
                    delta = obj["choices"][0]["delta"].get("content", "")
                    if delta:
                        yield delta
                except Exception:
                    # Tolerate provider-specific keepalive lines
                    continue
