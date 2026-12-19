"""R3b Teacher prep (ADR 0010), through GeckoTutor with scripted models: while the student answers a transfer
check, a helper drafts the next idea's page and check card; the Teacher may adopt them, and every check still
runs on what it adopts."""
import threading

from gecko.core.model import ModelReply
from gecko.core.tutor import GeckoTutor

from scripted_model import ScriptedModel, reply
from test_teaching_cycle import BRIDGE, CASE_G, LEARN, PLAN, DONE, SAY, _taught_map, check, page, probe, sent

RIGHT = "Answer: sin(x^2) (confidence 80%) My thinking: x^2 goes inside sin"
WRONG = "Answer: sin x + x^2 (confidence 50%)"
DRAFT = reply(page("g", bridge=BRIDGE), check("g", choices=CASE_G))
ADOPT = reply(("plan", _taught_map()), ("use_prepared", {"what": "page"}), ("use_prepared", {"what": "card"}))


def prepped(tmp_path, *teaching, draft=DRAFT, prep=None):
    """A lesson whose Teacher has just shown idea c's page and transfer check, with Teacher prep on."""
    model = ScriptedModel([reply(probe()), reply(DONE), reply(("plan", PLAN), SAY), reply(page(), check()),
                           *teaching])
    prep = prep or ScriptedModel([draft])
    tutor = GeckoTutor(model, data_dir=tmp_path, teacher_prep=prep)
    s = tutor.open(LEARN)
    s.send(None)
    s.send("Answer: Two functions added (confidence 90%) My thinking: you add them")
    s.send("ok")  # idea c: page and transfer check; the student is now answering it
    return tutor, model, prep, s


def tool_names(model) -> list[str]:
    return [t["function"]["name"] for t in model.requests[-1]["tools"]]


def test_the_next_ideas_page_is_drafted_while_the_student_answers_the_transfer_check(tmp_path):
    tutor, model, prep, s = prepped(tmp_path)
    tutor.wait_for_helpers()
    assert len(prep.requests) == 1
    assert "The chain rule" in prep.requests[0]["messages"][-1]["content"]  # idea g comes after c


def test_the_teacher_can_show_the_drafted_page_and_card_after_a_pass(tmp_path):
    tutor, model, prep, s = prepped(tmp_path, ADOPT)
    tutor.wait_for_helpers()
    msg = s.send(RIGHT)
    assert "prepared" in sent(model) and "use_prepared" in tool_names(model)
    assert msg.lesson["node"] == "g" and msg.lesson["bridge"] == BRIDGE
    assert msg.card.choices == list(CASE_G)


def test_after_a_miss_the_draft_is_dropped_and_never_offered(tmp_path):
    repair_turn = reply(page(notes="Smaller: inside first.", mistake="slip"), check(choices=("e^(3x)", "e^3 + x")))
    tutor, model, prep, s = prepped(tmp_path, repair_turn)
    tutor.wait_for_helpers()
    s.send(WRONG)
    assert "prepared" not in sent(model) and "use_prepared" not in tool_names(model)


def test_a_drafted_page_still_goes_through_every_page_check(tmp_path):
    no_bridge = reply(page("g"), check("g", choices=CASE_G))  # a new idea's page needs a bridge
    own = reply(page("g", bridge=BRIDGE), check("g", choices=CASE_G))
    tutor, model, prep, s = prepped(tmp_path, ADOPT, own, draft=no_bridge)
    tutor.wait_for_helpers()
    msg = s.send(RIGHT)
    assert any(r.startswith("REFUSED") and "bridge" in r for r in model.tool_results())
    assert msg.lesson["bridge"] == BRIDGE  # the Teacher's own page, written after the draft was refused


def test_without_a_draft_the_teacher_is_not_offered_one(tmp_path):
    tutor, model, prep, s = prepped(tmp_path, ADOPT, draft=reply(text="(no tools)"))
    tutor.wait_for_helpers()
    s.send(RIGHT)
    assert "use_prepared" not in tool_names(model)


class Blocked:
    """A helper model that has not finished when the student answers."""

    def __init__(self):
        self.release = threading.Event()
        self.requests = []

    def complete(self, system, messages, tools):
        self.requests.append(messages)
        self.release.wait(5)
        return DRAFT


def test_a_turn_never_waits_for_a_helper_that_has_not_finished(tmp_path):
    blocked = Blocked()
    own = reply(("plan", _taught_map()), page("g", bridge=BRIDGE), check("g", choices=CASE_G))
    tutor, model, prep, s = prepped(tmp_path, own, prep=blocked)
    msg = s.send(RIGHT)  # no wait_for_helpers: the app path
    assert msg.lesson["node"] == "g" and "use_prepared" not in tool_names(model)
    blocked.release.set()
    tutor.wait_for_helpers()


def test_the_helpers_cost_counts_toward_the_session(tmp_path):
    tutor, model, prep, s = prepped(tmp_path, ADOPT,
                                    draft=ModelReply(tool_calls=DRAFT.tool_calls, cost_usd=0.25))
    tutor.wait_for_helpers()
    s.send(RIGHT)
    assert tutor.store.load(s.id).cost_usd >= 0.25


def test_a_draft_waits_for_the_turn_the_teacher_moves_on(tmp_path):
    """Live (2026-12-19): the Teacher marked the idea taught in the pass turn and showed the next page a turn
    later, the slowest turn of all; the draft had been dropped by then."""
    map_only = reply(("plan", _taught_map()), ("say", {"text": "You have it. Next: how fast it changes."}))
    adopt_page = reply(("use_prepared", {"what": "page"}), ("use_prepared", {"what": "card"}))
    ends_turn = reply(text="The map is updated.")  # live: the model answered the tutor's nudge with text
    tutor, model, prep, s = prepped(tmp_path, map_only, ends_turn, adopt_page)
    tutor.wait_for_helpers()
    s.send(RIGHT)  # the pass turn: the map only
    msg = s.send("ok")  # the next turn: the drafted page
    assert "use_prepared" in tool_names(model)
    assert msg.lesson["node"] == "g" and msg.card.choices == list(CASE_G)


def test_a_draft_is_dropped_once_the_teacher_writes_its_own_page(tmp_path):
    own = reply(("plan", _taught_map()), page("g", bridge=BRIDGE), check("g", choices=CASE_G))
    tutor, model, prep, s = prepped(tmp_path, own, reply(("say", {"text": "Read the page."})))
    tutor.wait_for_helpers()
    s.send(RIGHT)
    s.send("ok")
    assert "use_prepared" not in tool_names(model)
