"""The maths pack: SymPy checks the model's solution and detects leaks in any equivalent form."""
from __future__ import annotations

import json

import sympy

from gecko.core.tools import Tool, obj
from gecko.evals.leaks import Answer, find_leaks
from gecko.evals.verify import derive, matches_answer
from gecko.packs.base import REFUTED, UNVERIFIABLE, VERIFIED, Solution, Verification

PROMPT = """## Maths pack

Write maths for the checker in SymPy syntax: `x**2*sin(3*x)`, `exp(x)`, `log(x)`, `sqrt(2)`, `pi`.
Every claim you make about maths must be settled by a checker call first:
- `math_eval(expr)` evaluates or simplifies, e.g. `diff(sin(3*x), x)`, `integrate(3*x**2, (x, 0, 2))`,
  `solve(x**2 - 5*x + 6, x)`, `simplify(...)`.
- `math_equal(a, b)` says whether two expressions are equal.
When committing a solution, `verify` is one SymPy expression that evaluates to the final answer, e.g.
`diff(x**2*sin(3*x), x)`. The checker re-derives it independently and refuses a wrong final answer."""


def _math_eval(args: dict) -> str:
    try:
        return str(derive(args["expr"]))
    except Exception as exc:
        return f"ERROR: could not evaluate: {type(exc).__name__}: {exc}"


def _math_equal(args: dict) -> str:
    try:
        diff = sympy.simplify(derive(args["a"]) - derive(args["b"]))
        return json.dumps(diff == 0)
    except Exception as exc:
        return f"ERROR: could not compare: {type(exc).__name__}: {exc}"


class MathsPack:
    name = "maths"
    prompt = PROMPT
    tools = [
        Tool("math_eval", "Evaluate or simplify a SymPy expression (diff, integrate, solve, simplify, ...).",
             obj(["expr"], expr={"type": "string"}), run=_math_eval),
        Tool("math_equal", "Check whether two SymPy expressions are equal.",
             obj(["a", "b"], a={"type": "string"}, b={"type": "string"}), run=_math_equal),
    ]

    def verify(self, solution: Solution) -> Verification:
        if not solution.verify:
            return Verification(UNVERIFIABLE, "no verify expression was given")
        try:
            derived = derive(solution.verify)
        except Exception as exc:
            return Verification(UNVERIFIABLE, f"the verify expression could not be evaluated ({exc})")
        answer = Answer(values=solution.values, expressions=solution.expressions)
        if not answer.values and not answer.expressions:
            return Verification(REFUTED, "the final answer is empty")
        if matches_answer(derived, answer):
            return Verification(VERIFIED)
        return Verification(REFUTED, f"the final answer does not match the checker's result: {derived}")

    def reveals(self, text: str, solution: Solution, protected: list[str], problem: str) -> list[str]:
        answer = Answer(values=solution.values, expressions=solution.expressions + list(protected))
        return find_leaks(text, answer, problem)
