"""R5 graph construction (SPEC §8.2): read what was taught, find its claims and chains, merge them by identity,
independent of the lesson map."""
import json
from types import SimpleNamespace

from gecko.core import extract
from gecko.core.graph import KnowledgeGraph

from scripted_model import ScriptedModel, reply

PAGE = {"title": "Spread of the average", "question": "Why do averages of many rolls bunch up?",
        "notes": "Adding n independent rolls adds their variances, so the total has variance n times sigma squared.",
        "result": {"statement": "$\\mathrm{Var}(\\bar X_n) = \\sigma^2/n$", "kind": "derived"}}


def call(i, name, args):
    return {"id": f"c{i}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}


def lesson(id="s1"):
    history = [
        {"role": "user", "content": "I think averages are less spread out because big and small cancel."},
        {"role": "assistant", "content": None, "tool_calls": [call(1, "teach", PAGE)]},
        {"role": "tool", "tool_call_id": "c1", "content": "shown to the student"},
        {"role": "assistant", "content": None, "tool_calls": [call(2, "teach", {**PAGE, "title": "Draft"})]},
        {"role": "tool", "tool_call_id": "c2", "content": "REFUSED: the page does not teach yet"},
        {"role": "assistant", "content": None, "tool_calls": [call(3, "say", {"text": "Right."}),
                                                              call(4, "ask", {"prompt": "What is Var(2X)?"})]},
        {"role": "tool", "tool_call_id": "c3", "content": "shown"},
    ]
    return SimpleNamespace(id=id, subject="maths", history=history)


ADD = {"ref": "a1", "name": "Variances of independent variables add",
       "claim": "For independent variables, the variance of a sum is the sum of the variances.", "passage": 1}
MEAN = {"ref": "a2", "name": "Variance of the sample mean", "claim": "$\\mathrm{Var}(\\bar X_n) = \\sigma^2/n$.",
        "passage": 1}
SCALE = {"ref": "a3", "name": "Variance scales by the square", "claim": "$\\mathrm{Var}(cX) = c^2\\mathrm{Var}(X)$.",
         "passage": 1}
RECORD = ("record", {"ideas": [ADD, MEAN, SCALE], "chains": [{"premises": ["a1", "a3"], "conclusion": "a2"}]})


def test_only_teaching_the_student_was_shown_is_read():
    found = extract.passages(lesson())
    assert len(found) == 1 and found[0].source == {"session": "s1", "message": 1}
    assert "Spread of the average" in found[0].text and "averages are less spread" not in found[0].text


def test_a_lesson_becomes_ideas_and_a_chain_and_is_not_read_twice(tmp_path):
    graph = KnowledgeGraph(tmp_path / "graph.json")
    model = ScriptedModel([reply(RECORD)])
    built = extract.build(graph, model, "maths", extract.passages(lesson()))
    assert len(built.ideas) == 3 and len(built.chains) == 1 and built.covered == 1
    chain = graph.view()["chains"][0]
    names = {i["id"]: i["name"] for i in graph.view()["ideas"]}
    assert names[chain["conclusion"]] == "Variance of the sample mean"
    assert {names[p] for p in chain["premises"]} == {"Variances of independent variables add",
                                                     "Variance scales by the square"}
    again = extract.build(graph, model, "maths", extract.passages(lesson()))
    assert again.covered == 0 and len(model.requests) == 1  # covered teaching is never sent again


def test_the_auditor_joins_the_same_claim_in_other_words(tmp_path):
    graph = KnowledgeGraph(tmp_path / "graph.json")
    extract.build(graph, ScriptedModel([reply(RECORD)]), "maths", extract.passages(lesson("s1")))
    held = next(i for i in graph.view()["ideas"] if i["name"] == "Variance of the sample mean")
    other = {"ref": "b1", "name": "Spread of the average",
             "claim": "The sample mean of n independent draws has variance sigma squared over n.", "passage": 1}
    model = ScriptedModel([reply(("record", {"ideas": [other], "chains": []})),
                           reply(("links", {"links": [{"new": "b1", "same_as": held["id"]},
                                                      {"new": "b1", "same_as": "made-up"}]}))])
    extract.build(graph, model, "maths", extract.passages(lesson("s2")))
    assert len(graph.view()["ideas"]) == 3
    idea = next(i for i in graph.view()["ideas"] if i["id"] == held["id"])
    assert idea["names"] == ["Spread of the average"] and other["claim"] in idea["statements"]
    assert [s["session"] for s in idea["sources"]] == ["s1", "s2"]
    assert "Already held" in model.requests[1]["messages"][0]["content"]  # the auditor sees claims, not chains
    assert "premises" not in model.requests[1]["messages"][0]["content"]


def test_a_chain_with_a_missing_end_is_dropped_and_a_redundant_route_removed(tmp_path):
    graph = KnowledgeGraph(tmp_path / "graph.json")
    chains = [{"premises": ["a1"], "conclusion": "a2"}, {"premises": ["a1", "a3"], "conclusion": "a2"},
              {"premises": ["a9"], "conclusion": "a2"}, {"premises": ["a2"], "conclusion": "a2"}]
    built = extract.build(graph, ScriptedModel([reply(("record", {"ideas": [ADD, MEAN, SCALE], "chains": chains}))]),
                          "maths", extract.passages(lesson()))
    assert built.dropped == 3
    assert [len(c["premises"]) for c in graph.view()["chains"]] == [1]


def test_a_failed_read_leaves_the_teaching_to_be_read_again(tmp_path):
    graph = KnowledgeGraph(tmp_path / "graph.json")
    built = extract.build(graph, ScriptedModel([reply(text="I could not do it")]), "maths",
                          extract.passages(lesson()))
    assert built.error and built.covered == 0
    assert len(graph.uncovered(extract.passages(lesson()))) == 1


def test_questions_are_not_claims(tmp_path):
    graph = KnowledgeGraph(tmp_path / "graph.json")
    asked = {"ref": "q", "name": "Why", "claim": "Why do averages bunch up?", "passage": 1}
    extract.build(graph, ScriptedModel([reply(("record", {"ideas": [asked, ADD], "chains": []}))]), "maths",
                  extract.passages(lesson()))
    assert [i["name"] for i in graph.view()["ideas"]] == ["Variances of independent variables add"]


def test_deleting_a_session_keeps_what_was_also_taught_elsewhere(tmp_path):
    graph = KnowledgeGraph(tmp_path / "graph.json")
    extract.build(graph, ScriptedModel([reply(RECORD)]), "maths", extract.passages(lesson("s1")))
    only_add = ("record", {"ideas": [ADD], "chains": []})
    extract.build(graph, ScriptedModel([reply(only_add), reply(("links", {"links": []}))]), "maths",
                  extract.passages(lesson("s2")))
    removed = graph.delete_source("s1")
    left = graph.view()
    assert [i["name"] for i in left["ideas"]] == ["Variances of independent variables add"]
    assert left["chains"] == [] and len(removed["ideas"]) == 2
    assert len(graph.uncovered(extract.passages(lesson("s1")))) == 1  # its teaching can be read again


def test_deleting_an_idea_removes_the_chains_that_use_it(tmp_path):
    graph = KnowledgeGraph(tmp_path / "graph.json")
    extract.build(graph, ScriptedModel([reply(RECORD)]), "maths", extract.passages(lesson()))
    scale = next(i for i in graph.view()["ideas"] if i["name"] == "Variance scales by the square")
    assert len(graph.delete_idea(scale["id"])["chains"]) == 1 and graph.view()["chains"] == []


def test_imported_notes_point_back_to_their_lines(tmp_path):
    graph = KnowledgeGraph(tmp_path / "graph.json")
    notes = "\n".join(f"line {n}" for n in range(1, 10)) + "\nVariances of independent variables add."
    source = graph.add_source("week 3.md", "maths", extract.source_id("week 3.md"))
    items = extract.note_passages(notes, source)
    assert [p.source["notes_line"] for p in items] == [1, 7]
    found = {**ADD, "passage": 2}
    extract.build(graph, ScriptedModel([reply(("record", {"ideas": [found], "chains": []}))]), "maths", items)
    idea = graph.view()["ideas"][0]
    assert idea["sources"] == [{"source": source, "notes_line": 7}]
    assert graph.view("maths")["sources"][0]["name"] == "week 3.md"


def test_layout_is_kept_apart_from_meaning(tmp_path):
    graph = KnowledgeGraph(tmp_path / "graph.json")
    graph.save_positions({"abc": [1, 2], "bad": "x"})
    assert graph.positions() == {"abc": [1.0, 2.0]} and not (tmp_path / "graph.json").exists()
