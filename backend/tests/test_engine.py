"""Engine tests on realistic student mistakes.

Each case is a line of working a real student might write, and what GUIDEAi
must conclude about it. Add your classmates' real wrong working here.
"""
import pytest
import sympy as sp

from guideai.ai import parse_reply
from guideai.buggy import correct_derivative
from guideai.checker import check, equivalent
from guideai.hints import forbidden_answers, hint, leaks, nudge
from guideai.parse import parse_expression, parse_function, x
from guideai.problems import FAMILIES, bank, similar

# (question, working, expected status, first error line, expected mistake tag)
CASES = [
    ("y = x^2 sin(3x)", ["dy/dx = 2x sin(3x) + 3x^2 cos(3x)"], "correct", None, None),
    ("y = x^2 sin(3x)", ["dy/dx = 2x sin(3x) + x^2 cos(3x)"], "error", 0, "chain_forgot"),
    ("y = x^2 sin(3x)", ["dy/dx = 2x * 3cos(3x)"], "error", 0, "product_of_derivs"),
    ("y = x^2 sin(3x)", ["dy/dx = 2x sin(3x)"], "error", 0, "product_missing_term"),
    ("y = x^2 sin(3x)", ["dy/dx = x^2 sin(3x)"], "error", 0, "no_differentiation"),
    ("y = (2x+1)^5", ["dy/dx = 5(2x+1)^4"], "error", 0, "chain_forgot"),
    ("y = (2x+1)^5", ["dy/dx = 5(2x+1)^5 * 2"], "error", 0, "power_no_reduce"),
    ("y = (2x+1)^5", ["dy/dx = 10(2x+1)^4"], "correct", None, None),
    ("y = (x^2+1)/(x-3)", ["dy/dx = (x^2+1 - 2x(x-3))/(x-3)^2"], "error", 0, "quotient_sign"),
    ("y = (x^2+1)/(x-3)", ["dy/dx = (2x(x-3) - (x^2+1))/(x-3)"], "error", 0, "quotient_no_square"),
    ("y = (x^2+1)/(x-3)", ["dy/dx = (2x(x-3) - (x^2+1))/(x-3)^2", "= (x^2 - 6x - 1)/(x-3)^2"], "correct", None, None),
    ("y = e^(4x) cos x", ["dy/dx = 4e^(4x) cos x + e^(4x) sin x"], "error", 0, "trig_sign"),
    ("y = ln(x^2+1)", ["dy/dx = 1/(x^2+1)"], "error", 0, "log_no_inner"),
    ("y = ln(x^2+1)", ["dy/dx = 2x/(x^2+1)"], "correct", None, None),
    ("y = 2^(3x)", ["dy/dx = 3*2^(3x)"], "error", 0, "exp_forgot_ln"),
    ("y = e^(3x)", ["dy/dx = 3x e^(3x - 1)"], "error", 0, "exp_power_rule"),
    ("y = (sin(x))^2", ["dy/dx = 2 sin x cos x"], "correct", None, None),
    ("y = sqrt(x^2+4)", ["dy/dx = x/sqrt(x^2+4)"], "correct", None, None),
    ("y = x^3 e^(2x)", ["dy/dx = 3x^2 e^(2x) + 2x^3 e^(2x)"], "correct", None, None),
]


@pytest.mark.parametrize("question,working,status,line,tag", CASES)
def test_cases(question, working, status, line, tag):
    r = check(parse_function(question), working)
    assert r.status == status
    assert r.first_error == line
    assert r.mistake == tag


def test_named_parts_and_carried_errors():
    f = parse_function("y = x^2 sin(3x)")
    r = check(f, ["u = x^2", "v = sin(3x)", "u' = 2x", "v' = cos(3x)", "dy/dx = u'v + uv'",
                  "= 2x sin(3x) + x^2 cos(3x)"])
    assert [l.status for l in r.lines] == ["given", "given", "ok", "error", "carried", "carried"]
    assert r.first_error == 3 and r.mistake == "chain_forgot"


def test_slip_in_a_named_part_is_carried_without_the_rule_line():
    # the student skips "dy/dx = u'v + uv'" and writes the expanded result straight away
    f = parse_function("y = x^2 sin(3x)")
    r = check(f, ["u = x^2", "v = sin(3x)", "u' = 2x", "v' = cos(3x)",
                  "dy/dx = 2x sin(3x) + x^2 cos(3x)", "dy/dx = x(2 sin(3x) + x cos(3x))"])
    assert [l.status for l in r.lines] == ["given", "given", "ok", "error", "carried", "carried"]
    assert r.carried == [4, 5]
    # a line that is wrong for another reason is still an error
    r = check(f, ["u = x^2", "v = sin(3x)", "u' = 2x", "v' = cos(3x)", "dy/dx = 2x sin(3x) + x^2 sin(3x)"])
    assert r.lines[-1].status == "error"


def test_fixed_working_is_correct():
    f = parse_function("y = x^2 sin(3x)")
    r = check(f, ["u = x^2", "v = sin(3x)", "u' = 2x", "v' = 3cos(3x)", "dy/dx = u'v + uv'"])
    assert r.status == "correct"


def test_unfinished_and_unreadable():
    f = parse_function("y = x^2 sin(3x)")
    assert check(f, ["u = x^2", "v = sin(3x)"]).status == "unfinished"
    r = check(f, ["dy/dx = ???", "dy/dx = 2x sin(3x) + 3x^2 cos(3x)"])
    assert r.lines[0].status == "unreadable" and r.status == "correct"


@pytest.mark.parametrize("text", ["2xsin(3x)", "2x sin 3x", "x^2cos(x)", "sin^2(x)", "e^(2x)sin x", "2x·sin(3x)"])
def test_parser_reads_common_styles(text):
    parse_expression(text)


@pytest.mark.parametrize("question,working", [(q, w) for q, w, s, *_ in CASES if s == "error"])
def test_no_hint_ever_leaks_the_answer(question, working):
    f = parse_function(question)
    r = check(f, working)
    bad = forbidden_answers(f, r)
    for level in range(1, 6):
        h = hint(f, r, level)
        assert not leaks(h["text"], bad), (level, h["text"])
        for c in h.get("choices", []):
            assert not leaks(c["label"] + " " + c["feedback"], bad)
    assert not leaks(nudge(r)["text"], bad)


def test_guard_catches_a_leak():
    f = parse_function("y = x^2 sin(3x)")
    r = check(f, ["dy/dx = 2x sin(3x)"])
    assert leaks(r"So \(\frac{dy}{dx} = 2x\sin{\left(3 x \right)} + 3 x^{2} \cos{\left(3 x \right)}\)", forbidden_answers(f, r))
    assert not leaks(r"Compare with \(\cos(5x)\).", forbidden_answers(f, r))


def test_hint_ladder_follows_the_design_order():
    f = parse_function("y = x^2 sin(3x)")
    r = check(f, ["u = x^2", "v = sin(3x)", "u' = 2x", "v' = cos(3x)", "dy/dx = u'v + uv'"])
    n = nudge(r)
    assert n["text"].startswith("Line 4:") and "carries this slip forward" in n["sub"]
    h1 = hint(f, r, 1)
    assert h1["title"] == "a question" and sum(c["correct"] is True for c in h1["choices"]) == 1
    assert "Chain rule" in hint(f, r, 2)["text"]
    h3 = hint(f, r, 3)
    assert h3["circle"] and "?" in h3["text"]
    h4 = hint(f, r, 4)
    assert len(h4["visual"]["x"]) > 50 and len(h4["visual"]["true_slope"]) == len(h4["visual"]["their_slope"])
    assert "cos(5x)" in hint(f, r, 5)["text"]


def test_ring_lands_on_the_wrong_part():
    f = parse_function("y = x^2 sin(3x)")
    segs = check(f, ["dy/dx = 2x sin(3x) + x^2 cos(3x)"]).lines[0].segments
    assert [s["text"] for s in segs if s["mark"] == "wrong"] == ["x^2 cos(3x)"]
    assert "".join(s["text"] for s in segs) == "dy/dx = 2x sin(3x) + x^2 cos(3x)"
    segs = check(f, ["dy/dx = 2x sin(3x)"]).lines[0].segments
    assert [s["mark"] for s in segs if s["mark"]] == ["missing"]
    segs = check(f, ["u = x^2", "v = sin(3x)", "v' = cos(3x)  <- check this"]).lines[2].segments
    assert [s["text"] for s in segs if s["mark"] == "wrong"] == ["cos(3x)"]


def test_margin_comments_are_ignored():
    f = parse_function("y = x^2 sin(3x)")
    assert check(f, ["dy/dx = 2x sin(3x) + 3x^2 cos(3x)  <- product rule!"]).status == "correct"


def test_stuck_at_start_gets_a_shape_question():
    for text, right in [("y = x^2 sin(3x)", "A product of two parts"), ("y = (x^2+1)/(x-3)", "A fraction"),
                        ("y = (2x+1)^5", "A function inside a function")]:
        f = parse_function(text)
        h = hint(f, check(f, []), 1)
        assert h["text"].startswith("That's okay") and [c["label"] for c in h["choices"] if c["correct"]] == [right]


def test_rule_by_rule_derivative_matches_sympy():
    for p in bank():
        f = parse_function(p["text"])
        assert equivalent(correct_derivative(f), sp.diff(f, x)), p
    for fam in FAMILIES:
        for seed in range(20):
            f = parse_function(similar(fam, seed=seed)["text"])
            assert equivalent(correct_derivative(f), sp.diff(f, x))


def test_transcription_reply_parsing():
    reply = 'Here you go:\n{"problem": "y = x^2 sin(3x)", "lines": [{"text": "dy/dx = 2x sin(3x)", "box": [0.1, 0.2, 0.6, 0.25]}, "= done"]}'
    d = parse_reply(reply)
    assert d["problem"] == "y = x^2 sin(3x)"
    assert d["lines"][0]["box"] == [0.1, 0.2, 0.6, 0.25] and d["lines"][1]["box"] is None
