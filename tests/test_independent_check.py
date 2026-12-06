"""The card checker (SPEC R3b): before a card the maths checker cannot confirm reaches the student, a second
model call solves it on its own, without being told the author's answer. A card it cannot agree with goes back.

Live (app-52bc6405): "told the card is one of A, B, C, E, how many outcomes?" offered 3, 6, 2 and 1, with 3
marked right. Nothing could check a worded card, so the student was marked right for a wrong answer.
"""
from gecko.core.card_check import checker_view
from gecko.core.tutor import GeckoTutor

from scripted_model import ScriptedModel, reply

LEARN = {"id": "l1", "kind": "learn", "subject": "maths", "goal": "Understand conditional probability.",
         "concepts": ["conditioning"]}
PROMPT = ("Six cards are labelled A to F. You draw one at random and are told its letter is one of A, B, C, E. "
          "How many equally likely outcomes do you now count over?")
BROKEN = ["3 outcomes: B, C, E", "6 outcomes: A to F", "2 outcomes: A and E", "1 outcome: E"]
FIXED = ["4 outcomes: A, B, C, E", "6 outcomes: A to F", "2 outcomes: A and E", "1 outcome: E"]


def card(choices, answer=None, prompt=PROMPT, **extra):
    return ("ask", {"kind": "probe", "prompt": prompt, "choices": list(choices), "answer": answer or choices[0],
                    "concept": "conditioning", **extra})


def pick(choice_text, view_choices, working="I counted the letters I was told about."):
    """The checker's reply: the choice it worked out, by its number in the order it was shown."""
    return reply(("pick", {"working": working, "verdict": "one", "choice": view_choices.index(choice_text) + 1}))


def shown_choices(checker, n=-1) -> list[str]:
    """The choices in the order the checker saw them (numbered lines of its last request)."""
    text = checker.requests[n]["messages"][-1]["content"]
    return [line.split(". ", 1)[1] for line in text.splitlines() if line[:1].isdigit() and ". " in line]


def run(tmp_path, author, checker_replies):
    model = ScriptedModel([reply(c) for c in author])
    checker = ScriptedModel([])
    tutor = GeckoTutor(model, data_dir=tmp_path, card_checker=checker)

    def respond(system, messages, tools):  # answer from the choices as actually shown
        checker.requests.append({"system": system, "messages": [dict(m) for m in messages], "tools": tools})
        return checker_replies.pop(0)(shown_choices(checker))
    checker.complete = respond
    msg = tutor.open(LEARN).send(None)
    return msg, model, checker


def test_the_checker_never_sees_which_choice_the_author_marked_right():
    a = checker_view(card(FIXED)[1], {})
    b = checker_view(card(FIXED, answer=FIXED[2])[1], {})
    assert a == b and "4 outcomes: A, B, C, E" in a


def test_a_card_the_checker_agrees_with_is_shown(tmp_path):
    msg, model, checker = run(tmp_path, [card(FIXED)], [lambda v: pick(FIXED[0], v)])
    assert msg.card.choices == FIXED and len(checker.requests) == 1


def test_a_card_whose_right_choice_the_checker_does_not_reach_is_sent_back(tmp_path):
    msg, model, checker = run(tmp_path, [card(BROKEN), card(FIXED)],
                              [lambda v: reply(("pick", {"working": "A, B, C, E are four letters.", "verdict": "none"})),
                               lambda v: pick(FIXED[0], v)])
    assert msg.card.choices == FIXED
    first = model.tool_results()[0]
    assert first.startswith("REFUSED") and "no right choice" in first and "four letters" in first


def test_a_different_pick_sends_the_card_back_with_the_checkers_working(tmp_path):
    msg, model, checker = run(tmp_path, [card(FIXED, answer=FIXED[2]), card(FIXED)],
                              [lambda v: pick(FIXED[0], v, "Four letters remain."), lambda v: pick(FIXED[0], v)])
    assert msg.card.choices == FIXED
    first = model.tool_results()[0]
    assert first.startswith("REFUSED") and FIXED[0] in first and "Four letters remain." in first


def test_two_right_choices_are_sent_back(tmp_path):
    msg, model, checker = run(tmp_path, [card(FIXED), card(FIXED)],
                              [lambda v: reply(("pick", {"working": "Both fit.", "verdict": "several"})),
                               lambda v: pick(FIXED[0], v)])
    assert "more than one" in model.tool_results()[0]


def test_a_card_the_maths_checker_confirmed_is_not_checked_again(tmp_path):
    maths = card(["$2x + 1$", "$2x^2 + 1$"], prompt="What is the derivative of $x^2 + x$?", verify="2*x + 1")
    msg, model, checker = run(tmp_path, [maths], [])
    assert msg.card is not None and checker.requests == []


def test_a_checker_that_gives_no_usable_answer_lets_the_card_through(tmp_path):
    msg, model, checker = run(tmp_path, [card(FIXED)], [lambda v: reply(text="I think it is 4.")])
    assert msg.card.choices == FIXED


def test_the_check_costs_count_toward_the_turn(tmp_path):
    msg, model, checker = run(tmp_path, [card(FIXED)],
                              [lambda v: reply(("pick", {"working": "4", "verdict": "one",
                                                         "choice": v.index(FIXED[0]) + 1}), cost=0.002)])
    assert msg.cost_usd >= 0.002


def test_without_a_card_checker_nothing_changes(tmp_path):
    model = ScriptedModel([reply(card(BROKEN))])
    msg = GeckoTutor(model, data_dir=tmp_path).open(LEARN).send(None)
    assert msg.card.choices == BROKEN


def test_the_checkers_verdict_is_kept_with_the_students_answer(tmp_path):
    model = ScriptedModel([reply(card(FIXED)), reply(card(FIXED, prompt="Again: " + PROMPT))])
    checker = ScriptedModel([])
    tutor = GeckoTutor(model, data_dir=tmp_path, card_checker=checker)
    checker.complete = lambda system, messages, tools: pick(
        FIXED[0], [l.split(". ", 1)[1] for l in messages[-1]["content"].splitlines() if l[:1].isdigit()])
    s = tutor.open(LEARN)
    s.send(None)
    s.send("Answer: 4 outcomes: A, B, C, E (confidence 80%)")
    assert tutor.store.load(s.id).evidence[0]["checked"] == "one"
