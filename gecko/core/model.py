"""The model port: any AI model the tutor core can think with (ADR 0001 keeps the core model-agnostic).

    model.complete(system, messages, tools) -> ModelReply

`messages` and `tools` use the OpenAI chat format, which DeepSeek and most providers accept.
Adapters: DeepSeekModel (here) and ScriptedModel (tests).
"""
from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

ROOT = Path(__file__).resolve().parents[2]


@dataclass
class ToolCall:
    id: str
    name: str
    raw_args: str  # exactly what the model sent; repaired and validated by the toolbox


@dataclass
class ModelReply:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0


class Model(Protocol):
    def complete(self, system: str, messages: list[dict], tools: list[dict]) -> ModelReply: ...


def read_env(name: str) -> str | None:
    """Environment first, then the git-ignored .env at the repo root."""
    if os.environ.get(name):
        return os.environ[name]
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition("=")
            if key.strip() == name and value.strip():
                return value.strip().strip('"').strip("'")
    return None


class DeepSeekModel:
    """DeepSeek's OpenAI-compatible chat API over plain HTTP (no SDK dependency).

    Prices are USD per million tokens; check https://api-docs.deepseek.com/quick_start/pricing and
    override with GECKO_PRICE_IN / GECKO_PRICE_OUT if they change.
    """

    URL = "https://api.deepseek.com/chat/completions"

    def __init__(self, model: str = "deepseek-chat", api_key: str | None = None, timeout: float = 120.0):
        self.model = model
        self.api_key = api_key or read_env("DEEPSEEK_API_KEY")
        if not self.api_key:
            raise RuntimeError("DEEPSEEK_API_KEY is not set (environment or .env)")
        self.timeout = timeout
        self.price_in = float(read_env("GECKO_PRICE_IN") or 0.27)
        self.price_out = float(read_env("GECKO_PRICE_OUT") or 1.10)

    def complete(self, system: str, messages: list[dict], tools: list[dict]) -> ModelReply:
        body = {"model": self.model, "messages": [{"role": "system", "content": system}, *messages]}
        if tools:
            body["tools"] = tools
        req = urllib.request.Request(
            self.URL,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"},
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        msg = data["choices"][0]["message"]
        usage = data.get("usage", {})
        tin, tout = usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)
        return ModelReply(
            text=msg.get("content") or "",
            tool_calls=[
                ToolCall(id=c["id"], name=c["function"]["name"], raw_args=c["function"].get("arguments") or "{}")
                for c in msg.get("tool_calls") or []
            ],
            input_tokens=tin,
            output_tokens=tout,
            cost_usd=(tin * self.price_in + tout * self.price_out) / 1_000_000,
        )
