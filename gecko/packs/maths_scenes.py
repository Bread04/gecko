"""R7b teaching scenes for the maths pack (ADR 0016, docs/design/r7b-visuals.md).

The Teacher fills a template spec; this module computes every value the scene shows (positions, slopes, the
prediction's answer) with SymPy, or refuses with a reason the Teacher can act on. The browser only draws the
result. Model-written text is never evaluated: an expression passes a whitelist before SymPy reads it.
"""
from __future__ import annotations

import math
import re

import sympy
from sympy.parsing.sympy_parser import parse_expr, standard_transformations

SCENE_KINDS = ("vector_sum", "surface_slice")
BEATS = 4
MAX_BEAT, MAX_TITLE = 220, 60
SLIDER = {"min": -1.0, "max": 2.5, "step": 0.05}  # the a and b sliders of vector_sum
SPAN = 2  # surface_slice draws x and y from −2 to 2

# Which scene fits an idea, read from the idea's own words on the lesson map. Code decides when a scene is
# offered; the Teacher still writes the spec, and build() still checks it. First match wins.
FITS = (
    ("surface_slice", re.compile(r"partial derivative|\\partial|∂|slic(e|es|ed|ing)\b.*surface|surface.*slic"
                                 r"|(hold|holding|held|fix|fixing|fixed|freez\w*)\b.{0,40}\b(fixed|constant|one variable)",
                                 re.I)),
    ("vector_sum", re.compile(r"linear combination|vector (sum|addition)|add(ing)? (two )?vectors"
                              r"|scal\w+ (two |the )?vectors|resultant|parallelogram rule|\bspan\b", re.I)),
)


def scene_for(idea: dict) -> str | None:
    """The scene kind that fits a lesson-map idea, or None when words teach it as well."""
    text = " ".join(str(idea.get(k) or "") for k in ("idea", "says"))
    return next((kind for kind, words in FITS if words.search(text)), None)

PROMPT = (
    "Teaching scenes (R7b). A scene is a short interactive picture in four beats: show the object, add the mark "
    "that carries the idea, let the student move something, then ask them to predict in the scene before the "
    "formula appears. Use one when seeing the idea move teaches it better than words. Set 'visual' to a scene "
    "spec; code computes every value, so give only these fields. 'beats' is exactly four short lines of "
    "narration, the last one the prediction, and none of them states the prediction's answer.\n"
    "- {kind: 'vector_sum', title, u: [x, y], v: [x, y], target: [x, y], beats}: scale u by a and v by b and add "
    "them; the student moves a and b to land a·u + b·v on target. u and v must not be parallel, and target must "
    "be reachable with a and b between -1 and 2.5.\n"
    "- {kind: 'surface_slice', title, z: an expression in x and y such as '(x**2 - y**2)/2', hold: 'y', at: a "
    "number between -1.5 and 1.5, beats}: a surface the student turns, sliced at y = at; the student moves a "
    "point along the cut and reads its slope, the partial derivative ∂z/∂x. The prediction asks where the "
    "slope is zero, so the cut must be flat at exactly one x between -2 and 2."
)

_COMMON = {"kind", "title", "beats"}
_FIELDS = {"vector_sum": _COMMON | {"u", "v", "target"},
           "surface_slice": _COMMON | {"z", "hold", "at"}}


def build(spec: dict) -> dict:
    kind = spec.get("kind") if isinstance(spec, dict) else None
    if kind not in _FIELDS:
        raise ValueError(f"the scene kinds are {', '.join(SCENE_KINDS)}")
    extra = set(spec) - _FIELDS[kind]
    if extra:
        raise ValueError(f"{kind} takes only {', '.join(sorted(_FIELDS[kind]))}; remove {', '.join(sorted(extra))}: "
                         "its values are computed by code")
    title, beats = _title(spec), _beats(spec)
    body = _vector_sum(spec) if kind == "vector_sum" else _surface_slice(spec)
    return {"kind": kind, "title": title, "beats": beats, **body}


# ---------------------------------------------------------------- shared checks

def _title(spec: dict) -> str:
    title = str(spec.get("title") or "").strip()
    if not title or len(title) > MAX_TITLE:
        raise ValueError(f"the title is one short line, at most {MAX_TITLE} characters")
    return title


def _beats(spec: dict) -> list[str]:
    beats = spec.get("beats")
    if (not isinstance(beats, list) or len(beats) != BEATS
            or not all(isinstance(b, str) and b.strip() and len(b) <= MAX_BEAT for b in beats)):
        raise ValueError(f"'beats' is exactly {BEATS} lines of narration (show, connect, play, predict), each at "
                         f"most {MAX_BEAT} characters")
    return [b.strip() for b in beats]


def _number(value, name: str) -> sympy.Rational:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a number")
    return sympy.Rational(str(value))


def _pair(value, name: str) -> list[sympy.Rational]:
    if not isinstance(value, list) or len(value) != 2:
        raise ValueError(f"{name} is a pair of numbers [x, y]")
    return [_number(v, f"each part of {name}") for v in value]


def _show(value) -> str:
    return f"{float(value):g}"


# ---------------------------------------------------------------- vector_sum

def _vector_sum(spec: dict) -> dict:
    u, v, target = (_pair(spec.get(k), k) for k in ("u", "v", "target"))
    for name, vec in (("u", u), ("v", v)):
        if vec == [0, 0]:
            raise ValueError(f"{name} is the zero vector: give it a direction")
        if any(abs(c) > 3 for c in vec):
            raise ValueError(f"keep each part of {name} between -3 and 3 so the picture fits")
    a, b = sympy.symbols("a b")
    det = u[0] * v[1] - u[1] * v[0]
    if det == 0:
        raise ValueError("u and v are parallel, so a·u + b·v only reaches one line: choose v in another direction")
    solved = sympy.solve([a * u[0] + b * v[0] - target[0], a * u[1] + b * v[1] - target[1]], [a, b], dict=True)[0]
    sa, sb = solved[a], solved[b]
    if not all(SLIDER["min"] <= s <= SLIDER["max"] for s in (sa, sb)):
        raise ValueError(f"the target needs a = {_show(sa)} and b = {_show(sb)}, which the sliders cannot reach: "
                         f"choose a target that a and b between {_show(SLIDER['min'])} and {_show(SLIDER['max'])} reach")
    return {"u": [float(c) for c in u], "v": [float(c) for c in v], "target": [float(c) for c in target],
            "answer": {"a": float(sa), "b": float(sb)}, "slider": dict(SLIDER),
            "formula": {"sum": r"\mathbf{w} = a\,\mathbf{u} + b\,\mathbf{v}"},
            "answer_text": f"a = {_show(sa)} and b = {_show(sb)} land w on the target."}


# ---------------------------------------------------------------- surface_slice

_X, _Y = sympy.symbols("x y", real=True)
_NAMES = {"x": _X, "y": _Y, "sin": sympy.sin, "cos": sympy.cos, "exp": sympy.exp, "sqrt": sympy.sqrt,
          "pi": sympy.pi}
_SAFE = re.compile(r"[0-9xy+\-*/(). ^a-z]{1,60}")


def _expression(text) -> sympy.Expr:
    text = str(text or "")
    names = set(re.findall(r"[A-Za-z_]\w*", text))
    if not _SAFE.fullmatch(text) or "__" in text or not names <= set(_NAMES):
        raise ValueError("z uses only x, y, numbers, + - * / ** ( ) and sin, cos, exp, sqrt, pi, in at most 60 "
                         "characters")
    try:
        globals_ = {"Integer": sympy.Integer, "Float": sympy.Float, "Rational": sympy.Rational,
                    "Symbol": sympy.Symbol, "__builtins__": {}}
        expr = parse_expr(text.replace("^", "**"), local_dict=dict(_NAMES), global_dict=globals_,
                          transformations=standard_transformations, evaluate=True)
    except Exception as exc:  # a malformed expression, not code: report it to the Teacher
        raise ValueError(f"z could not be read as an expression: {type(exc).__name__}") from exc
    if not isinstance(expr, sympy.Expr) or not expr.free_symbols <= {_X, _Y} or _X not in expr.free_symbols:
        raise ValueError("z is an expression in x and y that changes with x")
    return expr


def _finite(values, what: str) -> list[float]:
    out = []
    for value in values:
        f = complex(value)
        if f.imag or not math.isfinite(f.real):
            raise ValueError(f"z is not finite and real everywhere on {what}, from -{SPAN} to {SPAN}: choose "
                             "an expression defined on the whole square")
        out.append(round(f.real, 12))
    return out


def _surface_slice(spec: dict) -> dict:
    z = _expression(spec.get("z"))
    if spec.get("hold") != "y":
        raise ValueError("hold is 'y': the slice keeps y fixed and the student moves along x")
    at = _number(spec.get("at"), "at")
    if abs(at) > sympy.Rational(3, 2):
        raise ValueError("at is the fixed y of the slice, between -1.5 and 1.5")
    steps = [sympy.Rational(i, 4) for i in range(-4 * SPAN, 4 * SPAN + 1)]  # 17 points, step 0.25
    f = sympy.lambdify((_X, _Y), z, "math")
    try:
        grid = [_finite((f(float(x), float(y)) for x in steps), "the square") for y in steps]
    except (ZeroDivisionError, ValueError, OverflowError) as exc:
        raise ValueError(f"z is not finite on the square from -{SPAN} to {SPAN}") from exc
    cut, slope_expr = z.subs(_Y, at), sympy.diff(z, _X)
    slope = slope_expr.subs(_Y, at)
    xs = [sympy.Rational(i, 20) for i in range(-20 * SPAN, 20 * SPAN + 1)]  # 81 points, step 0.05
    zc, sc = sympy.lambdify(_X, cut, "math"), sympy.lambdify(_X, slope, "math")
    try:
        slice_z = _finite((zc(float(x)) for x in xs), "the slice")
        slice_s = _finite((sc(float(x)) for x in xs), "the slice")
    except (ZeroDivisionError, ValueError, OverflowError) as exc:
        raise ValueError(f"z is not finite on the slice from -{SPAN} to {SPAN}") from exc
    zeros = sympy.solveset(slope, _X, domain=sympy.Interval(-SPAN, SPAN))
    flat = list(zeros) if isinstance(zeros, sympy.FiniteSet) else [] if zeros is sympy.S.EmptySet else None
    if flat is None or len(flat) != 1:
        found = "nowhere" if flat == [] else "at more than one x" if flat else "on a whole interval or cannot be found"
        raise ValueError(f"the slice must be flat at exactly one x between -{SPAN} and {SPAN} for the prediction, "
                         f"but its slope is zero {found}: choose another z or at")
    x0 = flat[0]
    held = _show(at)
    return {"z": str(spec["z"]), "hold": "y", "at": float(at),
            "grid": {"from": -SPAN, "step": 0.25, "z": grid},
            "slice": {"x": [float(x) for x in xs], "z": slice_z, "slope": slice_s},
            "zrange": [min(min(r) for r in grid), max(max(r) for r in grid)],
            "answer": {"x": float(x0)},
            "formula": {"surface": "z = " + sympy.latex(z),
                        "derivative": r"\frac{\partial z}{\partial x} = " + sympy.latex(slope_expr)},
            "answer_text": f"With y held at {held}, the slope of the slice is zero at x = {_show(x0)}."}
