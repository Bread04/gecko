"""The five-level hint ladder and the answer guard.

The order follows the GUIDEAi screens ("Hint 1 of 5"). Checking the work
first gives a free nudge in the bubble: which line, and a question about it.
After that, one level per request, always aimed at the first wrong step:
  1. Question       - a step-back question with choices (an idea, not maths)
  2. Principle      - the rule that line needs, in general form
  3. Show the slip  - circle the exact part, and the step's frame with blanks
  4. Visual hint    - the real slope against the slope from the student's line
  5. Similar example- the same rule worked on a different function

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
LEVEL_TITLES = {1: "a question", 2: "the principle", 3: "show the slip", 4: "a visual hint", 5: "a similar example"}
LEVEL_TABS = ["Question", "Principle", "Show the slip", "Visual hint", "Similar example"]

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




# ---------------------------------------------------------------------------
# Step-back questions with choices (hint 1). They test an idea, never the maths
# answer, so a student can't pick the final result from a list.
# ---------------------------------------------------------------------------
def _choice(label, correct, feedback):
    return {"label": label, "correct": correct, "feedback": feedback}


def step_back(result: CheckResult, line_no: int) -> dict:
    tag = result.mistake
    info = {k: (L(v) if isinstance(v, sp.Basic) else v) for k, v in result.site_info.items()}
    node, inner = info.get("node", "this part"), info.get("inner", "the inside")
    fix = f"Now fix line {line_no}."
    if tag in ("chain_forgot", "log_no_inner"):
        return {"question": rf"The inside of \({node}\) is \({inner}\). After you differentiate the outside, the chain rule says you…",
                "choices": [_choice("multiply by the derivative of the inside", True, "Yes. " + fix),
                            _choice("add the derivative of the inside", False, "Not add. The chain rule links the two rates by multiplying them."),
                            _choice("are done", False, "Not yet. The inside changes too, and that change has to be counted.")]}
    if tag in ("product_of_derivs", "product_missing_term"):
        return {"question": rf"\({node}\) is one part times another. How many terms does its derivative have?",
                "choices": [_choice("One", False, "One term would ignore that both parts change. Each change gets its own term."),
                            _choice("Two", True, "Yes, two: one where the first part changes, one where the second does. " + fix),
                            _choice("Not sure", False, "Each part changes, so each gets its own term: that makes two.")]}
    if tag == "quotient_sign":
        return {"question": "In the quotient rule, which term comes first on top?",
                "choices": [_choice("(top)′ × bottom", True, "Yes, and then minus the other term. " + fix),
                            _choice("top × (bottom)′", False, "The other way round. Order matters because of the minus sign.")]}
    if tag == "quotient_no_square":
        return {"question": "In the quotient rule, what goes on the bottom?",
                "choices": [_choice("the bottom, as it is", False, "Close, but it is the bottom squared."),
                            _choice("the bottom, squared", True, "Yes. " + fix),
                            _choice("the derivative of the bottom", False, "No, the bottom of the answer is the original bottom, squared.")]}
    if tag == "quotient_as_ratio":
        return {"question": "Can you differentiate the top and the bottom separately, then divide?",
                "choices": [_choice("Yes", False, "Sadly not. A fraction needs the quotient rule."),
                            _choice("No", True, "Right, a fraction needs the quotient rule. " + fix)]}
    if tag == "power_no_reduce":
        return {"question": "When you differentiate a power, what happens to the power itself?",
                "choices": [_choice("It stays the same", False, "It changes: think of x² becoming 2x."),
                            _choice("It goes down by 1", True, "Yes. " + fix),
                            _choice("It goes up by 1", False, "That's integration. Differentiating lowers the power.")]}
    if tag == "power_no_coeff":
        return {"question": "When you differentiate a power, where does the old power go?",
                "choices": [_choice("It disappears", False, "It doesn't vanish. Think of x² becoming 2x."),
                            _choice("It comes down in front", True, "Yes. " + fix)]}
    if tag == "trig_sign":
        return {"question": "Picture the graph of cos x just after x = 0. Is it going up or down?",
                "choices": [_choice("Up", False, "Look again: cos x starts at its highest point, 1, and falls."),
                            _choice("Down", True, "Yes, so its slope there is negative. Check the sign on line " + str(line_no) + "."),
                            _choice("Not sure", False, "cos x starts at 1, its highest point, then falls. So its slope there is negative.")]}
    if tag == "exp_forgot_ln":
        return {"question": rf"Is the base of \({node}\) the number e?",
                "choices": [_choice("Yes", False, "Look again at the base: it's a plain number, not e."),
                            _choice("No", True, "Right. For any base other than e, an extra factor appears. Which one? " + fix)]}
    if tag == "exp_power_rule":
        return {"question": rf"In \({node}\), where is the x?",
                "choices": [_choice("In the base", False, "Look again: the base is a number."),
                            _choice("In the power", True, "Yes, so the power rule doesn't apply here. " + fix)]}
    if tag == "no_differentiation":
        return {"question": "What should a dy/dx line describe?",
                "choices": [_choice("y itself", False, "That's the question. dy/dx is something new."),
                            _choice("how fast y changes", True, "Yes. Your line still describes y itself. " + fix)]}
    kind, _ = ("product", "")
    return {"question": f"Which rule did you use on line {line_no}?",
            "choices": [_choice("Product rule", None, "Check it fits the shape, then redo the line one part at a time."),
                        _choice("Chain rule", None, "Check it fits the shape, then redo the line one part at a time."),
                        _choice("Quotient rule", None, "Check it fits the shape, then redo the line one part at a time."),
                        _choice("Not sure", None, "Look at the shape of y first: product, fraction or function of a function?")]}


def start_question(f: sp.Expr) -> dict:
    """For a student who can't start: what shape is y? (screen: 'not sure where to even start')"""
    kind, _ = _structure(f)
    names = {"product": "the product rule", "quotient": "the quotient rule", "chain": "the chain rule",
             "sum": "term-by-term differentiation", "power": "the power rule"}
    first = {"product": "Name the parts on the first lines: u = … and v = …",
             "quotient": "Name the top and the bottom: u = … (top) and v = … (bottom)",
             "chain": "Name the inside first: u = … (the part inside)",
             "sum": "Take one term at a time.", "power": "Bring the power down, then lower it by one."}
    options = [("A product of two parts", "product"), ("A fraction", "quotient"),
               ("A function inside a function", "chain"), ("A sum of terms", "sum")]
    if kind == "power":
        options[-1] = ("A single power of x", "power")
    hint_wrong = "Not quite. Ask: if you worked out y for a number x, what would you do last? That last step is its shape."
    return {
        "question": rf"That's okay. Before any maths: what shape is \(y = {L(f)}\)?",
        "choices": [_choice(label, k == kind,
                            (f"Yes. So you'll need {names[kind]}. {first[kind]}" if k == kind else hint_wrong))
                    for label, k in options],
    }


def nudge(result: CheckResult) -> dict:
    """The bubble that appears right after checking (the free first nudge)."""
    n_look = 1 if result.status == "error" else 0
    header = {"checked": result.checked, "to_look": n_look}
    if result.status == "correct":
        return {**header, "text": "All lines check out.", "sub": None}
    if result.status != "error":
        return {**header, "text": "No slips so far. Keep going, one step per line.", "sub": None}
    line_no = (result.first_error or 0) + 1
    tag = result.mistake
    fmt = {k: (L(v) if isinstance(v, sp.Basic) else v) for k, v in result.site_info.items()}
    q = QUESTIONS.get(tag, "").format(**fmt) if tag else ""
    if q and q[0].isalpha():
        q = q[0].lower() + q[1:]
    text = f"Line {line_no}: " + (q if q else "something here doesn't check out. Which rule did you use, and did you use all of it?")
    sub = None
    if result.carried:
        nums = [c + 1 for c in result.carried]
        which = f"Line {nums[0]} is" if len(nums) == 1 else "Lines " + ", ".join(map(str, nums[:-1])) + f" and {nums[-1]} are"
        sub = f"{which} good maths. {'It just carries' if len(nums) == 1 else 'They just carry'} this slip forward."
    return {**header, "text": text, "sub": sub}


def visual_data(result: CheckResult) -> dict | None:
    """Slope of the real function vs the slope the student's line gives (no numbers shown)."""
    g, theirs = result.error_target, result.error_value
    if not isinstance(g, sp.Expr) or not isinstance(theirs, sp.Expr) or theirs.free_symbols - {x}:
        return None
    true_d = correct_derivative(g)
    import math
    xs, ys, ts, ss = [], [], [], []
    for i in range(121):
        xv = -3 + 6 * i / 120
        try:
            yv = complex(g.subs(x, xv).evalf())
            tv = complex(true_d.subs(x, xv).evalf())
            sv = complex(theirs.subs(x, xv).evalf())
        except Exception:
            continue
        if any(abs(v.imag) > 1e-9 or not math.isfinite(v.real) for v in (yv, tv, sv)):
            continue
        xs.append(round(xv, 4)); ys.append(round(yv.real, 5)); ts.append(round(tv.real, 5)); ss.append(round(sv.real, 5))
    if len(xs) < 20:
        return None
    # start the slider where the two slopes clearly differ
    diffs = [abs(t - s) / (1 + abs(t)) for t, s in zip(ts, ss)]
    start = max(range(len(xs)), key=lambda i: diffs[i] - 0.002 * abs(xs[i]))
    return {"label": L(g), "x": xs, "y": ys, "true_slope": ts, "their_slope": ss, "start": start}


def hint(f: sp.Expr, result: CheckResult, level: int) -> dict:
    level = max(1, min(5, int(level)))
    forbidden = forbidden_answers(f, result)
    base = {"level": level, "title": LEVEL_TITLES[level], "tabs": LEVEL_TABS, "line": result.first_error}

    if result.status == "correct":
        return {**base, "level": 0, "title": "no hint needed", "text": "Every step checks out."}

    if result.status != "error":  # nothing wrong yet: help the student start or continue
        kind, rule = _structure(f)
        if level == 1:
            sq = start_question(f)
            return {**base, "text": sq["question"], "choices": sq["choices"]}
        text = {
            2: rf"\(y\) is {STRUCTURE.get(kind, 'a single term')}. " + rule,
            3: "Name the parts first. Write u = … and v = … (or the inside and the outside) on separate lines.",
            4: "Differentiate each named part on its own line (u′ = …, v′ = …), then combine them with the rule.",
            5: "Same idea on a different function: \\(" + EXAMPLES.get(kind, EXAMPLES["power"])[0][1] + "\\)",
        }[level]
        return {**base, "text": text}

    line_no = (result.first_error or 0) + 1
    idea = result.idea or "start"
    node = result.site_info.get("node")
    out = dict(base)
    text = None
    if level == 1:
        sb = step_back(result, line_no)
        text, out["choices"] = sb["question"], sb["choices"]
    elif level == 2:
        text = RULES.get(idea, RULES["chain"]) if result.mistake else \
            "Re-check this line one part at a time. Which rule does each part need?"
        if leaks(text, forbidden):
            text = RULES_IN_WORDS.get(idea, "Which rule does this part need? Write the rule down before you use it.")
    elif level == 3:
        where = rf"The slip is in how you handled \({L(node)}\). " if node is not None else f"The slip is on line {line_no}. "
        text = where + (_frame(result) or "Split the line into parts, differentiate each part on its own line, then combine.")
        out["circle"] = True
    elif level == 4:
        vis = visual_data(result)
        if vis:
            out["visual"] = vis
            text = (rf"Move the point along \(y = {vis['label']}\). The solid line is its real slope. The dashed line is "
                    f"the slope your line {line_no} gives. Where they split apart, your line is off.")
        else:
            text = f"Sketch the function. Does the slope your line {line_no} gives match the steepness of the curve?"
    elif level == 5:
        for src, worked in EXAMPLES.get(idea, EXAMPLES["chain"]):
            ex = parse_expression(src)
            if not equivalent(ex, f) and not (node is not None and equivalent(ex, node)):
                text = rf"Same rule, different function: \({worked}\). Now do the same thing on line {line_no}."
                break

    def unsafe(t):
        return t is None or leaks(t, forbidden)
    if unsafe(text) or any(leaks(c["label"] + " " + c["feedback"], forbidden) for c in out.get("choices", [])):
        out.pop("choices", None)
        text = f"Look again at line {line_no}, one part at a time. I can't say more without giving away the answer."
    out["text"] = text
    return out
