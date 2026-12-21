"""Regression cases from the inverse-matrix lesson review; stable behaviour stays available."""
import copy

import pytest

from gecko.core import cards, lesson
from gecko.core import card_check
from gecko.core.guard import review
from gecko.core.knowledge import KnowledgeRecord
from gecko.core.session import SessionState
from gecko.core.tutor import GeckoTutor
from gecko.packs.maths import MathsPack
from scripted_model import ScriptedModel, reply
from test_teaching_cycle import PLAN, NEW_CASE, check, page


def reasoning_card(**changes):
    args = dict(kind="check", node="c", prompt="Which reason explains the composition? Explain your choice.",
                choices=["One function feeds another", "The functions are added"],
                answer="One function feeds another", model_answer="The inner output becomes the outer input.",
                target="reason", concept="Composite functions", reasoning_required=True, refined=True)
    args.update(changes)
    return cards.pending(args, "teacher")


def session(tmp_path, *replies):
    model = ScriptedModel(list(replies))
    tutor = GeckoTutor(model, tmp_path, lesson_refinement=True)
    state = SessionState(id="refine", mode="learn", role="teacher", subject="maths", view={},
                         plan=copy.deepcopy(PLAN), pages=[page()[1]],
                         card=reasoning_card(), cycle=dict(node="c", stage="checking", track_stage="build"))
    tutor.store.save(state)
    return tutor, model, tutor.resume(state.id)


def test_a_correct_choice_waits_for_reasoning_before_passing(tmp_path):
    tutor, _, s = session(tmp_path, reply(("say", {"text": "Correct."})))
    msg = s.send("Answer: One function feeds another (confidence 90%) My thinking: Functions are always added.")
    state = tutor.store.load(s.id)
    assert state.evidence[-1]["correct"] is True  # the answer key stays in code
    assert state.evidence[-1]["reasoning_correct"] is None
    assert state.awaiting_grade and state.progress.get("c", {}).get("passed", 0) == 0
    assert "Correct." not in msg.text
    assert state.stages_done == []


def test_incorrect_reasoning_keeps_a_correct_pick_but_repairs_the_idea(tmp_path):
    tutor, _, s = session(tmp_path, reply(("grade", {"correct": False, "note": "Adds the functions instead."}),
                                          page(mistake="concept", approach="contrast"),
                                          ("ask", {**check(transfer=False, choices=NEW_CASE)[1],
                                                   "target": "result", "model_answer": "Feed the inner output into exp."})))
    msg = s.send("Answer: One function feeds another (confidence 90%) My thinking: Functions are always added.")
    state = tutor.store.load(s.id)
    assert state.evidence[-1]["correct"] is True
    assert state.evidence[-1]["reasoning_correct"] is False
    assert state.progress["c"]["open"] and state.progress["c"]["passed"] == 0
    assert msg.graded["reasoning_correct"] is False


def test_a_missing_reason_gets_an_explanation_request_without_a_misconception(tmp_path):
    explain = ("ask", dict(kind="explain", node="c", transfer=False,
                          prompt="How does one function use the other one's output?",
                          model_answer="The inner output becomes the outer input."))
    tutor, _, s = session(tmp_path, reply(explain))
    msg = s.send("Answer: One function feeds another (confidence 100%)")
    state = tutor.store.load(s.id)
    assert msg.card.kind == "explain"
    assert not state.evidence[-1]["misconception"]
    assert state.progress.get("c", {}).get("passed", 0) == 0


def test_a_model_cannot_award_reasoning_without_review_criteria(tmp_path):
    tutor, _, s = session(tmp_path, reply(("grade", {"correct": True})))
    s.send("Answer: One function feeds another My thinking: The inner output is passed on.")
    assert tutor.store.load(s.id).awaiting_grade  # a specific review note is required


def test_pending_reasoning_is_not_independent_evidence(tmp_path):
    ev = cards.grade(reasoning_card(transfer=True),
                     "Answer: One function feeds another My thinking: They are added.")
    state = SessionState(id="evidence", mode="learn", role="teacher", subject="maths", view={}, evidence=[ev])
    record = KnowledgeRecord(tmp_path / "knowledge.json")
    assert record.observe(state) == []
    ev["reasoning_correct"] = False
    assert record.observe(state)[0]["status"] == "exploring"
    assert not record._read()["events"]["evidence:0"]["independent"]


def test_first_check_cannot_skip_straight_to_transfer():
    why = lesson.bad_check(dict(node="c", transfer=True), dict(node="c", stage="paged"), PLAN, refined=True)
    assert why and "first" in why


def test_a_skipped_first_card_cannot_bypass_the_initial_check():
    why = lesson.bad_check(dict(node="c", transfer=True), dict(node="c", stage="checking"), PLAN, refined=True)
    assert why and "first" in why


def test_a_refined_reason_question_names_what_is_being_assessed():
    args = dict(reasoning_card(), prompt="Which statement is true?")
    assert "reason" in cards.bad_card(args, MathsPack())


def test_row_visual_is_verified_and_cannot_accept_model_written_html():
    visual = MathsPack().lesson_visual({"kind": "row_operations"})
    assert len(visual["frames"]) == 11
    for frame in visual["frames"]:
        a, b, c = frame["equation"]
        assert a * 2 + b == c
        assert b - a == -2
        assert frame["forward"] and frame["undo"]
    with pytest.raises(ValueError):
        MathsPack().lesson_visual({"kind": "row_operations", "html": "<script>alert(1)</script>"})


@pytest.mark.parametrize("protected", [5, 7])
def test_visual_values_are_checked_by_the_guard_even_outside_a_detour(tmp_path, protected):
    tutor, model, s = session(tmp_path)
    state = tutor.store.load(s.id)
    state.cycle = None
    state.pages = []
    state.solution = dict(values=[protected], expressions=[], steps=[], verify=str(protected))
    state.verified = True
    args = page(visual={"kind": "row_operations"})[1]
    toolbox, _ = tutor._setup("teacher", MathsPack(), s.id)
    tutor._blocks = 0
    from gecko.core.model import ToolCall
    import json
    reason = tutor._run(state, toolbox, MathsPack(), ToolCall("visual", "teach", json.dumps(args)), [])
    assert reason.startswith("BLOCKED") and str(protected) in reason


def test_a_fixed_row_visual_cannot_reveal_a_detour_answer():
    state = SessionState(id="detour", mode="learn", role="teacher", subject="maths", view={}, parked={"mode": "guide"})
    assert review("teach", page(visual={"kind": "row_operations"})[1], state, MathsPack())


def test_refinement_is_opt_in_and_does_not_modify_shared_tools(tmp_path, monkeypatch):
    monkeypatch.delenv("GECKO_LESSON_REFINEMENT", raising=False)
    stable = GeckoTutor(ScriptedModel([]), tmp_path / "stable")
    refined = GeckoTutor(ScriptedModel([]), tmp_path / "refined", lesson_refinement=True)
    _, stable_prompt = stable._setup("teacher", MathsPack(), "s")
    new_tools, new_prompt = refined._setup("teacher", MathsPack(), "s")
    old_tools, _ = stable._setup("teacher", MathsPack(), "s")
    assert "Lesson refinement" not in stable_prompt and "Lesson refinement" in new_prompt
    assert "row_operations" in new_tools.tools["teach"].parameters["properties"]["visual"]["properties"]["kind"]["enum"]
    assert old_tools.tools["teach"].parameters["properties"]["visual"]["properties"]["kind"]["enum"] == ["die_mean"]


def test_reasoned_initial_check_then_transfer_are_both_required(tmp_path):
    transfer = {**check(choices=NEW_CASE)[1], "target": "result", "model_answer": "Feed the inner output into exp."}
    tutor, _, s = session(tmp_path, reply(("grade", {"correct": True, "note": "Identifies the inner output as input."}),
                                          ("ask", transfer)))
    state = tutor.store.load(s.id)
    state.cycle["refined"] = True
    tutor.store.save(state)
    s.send("Answer: One function feeds another My thinking: The inside output goes into the outside function.")
    state = tutor.store.load(s.id)
    assert state.progress["c"]["passed"] == 1 and not state.progress["c"]["last_transfer"]
    assert not lesson.is_taught(state.progress["c"])
    assert state.stages_done == []


def test_rejected_reasoning_stays_rejected_across_a_resume(tmp_path):
    tutor, _, s = session(tmp_path, reply(("grade", {"correct": False, "note": "Confuses addition with composition."})))
    s.send("Answer: One function feeds another My thinking: You add their outputs.")
    resumed = GeckoTutor(ScriptedModel([]), tmp_path, lesson_refinement=True).store.load(s.id)
    assert resumed.evidence[-1]["correct"] is True and resumed.evidence[-1]["reasoning_correct"] is False
    assert resumed.cycle["stage"] == "repair" and not resumed.stages_done


def test_asking_for_a_reason_then_reviewing_it_advances_only_once(tmp_path):
    explain = ("ask", dict(kind="explain", node="c", transfer=False,
                          prompt="How is the inner output used?", model_answer="It becomes the outer input."))
    transfer = {**check(choices=NEW_CASE)[1], "target": "result", "model_answer": "The inner value is fed to exp."}
    tutor, _, s = session(tmp_path, reply(explain),
                         reply(("grade", {"correct": True, "note": "Names the input-output link."}), ("ask", transfer)))
    s.send("Answer: One function feeds another")
    s.send("My thinking: Its inner output becomes the input to the outer function.")
    state = tutor.store.load(s.id)
    assert state.progress["c"]["passed"] == 1 and not lesson.is_taught(state.progress["c"])


def test_a_pending_probe_keeps_its_reasoning_gate_when_the_flag_is_turned_off(tmp_path):
    tutor, _, s = session(tmp_path)
    state = tutor.store.load(s.id)
    state.role = "prober"
    state.card["role"] = "prober"
    tutor.store.save(state)
    reopened = GeckoTutor(ScriptedModel([reply(("grade", {"correct": False, "note": "Addition is not composition."}))]),
                          tmp_path, lesson_refinement=False)
    reopened.resume(s.id).send("Answer: One function feeds another My thinking: Add their outputs.")
    assert reopened.store.load(s.id).evidence[-1]["reasoning_correct"] is False


def test_a_missing_probe_reason_cannot_become_a_known_floor(tmp_path):
    from test_teaching_cycle import DONE
    tutor, _, s = session(tmp_path, reply(DONE))
    state = tutor.store.load(s.id)
    state.role = "prober"
    state.card["role"] = "prober"
    tutor.store.save(state)
    s.send("Answer: One function feeds another")
    state = tutor.store.load(s.id)
    assert state.probe is None and state.role == "prober"


def test_a_reasoning_followup_cannot_skip_the_initial_transfer_level():
    cycle = dict(node="c", stage="reasoning", reasoning_transfer=False)
    assert lesson.bad_check(dict(node="c", kind="explain", transfer=True), cycle, PLAN, refined=True)


def test_the_refined_transfer_completes_the_stage_only_after_its_reason_passes(tmp_path):
    tutor, _, s = session(tmp_path, reply(("grade", {"correct": True, "note": "Uses the inner output as the next input."})))
    state = tutor.store.load(s.id)
    state.card["transfer"] = True
    state.cycle["refined"] = True
    state.progress["c"] = dict(passed=1, open=False, last_transfer=False, initial_pass=True, refined=True)
    tutor.store.save(state)
    s.send("Answer: One function feeds another My thinking: The first output is the second function's input.")
    state = tutor.store.load(s.id)
    assert lesson.is_taught(state.progress["c"]) and state.stages_done == ["build"]


def test_an_independent_reader_can_reject_an_ambiguous_question():
    model = ScriptedModel([reply(("pick", {"verdict": "ambiguous", "working": "Ask for the reason, not the conclusion."}))])
    args = reasoning_card()
    verdict = card_check.solve(model, args, {"refined": True})
    assert verdict.verdict == "ambiguous"
    assert "ambiguous" in card_check.refusal(verdict, args)


def test_the_browser_never_receives_the_private_reasoning_rubric(tmp_path, monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-only-no-network")
    from gecko.playground_prototype import __main__ as app
    from gecko.core.graph import KnowledgeGraph
    from gecko.core.chapters import Chapters
    args = dict(reasoning_card())
    args["kind"] = "probe"
    args["model_answer"] = "secret reasoning criterion"
    tutor = GeckoTutor(ScriptedModel([reply(("ask", args))]), tmp_path / "sessions", lesson_refinement=True)
    monkeypatch.setattr(app, "tutor", tutor)
    monkeypatch.setattr(app, "knowledge", KnowledgeRecord(tmp_path / "record.json"))
    monkeypatch.setattr(app, "graph", KnowledgeGraph(tmp_path / "graph.json"))
    monkeypatch.setattr(app, "chapters", Chapters(tmp_path / "chapters.json"))
    monkeypatch.setattr(app, "link_new_concepts", lambda *_: None)
    response = app.app_call("/app/open", {"mode": "learn", "subject": "maths"})
    assert response["message"]["card"]["reasoning_required"]
    assert "reasoning_key" not in response["message"]["card"]
    assert "secret reasoning criterion" not in str(response)


@pytest.mark.live
def test_real_teacher_rejects_a_correct_pick_with_the_wrong_reason(tmp_path):
    from gecko.core.model import DeepSeekModel, read_env
    assert read_env("DEEPSEEK_API_KEY"), "DEEPSEEK_API_KEY is missing"
    tutor = GeckoTutor(DeepSeekModel(), tmp_path, lesson_refinement=True)
    card = cards.pending(dict(kind="check", node="row", concept="Reversible row operations", target="reason",
        prompt="Why does adding twice the first equation to the second preserve the system's solutions? Explain.",
        choices=["The operation can be undone", "The number of equations is unchanged"],
        answer="The operation can be undone", reasoning_required=True,
        model_answer="Keep the first equation and subtract twice it to recover the original second. "
                     "Both directions preserve every shared solution; equation count alone is not enough."), "teacher")
    state = SessionState(id="live-reason", mode="learn", role="teacher", subject="maths", view={}, card=card,
        plan={"nodes":[{"id":"row","idea":"Row operations","status":"now"},
                       {"id":"goal","idea":"Invert a matrix","status":"goal"}],"edges":[]},
        cycle={"node":"row","stage":"checking","refined":True})
    tutor.store.save(state)
    tutor.resume(state.id).send("Answer: The operation can be undone (confidence 100%) My thinking: "
                                "The number of equations is the same, so that alone guarantees the same solutions.")
    saved=tutor.store.load(state.id)
    assert saved.evidence[-1]["correct"] is True
    assert saved.evidence[-1]["reasoning_correct"] is False
    assert saved.progress["row"]["passed"] == 0
