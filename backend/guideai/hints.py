"""The five-level hint ladder and the answer guard.

One level per request, always aimed at the first wrong step:
  1. Where   - which line to look at
  2. Idea    - which rule that line needs, in general form
  3. Ask     - a question about the exact mistake
  4. Example - the same rule worked on a different function
  5. Frame   - the step's structure with blanks to fill

The guard checks every maths snippet before a hint is shown. If a snippet
equals the final derivative (or the correct result of the wrong step), the
hint is replaced. GUIDEAi never gives the answer.
"""
from __future__ import annotations

import re

import sympy as sp

from .buggy import BUGS, correct_derivative
from .checker import CheckResult, equivalent
from .parse import ParseError, parse_expression, x

L = sp.latex
LEVEL_TITLES = {1: "Where to look", 2: "Which idea", 3: "A question", 4: "A similar example", 5: "Fill the gaps"}

RULES = {
    "chain": r"Chain rule: for a function of a function, \(\frac{d}{dx} f(g(x)) = f'(g(x))\cdot g'(x)\). Differentiate the outside, keep the inside, then multiply by the derivative of the inside.",
    "product": r"Product rule: if \(y = u\,v\), then \(\frac{dy}{dx} = u'v + uv'\). There are always two terms.",
    "quotient": r"Quotient rule: if \(y = \frac{u}{v}\), then \(\frac{dy}{dx} = \frac{u'v - uv'}{v^2}\). Top: \(u'v\) first, then minus. Bottom: \(v\) squared.",
    "power": r"Power rule: \(\frac{d}{dx} x^n = n\,x^{n-1}\). Bring the power down in front, then reduce the power by 1.",
    "trig": r"Trig derivatives: \(\frac{d}{dx}\sin x = \cos x\) and \(\frac{d}{dx}\cos x = -\sin x\). Only cos gives a minus sign.",
    "exp": r"Exponentials: \(\frac{d}{dx} e^{x} = e^{x}\) and \(\frac{d}{dx} a^{x} = a^{x}\ln a\). The variable is in the power, so the power rule does not apply.",
    "start": r"Differentiating means finding the rate of change. Your line should be a new expression for \(\frac{dy}{dx}\), not the original function.",
}

# Used when the rule with symbols would give this exact step away.
RULES_IN_WORDS = {
    "trig": "Trig derivatives: sin and cos swap when you differentiate, and exactly one of the two directions picks up a minus sign. Which one?",
    "power": "Power rule: bring the power down in front, then lower the power by one.",
    "exp": "Exponentials: the function stays the same, then you multiply by a log of the base and by the derivative of the power.",
}

# Worked examples on other functions. Two per idea, in case one matches the student's problem.
EXAMPLES = {
    "chain": [("cos(5*x)", r"\frac{d}{dx}\cos(5x) = -\sin(5x)\cdot 5 = -5\sin(5x)"),
              ("(3*x - 2)**4", r"\frac{d}{dx}(3x-2)^4 = 4(3x-2)^3\cdot 3 = 12(3x-2)^3")],
    "product": [("x**3*exp(x)", r"\frac{d}{dx}\left(x^3 e^{x}\right) = 3x^2\cdot e^{x} + x^3\cdot e^{x}"),
                ("x*cos(x)", r"\frac{d}{dx}(x\cos x) = 1\cdot\cos x + x\cdot(-\sin x)")],
    "quotient": [("sin(x)/x", r"\frac{d}{dx}\frac{\sin x}{x} = \frac{\cos x\cdot x - \sin x\cdot 1}{x^2}"),
                 ("x/(x + 2)", r"\frac{d}{dx}\frac{x}{x+2} = \frac{1\cdot(x+2) - x\cdot 1}{(x+2)^2} = \frac{2}{(x+2)^2}")],
    "power": [("x**7", r"\frac{d}{dx}x^7 = 7x^6"), ("x**(-2)", r"\frac{d}{dx}x^{-2} = -2x^{-3}")],
    "trig": [("cos(x)", r"\frac{d}{dx}\cos x = -\sin x"), ("sin(x)", r"\frac{d}{dx}\sin x = \cos x")],
    "exp": [("2**x", r"\frac{d}{dx}2^{x} = 2^{x}\ln 2"), ("exp(4*x)", r"\frac{d}{dx}e^{4x} = 4e^{4x}")],
    "start": [("x**3", r"y = x^3 \;\Rightarrow\; \frac{dy}{dx} = 3x^2")],
}

QUESTIONS = {
    "chain_forgot": "When you differentiated \\({node}\\), the inside is \\({inner}\\). After differentiating the outside, what does the chain rule tell you to multiply by?",
    "log_no_inner": "You wrote \\(\\frac{{1}}{{{inner}}}\\) for \\({node}\\). The inside is not just \\(x\\). What else must you multiply by?",
    "product_of_derivs": "\\({node}\\) is a product of two parts. Does the product rule multiply the two derivatives together, or add two terms?",
    "product_missing_term": "The product rule gives two terms for \\({node}\\). How many terms does your line have? Which one is missing?",
    "quotient_sign": "In the quotient rule, which comes first on top: \\(u'v\\) or \\(uv'\\)? Check the order in your line.",
    "quotient_no_square": "What goes on the bottom in the quotient rule? Compare it with the bottom of your line.",
    "quotient_as_ratio": "Can you differentiate the top and the bottom of \\({node}\\) separately and then divide? Which rule handles a fraction like this?",
    "power_no_reduce": "When you differentiate \\({node}\\), you brought the power down. What should happen to the power itself?",
    "power_no_coeff": "When you differentiate \\({node}\\), the power drops by 1. Where does the old power go?",
    "trig_sign": "Check the sign on the derivative of \\({node}\\). Which of sin and cos picks up a minus sign?",
    "exp_forgot_ln": "In \\({node}\\) the base is a number, not \\(e\\). What extra factor appears when you differentiate it?",
    "exp_power_rule": "In \\({node}\\), where is the \\(x\\): in the base or in the power? Does the power rule apply?",
    "no_differentiation": "Your line is the same as the original function. What changes when you differentiate it?",
}

STRUCTURE = {
    "product": "a product of two parts",
    "quotient": "a fraction (one part divided by another)",
    "chain": "a function of a function (something inside something)",
    "sum": "a sum of terms, so you can differentiate each term on its own",
    "power": "a power of x",
}


def _structure(f: sp.Expr) -> tuple[str, str]:
    from .buggy import _split_mul
    if f.is_Add:
        return "sum", "Differentiate each term on its own, then add the results."
    if f.is_Mul:
        _, num, den = _split_mul(f)
        if num and den:
            return "quotient", RULES["quotient"]
        if len(num) + len(den) >= 2:
            return "product", RULES["product"]
        f = (num + den)[0] if num else den[0] ** -1
    if f.is_Pow and not f.exp.has(x):
        return ("power", RULES["power"]) if f.base == x else ("chain", RULES["chain"])
    if isinstance(f, sp.Function) and f.args[0] != x:
        return "chain", RULES["chain"]
    if f.is_Pow:
        return "chain", RULES["exp"]
    return "power", RULES["power"]


_SNIPPET = re.compile(r"\\\((.+?)\\\)", re.S)


def latex_to_text(s: str) -> str:
    """Rough LaTeX -> plain maths, good enough for the expressions hints contain."""
    t = s
    for a, b in [(r"\left", ""), (r"\right", ""), (r"\cdot", "*"), (r"\times", "*"),
                 (r"\,", " "), (r"\;", " "), (r"\!", ""), (r"\ ", " "), (r"\ln", "ln"), (r"\log", "ln")]:
        t = t.replace(a, b)
    for _ in range(10):  # innermost \frac{a}{b} and \sqrt{a} first
        new = re.sub(r"\\frac\{([^{}]*)\}\{([^{}]*)\}", r"((\1)/(\2))", t)
        new = re.sub(r"\\sqrt\{([^{}]*)\}", r"sqrt(\1)", new)
        new = re.sub(r"\^\{([^{}]*)\}", r"^(\1)", new)
        new = re.sub(r"\\(sin|cos|tan|sec|csc|cot|exp)\{([^{}]*)\}", r"\1(\2)", new)
        if new == t:
            break
        t = new
    t = re.sub(r"\\(sin|cos|tan|sec|csc|cot|exp|pi)", r" \1", t)
    return t.replace("{", "(").replace("}", ")")


def _readings(s: str) -> list[sp.Expr]:
    out = []
    try:
        out.append(parse_expression(latex_to_text(s)))
    except Exception:
        pass
    try:
        from sympy.parsing.latex import parse_latex
        e = parse_latex(s, backend="lark")
        out.append(e.subs({sym: x for sym in e.free_symbols if sym.name == "x"}))
    except Exception:
        pass
    return out


def _snippet_values(text: str) -> list[sp.Expr]:
    """Pull every maths snippet out of a hint and read each side as an expression."""
    out = []
    for snip in _SNIPPET.findall(text):
        for side in re.split(r"=|\\Rightarrow", snip):
            s = side.strip()
            if not s or "frac{d}{dx}" in s or "frac{dy}{dx}" in s:
                continue
            out.extend(_readings(s))
    return out


def leaks(text: str, forbidden: list[sp.Expr]) -> bool:
    """True if any maths snippet in text equals a forbidden answer."""
    for value in _snippet_values(text):
        if not isinstance(value, sp.Expr) or value.free_symbols - {x} or not value.has(x):
            continue
        if any(equivalent(value, bad) for bad in forbidden):
            return True
    return False


def forbidden_answers(f: sp.Expr, result: CheckResult) -> list[sp.Expr]:
    bad = [correct_derivative(f)]
    node = result.site_info.get("node")
    if isinstance(node, sp.Expr):
        bad.append(correct_derivative(node))
    return bad


def _frame(result: CheckResult) -> str | None:
    tag, info = result.mistake, result.site_info
    node = info.get("node")
    if tag is None or node is None:
        return None
    idea = BUGS[tag]["idea"]
    if idea == "product":
        return rf"Take \(u = {L(info['u'])}\) and \(v = {L(info['v'])}\). Then \(\frac{{dy}}{{dx}} = u'\cdot v + u\cdot v'\). Work out \(u'\) and \(v'\), then put all four pieces in."
    if idea == "quotient":
        return rf"Take \(u = {L(info['u'])}\) (top) and \(v = {L(info['v'])}\) (bottom). Fill in: \(\frac{{dy}}{{dx}} = \frac{{(\;?\;)\cdot v - u\cdot(\;?\;)}}{{v^2}}\)."
    if tag in ("chain_forgot", "log_no_inner") and isinstance(node, sp.Function):
        outer = sp.diff(node.func(x), x).subs(x, info["inner"])
        return rf"For \({L(node)}\): outside derivative \(\times\) inside derivative \(= {L(outer)} \times (\;?\;)\). What is the derivative of \({L(info['inner'])}\)?"
    if idea in ("power", "chain") and node.is_Pow:
        n, b = info.get("n"), info.get("inner")
        if n is not None:
            return rf"For \({L(node)}\): \(\;{L(n)}\cdot({L(b)})^{{\,?}} \times (\text{{derivative of }} {L(b)})\). What goes in the power, and what is the last bracket?"
    if idea == "trig":
        other = "sin" if info.get("func") == "cos" else "cos"
        return rf"For \({L(node)}\): the derivative is \((\pm)\,\{other}(\dots)\) times the derivative of the inside. Is it plus or minus?"
    if idea == "exp":
        return rf"For \({L(node)}\): keep \({L(node)}\) as it is, then multiply by two things: a log of the base, and the derivative of the power. Write each one."
    return None


def hint(f: sp.Expr, result: CheckResult, level: int) -> dict:
    level = max(1, min(5, int(level)))
    forbidden = forbidden_answers(f, result)

    if result.status == "correct":
        return {"level": 0, "title": "No hint needed", "text": "Every step checks out. Try a similar problem to make sure it sticks."}

    if result.status != "error":  # nothing wrong yet: help the student start or continue
        kind, rule = _structure(f)
        start = {
            1: rf"Look at the shape of \(y = {L(f)}\). Is it a product, a fraction, a function inside another function, or a sum?",
            2: rf"\(y\) is {STRUCTURE.get(kind, 'a single term')}. " + rule,
            3: "Name the parts first. Write u = ... and v = ... (or the inside and the outside) on separate lines.",
            4: "Here is the same idea on a different function: \\(" + EXAMPLES.get(kind, EXAMPLES["power"])[0][1] + "\\)",
            5: "Differentiate each named part on its own line (u' = ..., v' = ...), then combine them with the rule.",
        }[level]
        return {"level": level, "title": LEVEL_TITLES[level], "text": start, "line": None}

    line_no = (result.first_error or 0) + 1
    tag = result.mistake
    idea = result.idea or "start"
    node = result.site_info.get("node")
    fmt = {k: (L(v) if isinstance(v, sp.Basic) else v) for k, v in result.site_info.items()}

    text = None
    if level == 1:
        text = f"Look at line {line_no}." + (" Every line above it is correct." if line_no > 1 else "")
        if node is not None:
            text += rf" The slip is in how you handled \({L(node)}\)."
    elif level == 2:
        text = RULES.get(idea, RULES["chain"]) if tag else "Re-check this line one part at a time. Which rule did you use for each part?"
        if leaks(text, forbidden):  # the rule itself would give this step away
            text = RULES_IN_WORDS.get(idea, "Which rule does this part need? Write the rule down before you use it.")
    elif level == 3:
        text = QUESTIONS.get(tag, "").format(**fmt) if tag else None
        if not text:
            text = f"Redo line {line_no} slowly. Which part of the function did you differentiate first, and what rule did you use for it?"
    elif level == 4:
        for src, worked in EXAMPLES.get(idea, EXAMPLES["chain"]):
            ex = parse_expression(src)
            if not equivalent(ex, f) and not (node is not None and equivalent(ex, node)):
                text = rf"Same rule, different function: \({worked}\). Now do the same thing to your line."
                break
    elif level == 5:
        text = _frame(result) or f"Split line {line_no} into parts. Name each part (u = ..., v = ...), differentiate each one on its own line, then combine."

    if text is None or leaks(text, forbidden):
        text = f"Look again at line {line_no}, one part at a time. I can't say more without giving away the answer."
    return {"level": level, "title": LEVEL_TITLES[level], "text": text, "line": result.first_error}
