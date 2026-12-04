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
GLUED = re.compile(rf"(?<=[0-9A-Za-z)])({FUNC})(?=[\s(0-9]|x(?![A-Za-z]))")  # 2xsin(3x) -> 2x sin(3x)
BARE = re.compile(rf"\b({FUNC})\s+({TOKEN})")                          # sin 3x -> sin(3x)
TIGHT = re.compile(rf"\b({FUNC})([0-9.]+[A-Za-z](?:\^[0-9]+)?|x(?![A-Za-z]))")  # sin2x, sinx -> sin(2x), sin(x)
# A superscript copied flat loses its brackets. Only for e or a number as the base, where e^2x can only
# mean e^(2x); x^2y stays x²·y. With a space (e^2 x) it stays e²·x.
FLAT_POWER = re.compile(r"(?<![A-Za-z0-9_.])(e|[0-9]+(?:\.[0-9]+)?)\^(-?[0-9.]*[A-Za-z])(?![A-Za-z0-9(])")
# x^1/2 is a root: nobody writes x^1 on purpose. x^2/3 stays x² over 3, as in x^3/3.
UNIT_ROOT = re.compile(r"\^(-?1/[0-9]+)(?![0-9])")
VAR_BRACKET = re.compile(r"(?<![A-Za-z_])([a-eij-zA-Z])\s*\(")          # x(2 + x) -> x*(2 + x); f(x) stays


LATEX_WORDS = [(r"\left", ""), (r"\right", ""), (r"\dfrac", r"\frac"), (r"\tfrac", r"\frac"),
               (r"\cdot", "*"), (r"\times", "*"), (r"\div", "/"), (r"\pi", "pi"), (r"\infty", "oo"),
               (r"\,", " "), (r"\;", " "), (r"\:", " "), (r"\!", ""), (r"\(", " "), (r"\)", " "), (r"\[", " "),
               (r"\]", " "), ("$", " ")]
LATEX_FRAC = re.compile(r"\\frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}")
LATEX_ROOT_N = re.compile(r"\\sqrt\s*\[([^\]]*)\]\s*\{([^{}]*)\}")
LATEX_ROOT = re.compile(r"\\sqrt\s*\{([^{}]*)\}")
LATEX_GROUP = re.compile(r"([\^_])\s*\{([^{}]*)\}")
LATEX_COMMAND = re.compile(r"\\([A-Za-z]+)")
PLAIN_NUMBER = re.compile(r"\s*-?[0-9]+(?:\.[0-9]+)?\s*")


def from_latex(text: str) -> str:
    """LaTeX -> plain maths, so Gecko's $...$ reads exactly like plain text. Prose passes through unchanged."""
    if "\\" not in text and "$" not in text:
        return text
    for k, v in LATEX_WORDS:
        text = text.replace(k, v)
    while True:  # innermost groups first, until nothing changes
        before = text
        text = LATEX_GROUP.sub(lambda m: f"{m.group(1)}({m.group(2)})", text)
        text = LATEX_FRAC.sub(_frac, text)
        text = LATEX_ROOT_N.sub(r"((\2)^(1/(\1)))", text)
        text = LATEX_ROOT.sub(r"sqrt(\1)", text)
        if text == before:
            break
    return LATEX_COMMAND.sub(r" \1", text)  # \sin -> sin, \theta -> theta


def _frac(m: re.Match) -> str:
    top, bottom = m.group(1), m.group(2)
    if PLAIN_NUMBER.fullmatch(top) and PLAIN_NUMBER.fullmatch(bottom):
        return f"{top.strip()}/{bottom.strip()}"  # \frac{7}{2} -> 7/2, so it reads as the number 3.5
    return f"(({top})/({bottom}))"


def normalise(text: str) -> str:
    text = from_latex(text)
    for k, v in {**LOOKALIKES, **FRACTIONS}.items():
        text = text.replace(k, v)
    text = SUPER_RUN.sub(lambda m: "^(" + "".join(SUPERSCRIPTS[c] for c in m.group()) + ")", text)
    text = FLAT_POWER.sub(r"\1^(\2)", text)
    text = UNIT_ROOT.sub(r"^(\1)", text)
    text = ABS.sub(r"(Abs(\1))", text)
    text = ROOT_PAREN.sub("sqrt(", text)
    text = ROOT_TOKEN.sub(r"sqrt(\1)", text)
    text = GLUED.sub(r" \1", text)
    text = TRIG_POWER.sub(lambda m: f"({m.group(1)}({_strip(m.group(3))}))^{m.group(2)}", text)
    text = BARE.sub(r"\1(\2)", text)
    text = TIGHT.sub(r"\1(\2)", text)
    return VAR_BRACKET.sub(r"\1*(", text)


def _strip(arg: str) -> str:
    return arg[1:-1] if arg.startswith("(") and arg.endswith(")") else arg
