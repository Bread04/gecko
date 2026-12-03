"""A fake AI model for testing the tutor core: it replays scripted replies and records what it was sent."""
from __future__ import annotations

import itertools
import json

from gecko.core.model import ModelReply, ToolCall

_ids = itertools.count(1)


def reply(*calls, text: str = "", cost: float = 0.0) -> ModelReply:
    """reply(("say", {"text": "hi"}), ("hint", '{"rung": 0, ...}')) — args may be a dict or a raw string."""
    return ModelReply(
        text=text,
        tool_calls=[
            ToolCall(id=f"call_{next(_ids)}", name=name, raw_args=args if isinstance(args, str) else json.dumps(args))
            for name, args in calls
        ],
        cost_usd=cost,
    )


class ScriptedModel:
    def __init__(self, replies: list[ModelReply]):
        self.replies = list(replies)
        self.requests: list[dict] = []  # what the tutor sent, for assertions

    def complete(self, system, messages, tools):
        self.requests.append({"system": system, "messages": [dict(m) for m in messages], "tools": tools})
        if not self.replies:
            return ModelReply(text="(script exhausted)")
        return self.replies.pop(0)

    def tool_results(self) -> list[str]:
        """Every tool result the tutor fed back to the model, in order (e.g. guard block reasons)."""
        seen, out = set(), []
        for req in self.requests:
            for m in req["messages"]:
                if m.get("role") == "tool" and m["tool_call_id"] not in seen:
                    seen.add(m["tool_call_id"])
                    out.append(m["content"])
        return out
