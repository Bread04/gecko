from gecko.core.goals import vague
from gecko.core.tutor import GeckoTutor

from scripted_model import ScriptedModel, reply
from test_tutor import NOTES, probe


VIEW = {k: v for k, v in NOTES.items() if k != "learning_goal"}
OUTCOME = "Derive integration by parts from the product rule"
CHOICE = ("ask", {"kind": "choice", "prompt": "What would you like to be able to do by the end?",
                  "choices": [OUTCOME, "Solve unfamiliar integration-by-parts problems without hints",
                              "Explain when to use integration by parts"]})
AGREE = ("set_goal", {"outcome": OUTCOME, "success_check": "Justify each step of the derivation without hints.",
                      "student_words": OUTCOME})
PROBE = probe("Which rule differentiates a product?", ("u'v + uv'", "u'v'"), concept="the product rule")


def make(tmp_path, *replies):
    model = ScriptedModel(list(replies))
    tutor = GeckoTutor(model, data_dir=tmp_path)
    return tutor, model


def results(tutor, session):
    return [m["content"] for m in tutor.store.load(session.id).history if m["role"] == "tool"]


def test_missing_goal_gets_contextual_ungraded_choices_before_any_probe(tmp_path):
    tutor, model = make(tmp_path, reply(CHOICE))
    session = tutor.open(VIEW)
    msg = session.send(None)
    state = tutor.store.load(session.id)
    assert msg.card.kind == "choice" and state.role == "goal_setter"
    assert state.card is None and state.evidence == [] and state.plan is None
    assert state.learning_goal is None
    assert "product rule" in str(model.requests[0])
    names = {t["function"]["name"] for t in model.requests[0]["tools"]}
    assert "set_goal" in names and "probe_done" not in names and "teach" not in names


def test_selecting_a_goal_hands_over_to_diagnosis_without_grading_the_preference(tmp_path):
    tutor, model = make(tmp_path, reply(CHOICE), reply(AGREE), reply(PROBE))
    session = tutor.open(VIEW)
    session.send(None)
    msg = session.send(OUTCOME)
    state = tutor.store.load(session.id)
    assert msg.card.kind == "probe" and state.role == "prober"
    assert state.learning_goal["outcome"] == OUTCOME
    assert state.view["goal"] == OUTCOME
    assert state.evidence == [] and msg.graded is None
    assert "probe_answers" not in state.student_model
    assert "success check" in str(model.requests[-1]).lower()


def test_a_clear_typed_goal_does_not_need_an_extra_confirmation(tmp_path):
    tutor, model = make(tmp_path, reply(AGREE), reply(PROBE))
    session = tutor.open({**VIEW, "session_goal": OUTCOME})
    msg = session.send(None)
    assert msg.card.kind == "probe" and tutor.store.load(session.id).learning_goal
    assert len(model.requests) == 2  # agree, then diagnose in the same turn


def test_a_vague_goal_cannot_be_silently_replaced_with_an_invented_goal(tmp_path):
    broad = ("set_goal", {**AGREE[1], "student_words": "understand everything"})
    tutor, _ = make(tmp_path, reply(broad), reply(CHOICE))
    session = tutor.open({**VIEW, "session_goal": "understand everything"})
    msg = session.send(None)
    assert msg.card.kind == "choice" and tutor.store.load(session.id).learning_goal is None
    assert any("still broad" in text for text in results(tutor, session))


def test_source_notes_are_not_permission_to_choose_a_goal(tmp_path):
    fabricated = ("set_goal", {**AGREE[1], "student_words": "Integration by parts"})
    tutor, _ = make(tmp_path, reply(fabricated), reply(CHOICE))
    session = tutor.open(VIEW)
    assert session.send(None).card.kind == "choice"
    assert any("not the notes" in text for text in results(tutor, session))


def test_free_text_can_replace_a_suggested_goal(tmp_path):
    own_goal = "Explain why the product rule can be integrated"
    agree = ("set_goal", {**AGREE[1], "outcome": own_goal, "student_words": own_goal})
    tutor, _ = make(tmp_path, reply(CHOICE), reply(agree), reply(PROBE))
    session = tutor.open(VIEW)
    session.send(None)
    session.send(own_goal)
    assert tutor.store.load(session.id).learning_goal["outcome"] == own_goal


def test_agreement_alone_is_not_a_goal_choice(tmp_path):
    agreed = ("set_goal", {**AGREE[1], "student_words": "ok"})
    tutor, _ = make(tmp_path, reply(CHOICE), reply(agreed), reply(CHOICE))
    session = tutor.open(VIEW)
    session.send(None)
    msg = session.send("ok")
    assert msg.card.kind == "choice" and tutor.store.load(session.id).learning_goal is None
    assert tutor.store.load(session.id).evidence == []


def test_goal_persists_when_the_session_is_resumed(tmp_path):
    tutor, _ = make(tmp_path, reply(CHOICE), reply(AGREE), reply(PROBE))
    session = tutor.open(VIEW)
    session.send(None)
    tutor.resume(session.id).send(OUTCOME)
    reloaded = GeckoTutor(ScriptedModel([]), data_dir=tmp_path).store.load(session.id)
    assert reloaded.learning_goal["student_words"] == OUTCOME


def test_a_goal_question_cannot_also_accept_its_own_suggested_answer(tmp_path):
    tutor, _ = make(tmp_path, reply(CHOICE, AGREE))
    session = tutor.open({**VIEW, "session_goal": OUTCOME})
    assert session.send(None).card.kind == "choice"
    assert tutor.store.load(session.id).learning_goal is None


def test_obvious_broad_requests_are_recognised():
    for text in ("", "OK", "I want to understand everything", "learn these notes", "revision", "not sure", "prepare for exams"):
        assert vague(text), text
    assert not vague(OUTCOME)


def test_goal_choices_cannot_have_a_right_answer(tmp_path):
    graded = ("ask", {**CHOICE[1], "answer": OUTCOME})
    tutor, _ = make(tmp_path, reply(graded), reply(CHOICE))
    session = tutor.open(VIEW)
    assert session.send(None).card.kind == "choice"
    assert any("ungraded preference" in text for text in results(tutor, session))


def test_a_goal_turn_cannot_end_with_a_vague_free_text_question_only(tmp_path):
    tutor, _ = make(tmp_path, reply(("say", {"text": "What would make this session useful?"})), reply(CHOICE))
    session = tutor.open(VIEW)
    assert session.send(None).card.kind == "choice"


def test_app_passes_the_requested_outcome_and_returns_the_agreed_goal(tmp_path, monkeypatch):
    from gecko.playground_prototype import __main__ as app
    from gecko.core.knowledge import KnowledgeRecord
    tutor, _ = make(tmp_path, reply(CHOICE), reply(AGREE), reply(PROBE))
    monkeypatch.setattr(app, "tutor", tutor)
    monkeypatch.setattr(app, "knowledge", KnowledgeRecord(tmp_path / "knowledge.json"))
    response = app.app_call("/app/open", {"mode": "learn", "subject": "maths", "notes": VIEW["notes"],
                                          "focus": "the derivation", "session_goal": "understand everything"})
    assert response["role"] == "goal_setter" and response["knowledge"] == []
    assert tutor.store.load(response["id"]).view["session_goal"] == "understand everything"
    response = app.app_call("/app/send", {"id": response["id"], "text": OUTCOME})
    assert response["learning_goal"]["outcome"] == OUTCOME and response["role"] == "prober"
    assert response["knowledge"] == [] and response["trail"] == []


def test_the_latest_reply_takes_precedence_over_the_initial_goal(tmp_path):
    newer = "Solve unfamiliar integration-by-parts problems without hints"
    agree_new = ("set_goal", {**AGREE[1], "outcome": newer, "student_words": newer})
    tutor, _ = make(tmp_path, reply(CHOICE), reply(AGREE), reply(agree_new), reply(PROBE))
    session = tutor.open({**VIEW, "session_goal": OUTCOME})
    session.send(None)
    session.send(newer)
    assert tutor.store.load(session.id).learning_goal["outcome"] == newer
    assert any("latest goal reply" in text for text in results(tutor, session))


def test_a_rejected_diagnostic_is_rephrased_without_weakening_the_checker(tmp_path):
    bad = ("ask", {"kind": "probe", "prompt": "Which statement?", "concept": "the product rule",
                   "choices": ["Same", "Same"], "answer": "Same"})
    tutor, model = make(tmp_path, reply(AGREE), reply(bad), reply(bad), reply(PROBE))
    session = tutor.open({**VIEW, "session_goal": OUTCOME})
    assert session.send(None).card.kind == "probe"
    assert sum(text.startswith("ERROR") for text in results(tutor, session)) == 2
    assert "Change the question" in str(model.requests[-1])


def test_a_typed_request_without_notes_is_clarified_first_but_a_review_is_not(tmp_path):
    from gecko.core.tutor import GeckoTutor
    from scripted_model import ScriptedModel
    tutor = GeckoTutor(ScriptedModel([]), data_dir=tmp_path)
    typed = tutor.open({"id": "app", "kind": "learn", "subject": "maths", "notes": "", "session_goal": "bayes"})
    assert tutor.store.load(typed.id).role == "goal_setter"
    review = tutor.open({"id": "app", "kind": "learn", "subject": "maths", "notes": "", "session_goal": "",
                         "goal": "Revisit x", "review_concept": "x"})
    assert tutor.store.load(review.id).role == "prober"
