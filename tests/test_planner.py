"""R3b Planner (ADR 0010), through GeckoTutor with scripted models: after a graded answer, a helper proposes a
revised lesson map in the background; the Teacher may adopt it a turn later, and every map check still runs."""
import copy

from gecko.core.tutor import GeckoTutor

from scripted_model import ScriptedModel, reply
from test_teaching_cycle import DONE, LEARN, NEW_CASE, PLAN, SAY, check, page, probe

RIGHT = "Answer: sin(x^2) (confidence 80%) My thinking: x^2 goes inside sin"
RIGHT_AGAIN = "Answer: e^(3x) (confidence 80%) My thinking: 3x goes inside e^u"
TRANSFER = reply(("say", {"text": "Yes. Now a new case."}), check(transfer=True, choices=NEW_CASE))


def revised(**change) -> dict:
    """The map with one idea's 'why' sharpened by what the answer showed."""
    m = copy.deepcopy(PLAN)
    m["nodes"][1]["why"] = change.get("why", "What happens when sin is fed 3x instead of x?")
    for k, v in change.items():
        if k != "why":
            m[k] = v
    return m


ADOPT = reply(("use_prepared", {"what": "map"}), ("say", {"text": "Here is the updated path."}))


def planned(tmp_path, *teaching, proposal=None):
    """A lesson where idea c's first check has just been answered right; the Planner is on."""
    model = ScriptedModel([reply(probe()), reply(DONE), reply(("plan", PLAN), SAY),
                           reply(page(), check(transfer=False)), TRANSFER, *teaching])
    planner = ScriptedModel([reply(("plan", proposal if proposal is not None else revised()))])
    tutor = GeckoTutor(model, data_dir=tmp_path, planner=planner)
    s = tutor.open(LEARN)
    s.send(None)
    s.send("Answer: Two functions added (confidence 90%) My thinking: you add them")
    s.send("ok")  # page and first check on c
    s.send(RIGHT)  # graded: the Planner starts behind the student's back
    return tutor, model, planner, s


def told(model, word: str) -> bool:
    """The Teacher was told `word` in any message it was sent this turn."""
    return any(word in m["content"] for m in model.requests[-1]["messages"] if m["role"] == "user")


def tool_names(model) -> list[str]:
    return [t["function"]["name"] for t in model.requests[-1]["tools"]]


def test_the_planner_reads_the_graded_answer_in_the_background(tmp_path):
    tutor, model, planner, s = planned(tmp_path)
    tutor.wait_for_helpers()
    assert len(planner.requests) == 1
    assert "sin(x^2)" in planner.requests[0]["messages"][-1]["content"]  # the answer it re-plans from


def test_the_teacher_can_adopt_the_proposed_map_a_turn_later(tmp_path):
    tutor, model, planner, s = planned(tmp_path, ADOPT)
    tutor.wait_for_helpers()
    msg = s.send(RIGHT_AGAIN)
    assert told(model, "proposed") and "use_prepared" in tool_names(model)
    assert msg.plan["nodes"][1]["why"] == revised()["nodes"][1]["why"]


def test_a_proposal_that_changes_nothing_is_not_offered(tmp_path):
    tutor, model, planner, s = planned(tmp_path, ADOPT, proposal=copy.deepcopy(PLAN))
    tutor.wait_for_helpers()
    s.send(RIGHT_AGAIN)
    assert not told(model, "proposed") and "use_prepared" not in tool_names(model)


def test_a_proposed_map_still_goes_through_every_map_check(tmp_path):
    looped = revised(edges=PLAN["edges"] + [{"from": "g", "to": "f"}])  # a loop: refused for any map
    own = reply(("say", {"text": "Good. On to the next part."}))
    tutor, model, planner, s = planned(tmp_path, ADOPT, own, proposal=looped)
    tutor.wait_for_helpers()
    msg = s.send(RIGHT_AGAIN)
    assert any(r.startswith("ERROR") and "loop" in r for r in model.tool_results())
    assert msg.plan is None  # nothing refused reaches the student


def test_an_off_script_reply_drops_the_proposal(tmp_path):
    tutor, model, planner, s = planned(tmp_path, reply(("say", {"text": "Let us look at it another way."})))
    tutor.wait_for_helpers()
    s.send("I don't understand")
    assert not told(model, "proposed") and "use_prepared" not in tool_names(model)
