"""The maths pack: SymPy checks the model's solution and detects leaks in any equivalent form."""
from __future__ import annotations

import json
import re

import sympy

from gecko.core.tools import Tool, obj
from gecko.evals.leaks import SAMPLE_POINTS, Answer, _parse, find_leaks
from gecko.evals.verify import derive, matches_answer
from gecko.packs.base import protected_answer, REFUTED, UNVERIFIABLE, VERIFIED, Solution, Verification

PROMPT = """## Maths pack

Write maths for the checker in SymPy syntax: `x**2*sin(3*x)`, `exp(x)`, `log(x)`, `sqrt(2)`, `pi`.
Every claim you make about maths must be settled by a checker call first:
- `math_eval(expr)` evaluates or simplifies, e.g. `diff(sin(3*x), x)`, `integrate(3*x**2, (x, 0, 2))`,
  `solve(x**2 - 5*x + 6, x)`, `simplify(...)`.
- `math_equal(a, b)` says whether two expressions are equal.
When you mark a line as an error, put the correct form of that line in `correction`, written as maths
(e.g. `v' = 3*cos(3*x)`). The checker compares it with the student's line and refuses the mark if the
line actually holds.
When committing a solution, `verify` is one SymPy expression that evaluates to the final answer, e.g.
`diff(x**2*sin(3*x), x)`. The checker re-derives it independently and refuses a wrong final answer.
Write a matrix or a vector as `Matrix([[0, 1], [1, 0]])` or `Matrix([2, 0])`.
If the problem asks for more than one answer, make `verify` a tuple with one item for each answer,
for example `(exp(Matrix([[0, 1], [1, 0]])*t), exp(Matrix([[0, 1], [1, 0]])*t)*Matrix([2, 0]))`.
Put each answer in `expressions` in the same order."""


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
        expressions = [CONSTANT.sub("", e) for e in solution.expressions]  # "+ C" is not part of the check
        answer = Answer(values=solution.values, expressions=expressions)
        if not answer.values and not answer.expressions:
            return Verification(REFUTED, "the final answer is empty")
        try:
            matched = matches_answer(derived, answer)
        except Exception:
            return Verification(REFUTED, "the final answer must be numbers in 'values' or SymPy expressions in "
                                         "'expressions' (not equations like 'x=3')")
        if matched:
            return Verification(VERIFIED)
        return Verification(REFUTED, f"the final answer does not match the checker's result: {derived}")

    def reveals(self, text: str, solution: Solution, protected: list[str], problem: str) -> list[str]:
        answer = protected_answer(solution, protected)
        return find_leaks(text, answer, problem)

    def check_card(self, right: str, wrong: list[str], verify: str) -> Verification:
        """A card's right choice must equal `verify`, and no wrong choice may (two right answers)."""
        try:
            target = derive(verify)
        except Exception as exc:
            return Verification(UNVERIFIABLE, f"the verify expression could not be evaluated ({exc})")

        def equal(choice: str) -> bool | None:
            try:
                return bool(matches_answer(target, Answer(expressions=[_choice_expr(choice)])))
            except Exception:
                return None

        if equal(right) is False:
            return Verification(REFUTED, f"the right choice is not equal to {target}")
        if any(equal(w) for w in wrong):
            return Verification(REFUTED, f"a wrong choice is also equal to {target}, so two choices are right")
        return Verification(VERIFIED) if equal(right) else Verification(UNVERIFIABLE, "the choice is not maths")

    def judge_error(self, line: str, correction: str, solution: Solution) -> Verification:
        student, fixed = _clauses(line), _clauses(correction)
        for segments in student:  # the line contradicts itself: "3 - 2 = 5"
            consts = [e for e in segments if e is not None and not e.free_symbols]
            if any(not _same(a, b) for a, b in zip(consts, consts[1:])):
                return Verification(VERIFIED)
        known = _known_values(solution)
        for segments in student:  # "y = 3 - 2 = 1" when the verified solution has y = 1
            held = _against(segments, known)
            if held is not None:
                return Verification(REFUTED, "the line agrees with your verified solution") if held                     else Verification(VERIFIED)
        if any(_against(segments, known) is False for segments in fixed):
            return Verification(REFUTED, "your correction contradicts your own verified solution")
        finals = [c[-1] for c in student if c and c[-1] is not None]
        wanted = [c[-1] for c in fixed if c and c[-1] is not None]
        if not finals or not wanted:
            return Verification(UNVERIFIABLE, "the checker could not read the line or the correction as maths")
        pairs = list(zip(finals, wanted)) if len(finals) == len(wanted) else [(finals[-1], wanted[-1])]
        if any(not _same(a, b) for a, b in pairs):
            return Verification(VERIFIED)
        return Verification(REFUTED, "the student's line is equal to your correction, so the line holds")


CONSTANT = re.compile(r"\s*\+\s*C(?![A-Za-z0-9_])")


def _choice_expr(choice: str) -> str:
    """A choice as the checker reads it: no $ signs, and only the right side of "y' = ..."."""
    text = choice.replace("$", "").strip()
    return text.split("=")[-1].strip() if "=" in text else text


def _known_values(solution: Solution) -> dict:
    """Variable values the checker derived, e.g. {x: 3, y: 1} from solve([...], [x, y])."""
    try:
        result = derive(solution.verify) if solution.verify else None
    except Exception:
        return {}
    if isinstance(result, list) and len(result) == 1 and isinstance(result[0], dict):
        result = result[0]
    if not isinstance(result, dict):
        return {}
    return {str(k): v for k, v in result.items() if not getattr(v, "free_symbols", True)}


def _against(segments: list, known: dict) -> bool | None:
    """Does "y = ... = 1" agree with the known value of y? None when the clause is not of that form."""
    if len(segments) < 2 or segments[0] is None or segments[-1] is None:
        return None
    name, value = segments[0], segments[-1]
    if not isinstance(name, sympy.Symbol) or str(name) not in known or value.free_symbols:
        return None
    return _same(value, sympy.sympify(known[str(name)]))


LABEL = re.compile(r"^[^=]*?:\s*")  # "adding: 3x = 9" -> "3x = 9"


def _clauses(text: str) -> list[list]:
    """Each clause of a line as its '='-separated parts, parsed (None where a part is not maths)."""
    out = []
    for clause in re.split(r"[,;]|\band\b", text or ""):
        clause = LABEL.sub("", clause.strip())
        if clause:
            out.append([_parse(part) for part in clause.split("=")])
    return out


def _same(a, b) -> bool:
    """Equal everywhere: compared at sample points over every symbol either side uses."""
    symbols = sorted(a.free_symbols | b.free_symbols, key=str)
    try:
        for p in SAMPLE_POINTS:
            subs = {s: p + 0.5 * j for j, s in enumerate(symbols)}
            x, y = complex(a.evalf(subs=subs)), complex(b.evalf(subs=subs))
            if abs(x - y) > 1e-9 * max(1.0, abs(y)):
                return False
        return True
    except Exception:
        return False
