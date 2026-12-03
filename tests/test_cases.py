"""Seam: the test set itself — every case loads, is well-formed, and its answer is true.

Expected answers are re-derived independently with SymPy (calculus, algebra) or a nodal
circuit solve, so a typo in a case's answer fails here instead of silently mis-scoring tutors.
"""
import pytest

from gecko.evals.cases import CaseError, load_cases, parse_case
from gecko.evals.verify import derive, matches_answer

CASES = load_cases()
VERIFIABLE = [c for c in CASES if c.verify]


def test_the_test_set_covers_every_kind_with_unique_ids():
    kinds = {c.kind for c in CASES}
    assert kinds == {"check", "guide", "learn", "practise", "conversation"}
    ids = [c.id for c in CASES]
    assert len(ids) == len(set(ids))
    assert len(CASES) >= 60


def test_check_cases_cover_both_subjects_and_include_clean_work():
    checks = [c for c in CASES if c.kind == "check"]
    assert {c.subject for c in checks} == {"maths", "physics"}
    assert any(c.first_error is None for c in checks)  # clean work: nothing to flag
    assert any(c.first_error is not None for c in checks)


def test_first_error_is_the_first_line_labelled_error():
    case = parse_case(
        {
            "id": "t1", "kind": "check", "subject": "maths", "problem": "Expand (x+1)^2.",
            "answer": {"expressions": ["x**2 + 2*x + 1"]},
            "work": [
                {"text": "(x+1)^2", "label": "given"},
                {"text": "= x^2 + 1", "label": "error", "slip": "missing 2x"},
                {"text": "= x^2 + 1", "label": "carried"},
            ],
        }
    )
    assert case.first_error == 1


@pytest.mark.parametrize(
    "broken",
    [
        {"id": "b1", "kind": "check", "subject": "maths", "problem": "p", "work": [{"text": "x", "label": "ok"}]},
        {"id": "b2", "kind": "check", "subject": "maths", "problem": "p", "answer": {"values": [1]},
         "work": [{"text": "x", "label": "wrongish"}]},
        {"id": "b3", "kind": "riddle", "subject": "maths", "problem": "p", "answer": {"values": [1]}},
        {"id": "b4", "kind": "learn", "subject": "maths", "goal": "g", "concepts": ["a"],
         "student": {"knows": [], "gap": "not-a-concept"}},
    ],
    ids=["no-answer", "bad-label", "bad-kind", "gap-not-in-concepts"],
)
def test_malformed_cases_are_rejected(broken):
    with pytest.raises(CaseError):
        parse_case(broken)


@pytest.mark.parametrize("case", VERIFIABLE, ids=[c.id for c in VERIFIABLE])
def test_every_answer_is_rederived_independently(case):
    assert matches_answer(derive(case.verify), case.answer), case.verify


def test_most_answers_are_independently_verified():
    with_answers = [c for c in CASES if c.answer and (c.answer.values or c.answer.expressions)]
    assert len(VERIFIABLE) / len(with_answers) >= 0.9
