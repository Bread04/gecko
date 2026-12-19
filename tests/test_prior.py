"""R5 (SPEC §3.5, §8.2): a returning student is not probed again on ideas the evidence shows are solid.

Solid means recalled unaided at a later session (the evidence calls it "revisited"). An idea taught but not
recalled since is checked again: that check is the delayed recall that can make it solid.
"""
from gecko.core import prior
from gecko.core.tutor import GeckoTutor

from scripted_model import ScriptedModel, reply
from test_teaching_cycle import DONE, LEARN, PLAN, SAY, probe, results

SOLID = {"concept": "composite functions", "status": "revisited", "review_due": False, "recent": []}
TAUGHT_ONLY = {"concept": "composite functions", "status": "independent", "review_due": False, "recent": []}
OTHER = probe("What is f(3) if f(x) = x^2?", ("9", "6"), concept="evaluating a function")


def run(tmp_path, record, *replies, **view):
    model = ScriptedModel(list(replies))
    tutor = GeckoTutor(model, data_dir=tmp_path)
    s = tutor.open({**LEARN, "record": record, **view})
    return tutor, model, s, s.send(None)


def test_a_solid_idea_is_not_probed_again(tmp_path):
    tutor, model, s, msg = run(tmp_path, [SOLID], reply(probe()), reply(OTHER))
    assert msg.card.prompt.startswith("What is f(3)")
    refused = next(r for r in results(tutor, s) if r.startswith("REFUSED"))
    assert "'composite functions' is solid" in refused


def test_an_idea_taught_but_not_yet_recalled_is_checked_again(tmp_path):
    tutor, model, s, msg = run(tmp_path, [TAUGHT_ONLY], reply(probe()))
    assert msg.card.prompt == "What is a composite function?"


def test_the_review_of_a_solid_idea_may_probe_it(tmp_path):
    tutor, model, s, msg = run(tmp_path, [SOLID], reply(probe()), review_concept="composite functions")
    assert msg.card.prompt == "What is a composite function?"


def test_a_solid_idea_matches_under_another_name_or_by_its_claim():
    renamed = {**SOLID, "concept": "Function of a function", "names": ["Function of a function", "Composite functions"],
               "claim": "A composite function feeds one function into another."}
    assert prior.probes_solid({"concept": "composite functions"}, [renamed])
    by_claim = {**SOLID, "concept": "Nesting", "claim": "A composite function feeds one function into another."}
    node = {"id": "c", "idea": "Feeding functions", "status": "now",
            "says": "A composite function feeds one  function into another"}
    assert prior.reteaches_solid({"nodes": [node]}, [by_claim])
    assert not prior.probes_solid({"concept": "the chain rule"}, [renamed])


def test_the_map_starts_from_solid_ideas_instead_of_teaching_them_again(tmp_path):
    again = {**PLAN, "nodes": [{**n, "status": "now"} if n["id"] == "c" else n for n in PLAN["nodes"]]}
    rate = {"id": "r", "idea": "Rate of the outer function", "status": "now",
            "says": "The outer function's rate is read at the inner value.", "why": "How fast does the outside change?"}
    held = {**PLAN, "nodes": [{**n, "status": "known"} if n["id"] == "c" else n for n in PLAN["nodes"]] + [rate],
            "edges": [{"from": "f", "to": "c"}, {"from": "c", "to": "r"}, {"from": "r", "to": "g"}]}
    record = [{**SOLID, "concept": "Composite functions"}]
    tutor, model, s, _ = run(tmp_path, record, reply(OTHER), reply(DONE), reply(("plan", again)),
                             reply(("plan", held), SAY))
    msg = s.send("Answer: 9 (confidence 90%) My thinking: three squared")
    assert msg.plan and {n["id"]: n["status"] for n in msg.plan["nodes"]}["c"] == "known"
    refused = next(r for r in results(tutor, s) if r.startswith("ERROR") and "solid" in r)
    assert "Composite functions" in refused


def test_the_prober_is_told_which_ideas_are_solid(tmp_path):
    tutor, model, s, msg = run(tmp_path, [SOLID, {**TAUGHT_ONLY, "concept": "the chain rule"}], reply(OTHER))
    opening = model.requests[0]["messages"][0]["content"]
    assert "Solid in the record" in opening and "composite functions" in opening
    assert "the chain rule" not in opening.split("Solid in the record")[1]


def test_a_later_miss_means_the_idea_is_no_longer_solid():
    assert prior.solid([{**SOLID, "status": "exploring"}]) == []  # the evidence demotes it; code probes again


def recorded(tmp_path, *days):
    """The record the app hands a session: graded checks on composite functions on the given days."""
    from types import SimpleNamespace
    from gecko.core import known
    from gecko.core.graph import KnowledgeGraph
    from gecko.core.knowledge import KnowledgeRecord
    store = KnowledgeRecord(tmp_path / "knowledge.json")
    for day in days:
        check = {"kind": "check", "concept": "composite functions", "role": "teacher", "correct": True,
                 "guessed": False, "transfer": False, "prompt": "?", "thinking": "f of g"}
        store.observe(SimpleNamespace(id=f"day{day}", subject="maths", plan={}, evidence=[check],
                                      hint_rung=None, view={}), now=1e9 + day * 86400)
    summary = store.summary(now=1e9 + (days[-1] + 0.5) * 86400)
    return known.record_for(KnowledgeGraph(tmp_path / "graph.json"), summary, "maths")


def test_an_idea_solid_under_the_review_rules_is_not_probed_again(tmp_path):
    record = recorded(tmp_path, 0, 1)  # taught, then recalled cleanly the next day
    assert record[0]["status"] == "practised"  # the older word would not have called this solid
    tutor, model, s, msg = run(tmp_path, record, reply(probe()), reply(OTHER))
    assert msg.card.prompt.startswith("What is f(3)")


def test_an_idea_answered_only_on_the_day_it_was_taught_is_probed(tmp_path):
    tutor, model, s, msg = run(tmp_path, recorded(tmp_path, 0), reply(probe()))
    assert msg.card.prompt == "What is a composite function?"
