"""Fixed, code-verified teaching models. Never execute model-authored visual code."""
from __future__ import annotations

import sympy


def row_operations(request: dict) -> dict:
    if request != {"kind": "row_operations"}:
        raise ValueError("row_operations takes only kind; its equations and diagram are verified by code")
    original = sympy.Matrix([[1, 1, 3], [1, -1, 1]])
    point = sympy.Matrix([2, 1])
    frames = []
    for half in range(-4, 7):
        t = sympy.Rational(half, 2)
        elementary = sympy.Matrix([[1, 0], [t, 1]])
        changed = elementary * original
        undo = sympy.Matrix([[1, 0], [-t, 1]])
        if undo * changed != original or changed[:, :2] * point != changed[:, 2]:
            raise ValueError("the row operation model failed its mathematical check")
        a, b, c = changed[1, :]
        terms: list[str] = []
        for coefficient, symbol in ((a, "x"), (b, "y")):
            if not coefficient:
                continue
            magnitude = "" if abs(coefficient) == 1 else f"{float(abs(coefficient)):g}"
            sign = (" − " if coefficient < 0 else " + ") if terms else ("−" if coefficient < 0 else "")
            terms.append(f"{sign}{magnitude}{symbol}")
        label = f"{''.join(terms)} = {float(c):g}"
        frames.append({"multiple": float(t), "equation": [float(a), float(b), float(c)], "label": label,
                       "forward": f"New second = old second {'−' if t < 0 else '+'} {float(abs(t)):g} × first. {label}",
                       "undo": f"Undo: {'add' if t < 0 else 'subtract'} {float(abs(t)):g} times the unchanged first equation.",
                       "check": f"At (2, 1), the second equation gives {c} = {c}."})
    return {"kind": "row_operations", "title": "The line changes; the shared solution stays",
            "description": "Keep x + y = 3. Add a multiple of it to x - y = 1. Both equations still meet at (2, 1).",
            "axis_labels": "x and y axis labels: -2, -1, 0, 1, 2, 3, 4, 5.",
            "original": ["x + y = 3", "x - y = 1"], "point": [2, 1], "frames": frames}
