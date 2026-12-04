"""The subject-pack port (ADR 0001): everything a subject adds to the subject-neutral core."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Protocol

from gecko.core.tools import Tool
from gecko.evals.leaks import Answer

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

    def judge_error(self, line: str, correction: str, solution: Solution) -> Verification:
        """Does the checker agree the student's line is wrong? VERIFIED = yes, it is wrong;
        REFUTED = no, the line holds; UNVERIFIABLE = the checker cannot tell."""
        ...


QUANTITY = re.compile(r"^\s*(-?\d+(?:\.\d+)?)(?:\s+[A-Za-zΩµ°%][^=]*)?\s*$")  # "7.2 V", "50 %"


CONSTANT = re.compile(r"\s*\+\s*C(?![A-Za-z0-9_])")  # an integral's constant is not part of it


def protected_answer(solution: Solution, protected: list[str]) -> Answer:
    """What the guard must never let out: the final answer and private corrections. A number committed with
    its unit ("7.2 V") is protected as the number too, so "7.2" in any wording is caught."""
    expressions = [CONSTANT.sub("", e) for e in solution.expressions + list(protected)]
    values = list(solution.values)
    for e in expressions:
        m = QUANTITY.match(e)
        if m:
            values.append(float(m.group(1)))
    return Answer(values=values, expressions=expressions + _matrix_entries(expressions))


def _matrix_entries(expressions: list[str]) -> list[str]:
    """Each non-constant entry of a matrix or vector answer, so "x_1 = e^t + e^{-t}" is caught on its own."""
    from gecko.evals.verify import derive  # SymPy work only when an answer is a matrix
    out = []
    for e in expressions:
        if "Matrix" not in e:
            continue
        try:
            entries = list(derive(e))
        except Exception:
            continue
        out += [str(x) for x in entries if getattr(x, "free_symbols", None)]
    return out
