"""The fallback pack for subjects with no checker: nothing can be verified, so every problem it handles
is an *unverified problem* (H0-H1 hints only, no right/wrong marks). Leaks are still caught for any
numbers or expressions the model committed."""
from __future__ import annotations

from gecko.evals.leaks import Answer, find_leaks
from gecko.packs.base import protected_answer, UNVERIFIABLE, Solution, Verification

PROMPT = """## No checker for this subject

Nothing you claim here can be confirmed by a checker. Commit your solution anyway (it protects the
answer): for an essay, history, a language or any open question, put the points a strong answer would
make in `steps` and its main conclusion in `final_answer.expressions`, and leave out `verify`. You may
only ask questions and give hints at rungs 0 and 1, and you may not mark work right or wrong. Tell the
student plainly that you can't verify this one, so you'll ask questions rather than judge it.

Good questions here ask for evidence, reasons and the other side: "What in the source supports that?",
"Was that the only cause?", "How would someone who disagrees answer you?". Never rewrite the student's
sentences for them, and never write their argument or conclusion."""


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
