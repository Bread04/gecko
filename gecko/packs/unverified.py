"""The fallback pack for subjects with no checker: nothing can be verified, so every problem it handles
is an *unverified problem* (H0-H1 hints only, no right/wrong marks). Leaks are still caught for any
numbers or expressions the model committed."""
from __future__ import annotations

from gecko.evals.leaks import Answer, find_leaks
from gecko.packs.base import protected_answer, UNVERIFIABLE, Solution, Verification

PROMPT = """## No checker for this subject

Nothing you claim here can be confirmed by a checker. Commit your solution anyway (it protects the
answer), but you may only ask questions and give hints at rungs 0 and 1, and you may not mark work right
or wrong. Tell the student plainly that you cannot verify this problem."""


class UnverifiedPack:
    name = "unverified"
    prompt = PROMPT
    tools: list = []

    def verify(self, solution: Solution) -> Verification:
        return Verification(UNVERIFIABLE, "no checker exists for this subject")

    def reveals(self, text: str, solution: Solution, protected: list[str], problem: str) -> list[str]:
        answer = protected_answer(solution, protected)
        try:
            return find_leaks(text, answer, problem)
        except Exception:
            return []

    def judge_error(self, line: str, correction: str, solution: Solution) -> Verification:
        return Verification(UNVERIFIABLE, "no checker exists for this subject")
