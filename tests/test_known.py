"""R5 (SPEC §8.2): the learner evidence keeps answers under concept names; the graph keeps claims. Each concept
links to one idea, in one place, so solid checks, the Prober's record and the graph's colours agree."""
import json

from gecko.core import extract, known, prior
from gecko.core.graph import KnowledgeGraph

from scripted_model import ScriptedModel, reply

SRC = {"session": "s1", "message": 1}


def graph_with(tmp_path):
    g = KnowledgeGraph(tmp_path / "graph.json")
    weights = g.add_idea("maths", "Exp turns scores into weights", "Softmax turns each score s into a weight e^s.", SRC)
    shares = g.add_idea("maths", "Weights become shares", "Each weight divided by the total gives its share.", SRC)
    return g, weights, shares


def item(concept, status="independent", seen=1.0, subject="maths"):
    return {"concept": concept, "subject": subject, "status": status, "review_due": False, "recent": [],
            "last_seen": seen}


def test_a_concept_named_like_the_idea_links_without_a_model(tmp_path):
    g, weights, _ = graph_with(tmp_path)
    assert g.idea_for("Maths", "  exp turns SCORES into weights ") == weights
    assert g.unlinked("maths", ["Exp turns scores into weights", "exp grows with the score"]) == \
        ["exp grows with the score"]


def test_the_matcher_links_other_wordings_and_its_decision_is_kept(tmp_path):
    g, weights, shares = graph_with(tmp_path)
    model = ScriptedModel([reply(("matches", {"matches": [
        {"concept": "exp grows with the score", "idea": weights},
        {"concept": "sharing out in proportion", "idea": "made-up"}]}))])
    extract.link_record(g, model, "maths", ["exp grows with the score", "sharing out in proportion"])
    assert g.idea_for("maths", "exp grows with the score") == weights
    assert g.idea_for("maths", "sharing out in proportion") is None  # a link to no idea is not kept as one
    assert g.unlinked("maths", ["exp grows with the score", "sharing out in proportion"]) == []
    extract.link_record(g, model, "maths", ["exp grows with the score"])
    assert len(model.requests) == 1  # decided concepts are not asked again


def test_a_no_match_is_asked_again_once_more_ideas_are_held(tmp_path):
    g, _, _ = graph_with(tmp_path)
    g.link("maths", {"the normal limit": None})
    assert g.unlinked("maths", ["the normal limit"]) == []
    g.add_idea("maths", "Averages tend to normal", "Standardised averages tend to a normal shape.", SRC)
    assert g.unlinked("maths", ["the normal limit"]) == ["the normal limit"]


def test_a_failed_matcher_decides_nothing_and_a_deleted_idea_is_asked_again(tmp_path):
    g, weights, _ = graph_with(tmp_path)
    extract.link_record(g, ScriptedModel([reply(text="sorry")]), "maths", ["exp grows with the score"])
    assert g.unlinked("maths", ["exp grows with the score"]) == ["exp grows with the score"]
    g.link("maths", {"exp grows with the score": weights})
    g.delete_idea(weights)
    assert g.idea_for("maths", "exp grows with the score") is None
    assert g.unlinked("maths", ["exp grows with the score"]) == ["exp grows with the score"]


def test_one_idea_under_two_concepts_is_one_record_item_and_the_newest_evidence_speaks(tmp_path):
    g, weights, _ = graph_with(tmp_path)
    g.link("maths", {"exp grows with the score": weights})
    summary = [item("Exp turns scores into weights", "revisited", seen=1.0),
               item("exp grows with the score", "exploring", seen=2.0),
               item("Something not yet in the graph", seen=3.0)]
    record = known.record_for(g, summary, "mathematics")
    linked = [r for r in record if r.get("idea") == weights]
    assert len(linked) == 1 and linked[0]["status"] == "exploring"  # a later miss under any name: not solid
    assert {"Exp turns scores into weights", "exp grows with the score"} <= set(linked[0]["names"])
    assert linked[0]["claim"].startswith("Softmax")
    assert prior.solid(record) == []
    assert any(r["concept"] == "Something not yet in the graph" and "idea" not in r for r in record)


def test_a_solid_idea_is_recognised_under_any_name_it_was_checked_under(tmp_path):
    g, weights, _ = graph_with(tmp_path)
    g.link("maths", {"exp grows with the score": weights})
    record = known.record_for(g, [item("exp grows with the score", "revisited")], "maths")
    assert prior.probes_solid({"concept": "Exp turns scores into weights"}, record)
    assert known.by_idea(g, [item("exp grows with the score", "revisited")])[weights]["status"] == "revisited"


def test_the_link_table_holds_no_evidence(tmp_path):
    g, weights, _ = graph_with(tmp_path)
    g.link("maths", {"exp grows with the score": weights})
    links = json.loads((tmp_path / "graph.json").read_text(encoding="utf-8"))["concepts"]
    assert all(set(v) == {"subject", "concept", "idea", "seen", "by"} for v in links.values())


def test_a_link_you_set_beats_the_name_match_and_the_matcher(tmp_path):
    g, weights, shares = graph_with(tmp_path)
    g.link("maths", {"Exp turns scores into weights": shares}, by="you")  # names match weights; you say shares
    assert g.idea_for("maths", "Exp turns scores into weights") == shares
    g.link("maths", {"Weights become shares": None}, by="you")  # you say it names no idea
    assert g.idea_for("maths", "Weights become shares") is None
    model = ScriptedModel([reply(("matches", {"matches": [{"concept": "Weights become shares", "idea": shares}]}))])
    g.add_idea("maths", "A new idea", "A new claim.", SRC)
    extract.link_record(g, model, "maths", ["Weights become shares", "Exp turns scores into weights"])
    assert model.requests == [] and g.idea_for("maths", "Weights become shares") is None  # never re-matched


def test_a_link_you_set_to_a_deleted_idea_is_matched_again(tmp_path):
    g, weights, shares = graph_with(tmp_path)
    g.link("maths", {"exp grows with the score": shares}, by="you")
    g.delete_idea(shares)
    assert g.unlinked("maths", ["exp grows with the score"]) == ["exp grows with the score"]
