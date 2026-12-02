"""Problem bank: differentiation problems in families, plus "a similar one".

Each family is a pattern with random numbers. A "similar problem" keeps the
same rule but changes the numbers, so a retest looks new to the student.
"""
from __future__ import annotations

import random

FAMILIES = {
    "power_chain": {"ideas": ["chain", "power"], "title": "Power of a bracket",
                    "make": lambda r: f"y = ({r.choice([2,3,4,5])}x {r.choice(['+','-'])} {r.randint(1,7)})^{r.choice([3,4,5,6])}"},
    "product_trig": {"ideas": ["product", "chain", "trig"], "title": "Polynomial times trig",
                     "make": lambda r: f"y = x^{r.choice([2,3])} {r.choice(['sin','cos'])}({r.choice([2,3,4,5])}x)"},
    "product_exp": {"ideas": ["product", "chain", "exp"], "title": "Polynomial times exponential",
                    "make": lambda r: f"y = x^{r.choice([2,3,4])} e^({r.choice([2,3,-1,-2])}x)"},
    "quotient": {"ideas": ["quotient"], "title": "Fraction of polynomials",
                 "make": lambda r: f"y = (x^2 + {r.randint(1,6)})/(x - {r.randint(1,5)})"},
    "log_chain": {"ideas": ["chain"], "title": "Log of a polynomial",
                  "make": lambda r: f"y = ln({r.choice([1,2,3])}x^2 + {r.randint(1,9)})"},
    "exp_base": {"ideas": ["exp", "chain"], "title": "Exponential with base a",
                 "make": lambda r: f"y = {r.choice([2,3,5,10])}^({r.choice([2,3,4])}x)"},
    "exp_trig": {"ideas": ["product", "trig", "chain"], "title": "Exponential times trig",
                 "make": lambda r: f"y = e^({r.choice([2,3,4])}x) {r.choice(['sin','cos'])}(x)"},
    "trig_power": {"ideas": ["chain", "power", "trig"], "title": "Power of a trig function",
                   "make": lambda r: f"y = ({r.choice(['sin','cos'])}({r.choice([1,2,3])}x))^{r.choice([2,3])}".replace("(1x)", "(x)")},
    "sqrt_chain": {"ideas": ["chain", "power"], "title": "Square root of a polynomial",
                   "make": lambda r: f"y = sqrt({r.choice([1,2,3])}x^2 + {r.randint(1,9)})".replace("(1x", "(x")},
}

# The fixed starter set (the same for every student, so results can be compared).
STARTER = [
    ("p01", "power_chain", "y = (2x + 1)^5"),
    ("p02", "product_trig", "y = x^2 sin(3x)"),
    ("p03", "product_exp", "y = x^3 e^(2x)"),
    ("p04", "quotient", "y = (x^2 + 1)/(x - 3)"),
    ("p05", "log_chain", "y = ln(x^2 + 1)"),
    ("p06", "exp_base", "y = 2^(3x)"),
    ("p07", "exp_trig", "y = e^(4x) cos(x)"),
    ("p08", "trig_power", "y = (sin(x))^2"),
    ("p09", "sqrt_chain", "y = sqrt(x^2 + 4)"),
    ("p10", "power_chain", "y = (3x - 2)^4"),
    ("p11", "product_trig", "y = x^3 cos(2x)"),
    ("p12", "quotient", "y = (x^2 + 5)/(x - 2)"),
    ("p13", "product_exp", "y = x^2 e^(-x)"),
    ("p14", "log_chain", "y = ln(3x^2 + 2)"),
    ("p15", "trig_power", "y = (cos(2x))^3"),
]


def bank() -> list[dict]:
    return [{"id": pid, "family": fam, "title": FAMILIES[fam]["title"], "ideas": FAMILIES[fam]["ideas"], "text": text}
            for pid, fam, text in STARTER]


def similar(family: str, avoid: str = "", seed: int | None = None) -> dict:
    fam = FAMILIES.get(family) or FAMILIES["product_trig"]
    rng = random.Random(seed)
    text = fam["make"](rng)
    for _ in range(10):
        if text.replace(" ", "") != avoid.replace(" ", ""):
            break
        text = fam["make"](rng)
    return {"id": None, "family": family, "title": fam["title"], "ideas": fam["ideas"], "text": text}
