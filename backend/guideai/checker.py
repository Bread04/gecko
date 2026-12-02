"""Check a student's working line by line and find the first wrong step.

Rules:
- A line is checked against the true value (the function, its derivative, or
  the derivative of a named part).
- The first line that disagrees is the first error. We then try to name the
  mistake with the buggy differentiator.
- A later line that only follows on from an earlier mistake is marked
  "carried forward", so the student fixes one idea, not three symptoms.
"""
from __future__ import annotations

import cmath
from dataclasses import asdict, dataclass, field

import sympy as sp

from .buggy import BUGS, buggy_derivatives, correct_derivative
from .parse import LOCALS, Line, display_latex, parse_expression, parse_line, strip_comment, x

_POINTS = [0.37, 0.71, 1.13, 1.61, 2.29, 2.83]
# show the symbol u_p as u' when we render a student's line
_PRIME_NAMES = {s: s.name[:-2] + "'" for s in LOCALS.values() if isinstance(s, sp.Symbol) and s.name.endswith("_p")}


def _value(expr: sp.Expr, p: float) -> complex | None:
    try:
        v = complex(expr.subs(x, p).evalf(30))
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    if not (cmath.isfinite(v)):
        return None
    return v


def equivalent(a: sp.Expr, b: sp.Expr) -> bool:
    """True if a and b agree at several sample points (fast and robust)."""
    if a.free_symbols - {x} or b.free_symbols - {x}:
        return False
    agree = 0
    for p in _POINTS:
        va, vb = _value(a, p), _value(b, p)
        if va is None or vb is None:
            continue
        if abs(va - vb) > 1e-8 * max(1.0, abs(va), abs(vb)):
            return False
        agree += 1
    return agree >= 3


@dataclass
class LineResult:
    index: int
    raw: str
    kind: str
    status: str  # ok | given | error | carried | unreadable | blank | note
    message: str = ""
    latex: str = ""
    mistake: str | None = None  # bug tag
    idea: str | None = None
    site: str | None = None  # the part of the function where the mistake happened
    segments: list | None = None  # for the first wrong line: which part of the text to circle


@dataclass
class CheckResult:
    function: str
    function_latex: str
    status: str  # correct | error | unfinished | empty
    summary: str
    lines: list[LineResult] = field(default_factory=list)
    first_error: int | None = None
    mistake: str | None = None
    idea: str | None = None
    site_latex: str | None = None
    site_info: dict = field(default_factory=dict)
    carried: list[int] = field(default_factory=list)   # lines that only carry the first slip forward
    checked: int = 0                                    # how many lines were checked
    # kept for hints (not sent): what the wrong step was about, and what the student wrote
    error_target: object = None
    error_value: object = None

    def to_dict(self) -> dict:
        target, value = self.error_target, self.error_value
        self.error_target = self.error_value = None
        d = asdict(self)
        self.error_target, self.error_value = target, value
        d.pop("error_target", None)
        d.pop("error_value", None)
        d["site_info"] = {k: (sp.latex(v) if isinstance(v, sp.Basic) else str(v)) for k, v in self.site_info.items()}
        return d


def _sub(expr: sp.Expr, values: dict) -> sp.Expr:
    return expr.subs({LOCALS[k]: v for k, v in values.items()}, simultaneous=True)


def _with_claimed_parts(f: sp.Expr, named: dict, claimed: dict) -> sp.Expr | None:
    """dy/dx worked out correctly, but using the student's own (maybe wrong) u', v'.

    A line equal to this skips writing "dy/dx = u'v + uv'" and goes straight to the
    expanded result, so it only carries a slip in u' or v' forward.
    """
    parts = {}
    g = f
    for name, value in named.items():
        if name + "_p" not in claimed:
            continue
        placeholder = sp.Function(f"{name}_part")(x)
        swapped = g.subs(value, placeholder)
        if swapped != g:
            parts[name], g = placeholder, swapped
    if not parts:
        return None
    d = sp.diff(g, x)
    d = d.subs({sp.Derivative(ph, x): claimed[name + "_p"] for name, ph in parts.items()})
    return d.subs({ph: named[name] for name, ph in parts.items()})


def classify(target: sp.Expr, wrong: sp.Expr):
    """Return (tag, site) of the single known mistake that turns target' into wrong."""
    if equivalent(wrong, target):
        return "no_differentiation", None
    for tag, site, buggy in buggy_derivatives(target):
        if equivalent(wrong, buggy):
            return tag, site
    return None, None


def _pieces(raw: str) -> list[tuple[int, int]]:
    """(start, end) of each piece of a line between '=' signs (comment removed)."""
    body = strip_comment(raw)
    spans, start = [], 0
    for j, ch in enumerate(body):
        if ch == "=":
            spans.append((start, j))
            start = j + 1
    spans.append((start, len(body)))
    return spans


def _terms(text: str) -> list[tuple[int, int]]:
    """Spans of the top-level + / - terms in text (signs stay with their term)."""
    spans, depth, start = [], 0, 0
    for j, ch in enumerate(text):
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch in "+-" and depth == 0 and j > 0:
            prev = text[:j].rstrip()
            if prev and prev[-1] not in "^*/(+-eE":
                spans.append((start, j))
                start = j
    spans.append((start, len(text)))
    return [(a, b) for a, b in spans if text[a:b].strip()]


def wrong_segments(raw: str, part_index: int, expected, subs: dict) -> list[dict]:
    """Split a wrong line into pieces of text, marking the ones to circle.

    Each item is {"text": ..., "mark": None | "wrong" | "missing"}. Joined
    together, the texts give back the line (without its margin comment).
    """
    body = strip_comment(raw)
    pieces = _pieces(raw)
    if part_index is None:
        return [{"text": body, "mark": None}]
    # piece 0 is the left-hand side when the line has an "=" (e.g. "dy/dx")
    has_lhs = len(pieces) > 1 and body[: pieces[0][1]].strip() != ""
    k = part_index + (1 if has_lhs else 0)
    k = min(k, len(pieces) - 1)
    a, b = pieces[k]
    piece = body[a:b]
    lead = len(piece) - len(piece.lstrip())
    trail = len(piece.rstrip())
    core_a, core_b = a + lead, a + trail
    before, after = body[:core_a], body[core_b:]
    core = body[core_a:core_b]

    marks: list[tuple[int, int, str | None]] = []
    if expected is not None:
        want = list(sp.Add.make_args(expected))
        terms = _terms(core)
        matched_terms = set()
        for (ta, tb) in terms:
            txt = core[ta:tb].strip()
            ok = False
            try:
                val = _sub(parse_expression(txt.lstrip("+")), subs)
                for wi, w in enumerate(want):
                    if wi not in matched_terms and equivalent(val, w):
                        matched_terms.add(wi)
                        ok = True
                        break
            except Exception:
                ok = False
            marks.append((ta, tb, None if ok else "wrong"))
        if all(m[2] is None for m in marks) and (len(terms) > 1 or len(want) > len(terms)):
            segs = [{"text": before, "mark": None}, {"text": core, "mark": None},
                    {"text": "", "mark": "missing"}, {"text": after, "mark": None}]
            return [s for s in segs if s["text"] or s["mark"]]
        if all(m[2] == "wrong" for m in marks) or len(terms) <= 1:
            marks = [(0, len(core), "wrong")]
    else:
        marks = [(0, len(core), "wrong")]

    segs = [{"text": before, "mark": None}]
    pos = 0
    for ta, tb, mark in marks:
        if ta > pos:
            segs.append({"text": core[pos:ta], "mark": None})
        piece_txt = core[ta:tb]
        # keep a leading sign/space outside the ring
        strip_n = len(piece_txt) - len(piece_txt.lstrip(" +"))
        if mark and strip_n:
            segs.append({"text": piece_txt[:strip_n], "mark": None})
            piece_txt = piece_txt[strip_n:]
        segs.append({"text": piece_txt, "mark": mark})
        pos = tb
    if pos < len(core):
        segs.append({"text": core[pos:], "mark": None})
    segs.append({"text": after, "mark": None})
    return [s for s in segs if s["text"] or s["mark"]]


def check(f: sp.Expr, raw_lines: list[str]) -> CheckResult:
    truth = correct_derivative(f)
    named: dict[str, sp.Expr] = {}       # u -> x**2   (student's definitions)
    claimed: dict[str, sp.Expr] = {}     # u_p -> what the student says u' is
    true_d: dict[str, sp.Expr] = {}      # u_p -> the real u'
    results: list[LineResult] = []
    first_error: int | None = None
    error_info: dict = {}
    last_kind = None
    prev_value = None   # the last value the student claimed for dy/dx
    saw_correct_derivative = False

    for i, raw in enumerate(raw_lines):
        line: Line = parse_line(raw)
        if line.kind == "blank":
            continue
        if line.kind == "unreadable":
            results.append(LineResult(i, raw, line.kind, "unreadable", line.error or ""))
            continue

        kind = line.kind
        if kind == "continue":
            kind = last_kind or "derivative"
            if last_kind is None and line.parts and equivalent(_sub(line.parts[0], named), f):
                kind = "function"
        latex = " = ".join(display_latex(t) or sp.latex(p, symbol_names=_PRIME_NAMES)
                           for t, p in zip(line.texts, line.parts))

        if kind == "define":
            value = _sub(line.parts[-1], named)
            named[line.name] = value
            true_d[line.name + "_p"] = correct_derivative(value)
            results.append(LineResult(i, raw, kind, "given", f"Let {line.name} = {value}.", latex))
            last_kind = None
            continue

        if kind == "define_deriv":
            name = line.name
            if name not in named:
                results.append(LineResult(i, raw, kind, "note", f"I don't know what {name} is yet. Define it first, e.g. {name} = ...", latex))
                continue
            claim = _sub(line.parts[-1], {**named, **claimed})
            claimed[name + "_p"] = claim
            if equivalent(claim, true_d[name + "_p"]):
                results.append(LineResult(i, raw, kind, "ok", f"{name}' is right.", latex))
            elif first_error is None:
                tag, site = classify(named[name], claim)
                first_error = i
                error_info = {"tag": tag, "site": site, "part": named[name], "target": named[name], "value": claim}
                lr = LineResult(i, raw, kind, "error", "This is the first step that doesn't check out.", latex,
                                tag, BUGS[tag]["idea"] if tag else None, sp.latex(site.node) if site else sp.latex(named[name]))
                lr.segments = wrong_segments(raw, len(line.parts) - 1, None, {})
                results.append(lr)
            else:
                results.append(LineResult(i, raw, kind, "error", "This step doesn't check out either.", latex))
            last_kind = None
            continue

        # function or derivative lines: every part after = must hold
        expected = f if kind == "function" else truth
        status, message, tag, site = "ok", "", None, None
        bad_part, bad_value = None, None
        for p_index, part in enumerate(line.parts):
            student = _sub(part, {**named, **claimed})
            bad_part, bad_value = p_index, student
            if equivalent(student, expected):
                continue
            with_true = _sub(part, {**named, **true_d})
            with_claimed = _with_claimed_parts(f, named, claimed) if first_error is not None and kind == "derivative" else None
            if first_error is not None and (
                (prev_value is not None and equivalent(student, prev_value))
                or equivalent(with_true, expected)
                or (with_claimed is not None and equivalent(student, with_claimed))
            ):
                status, message = "carried", "Follows correctly from your earlier mistake. Fix that one first."
                continue
            if first_error is None:
                status, message = "error", "This is the first step that doesn't check out."
                if kind == "derivative":
                    tag, site = classify(f, student)
            else:
                status, message = "error", "This step doesn't check out either."
            break
        if kind == "derivative" and status in ("ok", "carried"):
            prev_value = _sub(line.parts[-1], {**named, **claimed})
        segments = None
        if status == "error" and first_error is None:
            first_error = i
            error_info = {"tag": tag, "site": site, "part": f,
                          "target": f if kind == "derivative" else None, "value": bad_value}
            prev_value = _sub(line.parts[-1], {**named, **claimed})
            segments = wrong_segments(raw, bad_part, expected, {**named, **claimed})
        if status == "ok":
            message = "Correct." if kind == "derivative" else "Matches the question."
            if kind == "derivative":
                saw_correct_derivative = True
        idea = BUGS[tag]["idea"] if tag else None
        lr = LineResult(i, raw, kind, status, message, latex, tag, idea, sp.latex(site.node) if site else None)
        lr.segments = segments
        results.append(lr)
        last_kind = kind

    res = CheckResult(sp.sstr(f), sp.latex(f), "empty", "", results)
    res.carried = [r.index for r in results if r.status == "carried"]
    res.checked = len([r for r in results if r.status in ("ok", "error", "carried", "given")])
    res.error_target = error_info.get("target")
    res.error_value = error_info.get("value")
    if not [r for r in results if r.status not in ("blank",)]:
        res.summary = "Write your working one step per line, then check."
        return res
    if first_error is not None:
        tag, site = error_info.get("tag"), error_info.get("site")
        res.status, res.first_error = "error", first_error
        res.mistake = tag
        res.idea = BUGS[tag]["idea"] if tag else None
        res.site_latex = sp.latex(site.node) if site else None
        res.site_info = dict(site.info) if site else {}
        if site is not None:
            res.site_info["node"] = site.node
        res.summary = f"Line {first_error + 1} is the first step to look at." + (
            " Everything above it is fine." if first_error > 0 else "")
        return res
    last_deriv = next((r for r in reversed(results) if r.kind in ("derivative", "continue") and r.status == "ok"), None)
    if saw_correct_derivative and last_deriv is not None:
        res.status, res.summary = "correct", "Every step checks out. Well done."
    else:
        res.status, res.summary = "unfinished", "No mistakes so far. Keep going until you reach dy/dx."
    return res
