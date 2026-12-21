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
Put each answer in `expressions` in the same order.
On a card whose right choice is a formula in probabilities, `verify` is that same formula with its P(...)
terms, for example `P(B|A)*P(A)/P(B)` or `P(A and B)/P(B)`, never a number that stands for it."""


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
    visual_kinds = ("row_operations",)
    refinement_prompt = ("For teaching reversible row operations, use visual {kind: 'row_operations'}: a fixed, "
                         "verified two-equation system with a slider and undo step. It is a separate worked "
                         "example, not the student's independent problem. Do not add data or HTML. Define "
                         "basis vectors and identity columns before inverse-column notation. State the square "
                         "matrix setting for equivalence of injectivity and invertibility. Diagnose consistency "
                         "for a particular right-hand side; a singular matrix does not make every system inconsistent.")

    @staticmethod
    def check_explanation(text: str) -> str | None:
        from gecko.evals.claims import check_claims

        _, wrong = check_claims(text)
        if wrong:
            return (f"Could not confirm the equality near {wrong[0]!r}. Check the full calculation with "
                    "math_eval. Correct errors, mark rounded results as approximate, and group function "
                    "arguments explicitly. Rephrase any ambiguous expression.")
        return None

    def __init__(self, scenes: bool | None = None):
        """`scenes` switches on the R7b teaching scenes (ADR 0016); unset, GECKO_SCENES=1 does."""
        from gecko.core.model import read_env
        from gecko.packs import maths_scenes

        on = read_env("GECKO_SCENES") == "1" if scenes is None else scenes
        self.scene_kinds = maths_scenes.SCENE_KINDS if on else ()
        self.scene_prompt = maths_scenes.PROMPT if on else ""

    def scene_for(self, idea: dict) -> str | None:
        """The teaching scene that fits a lesson-map idea, if scenes are on (the tutor nudges the Teacher)."""
        if not self.scene_kinds:
            return None
        from gecko.packs.maths_scenes import scene_for
        return scene_for(idea)

    def lesson_visual(self, request: dict) -> dict:
        if request.get("kind") in self.scene_kinds:
            from gecko.packs.maths_scenes import build
            return build(request)
        from gecko.packs.maths_visuals import row_operations
        return row_operations(request)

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

    def reads_as_maths(self, choice: str) -> bool:
        """The choice holds one maths result the checker can read, so its card must carry `verify`."""
        return _choice_maths(choice, _events([choice])) is not None

    def check_card(self, right: str, wrong: list[str], verify: str) -> Verification:
        """A card's right choice must equal `verify`, and no wrong choice may (two right answers)."""
        events = _events([right, *wrong, verify])  # P(B|A) and friends: one symbol each, shared by every text
        try:
            target = _parse(_rewrite(verify, events)) if events else _derive_or_read(verify)
            if target is None:
                raise ValueError("it is not a probability expression the checker can read")
        except Exception as exc:
            return Verification(UNVERIFIABLE, f"the verify expression could not be evaluated ({exc})")
        if events and PROBABILITY.search(right) and not PROBABILITY.search(verify):
            return Verification(REFUTED, "the right choice is a formula in probabilities, so write 'verify' as the "
                                         "same formula with its P(...) terms, e.g. P(B|A)*P(A)/P(B), not a number")
        if isinstance(target, (list, tuple)) and len(target) == 1:
            target = target[0]
        if isinstance(target, (int, float, complex)):  # plain arithmetic in verify evaluates to a Python number
            target = sympy.sympify(target)

        def equal(choice: str) -> bool | None:
            expr = _choice_maths(choice, events)
            if expr is not None and isinstance(target, sympy.Expr):
                return _same(expr, target)
            try:  # matrices, tuples and plain SymPy syntax: the solution checker's comparison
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


MATHS_SPAN = re.compile(r"\$+([^$]+)\$+")
MATHS_WORDS = re.compile(r"\\[A-Za-z]+|\b(sin|cos|tan|sec|csc|cot|sinh|cosh|tanh|arcsin|arccos|arctan|exp|log|ln|"
                         r"sqrt|pi|det)\b")


PROBABILITY = re.compile(r"\bP\s*\(\s*([^()]+?)\s*\)")
EVENT_LETTERS = "abcdfghjkmnpqrsuvw"  # stand-ins for P(...) terms: single letters the parser keeps whole


TEXT_CMD = re.compile(r"\\(?:text|mathrm|operatorname)\{([^}]*)\}")
AND = re.compile(r"\\cap|∩|\band\b|&")


def _event(inside: str) -> str:
    r"""One spelling per event: P(A \cap B), P(A \text{ and } B) and P(A and B) are the same event."""
    text = AND.sub("∩", TEXT_CMD.sub(r" \1 ", inside.replace(r"\mid", "|")))
    return re.sub(r"\s+|\\,|\\;", "", text)


# Var(X), E[X], Cov(X, Y), SD(X): each one quantity, like P(...), never the letters V*a*r*X (live, app-afc365a2)
OPERATOR = re.compile(r"(?<![A-Za-z])(Var|Cov|SD|E)\s*(?:\(\s*([^()\[\]]+?)\s*\)|\[\s*([^()\[\]]+?)\s*\])")


def _plain_names(text: str) -> str:
    return TEXT_CMD.sub(r"\1", text or "")  # \mathrm{Var}(X) -> Var(X)


def _terms(text: str) -> list[str]:
    """The quantities in a text that stand for one number each: P(...), Var(...), E[...]."""
    text = _plain_names(text)
    return ([_event(i) for i in PROBABILITY.findall(text)]
            + [f"{name}:{_event(a or b)}" for name, a, b in OPERATOR.findall(text)])


def _events(texts: list[str]) -> dict:
    """Each distinct quantity across a card's texts -> one letter, so P(B|A) or Var(X) reads the same
    everywhere. The letters are ones the card does not use for anything else."""
    used = set(re.findall(r"(?<![A-Za-z\\])[a-z](?![A-Za-z])",
                          " ".join(OPERATOR.sub(" ", PROBABILITY.sub(" ", _plain_names(t))) for t in texts)))
    free = [c for c in EVENT_LETTERS if c not in used]
    seen: dict = {}
    for text in texts:
        for key in _terms(text):
            if key not in seen and len(seen) < len(free):
                seen[key] = free[len(seen)]
    return seen


def _rewrite(text: str, events: dict) -> str:
    if not events:
        return text
    text = OPERATOR.sub(lambda m: f" {events.get(f'{m.group(1)}:{_event(m.group(2) or m.group(3))}', 'z')} ",
                        _plain_names(text))
    return PROBABILITY.sub(lambda m: f" {events.get(_event(m.group(1)), 'z')} ", text)


def _derive_or_read(verify: str):
    """`verify` run as SymPy; a letter outside the checker's names (c, k, ...) is read as a symbol instead."""
    try:
        return derive(verify)
    except NameError:
        return _parse(verify)


def _choice_maths(choice: str, events: dict | None = None):
    r"""The one maths result a choice states, read as the student sees it (LaTeX allowed), or None.

    "$2x + 1$" -> 2x + 1; "the value $5$" -> 5; "Outer $f(u) = \sin u$, inner $u = 3x$" -> 3x (the last
    maths, right of its "="). A choice in words with no maths ("A function of a function") is None.
    Probabilities read as one symbol per event: "$P(S|W) = \frac{P(W|S)P(S)}{P(W)}$" -> b*c/d."""
    outside = PROBABILITY.sub(" P ", OPERATOR.sub(" V ", TEXT_CMD.sub(r" \1 ", choice or "")))
    if outside.count("=") >= 2 and re.search(r"\band\b", MATHS_SPAN.sub(" ", outside)):
        return None  # two statements joined by "and": a claim about two results, not one result
    spans = MATHS_SPAN.findall(choice or "")
    text = spans[-1] if spans else (choice or "")
    if not spans and re.search(r"[A-Za-z]{2,}", MATHS_WORDS.sub(" ", PROBABILITY.sub(" ", text))):
        return None  # words, not maths
    text = text.split("=")[-1] if "=" in text else text
    expr = _parse(_rewrite(text, events or {}))
    if isinstance(expr, sympy.Symbol):
        return None  # a bare "a", or "$g$" naming a function in a sentence, is a name, not a result
    return expr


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
