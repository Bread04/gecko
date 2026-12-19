from copy import deepcopy
from types import SimpleNamespace

from gecko.core.knowledge import KnowledgeRecord


def state(session="one", **answer):
    evidence = dict(kind="check", concept="", node="v", role="teacher", prompt="Why does averaging reduce spread?",
                    correct=True, transfer=False, thinking="Independent fluctuations offset.", confidence=80, guessed=False)
    evidence.update(answer)
    return SimpleNamespace(id=session, subject="maths", plan={"nodes": [{"id": "v", "idea": "Variance of the mean"}]},
                           evidence=[evidence], hint_rung=None, view={})


def test_reading_and_acknowledgement_do_not_advance_the_record(tmp_path):
    store = KnowledgeRecord(tmp_path / "knowledge.json")
    session = state()
    session.evidence = []
    assert store.observe(session, now=100) == []
    session.evidence = [dict(correct=None)]
    assert store.observe(session, now=101) == []


def test_progress_survives_restart_and_repeated_saves_do_not_duplicate_answers(tmp_path):
    path = tmp_path / "knowledge.json"
    store = KnowledgeRecord(path)
    session = state()
    assert store.observe(session, now=100)[0]["status"] == "practised"
    store.observe(session, now=200)
    item = KnowledgeRecord(path).summary(now=200)[0]
    assert item["attempts"] == 1 and item["last_seen"] == 100
    assert item["recent"][0]["thinking"] == session.evidence[0]["thinking"]


def test_transfer_is_independent_but_a_guess_or_miss_is_not(tmp_path):
    store = KnowledgeRecord(tmp_path / "knowledge.json")
    assert store.observe(state(transfer=True), now=100)[0]["status"] == "independent"
    guessed = state("two", transfer=True, guessed=True)
    item = store.observe(guessed, now=200)[0]
    assert item["status"] == "exploring" and item["review_due"]
    assert not item["recent"][-1]["independent"]
    assert store.observe(state("three", transfer=True, correct=False), now=300)[0]["status"] == "exploring"


def test_retention_needs_success_in_a_later_session_at_least_a_day_apart(tmp_path):
    store = KnowledgeRecord(tmp_path / "knowledge.json")
    session = state(transfer=True)
    store.observe(session, now=100)
    session.evidence.append(deepcopy(session.evidence[0]))
    assert store.observe(session, now=100000)[0]["status"] == "independent"
    # Passing after being taught again is not evidence of retention.
    assert store.observe(state("retaught", transfer=True), now=150000)[0]["status"] == "independent"
    revisit = state("later", role="prober", before_teaching=True)
    revisit.view["review_concept"] = "Variance of the mean"
    assert store.observe(revisit, now=300000)[0]["status"] == "revisited"


def test_revisit_of_a_different_prerequisite_does_not_establish_retention(tmp_path):
    store = KnowledgeRecord(tmp_path / "knowledge.json")
    store.observe(state(transfer=True), now=100)
    revisit = state("later", role="prober", before_teaching=True)
    revisit.view["review_concept"] = "Independence"
    item = store.observe(revisit, now=200000)[0]
    assert item["status"] == "independent" and not item["recent"][-1]["retention_check"]


def test_review_becomes_due_a_day_after_an_idea_is_first_answered(tmp_path):  # ADR 0011 replaced the 3-day rule
    store = KnowledgeRecord(tmp_path / "knowledge.json")
    store.observe(state(transfer=True), now=100)
    assert not store.summary(now=100 + 0.5 * 86400)[0]["review_due"]
    assert store.summary(now=100 + 86400)[0]["review_due"]


def test_a_later_free_answer_grade_updates_the_same_event(tmp_path):
    store = KnowledgeRecord(tmp_path / "knowledge.json")
    session = state(correct=None)
    assert store.observe(session, now=100) == []
    session.evidence[0]["correct"] = False
    store.observe(session, now=200)
    session.evidence[0]["correct"] = True
    assert store.observe(session, now=300)[0]["attempts"] == 1


def test_subjects_stay_separate_but_math_aliases_share_a_record(tmp_path):
    store = KnowledgeRecord(tmp_path / "knowledge.json")
    store.observe(state(), now=100)
    other = state("two")
    other.subject = "Mathematics"
    assert len(store.observe(other, now=200)) == 1
    other.id, other.subject = "three", "physics"
    assert len(store.observe(other, now=300)) == 2


def test_reusing_a_map_node_does_not_relabel_past_evidence(tmp_path):
    store = KnowledgeRecord(tmp_path / "knowledge.json")
    session = state()
    store.observe(session, now=100)
    session.plan["nodes"][0]["idea"] = "A different prerequisite"
    assert store.observe(session, now=200)[0]["concept"] == "Variance of the mean"


DAY = 86400


def test_each_concept_reports_its_review_state_and_due_date(tmp_path):
    store = KnowledgeRecord(tmp_path / "knowledge.json")
    store.observe(state(), now=100)
    item = store.summary(now=100)[0]
    assert item["review"]["state"] == "learning" and item["review"]["due"] == 100 + DAY
    store.observe(state("next day"), now=100 + DAY)  # a clean recall the next day
    item = store.summary(now=100 + 2 * DAY)[0]
    assert item["review"] == {"state": "solid", "due": 100 + 4 * DAY, "gap": 3, "solid": True}
    assert not item["review_due"]
    assert store.summary(now=100 + 4 * DAY)[0]["review_due"]


def test_a_miss_shows_as_shaky_and_due(tmp_path):
    store = KnowledgeRecord(tmp_path / "knowledge.json")
    store.observe(state(), now=100)
    item = store.observe(state("later", correct=False), now=100 + 2 * DAY)[0]
    assert item["review"]["state"] == "shaky" and item["review_due"]


def test_a_hint_given_later_in_a_session_does_not_mark_earlier_answers_as_hinted(tmp_path):
    store = KnowledgeRecord(tmp_path / "knowledge.json")
    store.observe(state(), now=100)
    later = state("next day")
    store.observe(later, now=100 + DAY)
    later.hint_rung = 2  # the student asks for a hint on a later card in the same session
    store.observe(later, now=100 + DAY + 60)
    assert store.summary(now=100 + DAY + 60)[0]["review"]["gap"] == 3


def test_a_record_written_before_review_dates_still_loads(tmp_path):
    path = tmp_path / "knowledge.json"
    old = {"session": "one", "concept": "Variance of the mean", "subject": "maths", "at": 100, "correct": True,
           "guessed": False, "independent": False, "retention_check": False, "practice": True}
    path.write_text(__import__("json").dumps({"events": {"one:0": old}}), encoding="utf-8")
    item = KnowledgeRecord(path).summary(now=100)[0]
    assert item["review"]["due"] == 100 + DAY and item["status"] == "practised"
