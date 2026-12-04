"""Seam: find_leaks(message, answer) again, for the ways students and tutors actually write maths.

The same reader decides whether a student's line is their answer, judges a marked line, and catches a
tutor leak, so each form here must be recognised as the answer. Forms that genuinely differ must not be.
"""
import pytest

from gecko.evals.leaks import Answer, find_leaks

SAME = [
    ("2*x*sin(3*x) + 3*x**2*cos(3*x)", [
        "2x sin(3x) + 3x^2 cos(3x)", "2x sin 3x + 3x² cos 3x", "2xsin(3x)+3x^2cos(3x)",
        "2x·sin(3x) + 3x²·cos(3x)", "3x^2cos(3x) + 2xsin(3x)", "x(2sin(3x) + 3xcos(3x))",
        "2x × sin(3x) + 3x^{2} cos(3x)", "2x*sin(3x) + 3x**2*cos(3x)"]),
    ("sqrt(x)", ["√x", "√(x)", "x^(1/2)", "x^0.5", "sqrt x"]),
    ("log(x)", ["ln x", "ln(x)", "ln|x|"]),
    ("x**3/3", ["x³/3", "(1/3)x^3", "⅓x³", "x^3 / 3"]),
    ("pi/2", ["π/2", "pi/2"]),
    ("exp(2*x)", ["e^(2x)", "e^{2x}", "exp(2x)", "e²ˣ"]),
    ("1/(x+1)", ["(x+1)^-1", "(x+1)⁻¹", "1/(x + 1)"]),
    ("sin(x)**2", ["sin^2 x", "sin²x", "sin^2(x)", "(sin x)^2"]),
]


@pytest.mark.parametrize("answer,form", [(a, f) for a, forms in SAME for f in forms])
def test_common_ways_of_writing_the_answer_are_recognised(answer, form):
    assert find_leaks(f"So the answer is {form}.", Answer(expressions=[answer])), form


@pytest.mark.parametrize("answer,form", [
    ("2*x*sin(3*x) + 3*x**2*cos(3*x)", "2x sin(3x) + x^2 cos(3x)"),   # the classic chain-rule slip
    ("sin(x)**2", "sin(x^2)"),
    ("exp(2*x)", "2e^x"),
    ("pi/2", "pi"),
])
def test_forms_that_really_differ_are_not(answer, form):
    assert not find_leaks(f"So the answer is {form}.", Answer(expressions=[answer])), form
