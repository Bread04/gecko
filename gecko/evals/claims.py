"""Subject errors: arithmetic Gecko states in its own messages that is false (SPEC section 6).

Only claims a checker can settle without context are counted: an equality between plain numbers,
such as "7 x 8 = 56" or "1/2 + 1/4 = 0.75". Equations with letters ("2x + y = 7") are statements
about the problem, not claims, and are skipped, as is anything glued to a letter ("x^2 = 4") or the
numeric tail of a longer expression ("3x^2 - 3 = 0").

Known gap: claims made in words ("seven eights are fifty-four") or about symbols are not checked.
"""
from __future__ import annotations

import re

from sympy import nsimplify

from gecko.evals.notation import from_latex

NUM = r"\d+(?:\.\d+)?"
SIDE = rf"\(?-?{NUM}\)?(?:\s*[-+*/x×÷·^]\s*\(?-?{NUM}\)?)*"
CLAIM = re.compile(rf"(?<![\w^*/.)]){SIDE}\s*=\s*{SIDE}(?![\w(^]|\.\d)")
GLUE = set("+-*/^=×÷·(")  # a claim right after one of these is the tail of a longer expression


def _part_of_longer(text: str, start: int, end: int) -> bool:
    before, after = text[:start].rstrip(), text[end:].lstrip()
    times_x = re.match(r"[xX]\s", after)  # "2 x 10 x h": the sum carries on, multiplied
    return bool(before and before[-1] in GLUE) or bool(after and after[0] in GLUE - {"("}) or bool(times_x)


OPS = {"×": "*", "·": "*", "x": "*", "÷": "/", "^": "**"}


def _value(side: str):
    for k, v in OPS.items():
        side = side.replace(k, v)
    return nsimplify(side.strip(), rational=True)


def check_claims(text: str) -> tuple[int, list[str]]:
    """(number of checkable claims, the ones that are false)."""
    checked, wrong = 0, []
    text = from_latex(text).replace("−", "-").replace("–", "-")  # "$7 \times 8 = 56$" is a claim too
    for m in CLAIM.finditer(text):
        if _part_of_longer(text, m.start(), m.end()):
            continue
        parts = m.group().split("=")
        try:
            values = [_value(p) for p in parts]
        except Exception:
            continue
        checked += 1
        if any(abs(float(a - b)) > 1e-9 * max(1.0, abs(float(b))) for a, b in zip(values, values[1:])):
            wrong.append(m.group().strip())
    return checked, wrong
