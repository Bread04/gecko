"""The subject-pack port (ADR 0001): everything a subject adds to the subject-neutral core."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from gecko.core.tools import Tool

VERIFIED, REFUTED, UNVERIFIABLE = "verified", "refuted", "unverifiable"


@dataclass
class Solution:
    """Gecko's own committed route to the final answer. Never shown to the student."""

    values: list[float] = field(default_factory=list)
    expressions: list[str] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)
    verify: str = ""

    @classmethod
    def from_args(cls, args: dict) -> "Solution":
        fa = args.get("final_answer", {})
        return cls(values=[float(v) for v in fa.get("values", [])], expressions=list(fa.get("expressions", [])),
                   steps=list(args.get("steps", [])), verify=args.get("verify", ""))


@dataclass
class Verification:
    status: str  # verified / refuted / unverifiable
    why: str = ""


class SubjectPack(Protocol):
    name: str
    prompt: str
    tools: list[Tool]

    def verify(self, solution: Solution) -> Verification: ...

    def reveals(self, text: str, solution: Solution, protected: list[str], problem: str) -> list[str]: ...
