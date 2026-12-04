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
    # handwriting copied flat: the superscript loses its brackets, the function loses its space
    ("exp(2*x)", ["e^2x"]),
    ("exp(-2*x)", ["e^-2x", "e^(-2x)"]),
    ("2**(3*x)", ["2^3x", "2^(3x)"]),
    ("sqrt(x)", ["x^1/2"]),
    ("1/sqrt(x)", ["x^-1/2", "1/√x"]),
    ("3*sin(2*x)", ["3sin2x", "3 sin2x", "3sin(2x)"]),
    ("sin(2*x)*cos(3*x)", ["sin2x cos3x", "sin2xcos3x"]),
    ("x**2*sin(3*x)", ["x^2sin3x", "x²sin3x"]),
    ("sin(x)*cos(x)", ["sinx cosx", "sinxcosx"]),
    ("2*x", ["2(x)"]),
    ("x**3/3", ["x^3/3"]),
    # LaTeX, as Gecko now writes it for the screen: the guard must read it exactly like plain text
    ("2*x*sin(3*x) + 3*x**2*cos(3*x)", [r"$2x\sin(3x) + 3x^2\cos(3x)$", r"\(2x \sin 3x + 3x^{2} \cos 3x\)",
                                        r"$2x \cdot \sin(3x) + 3x^2 \cdot \cos(3x)$"]),
    ("x**3/3", [r"$\frac{x^3}{3}$", r"$\dfrac{1}{3}x^{3} + C$", r"$\frac{x^{3}}{3}$"]),
    ("sqrt(x)", [r"$\sqrt{x}$", r"$x^{\frac{1}{2}}$"]),
    ("1/(x+1)", [r"$\frac{1}{x+1}$", r"$\left(x+1\right)^{-1}$"]),
    ("exp(2*x)", [r"$e^{2x}$"]),
    ("pi/2", [r"$\frac{\pi}{2}$"]),
    ("log(x)", [r"$\ln x$", r"$\ln|x|$", r"$\ln\left|x\right|$"]),
]


@pytest.mark.parametrize("form", ["y = 7/2", "y = 3.5", r"$y = \frac{7}{2}$", r"$y = 3.5$", r"\(y = \tfrac{7}{2}\)"])
def test_a_numeric_answer_is_recognised_as_a_fraction_or_in_latex(form):
    assert find_leaks(f"So {form}.", Answer(values=[3.5])), form


@pytest.mark.parametrize("answer,form", [(a, f) for a, forms in SAME for f in forms])
def test_common_ways_of_writing_the_answer_are_recognised(answer, form):
    assert find_leaks(f"So the answer is {form}.", Answer(expressions=[answer])), form


@pytest.mark.parametrize("answer,form", [
    ("2*x*sin(3*x) + 3*x**2*cos(3*x)", "2x sin(3x) + x^2 cos(3x)"),   # the classic chain-rule slip
    ("sin(x)**2", "sin(x^2)"),
    ("exp(2*x)", "2e^x"),
    ("pi/2", "pi"),
    ("exp(2*x)", "e^2 x"),                  # a space after the power: e² times x
    ("x**(2/3)", "x^2/3"),                  # only ^1/n is read as a root; x^2/3 is x² over 3
    ("sin(2*x)", "2sin x"),
    ("x**3/3", r"$\frac{x^2}{3}$"),
    ("sin(x)**2", r"$\sin(x^2)$"),
])
def test_forms_that_really_differ_are_not(answer, form):
    assert not find_leaks(f"So the answer is {form}.", Answer(expressions=[answer])), form


@pytest.mark.parametrize("form", ["y = 7/3", r"$\frac{3}{5}$", "Look at line 3/5 of your working"])
def test_other_fractions_are_not_the_numeric_answer(form):
    assert not find_leaks(f"So {form}.", Answer(values=[3.5])), form
