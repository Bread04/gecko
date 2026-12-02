"""A differentiator that can make one typical student mistake on purpose.

We differentiate the function the way a student would (rule by rule). At one
chosen place ("site") we can inject a known mistake. If the student's wrong
line equals one of these buggy results, we know which mistake they made and
where. This is how GUIDEAi names the misconception instead of guessing.
"""
from __future__ import annotations

from dataclasses import dataclass

import sympy as sp

from .parse import x

# Student-facing description and the idea (rule) each mistake belongs to.
BUGS: dict[str, dict] = {
    "chain_forgot": {"idea": "chain", "label": "Chain rule: forgot to multiply by the derivative of the inside"},
    "product_of_derivs": {"idea": "product", "label": "Product rule: multiplied the two derivatives together"},
    "product_missing_term": {"idea": "product", "label": "Product rule: one of the two terms is missing"},
    "quotient_sign": {"idea": "quotient", "label": "Quotient rule: the two terms on top are the wrong way round"},
    "quotient_no_square": {"idea": "quotient", "label": "Quotient rule: the bottom should be squared"},
    "quotient_as_ratio": {"idea": "quotient", "label": "Quotient rule: differentiated top and bottom separately"},
    "power_no_reduce": {"idea": "power", "label": "Power rule: the power was not reduced by 1"},
    "power_no_coeff": {"idea": "power", "label": "Power rule: the old power was not brought down"},
    "trig_sign": {"idea": "trig", "label": "Trig derivative: sign error"},
    "exp_forgot_ln": {"idea": "exp", "label": "Exponential with base a: forgot the ln(a) factor"},
    "exp_power_rule": {"idea": "exp", "label": "Used the power rule on an exponential"},
    "log_no_inner": {"idea": "chain", "label": "Log rule: wrote 1/(inside) but forgot the derivative of the inside"},
    "no_differentiation": {"idea": "start", "label": "This line is the original function, not its derivative"},
}


@dataclass
class Site:
    path: tuple
    node: sp.Expr
    bugs: list[str]
    info: dict  # extra parts used by hints (u, v, inner, ...)


def _split_mul(e: sp.Mul):
    const, num, den = [], [], []
    for a in e.args:
        if not a.has(x):
            const.append(a)
        elif a.is_Pow and a.exp.is_number and a.exp.is_negative:
            den.append(a.base ** (-a.exp))
        else:
            num.append(a)
    return sp.Mul(*const), num, den


class Differ:
    """d/dx with an optional single injected mistake."""

    def __init__(self, target: tuple | None = None):
        self.target = target  # (path, bug) or None
        self.sites: list[Site] = []

    def _bug(self, path):
        if self.target and self.target[0] == path:
            return self.target[1]
        return None

    def _site(self, path, node, bugs, **info):
        if self.target is None and bugs:
            self.sites.append(Site(path, node, bugs, info))

    def d(self, e: sp.Expr, path: tuple = ()) -> sp.Expr:
        if not e.has(x):
            return sp.Integer(0)
        if e == x:
            return sp.Integer(1)
        bug = self._bug(path)

        if e.is_Add:
            return sp.Add(*[self.d(a, path + (i,)) for i, a in enumerate(e.args)])

        if e.is_Mul:
            c, num, den = _split_mul(e)
            if den and num:  # quotient u / v
                u, v = sp.Mul(*num), sp.Mul(*den)
                du, dv = self.d(u, path + ("u",)), self.d(v, path + ("v",))
                self._site(path, e, ["quotient_sign", "quotient_no_square", "quotient_as_ratio"], u=u, v=v)
                if bug == "quotient_sign":
                    return c * (u * dv - du * v) / v**2
                if bug == "quotient_no_square":
                    return c * (du * v - u * dv) / v
                if bug == "quotient_as_ratio":
                    return c * du / dv if dv != 0 else c * (du * v - u * dv) / v**2
                return c * (du * v - u * dv) / v**2
            factors = num + [f ** -1 for f in den]
            if len(factors) == 1:
                return c * self.d(factors[0], path + (0,))
            u, v = factors[0], sp.Mul(*factors[1:])
            du, dv = self.d(u, path + ("u",)), self.d(v, path + ("v",))
            self._site(path, e, ["product_of_derivs", "product_missing_term"], u=u, v=v)
            if bug == "product_of_derivs":
                return c * du * dv
            if bug == "product_missing_term":
                return c * du * v
            if bug == "product_missing_term_b":
                return c * u * dv
            return c * (du * v + u * dv)

        if e.is_Pow:
            b, n = e.base, e.exp
            if not n.has(x):  # power rule (with chain rule if the base is not x)
                db = self.d(b, path + (0,))
                bugs = ["power_no_reduce", "power_no_coeff"] + (["chain_forgot"] if b != x else [])
                self._site(path, e, bugs, inner=b, n=n)
                if bug == "power_no_reduce":
                    return n * b**n * db
                if bug == "power_no_coeff":
                    return b ** (n - 1) * db
                if bug == "chain_forgot":
                    return n * b ** (n - 1)
                return n * b ** (n - 1) * db
            if not b.has(x):  # a^g
                dn = self.d(n, path + (0,))
                bugs = ["exp_forgot_ln", "exp_power_rule"] + (["chain_forgot"] if n != x else [])
                self._site(path, e, bugs, inner=n, base=b)
                if bug == "exp_forgot_ln":
                    return e * dn
                if bug == "exp_power_rule":
                    return n * b ** (n - 1)
                if bug == "chain_forgot":
                    return e * sp.log(b)
                return e * sp.log(b) * dn
            # f(x)^g(x): rewrite with exp/log; no named mistakes here
            return self.d(sp.exp(n * sp.log(b)), path + ("rw",))

        if isinstance(e, sp.Function) and len(e.args) == 1:
            g = e.args[0]
            dg = self.d(g, path + (0,))
            outer = sp.diff(e.func(x), x).subs(x, g)
            bugs = ["chain_forgot"] if g != x else []
            if e.func in (sp.sin, sp.cos):
                bugs.append("trig_sign")
            if e.func is sp.exp:
                bugs.append("exp_power_rule")
            if e.func is sp.log and g != x:
                bugs = ["log_no_inner" if b == "chain_forgot" else b for b in bugs]
            self._site(path, e, bugs, inner=g, func=e.func.__name__)
            if bug in ("chain_forgot", "log_no_inner"):
                return outer
            if bug == "trig_sign":
                return -outer * dg
            if bug == "exp_power_rule":
                return g * sp.exp(g - 1)
            return outer * dg

        return sp.diff(e, x)  # anything else: trust SymPy, no named mistakes


def correct_derivative(f: sp.Expr) -> sp.Expr:
    return Differ().d(f)


def buggy_derivatives(f: sp.Expr) -> list[tuple[str, Site, sp.Expr]]:
    """Every result a student would get by making exactly one known mistake."""
    finder = Differ()
    finder.d(f)
    out = []
    for site in finder.sites:
        bugs = list(site.bugs)
        if "product_missing_term" in bugs:
            bugs.append("product_missing_term_b")
        for bug in bugs:
            try:
                wrong = Differ(target=(site.path, bug)).d(f)
            except Exception:
                continue
            tag = "product_missing_term" if bug == "product_missing_term_b" else bug
            out.append((tag, site, wrong))
    return out
