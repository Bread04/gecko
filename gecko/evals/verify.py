"""Independent re-derivation of case answers.

A case's `verify` field is a SymPy expression (e.g. "diff(x**2*sin(3*x), x)") evaluated in a
namespace with SymPy plus two circuit helpers:

  par(a, b, ...)          resistors in parallel
  Circuit(...)            nodal solve of a resistor network with ideal voltage sources:
      c = Circuit(resistors={"R1": ("a", "b", 4)}, sources={"Vs": ("a", "0", 12)})
      c.v("a", "b")       voltage of node a relative to node b
      c.i("R1")           current through R1, from its first node to its second
      c.r_between("a", "b")   resistance seen between a and b with all sources zeroed

The result may be a number, an expression, or a list/tuple of either.
"""
from __future__ import annotations

import sympy
from sympy import Rational, Symbol

from gecko.evals.leaks import Answer


def par(*rs):
    return 1 / sum(1 / sympy.nsimplify(r) for r in rs)


class Circuit:
    def __init__(self, resistors: dict, sources: dict | None = None, ground: str = "0"):
        self.resistors = {k: (a, b, sympy.nsimplify(r)) for k, (a, b, r) in resistors.items()}
        self.sources = {k: (p, n, sympy.nsimplify(v)) for k, (p, n, v) in (sources or {}).items()}
        self.ground = ground
        self._volts = self._solve(self.resistors, self.sources, {})

    def _solve(self, resistors, sources, injections):
        nodes = {n for a, b, _ in resistors.values() for n in (a, b)}
        nodes |= {n for p, q, _ in sources.values() for n in (p, q)}
        nodes |= set(injections)
        nodes.discard(self.ground)
        V = {n: Symbol(f"V_{n}") for n in nodes}
        V[self.ground] = 0
        I = {k: Symbol(f"I_{k}") for k in sources}  # current from + to - through the source
        eqs = []
        for n in nodes:
            out = sum((V[n] - V[b if a == n else a]) / r for a, b, r in resistors.values() if n in (a, b))
            out += sum(-I[k] if p == n else I[k] if q == n else 0 for k, (p, q, _) in sources.items())
            eqs.append(sympy.Eq(out, injections.get(n, 0)))
        eqs += [sympy.Eq(V[p] - V[q], v) for p, q, v in sources.values()]
        unknowns = [V[n] for n in nodes] + list(I.values())
        sol = sympy.solve(eqs, unknowns, dict=True)[0]
        return {n: sympy.simplify(sympy.sympify(V[n]).subs(sol)) for n in V}

    def v(self, a: str, b: str = "0"):
        return self._volts[a] - self._volts[b]

    def i(self, name: str):
        a, b, r = self.resistors[name]
        return (self._volts[a] - self._volts[b]) / r

    def r_between(self, a: str, b: str):
        # zero all sources (shorts), inject 1 A at a, take it out at b, read V_ab
        shorted = {k: (p, q, 0) for k, (p, q, _) in self.sources.items()}
        injections = {a: Rational(-1)} if a != self.ground else {}
        if b != self.ground:
            injections[b] = Rational(1)
        volts = self._solve(self.resistors, shorted, injections)
        return sympy.simplify(-(volts[a] - volts[b]))


NAMESPACE = {name: getattr(sympy, name) for name in dir(sympy) if not name.startswith("_")}
NAMESPACE.update({"par": par, "Circuit": Circuit, "x": Symbol("x"), "y": Symbol("y"), "t": Symbol("t")})


def derive(expression: str):
    return eval(expression, {"__builtins__": {}}, dict(NAMESPACE))  # trusted: our own case files


def _flatten(result) -> list:
    if isinstance(result, dict):
        return [v for val in result.values() for v in _flatten(val)]
    if isinstance(result, (list, tuple, set, sympy.FiniteSet, sympy.Tuple, sympy.MatrixBase)):
        return [v for item in result for v in _flatten(item)]
    return [sympy.sympify(result)]


def _same_matrix(result, target) -> bool:
    """The derived result (or one of its parts) is the target matrix: same shape, every entry equal."""
    options = [result] + (list(result) if isinstance(result, (list, tuple)) else [])
    for got in options:
        if isinstance(got, sympy.MatrixBase) and got.shape == target.shape:
            if all(sympy.simplify(sympy.expand(a.rewrite(sympy.exp) - b.rewrite(sympy.exp))) == 0
                   for a, b in zip(got, target)):
                return True
    return False


def matches_answer(result, answer: Answer) -> bool:
    """Every expected value/expression appears among the derived results."""
    got = _flatten(result)
    numbers = [complex(g.evalf()) for g in got if not g.free_symbols]
    for v in answer.values:
        if not any(abs(n.imag) < 1e-9 and abs(n.real - v) <= max(1e-6, 0.005 * abs(v)) for n in numbers):
            return False
    for e in answer.expressions:
        target = sympy.sympify(e, locals={"x": Symbol("x"), "y": Symbol("y"), "t": Symbol("t")})
        if isinstance(target, list) and target and all(isinstance(r, list) for r in target):
            target = sympy.Matrix(target)  # "[[a, b], [c, d]]" written as plain nested lists
        if isinstance(target, sympy.MatrixBase):  # a matrix or vector answer: same shape, every entry equal
            if not _same_matrix(result, target):
                return False
            continue
        if not any(sympy.simplify(g - target) == 0 for g in got if not isinstance(g, sympy.MatrixBase)):
            return False
    return True
