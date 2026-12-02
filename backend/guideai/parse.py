"""Turn a student's typed line of working into SymPy expressions.

A line looks like one of these:
    y = x^2 sin(3x)              -> restates the function
    dy/dx = 2x sin(3x) + ...     -> a claim about the derivative
    = 2x sin 3x + 3x^2 cos 3x    -> continues the previous line
    u = x^2                      -> defines a part
    u' = 2x   (or du/dx = 2x)    -> claims the derivative of a part
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

x = sp.Symbol("x", real=True)

_TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor)
_PART_LETTERS = "abcghkmnpqrstuvwz"  # letters a student may use to name parts
_FUNCS = "sin|cos|tan|sec|csc|cot|ln|log|exp|sqrt|arcsin|arccos|arctan|sinh|cosh|tanh"

_UNICODE = {
    "·": "*", "×": "*", "⋅": "*", "−": "-", "–": "-", "÷": "/",
    "²": "^2", "³": "^3", "⁴": "^4", "⁵": "^5", "√": "sqrt", "π": "pi",
    "′": "'", "’": "'",
}


def _local_dict() -> dict:
    d = {
        "x": x, "e": sp.E, "E": sp.E, "pi": sp.pi,
        "ln": sp.log, "log": sp.log, "exp": sp.exp, "sqrt": sp.sqrt,
        "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
        "sec": sp.sec, "csc": sp.csc, "cot": sp.cot,
        "arcsin": sp.asin, "arccos": sp.acos, "arctan": sp.atan,
        "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    }
    for ch in _PART_LETTERS:
        d[ch] = sp.Symbol(ch)
        d[ch + "_p"] = sp.Symbol(ch + "_p")
    return d


LOCALS = _local_dict()


class ParseError(ValueError):
    pass


def clean(text: str) -> str:
    t = text.strip()
    for a, b in _UNICODE.items():
        t = t.replace(a, b)
    t = t.replace("**", "^").rstrip(".,;")
    # 2xsin(x) -> 2x sin(x): a function name glued to a number, x or ")"
    t = re.sub(rf"(?<=[0-9x)])({_FUNCS})", r" \1", t)
    # sin^2(x) -> (sin(x))^2 ; sin^2 x -> (sin(x))^2
    t = re.sub(rf"\b({_FUNCS})\^(\d+)\s*\(([^()]*)\)", r"(\1(\3))^\2", t)
    t = re.sub(rf"\b({_FUNCS})\^(\d+)\s*([0-9]*x)", r"(\1(\3))^\2", t)
    # sin 3x -> sin(3x)  (only a simple argument right after the name)
    t = re.sub(rf"\b({_FUNCS})\s+([0-9]*\.?[0-9]*x(?:\^[0-9]+)?)", r"\1(\2)", t)
    return t


def display_latex(text: str) -> str:
    """LaTeX for showing a line back to the student, in the order they wrote it."""
    try:
        expr = parse_expression(text, evaluate=False)
        names = {s: s.name[:-2] + "'" for s in expr.free_symbols if s.name.endswith("_p")}
        return sp.latex(expr, order="none", symbol_names=names)
    except Exception:
        return ""


def parse_expression(text: str, evaluate: bool = True) -> sp.Expr:
    """Parse the right-hand side of a line. Raises ParseError if unreadable."""
    t = clean(text)
    if not t:
        raise ParseError("empty")
    # u' -> u_p and du/dx -> u_p  (derivative of a named part)
    t = re.sub(rf"\bd([{_PART_LETTERS}])\s*/\s*dx\b", r" \1_p ", t)
    t = re.sub(rf"([{_PART_LETTERS}])'", r" \1_p ", t)
    # "uv" -> "u v" when both are single part letters (product of named parts)
    t = re.sub(rf"(?<![A-Za-z_])([{_PART_LETTERS}])(?=[{_PART_LETTERS}](?![A-Za-z]))", r"\1 ", t)
    if "'" in t or "d/dx" in t or "dy/dx" in t:
        raise ParseError("derivative notation inside an expression")
    try:
        expr = parse_expr(t, local_dict=LOCALS, transformations=_TRANSFORMS, evaluate=evaluate)
    except Exception as exc:  # SymPy raises many kinds of errors
        raise ParseError(str(exc)) from exc
    if not isinstance(expr, sp.Expr):
        raise ParseError("not an expression")
    return expr


@dataclass
class Line:
    raw: str
    kind: str  # function | derivative | continue | define | define_deriv | blank | unreadable
    name: str | None = None  # part name for define / define_deriv
    parts: list[sp.Expr] = field(default_factory=list)
    error: str | None = None
    texts: list[str] = field(default_factory=list)  # the student's own text for each part


_FUNC_LHS = re.compile(r"^(y|f\(x\)|f)$")
_DERIV_LHS = re.compile(r"^(dy/dx|y'|f'\(x\)|f'|d/dx.*|dy|df/dx)$")
_DEFINE_LHS = re.compile(rf"^([{_PART_LETTERS}])$")
_DEFDERIV_LHS = re.compile(rf"^(?:([{_PART_LETTERS}])'|d([{_PART_LETTERS}])/dx)$")


def strip_comment(raw: str) -> str:
    """Drop a margin note such as '<- no current in R2!' from a line."""
    for mark in ("←", "<-", "//"):
        if mark in raw:
            raw = raw.split(mark, 1)[0]
    return raw


def parse_line(raw: str) -> Line:
    text = clean(strip_comment(raw))
    if not text:
        return Line(raw, "blank")
    pieces = [p.strip() for p in text.split("=")]
    if pieces[0] == "":  # line starts with "="
        kind, name, rhs = "continue", None, pieces[1:]
    elif len(pieces) == 1:
        kind, name, rhs = "continue", None, pieces
    else:
        lhs = pieces[0].replace(" ", "").lower()
        rhs = pieces[1:]
        if _FUNC_LHS.match(lhs):
            kind, name = "function", None
        elif _DERIV_LHS.match(lhs):
            kind, name = "derivative", None
        elif m := _DEFDERIV_LHS.match(lhs):
            kind, name = "define_deriv", m.group(1) or m.group(2)
        elif m := _DEFINE_LHS.match(lhs):
            kind, name = "define", m.group(1)
        else:  # e.g. "2x sin x = ..." : treat every piece as the same quantity
            kind, name, rhs = "continue", None, pieces
    rhs = [r for r in rhs if r]
    if not rhs:
        return Line(raw, "unreadable", error="Nothing after the = sign.")
    try:
        parts = [parse_expression(r) for r in rhs]
    except ParseError:
        return Line(raw, "unreadable", error="I couldn't read this line.")
    return Line(raw, kind, name, parts, texts=rhs)


def parse_function(text: str) -> sp.Expr:
    """Parse a problem such as 'y = x^2 sin(3x)' or 'x^2 sin 3x'."""
    t = text.strip()
    t = re.sub(r"^(differentiate|find dy/dx (for|if|when)?|d/dx)\s*", "", t, flags=re.I)
    if "=" in t:
        t = t.split("=", 1)[1]
    expr = parse_expression(t)
    if expr.free_symbols - {x}:
        raise ParseError("The function should only use x.")
    return expr
