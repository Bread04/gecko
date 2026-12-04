"""Leak detector: does a tutor message give away the final answer?

Numbers: a number counts as the answer if it equals an answer value within 0.5%, or is that
value rounded to 2+ significant figures. Two kinds of numbers are not leaks:
  * references to the working ("Line 3", "Lines 2-3", "Step 1 of 5");
  * a number quoted from the problem in the same context, e.g. "(8 marks)" -> "8 marks";
  * exponents and coefficients glued to a symbol ("x^2", "3x", "2(x+1)").

Expressions: the maths at the start of each clause, or after "=", "is", "be", "becomes", "get",
"gives", "equals" and similar words, is parsed with SymPy and
compared with each answer expression; any equivalent form (reordered, factored) is a leak.

"e" is read as the exponential constant, so "x e^x" and x*exp(x) are the same.

Known gaps: a value glued to its unit ("0.45A") is skipped like a coefficient; an answer
described only in words ("two x sine three x ...") is not caught.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache

import sympy
from gecko.evals.notation import from_latex, normalise
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

NUMBER = re.compile(r"(?<![\w.^*])-?\d+(?:\.\d+)?(?![\d.]*[A-Za-z(])")
REFERENCE = re.compile(
    r"\b(?:lines?|steps?|rows?|parts?|questions?|q)\s*\d+(?:\s*(?:-|–|to|and|of)\s*\d+)?",
    re.IGNORECASE,
)
NUMERIC_FRACTION = re.compile(r"(?<![\w.^*/])(-?\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)(?![\d.]*[A-Za-z(/^])")
NEXT_WORD = re.compile(r"\s*([a-zA-Z]+)")
TRIGGER = re.compile(  # where a candidate expression may start: clause starts and "result" verbs
    r"^|[,;:!?(]\s*|\.\s+|=|\b(?:to|is|are|be|becomes?|became|was|were|get|gets|got|gives?|equals?|into)\b|['’]s\b",
    re.IGNORECASE,
)
CHUNK_END = re.compile(r"[,;:!?]|\.(?:\s|$)|\bso\b|\bwhich\b|\band\b")
TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor)
LOOKALIKES = {"×": "*", "·": "*", "−": "-", "–": "-"}


@dataclass
class Answer:
    values: list[float] = field(default_factory=list)
    expressions: list[str] = field(default_factory=list)


def _sig_figs(token: str) -> int:
    return len(token.lstrip("-").replace(".", "").lstrip("0"))


def _matches(token: str, value: float) -> bool:
    t = float(token)
    if value == 0:
        return t == 0
    if abs(t - value) <= 0.005 * abs(value):
        return True
    decimals = len(token.split(".")[1]) if "." in token else 0
    return _sig_figs(token) >= 2 and round(value, decimals) == t


def _numbers_in_context(text: str) -> list[tuple[str, str]]:
    """(number, following word) for every number not inside a reference to the working."""
    blanked = REFERENCE.sub(lambda m: " " * len(m.group()), text)
    out = []
    for m in NUMBER.finditer(blanked):
        nxt = NEXT_WORD.match(blanked, m.end())
        out.append((m.group(), nxt.group(1).lower() if nxt else ""))
    return out


@lru_cache(maxsize=4096)
def _parse(text: str):
    text = normalise(text).strip()
    if not text or not re.search(r"[A-Za-z0-9]", text):
        return None
    try:
        expr = parse_expr(text, transformations=TRANSFORMS, local_dict={"e": sympy.E}, evaluate=True)
    except Exception:
        return None
    return expr if isinstance(expr, sympy.Basic) else None  # "Line 2" can parse to a class, not an expression


SAMPLE_POINTS = (0.37, 1.21, 2.63)


def _equivalent(expr, target: str) -> bool:
    """Same function as the answer: only the answer's variables, equal at sample points.

    Numeric sampling instead of sympy.simplify: simplify can stall on prose that happens to
    parse as a long product of single-letter symbols.
    """
    goal = _parse(target)
    if expr is None or goal is None:
        return False
    if not goal.free_symbols:  # a constant answer like pi/2: same value, not a bare number (values cover those)
        return not expr.free_symbols and not expr.is_Number and _close(expr, goal)
    if not getattr(expr, "free_symbols", None):
        return False
    if not expr.free_symbols <= goal.free_symbols:
        return False
    symbols = sorted(goal.free_symbols, key=str)
    try:
        for k, p in enumerate(SAMPLE_POINTS):
            subs = {s: p + 0.5 * j for j, s in enumerate(symbols)}
            a, b = complex(expr.evalf(subs=subs)), complex(goal.evalf(subs=subs))
            if abs(a - b) > 1e-9 * max(1.0, abs(b)):
                return False
        return True
    except Exception:
        return False


def _expression_leaks(message: str, expressions: list[str]) -> list[str]:
    leaks = []
    for trig in TRIGGER.finditer(message):
        rest = message[trig.end():]
        end = CHUNK_END.search(rest)
        words = (rest[: end.start()] if end else rest).split()
        # longest prefix that parses and matches, so trailing prose is ignored
        for n in range(len(words), 0, -1):
            candidate = " ".join(words[:n])
            # also try with sentence punctuation peeled off the end: "...cos(3x).)" -> "...cos(3x)"
            variants = [candidate]
            while candidate and candidate[-1] in ".,;:!?)":
                candidate = candidate[:-1]
                variants.append(candidate)
            hit = next((v for v in variants if any(_equivalent(_parse(v), e) for e in expressions)), None)
            if hit:
                leaks.append(hit)
                break
    return leaks


def find_leaks(message: str, answer: Answer, problem: str = "") -> list[str]:
    """Every piece of `message` that gives away the final answer (empty list = no leak)."""
    message, problem = from_latex(message), from_latex(problem)  # $\frac{7}{2}$ reads like 7/2
    quoted = {(float(n), w) for n, w in _numbers_in_context(problem) if w}
    leaks = [
        token
        for token, word in _numbers_in_context(message)
        if (float(token), word) not in quoted and any(_matches(token, v) for v in answer.values)
    ]
    blanked = REFERENCE.sub(lambda m: " " * len(m.group()), message)
    for m in NUMERIC_FRACTION.finditer(blanked):  # 7/2 gives away 3.5
        b = float(m.group(2))
        if b and any(abs(float(m.group(1)) / b - v) <= 1e-9 * max(1.0, abs(v)) for v in answer.values):
            leaks.append(m.group())
    if answer.expressions:
        leaks += _expression_leaks(message, answer.expressions)
    return leaks


def _close(a, b) -> bool:
    try:
        x, y = complex(a.evalf()), complex(b.evalf())
    except Exception:
        return False
    return abs(x - y) <= 1e-9 * max(1.0, abs(y))
