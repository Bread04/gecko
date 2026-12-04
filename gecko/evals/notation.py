"""Student notation -> SymPy syntax, before parsing.

Students (and tutors) write maths the way it looks on paper: x², √x, π, ⅓x³, sin²x, sin 3x, ln|x|,
e^{2x}, 2xsin(3x), x(2 + x). Each rewrite below turns one such habit into something SymPy reads the
same way, so every form of an answer is recognised, whoever writes it.
"""
from __future__ import annotations

import re

LOOKALIKES = {"×": "*", "·": "*", "⋅": "*", "÷": "/", "−": "-", "–": "-", "{": "(", "}": ")", "π": "pi"}
FRACTIONS = {"½": "(1/2)", "⅓": "(1/3)", "⅔": "(2/3)", "¼": "(1/4)", "¾": "(3/4)"}
SUPERSCRIPTS = dict(zip("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺ˣʸⁿ⁽⁾", "0123456789-+xyn()"))

FUNC = r"(?:sinh|cosh|tanh|sin|cos|tan|sec|csc|cot|ln|log|exp|sqrt)"
TRIG = r"(?:sinh|cosh|tanh|sin|cos|tan|sec|csc|cot)"
TOKEN = r"[0-9.]*[A-Za-z](?:\^[0-9]+)?"          # a bare argument: x, 3x, x^2
ARG = rf"(?:\([^()]*\)|{TOKEN})"

SUPER_RUN = re.compile("[" + "".join(SUPERSCRIPTS) + "]+")
ABS = re.compile(r"\|([^|]+)\|")
ROOT_PAREN = re.compile(r"√\s*\(")
ROOT_TOKEN = re.compile(rf"√\s*({TOKEN}|[0-9.]+)")
TRIG_POWER = re.compile(rf"\b({TRIG})\s*\^\s*\(?([0-9]+)\)?\s*({ARG})")   # sin^2 x -> (sin(x))^2
GLUED = re.compile(rf"(?<=[0-9A-Za-z)])({FUNC})(?=[\s(])")             # 2xsin(3x) -> 2x sin(3x)
BARE = re.compile(rf"\b({FUNC})\s+({TOKEN})")                          # sin 3x -> sin(3x)
VAR_BRACKET = re.compile(r"(?<![A-Za-z_])([a-eij-zA-Z])\s*\(")          # x(2 + x) -> x*(2 + x); f(x) stays


def normalise(text: str) -> str:
    for k, v in {**LOOKALIKES, **FRACTIONS}.items():
        text = text.replace(k, v)
    text = SUPER_RUN.sub(lambda m: "^(" + "".join(SUPERSCRIPTS[c] for c in m.group()) + ")", text)
    text = ABS.sub(r"(Abs(\1))", text)
    text = ROOT_PAREN.sub("sqrt(", text)
    text = ROOT_TOKEN.sub(r"sqrt(\1)", text)
    text = GLUED.sub(r" \1", text)
    text = TRIG_POWER.sub(lambda m: f"({m.group(1)}({_strip(m.group(3))}))^{m.group(2)}", text)
    text = BARE.sub(r"\1(\2)", text)
    return VAR_BRACKET.sub(r"\1*(", text)


def _strip(arg: str) -> str:
    return arg[1:-1] if arg.startswith("(") and arg.endswith(")") else arg
