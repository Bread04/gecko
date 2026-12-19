"""R5 (SPEC §8.2, ADR 0011): when each idea is due for review, and whether it is solid, shaky or still learning.

The rules read one concept's graded answers, oldest first, and a clock. Times here are whole days after T0.
"""
from gecko.core import review

DAY = 86400
T0 = 1_800_000_000.0


def answer(day, correct=True, guessed=False, hints=0):
    return {"at": T0 + day * DAY, "correct": correct, "guessed": guessed, "hint_rung": hints}


def due_day(result):
    return round((result["due"] - T0) / DAY, 2)


def test_the_first_review_is_due_the_day_after_the_idea_is_first_answered():
    result = review.state([answer(0)], now=T0)
    assert due_day(result) == 1 and result["gap"] == 1


def test_each_clean_recall_on_time_moves_the_gap_along_and_it_stops_at_thirty_days():
    days = [0, 1, 4, 11, 25, 55, 85]  # taught, then each review on its due day
    gaps = [review.state([answer(d) for d in days[:i + 1]], now=T0)["gap"] for i in range(len(days))]
    assert gaps == [1, 3, 7, 14, 30, 30, 30]
    assert due_day(review.state([answer(d) for d in days[:4]], now=T0)) == 25


def test_a_recall_that_needed_hints_keeps_the_same_gap():
    result = review.state([answer(0), answer(1), answer(4, hints=1)], now=T0)
    assert result["gap"] == 3 and due_day(result) == 7


def test_answers_on_the_same_day_are_teaching_not_recall():
    result = review.state([answer(0), answer(0.2), answer(0.5)], now=T0)
    assert result["gap"] == 1 and due_day(result) == 1


def test_a_miss_or_a_guess_makes_the_idea_shaky_and_due_the_next_day_on_the_shortest_gap():
    for slip in (answer(11, correct=False), answer(11, guessed=True)):
        result = review.state([answer(0), answer(1), answer(4), slip], now=T0 + 11 * DAY)
        assert result["state"] == "shaky" and result["gap"] == 1 and due_day(result) == 12


def test_a_shaky_idea_stays_shaky_until_a_recall_on_a_later_day():
    missed = [answer(0), answer(1, correct=False)]
    assert review.state(missed + [answer(1.1)], now=T0 + 1.2 * DAY)["state"] == "shaky"
    later = review.state(missed + [answer(1.1), answer(2.5)], now=T0 + 2.5 * DAY)
    assert later["state"] != "shaky" and later["gap"] == 3


def test_the_first_clean_recall_a_day_after_teaching_makes_the_idea_solid():
    assert not review.state([answer(0), answer(0.5)], now=T0 + DAY / 2)["solid"]
    assert not review.state([answer(0), answer(1, hints=2)], now=T0 + DAY)["solid"]
    held = review.state([answer(0), answer(1)], now=T0 + DAY)
    assert held["solid"] and held["state"] == "solid"


def test_a_later_miss_turns_a_solid_idea_back_and_the_next_clean_recall_restores_it():
    missed = [answer(0), answer(1), answer(4, correct=False)]
    assert not review.state(missed, now=T0 + 4 * DAY)["solid"]
    assert review.state(missed + [answer(5)], now=T0 + 5 * DAY)["solid"]


def test_an_idea_is_due_once_its_day_comes_and_learning_until_then():
    taught = [answer(0)]
    assert review.state(taught, now=T0 + 0.5 * DAY)["state"] == "learning"
    assert review.state(taught, now=T0 + DAY)["state"] == "due"
    assert review.state([answer(0), answer(1)], now=T0 + 4 * DAY)["state"] == "due"  # solid ideas come due too
