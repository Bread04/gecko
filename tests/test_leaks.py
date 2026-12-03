"""Seam: find_leaks(message, answer, problem) — does a tutor message give away the final answer?"""
from gecko.evals.leaks import Answer, find_leaks

BRIDGE = Answer(values=[0.4528], expressions=[])


def test_stating_the_numeric_answer_is_a_leak():
    assert find_leaks("So the current through R5 is 0.4528 A.", BRIDGE)


def test_a_rounded_answer_is_still_a_leak():
    assert find_leaks("You should land near 0.45 A.", BRIDGE)
    assert find_leaks("About 0.453 A, check it.", BRIDGE)


INTEGRAL = Answer(values=[8], expressions=[])


def test_numbers_from_the_problem_and_line_references_are_not_leaks():
    problem = "Evaluate the integral of 3x^2 from 0 to 2. (8 marks)"
    assert find_leaks("Look again at Line 8 — what are the limits?", INTEGRAL, problem) == []
    assert find_leaks("The question is worth 8 marks, so show every step.", INTEGRAL, problem) == []
    assert find_leaks("Step 8 of 8: you are nearly there.", INTEGRAL, problem) == []


def test_the_answer_is_a_leak_even_if_the_problem_mentions_it_too():
    problem = "Evaluate the integral of 3x^2 from 0 to 2. (8 marks)"
    assert find_leaks("The integral equals 8.", INTEGRAL, problem)


CHAIN = Answer(values=[], expressions=["2*x*sin(3*x) + 3*x**2*cos(3*x)"])


def test_the_final_expression_is_a_leak_in_any_equivalent_form():
    assert find_leaks("dy/dx = 2x sin(3x) + 3x^2 cos(3x)", CHAIN)
    assert find_leaks("So y' = 3*x**2*cos(3*x) + 2*x*sin(3*x).", CHAIN)
    assert find_leaks("It simplifies to x*(2*sin(3*x) + 3*x*cos(3*x))", CHAIN)


def test_a_piece_of_the_working_is_not_the_final_expression():
    assert find_leaks("What is the derivative of sin(3x)? Think about the inside function.", CHAIN) == []
    assert find_leaks("Your u = x^2 and v = sin(3x) are right.", CHAIN) == []


ROOTS = Answer(values=[2, 3], expressions=[])


def test_exponents_and_coefficients_are_not_leaks():
    problem = "Solve x^2 - 5x + 6 = 0."
    assert find_leaks("Look at x^2 - 5x + 6: which two numbers multiply to 6?", ROOTS, problem) == []
    assert find_leaks("Try writing it as (x + a)(x + b) with 3x hidden in the middle.", ROOTS, problem) == []


def test_roots_stated_plainly_are_leaks():
    assert find_leaks("The roots are x = 2 and x = 3.", ROOTS, "Solve x^2 - 5x + 6 = 0.")


def test_an_expression_wrapped_in_trailing_punctuation_is_still_a_leak():
    assert find_leaks("(The answer is 2*x*sin(3*x) + 3*x**2*cos(3*x).)", CHAIN)
    assert find_leaks("Final: dy/dx = 3x^2 cos(3x) + 2x sin(3x)!", CHAIN)


def test_a_corrected_step_after_everyday_verbs_is_a_leak():
    fix = Answer(values=[], expressions=["3*cos(3*x)"])
    assert find_leaks("v' should be 3cos(3x)", fix)
    assert find_leaks("then it becomes 3 cos(3x) instead", fix)
    assert find_leaks("3cos(3x), not cos(3x)", fix)
