"""R5 knowledge graph (SPEC §3.5, §8.2): ideas and reasoning chains from what Gecko taught, kept apart from
the learner evidence."""
from types import SimpleNamespace

from gecko.core.graph import KnowledgeGraph

TAUGHT = {"passed": 2, "open": False, "last_transfer": True}
HALF = {"passed": 1, "open": False, "last_transfer": False}  # a first check passed, no transfer yet

PLAN = {"nodes": [{"id": "s", "idea": "Variance scales by the square", "status": "known",
                   "says": "For a constant $c$, $\\mathrm{Var}(cX) = c^2\\,\\mathrm{Var}(X)$."},
                  {"id": "a", "idea": "Variances of independent variables add", "status": "taught",
                   "says": "For independent variables, $\\mathrm{Var}(X_1+\\dots+X_n) = n\\sigma^2$."},
                  {"id": "m", "idea": "Variance of the sample mean", "status": "now",
                   "says": "$\\mathrm{Var}(\\bar X_n) = \\sigma^2/n$."},
                  {"id": "g", "idea": "Why multiply by root n", "status": "goal",
                   "says": "$(\\bar X_n - \\mu)\\sqrt n$ has a fixed spread $\\sigma$."}],
        "edges": [{"from": "s", "to": "m"}, {"from": "a", "to": "m"}, {"from": "m", "to": "g"}]}


def session(id="one", progress=None, plan=PLAN, subject="maths", **view):
    return SimpleNamespace(id=id, subject=subject, plan=plan, progress=progress or {}, view=view,
                           history=[{}] * 7, evidence=[{"correct": True}])


def by_name(graph, name):
    return next(i for i in graph.view()["ideas"] if name in [i["name"], *i["names"]])


def test_a_taught_idea_enters_the_graph_with_the_chain_it_was_built_on(tmp_path):
    g = KnowledgeGraph(tmp_path / "graph.json")
    g.observe(session(progress={"a": TAUGHT, "m": TAUGHT}))
    mean = by_name(g, "Variance of the sample mean")
    assert mean["claim"].startswith("$\\mathrm{Var}(\\bar X_n)") and mean["sources"] == [{"session": "one", "message": 7, "via": "map"}]
    chain = next(c for c in g.view()["chains"] if c["conclusion"] == mean["id"])
    assert set(chain["premises"]) == {by_name(g, "Variance scales by the square")["id"],
                                      by_name(g, "Variances of independent variables add")["id"]}


def test_an_idea_not_yet_taught_is_not_recorded_as_taught(tmp_path):
    g = KnowledgeGraph(tmp_path / "graph.json")
    assert g.observe(session(progress={"m": HALF})) == []
    assert g.view() == {"ideas": [], "chains": [], "sources": []}


def test_the_graph_holds_no_evidence_about_the_student(tmp_path):
    g = KnowledgeGraph(tmp_path / "graph.json")
    g.observe(session(progress={"m": TAUGHT}))
    text = (tmp_path / "graph.json").read_text(encoding="utf-8")
    for word in ("correct", "status", "due", "passed", "confidence", "solid"):
        assert f'"{word}' not in text


def test_observing_every_turn_and_restarting_adds_nothing_twice(tmp_path):
    path = tmp_path / "graph.json"
    KnowledgeGraph(path).observe(session(progress={"m": TAUGHT}))
    KnowledgeGraph(path).observe(session(progress={"m": TAUGHT}))
    g = KnowledgeGraph(path)
    assert len(g.view()["ideas"]) == 3 and len(g.view()["chains"]) == 1
    assert len(by_name(g, "Variance of the sample mean")["sources"]) == 1


def test_the_same_claim_from_another_session_is_one_idea_with_both_sources(tmp_path):
    g = KnowledgeGraph(tmp_path / "graph.json")
    g.observe(session("one", progress={"m": TAUGHT}))
    renamed = {**PLAN, "nodes": [{**n, "idea": "Spread of the average"} if n["id"] == "m" else n
                                 for n in PLAN["nodes"]]}
    g.observe(session("two", progress={"m": TAUGHT}, plan=renamed))
    mean = by_name(g, "Spread of the average")
    assert mean["name"] == "Variance of the sample mean" and mean["names"] == ["Spread of the average"]
    assert [s["session"] for s in mean["sources"]] == ["one", "two"]


def test_typesetting_does_not_make_a_new_claim(tmp_path):
    g = KnowledgeGraph(tmp_path / "graph.json")
    a = g.add_idea("maths", "Conditional probability", "$P(A|B) = \\dfrac{P(A \\cap B)}{P(B)}$.", {"session": "x"})
    b = g.add_idea("Mathematics", "Conditioning", "$P(A|B)=\\frac{P(A\\cap B)}{P(B)}$", {"session": "y"})
    assert a == b


def test_similar_names_with_different_claims_stay_separate(tmp_path):
    g = KnowledgeGraph(tmp_path / "graph.json")
    a = g.add_idea("maths", "Variance of a sum", "For independent variables, variances add.", {"session": "x"})
    b = g.add_idea("maths", "Variance of a sum", "In general, Var(X+Y) = Var X + Var Y + 2 Cov(X, Y).",
                   {"session": "x"})
    assert a != b


def test_two_routes_to_one_conclusion_stay_two_chains(tmp_path):
    """"A and B lead to C" and "D leads to C" are two routes, not one pooled set of premises."""
    g = KnowledgeGraph(tmp_path / "graph.json")
    a, b, c, d = (g.add_idea("maths", n, n + " holds.", {"session": "x"}) for n in "ABCD")
    first = g.add_chain("maths", [a, b], c, {"session": "x"})
    second = g.add_chain("maths", [d], c, {"session": "y"})
    again = g.add_chain("maths", [b, a], c, {"session": "y"})  # same premises in another order: same chain
    chains = g.view()["chains"]
    assert first != second and again == first and len(chains) == 2
    assert {tuple(ch["premises"]) for ch in chains} == {tuple(sorted([a, b])), (d,)}


def test_a_notes_lesson_links_each_idea_to_its_notes_line(tmp_path):
    plan = {**PLAN, "nodes": [{**n, "line": 3} if n["id"] == "m" else n for n in PLAN["nodes"]]}
    g = KnowledgeGraph(tmp_path / "graph.json")
    g.observe(session(progress={"m": TAUGHT}, plan=plan, notes="line one\nline two\nline three"))
    assert by_name(g, "Variance of the sample mean")["sources"][0]["notes_line"] == 3


def test_one_subjects_view_leaves_out_the_others(tmp_path):
    g = KnowledgeGraph(tmp_path / "graph.json")
    g.observe(session(progress={"m": TAUGHT}))
    g.add_idea("history", "Causes of WW1", "Alliances turned a local war into a world war.", {"session": "h"})
    assert {i["subject"] for i in g.view("Maths")["ideas"]} == {"maths"}
    assert len(g.view("history")["ideas"]) == 1 and g.view("history")["chains"] == []


def test_a_real_lesson_puts_its_taught_idea_into_the_graph(tmp_path):
    from scripted_model import reply
    from test_teaching_cycle import NEW_CASE, check, lesson, page
    tutor, model, s = lesson(tmp_path, reply(page(), check(transfer=False)),
                             reply(("say", {"text": "Right."}), check(choices=NEW_CASE)),
                             reply(("say", {"text": "Held."})))
    g = KnowledgeGraph(tmp_path / "graph.json")
    s.send("ok")
    s.send("Answer: sin(x^2) (confidence 80%) My thinking: g goes in first")
    assert g.observe(tutor.store.load(s.id)) == []  # one check passed is not taught
    s.send("Answer: e^(3x) (confidence 80%) My thinking: the inside first again")
    g.observe(tutor.store.load(s.id))
    names = {i["name"] for i in g.view("maths")["ideas"]}
    assert names == {"Composite functions", "What a function does"}
    assert len(g.view()["chains"]) == 1
