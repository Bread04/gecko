from copy import deepcopy

import pytest

from gecko.core.session import SessionState
from gecko.core.tutor import GeckoTutor
from scripted_model import ScriptedModel, reply
from test_teaching_cycle import PLAN, page, check


def coach(phase="explore", **changes):
    data = dict(node="c", phase=phase, text="Imagine two machines. The first triples a number.",
                prompt="What leaves the first machine if you put in two?")
    if phase == "guide":
        data.update(text="Six leaves the first machine. The next machine squares whatever arrives.",
                    prompt="Which number enters the next machine and why?")
    return "coach", {**data, **changes}


def start(tmp_path, *responses):
    tutor = GeckoTutor(ScriptedModel(list(responses)), tmp_path, learn_v2=True)
    tutor.store.save(SessionState(id="step", mode="learn", role="teacher", subject="maths",
                                  view={}, plan=deepcopy(PLAN)))
    return tutor, tutor.resume("step")


def recap(quote):
    return "teach", dict(page()[1], insight=quote)


def test_progressive_teaching_then_independent_check(tmp_path):
    test = ("ask", dict(check(transfer=False)[1], target="result", model_answer="Use the inner output."))
    tutor, session = start(tmp_path, reply(page(), test), reply(coach(), test),
                           reply(coach("guide")), reply(recap("first output becomes the next input"), test), reply(test))
    assert session.send("Start").card.kind == "explore"
    assert not tutor.store.load("step").pages
    msg = tutor.resume("step").send("My thinking: six")
    assert msg.card.kind == "guide" and not msg.graded
    msg = session.send("My thinking: Six because the first output becomes the next input")
    assert msg.lesson and not msg.card and not msg.graded
    state = tutor.store.load("step")
    assert not state.evidence and not state.progress and not state.awaiting_grade
    assert "insight" not in msg.lesson
    assert session.send("Continue").card.kind == "check"


def test_confusion_requires_a_smaller_step_and_a_fresh_reply(tmp_path):
    smaller = coach("support", text="Follow just one arrow from the first machine.",
                    prompt="Where does that arrow end?")
    tutor, session = start(tmp_path, reply(coach()), reply(coach("guide")),
                           reply(recap("I don't know")), reply(smaller))
    session.send("Start")
    session.send("six")
    msg = session.send("Answer: I don't know")
    assert msg.card.kind == "support" and not msg.graded
    state = tutor.store.load("step")
    assert not state.evidence and not state.pages and not state.progress


def test_cannot_quote_an_invented_explanation_or_repeat_a_prompt(tmp_path):
    tutor, session = start(tmp_path, reply(coach()), reply(coach("guide")),
                           reply(recap("the first output becomes the next input")),
                           reply(coach("guide")), reply(coach("support", text="Think about a conveyor belt.",
                                                              prompt="Where does the belt carry the output?")))
    session.send("Start")
    session.send("six")
    assert session.send("I think twelve").card.kind == "support"
    assert not tutor.store.load("step").pages


def test_ungraded_reply_cannot_be_graded_as_a_previous_card(tmp_path):
    tutor, session = start(tmp_path, reply(coach()), reply(("grade", dict(correct=True, note="fine")),
                                                           coach("guide")))
    session.send("Start")
    session.send("six")
    assert not tutor.store.load("step").evidence


def test_coaching_disabled_by_default(tmp_path, monkeypatch):
    monkeypatch.setenv("GECKO_LEARN_V2", "0")
    tutor = GeckoTutor(ScriptedModel([]), tmp_path)
    assert "coach" not in tutor._setup("teacher", tutor.pack_for("maths"), "off")[0].tools


@pytest.mark.live
def test_live_guided_misconception(tmp_path):
    from gecko.core.model import DeepSeekModel
    tutor, session = start(tmp_path, reply(coach()), reply(coach("guide")))
    session.send("Start on node c, composite functions. I know what a function does.")
    session.send("Six")
    tutor.model = DeepSeekModel()
    msg = tutor.resume(session.id).send("I add the two functions because composition always means addition.")
    assert msg.card and msg.card.kind == "support"
    assert not msg.lesson and not tutor.store.load(session.id).evidence


@pytest.mark.parametrize("claim", ["0.0299955/0.01=2.9996", "2+3=7"])
def test_rewrite_unverified_coaching_arithmetic_before_display(tmp_path, claim):
    tutor, session = start(tmp_path, reply(coach(text=f"Consider the calculation {claim} here.")), reply(coach()))
    msg = session.send("Start")
    assert claim not in msg.text
    assert msg.card.kind == "explore"
    assert "triples" in tutor.store.load("step").coaching["text"]


def test_support_returns_to_guidance_before_recap(tmp_path):
    small = coach("support", text="Think about a conveyor belt.", prompt="Where does the belt end?")
    tutor, session = start(tmp_path, reply(coach()), reply(small), reply(recap("second machine")),
                           reply(coach("guide")), reply(recap("output becomes the input")))
    session.send("Start")
    assert session.send("I am confused").card.kind == "support"
    assert session.send("At the second machine").card.kind == "guide"
    assert session.send("The first output becomes the input of the next machine").lesson
    assert not tutor.store.load("step").progress


def test_coaching_guard_checks_the_explanation_and_question(tmp_path, monkeypatch):
    seen = []

    def guard(name, args, state, pack):
        seen.append((args.get("text"), args.get("prompt")))
        if "hidden" in args.get("prompt", ""):
            return "BLOCKED: hidden result"

    monkeypatch.setattr("gecko.core.tutor.review", guard)
    _, session = start(tmp_path, reply(coach(prompt="What is the hidden result?")), reply(coach()))
    msg = session.send("Start")
    assert seen[0] == (coach()[1]["text"], "What is the hidden result?")
    assert "hidden" not in msg.card.prompt
