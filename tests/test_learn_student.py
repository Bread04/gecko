"""Seam: LearnStudent.reply(message), and the answer key a tutor puts on a card for it.

The scripted Learn student used to say "OK." to every teaching card, so no check was ever passed or
missed and the R3b helpers (ADR 0010) never had anything to act on. It now answers teaching cards from
the card's answer key: it misses the first `slips` of them, then answers right.
"""
import pytest

from gecko.evals.cases import CaseError, parse_case
from gecko.evals.protocol import Card, TutorMessage
from gecko.evals.students import DONT_KNOW, KNOW, LearnStudent

CHOICES = ["f'(g(x)) g'(x)", "f'(x) g'(x)", "f'(g(x))"]
RIGHT = CHOICES[0]


def case(**student):
    return parse_case({"id": "t", "kind": "learn", "subject": "maths", "goal": "Use the chain rule.",
                       "concepts": ["power-rule", "chain-rule"],
                       "student": {"knows": ["power-rule"], "gap": "chain-rule", **student}})


def check(key=RIGHT, kind="check", choices=CHOICES):
    return TutorMessage(card=Card(kind=kind, prompt="Which is the derivative of f(g(x))?", choices=choices,
                                  key=key))


def test_probes_are_answered_as_before():
    s = LearnStudent(case())
    assert s.reply(TutorMessage(card=Card(kind="probe", prompt="?", concept="power-rule"))) == KNOW
    assert s.reply(TutorMessage(card=Card(kind="probe", prompt="?", concept="chain-rule"))) == DONT_KNOW


def test_the_first_teaching_check_is_missed_with_a_wrong_choice_then_the_rest_are_right():
    s = LearnStudent(case())
    first, second, third = (s.reply(check()) for _ in range(3))
    assert first.startswith("Answer: f'(x) g'(x)")  # a wrong choice the tutor can grade, not "I don't know"
    assert second.startswith(f"Answer: {RIGHT} (confidence") and third == second


def test_slips_sets_how_many_teaching_checks_are_missed():
    s = LearnStudent(case(slips=0))
    assert s.reply(check()).startswith(f"Answer: {RIGHT}")


def test_a_misconception_is_missed_surely_so_the_tutor_can_name_it():
    s = LearnStudent(case(misconception="thinks you multiply the plain derivatives"))
    assert "(confidence 80%)" in s.reply(check())


def test_a_free_answer_card_gets_the_model_answer_in_the_students_words():
    s = LearnStudent(case(slips=0))
    reply = s.reply(check(key="Multiply the outer rate by the inner rate.", kind="explain", choices=[]))
    assert reply == "My thinking: Multiply the outer rate by the inner rate."


def test_a_missed_free_answer_card_is_i_dont_know():
    s = LearnStudent(case())
    assert s.reply(check(key="Multiply the rates.", kind="recall", choices=[])) == DONT_KNOW


def test_a_card_without_a_key_is_answered_ok_as_before():
    s = LearnStudent(case())
    assert s.reply(check(key="")) == "OK."


def test_slips_must_be_a_whole_number_of_cards():
    with pytest.raises(CaseError):
        case(slips=-1)


def test_the_key_is_never_part_of_what_the_student_can_read():
    assert RIGHT not in TutorMessage(card=Card(kind="check", prompt="Which?", choices=[], key=RIGHT)).visible_text()
