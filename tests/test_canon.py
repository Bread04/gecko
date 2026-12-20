"""Knowledge Graph V2 (docs/design/knowledge-graph-v2.md): canonical concepts, atomic ideas, typed links,
understanding apart from review, safe migration. The organiser model is scripted; no live calls."""
import json

import pytest

from gecko.core import extract
from gecko.core.canon import atoms, migrate, naming, organise, queries, relations, store, understanding
from gecko.core.canon.store import KnowledgeMap
from gecko.core.graph import KnowledgeGraph
from gecko.core.knowledge import KnowledgeRecord

from scripted_model import ScriptedModel, reply

DAY = 86400.0
T0 = 1_800_000_000.0


def test_p0_choices_never_count_as_delayed_recall_or_clear_a_misconception():
    for extra in ({}, {"kind": "probe", "retention_check": True}):
        events = [{"at": T0, "correct": True, "picked": "A"},
                  {"at": T0 + DAY, "correct": True, "picked": "B", **extra}]
        u = understanding.assess(events, T0 + DAY)
        assert u["state"] == "LEARNING" and u["dimensions"]["recall"] == 0
        assert u["review"]["gap"] == 1 and u["review"]["status"] == "due"
        events[0].update(correct=False, misconception=True)
        u = understanding.assess(events, T0 + DAY)
        assert u["state"] == "SHAKY" and u["misconceptions"]


def test_p0_written_recall_needs_delay_new_session_no_hints_and_no_reteaching():
    first = {"at": T0, "session": "first", "correct": True, "picked": "A"}
    last = dict(at=T0 + DAY, session="next", correct=True, picked="My explanation", kind="recall",
                before_teaching=True, retention_check=True)
    for change in ({"hint_rung": 1}, {"session": "first"}, {"at": T0 + 4}, {"guessed": True},
                   {"before_teaching": False}, {"picked": ""}):
        u = understanding.assess([first, {**last, **change}], T0 + DAY)
        assert u["state"] != "SOLID" and not u["dimensions"]["recall"]
    u = understanding.assess([first, last], T0 + DAY)
    assert u["state"] == "SOLID" and u["dimensions"]["recall"] == u["dimensions"]["recognition"] == 1


def test_p0_map_context_and_reasons(tmp_path):
    w, a, b, c = _two(tmp_path)
    w.chain([a, b], c)
    w.answer("Variance of independent sums", True, T0, guessed=True)
    w.answer("Variance of independent sums", True, T0 + 30, picked="A")
    w.sync()
    s = w.snap(T0 + DAY)
    row = next(r for r in queries.recommendations(s) if r["id"] == b)
    assert "guess" in row["why"].lower() and row["review"] == "due"
    ctx = queries.tutor_context(s, c)
    assert {r["id"]: r["state"] for r in ctx["prerequisites"]} == {a: "UNCHECKED", b: "SHAKY"}
    assert ctx["targets"][0]["id"] == c and "picked" not in json.dumps(ctx)


def test_p0_map_open_uses_server_evidence_and_keeps_rubric_off_browser(tmp_path, monkeypatch):
    from gecko.core.canon.service import KnowledgeService
    from gecko.core.tutor import GeckoTutor
    from gecko.playground_prototype import __main__ as app

    w, a, b, c = _two(tmp_path)
    w.chain([a, b], c)
    name = "Variance of the sample mean"
    w.answer(name, True, T0, picked="A")
    w.sync()
    model = ScriptedModel([reply(("ask", {"kind": "recall", "concept": name, "prompt": "Explain the change.",
                                          "model_answer": "private rubric"}))])
    tutor = GeckoTutor(model, data_dir=tmp_path)
    for key, value in dict(tutor=tutor, graph=w.graph, knowledge=w.record, KNOWLEDGE_V2=True,
                           kservice=KnowledgeService(tmp_path, w.graph, w.record),
                           link_new_concepts=lambda state: None).items():
        monkeypatch.setattr(app, key, value)
    result = app.app_call("/app/open", {"mode": "learn", "goal": "Review", "map_target": c,
                                         "review_concept": name, "map_context": {"forged": True}})
    ctx = tutor.store.load(result["id"]).view["map_context"]
    assert len(ctx["prerequisites"]) == 2 and "forged" not in ctx
    assert result["message"]["card"]["kind"] == "recall"
    assert "private rubric" not in json.dumps(result)


# ------------------------------------------------------------------ helpers

class World:
    """A data folder with a graph, an evidence record and a map, joined the way the app joins them."""

    def __init__(self, path):
        self.dir = path
        self.graph = KnowledgeGraph(path / "graph.json")
        self.record = KnowledgeRecord(path / "knowledge.json")
        self.kmap = KnowledgeMap(path / migrate.MAP_FILE)
        self.events = {}

    def idea(self, name, claim, session="s1", subject="maths"):
        return self.graph.add_idea(subject, name, claim, {"session": session, "message": 1})

    def chain(self, premises, conclusion, session="s1"):
        return self.graph.add_chain("maths", premises, conclusion, {"session": session, "message": 2})

    def answer(self, concept, correct, at, **extra):
        self.events[f"e{len(self.events)}"] = {"session": extra.pop("session", "s1"), "concept": concept,
                                               "subject": "maths", "at": at, "correct": correct, "guessed": False,
                                               "independent": False, "retention_check": False, "practice": False,
                                               "prompt": "q", "thinking": "", "picked": None, "confidence": None,
                                               "misconception": False, "hint_rung": None, **extra}
        (self.dir / "knowledge.json").write_text(json.dumps({"events": self.events}), encoding="utf-8")

    def sync(self, migrating=False, now=T0):
        with self.kmap.change() as data:
            return migrate.sync(data, self.graph.view(), now, migrating)

    def snap(self, now=T0):
        return queries.Snapshot(self.kmap.read(), self.graph.view(), self.record.events(), self.graph.idea_for,
                                {}, now)

    def organise(self, said, migrating=False, now=T0):
        model = ScriptedModel([reply(("organise", said))])
        graph_ideas = {i["id"]: i for i in self.graph.view()["ideas"]}
        return organise.organise(self.kmap, graph_ideas, model, set(), migrating, now), model


def placed(idea_id, title, concept, type_="PRINCIPLE", **extra):
    return {"id": idea_id, "title": title, "type": type_, "concept": concept, "verdict": "ACCEPT", **extra}


STATS = {"domain": "Mathematics", "subject": "Probability and Statistics", "topic": "Conditional probability"}


# ------------------------------------------------------------------ TEST 1: one concept, many sources

def test_bayes_taught_in_five_lessons_is_one_concept_with_five_sources(tmp_path):
    w = World(tmp_path)
    claims = ["$P(A|B) = P(B|A)P(A)/P(B)$.", "Bayes' theorem reverses a conditional probability.",
              "The posterior depends on the prior.", "The evidence term normalises the posterior.",
              "A low base rate can make a positive test weak evidence."]
    ids = [w.idea(f"Bayes idea {n}", c, session=f"lesson{n}") for n, c in enumerate(claims)]
    w.idea("Same claim again", claims[0], session="lesson5")  # the graph already keeps one idea per claim
    w.sync()
    spellings = ["Bayes' theorem", "Bayes theorem", "Bayes's theorem", "bayes' Theorem", "Bayes’ theorem"]
    w.organise({"ideas": [placed(i, f"Bayes part {n}", spellings[n]) for n, i in enumerate(ids)],
                "concepts": [{"title": "Bayes' theorem", **STATS}], "relations": []})
    tree = queries.hierarchy(w.snap())
    real = [c for c in tree["concepts"].values() if not c["unsorted"]]
    assert len(real) == 1 and real[0]["title"] == "Bayes' theorem"
    assert real[0]["counts"]["ideas"] == 5 and real[0]["sources"] == 6
    path = [p["title"] for p in queries.concept_detail(w.snap(), real[0]["id"])["path"]]
    assert path == ["Mathematics", "Probability and Statistics", "Conditional probability", "Bayes' theorem"]


# ------------------------------------------------------------------ TEST 2: repeated imports

def test_importing_the_same_notes_twice_adds_nothing_twice(tmp_path):
    w = World(tmp_path)
    notes = "Expectation is linear.\nFor any X and Y, E[X + Y] = E[X] + E[Y], independent or not."
    record = ("record", {"ideas": [{"ref": "a1", "name": "Linearity of expectation", "claim":
                                    "For any X and Y, E[X+Y] = E[X] + E[Y].", "passage": 1}], "chains": []})
    model = ScriptedModel([reply(record), reply(record)])
    for _ in range(2):
        extract.build(w.graph, model, "maths", extract.note_passages(notes, extract.source_id("Week 1")))
        w.sync()
    assert len(model.requests) == 1 and len(w.kmap.read()["ideas"]) == 1
    gid = next(iter(w.kmap.read()["ideas"]))
    w.organise({"ideas": [placed(gid, "Linearity of expectation", "Expectation")], "concepts": [], "relations": []})
    again, model2 = w.organise({"ideas": [], "concepts": [], "relations": []})
    assert again["batches"] == 0 and model2.requests == []  # nothing pending: no second model call


# ------------------------------------------------------------------ TEST 3: atomic extraction

COMPOUND = "The sample mean has expectation mu, variance sigma^2/n and approaches a normal distribution as n grows."


def test_a_compound_claim_is_split_into_three_objectives_that_keep_their_assumptions(tmp_path):
    assert atoms.looks_compound(COMPOUND)
    assert not atoms.looks_compound("Expectation is linear.")
    w = World(tmp_path)
    gid = w.idea("Sample mean facts", COMPOUND)
    w.sync()
    iid = "i.i.d. observations with mean mu and variance sigma^2"
    parts = [{"title": "Expectation of the sample mean", "claim": "E[X̄] = mu.", "type": "FORMULA", "assumptions": [iid]},
             {"title": "Variance of the sample mean", "claim": "Var(X̄) = sigma^2/n.", "type": "FORMULA",
              "assumptions": [iid]},
             {"title": "Normal approximation of the sample mean", "claim": "For large n, X̄ is approximately normal.",
              "type": "PRINCIPLE", "assumptions": [iid, "finite variance"]}]
    w.organise({"ideas": [placed(gid, "Sample mean", "Sample mean", verdict="SPLIT", parts=parts)],
                "concepts": [], "relations": []})
    data = w.kmap.read()
    assert data["ideas"][gid]["status"] == "split" and len(data["ideas"][gid]["split_into"]) == 3
    kids = [data["ideas"][k] for k in data["ideas"][gid]["split_into"]]
    assert {k["title"] for k in kids} == {p["title"] for p in parts}
    assert all(iid in k["assumptions"] for k in kids)
    assert "finite variance" in next(k for k in kids if k["type"] == "PRINCIPLE")["assumptions"]
    tree = queries.hierarchy(w.snap())
    assert tree["totals"]["ideas"] == 3  # the parts are drawn, the original is kept behind them


def test_a_split_into_one_piece_or_trivial_copies_is_refused():
    parent = {"claim": "Expectation is linear.", "assumptions": []}
    assert atoms.validate_split(parent, [{"title": "x", "claim": "Expectation is linear."}]) == []
    assert atoms.validate_split(parent, [{"title": "a", "claim": "A."}]) == []


# ------------------------------------------------------------------ TEST 4: assumptions keep formulas apart

def test_similar_formulas_under_different_assumptions_are_never_merged(tmp_path):
    w = World(tmp_path)
    a = w.idea("Variance of a sum", "Var(X + Y) = Var(X) + Var(Y).")
    b = w.idea("Variance of a sum with covariance", "Var(X + Y) = Var(X) + Var(Y) + 2Cov(X, Y).", session="s2")
    w.sync()
    said = {"ideas": [placed(a, "Variance of a sum of independent variables", "Variance", "FORMULA",
                             assumptions=["X and Y independent"]),
                      placed(b, "Variance of a general sum", "Variance", "FORMULA", assumptions=["any X and Y"],
                             same_as=[{"id": a, "verdict": "same", "why": "both give Var(X+Y)"}])],
            "concepts": [], "relations": []}
    report, _ = w.organise(said)
    data = w.kmap.read()
    assert report["merged"] == 0 and data["ideas"][a]["status"] == data["ideas"][b]["status"] == "active"
    assert any(r["type"] == "CONTRASTS_WITH" for r in data["relations"].values())


def test_the_hard_rules_decide_not_the_model():
    from gecko.core.canon.resolve import decide
    d, p = {"type": "DEFINITION"}, {"type": "PROCEDURE"}
    assert decide(d, p, "same")[0] == "LINK"
    assert decide({"type": "FORMULA"}, {"type": "FORMULA"}, "same", migrating=True)[0] == "REVIEW"
    assert decide({"type": "FORMULA", "misconception": True}, {"type": "FORMULA"}, "same")[0] == "REVIEW"
    assert decide({"type": "FORMULA"}, {"type": "FORMULA"}, "same")[0] == "REUSE"
    assert decide({}, {}, "different")[0] == "CREATE"


# ------------------------------------------------------------------ TEST 5 and 6: understanding vs review

def test_importing_notes_establishes_no_understanding(tmp_path):
    w = World(tmp_path)
    w.graph.add_idea("maths", "Linearity of expectation", "E[X+Y] = E[X] + E[Y].", {"source": "src-1", "notes_line": 1})
    w.sync()
    snap = w.snap()
    assert all(u["state"] == "UNCHECKED" and u["review"]["status"] == "none" for u in snap.u.values())
    assert "not evidence" in next(iter(snap.u.values()))["basis"]


def test_a_solid_idea_can_be_due_for_review_at_the_same_time():
    events = [{"at": T0, "correct": True}, {"at": T0 + 1.5 * DAY, "correct": True}]
    later = understanding.assess(events, T0 + 6 * DAY)
    assert later["state"] == "SOLID" and later["review"]["status"] == "due"
    soon = understanding.assess(events, T0 + 2 * DAY)
    assert soon["state"] == "SOLID" and soon["review"]["status"] == "scheduled"


def test_shaky_is_a_demonstrated_miss_and_unchecked_is_no_evidence():
    assert understanding.assess([], T0)["state"] == "UNCHECKED"
    miss = understanding.assess([{"at": T0, "correct": False}], T0)
    assert miss["state"] == "SHAKY" and miss["answers"]["missed"] == 1
    mis = [{"at": T0 + i, "correct": i == 0, "misconception": i > 0} for i in range(3)]
    assert understanding.assess(mis, T0 + 5)["misconceptions"]


# ------------------------------------------------------------------ TEST 7: canonical naming

@pytest.mark.parametrize("raw,title,formula", [
    ("Read line 8: the scaled centred sample mean", "The scaled centred sample mean", ""),
    ("Bayes' theorem: P(A|B) = P(B|A)P(A)/P(B)", "Bayes' theorem", "P(A|B) = P(B|A)P(A)/P(B)"),
    ("Integration by parts: ∫ u dv = uv - ∫ v du", "Integration by parts", "∫ u dv = uv - ∫ v du"),
    ("As mentioned earlier, expectation is linear", "Expectation is linear", ""),
    ("Let's look at the chain rule", "The chain rule", ""),
    ("The product rule for differentiation (and how to use it", "The product rule for differentiation", ""),
    # regressions from the real record (2026-12-20): case and short inline maths carry meaning
    ("u is the differentiated factor", "u is the differentiated factor", ""),
    ("e^{-st} changes with t", "e^{-st} changes with t", ""),
    ("Evaluate $6\\div2(1+2)$ as 9", "Evaluate $6\\div2(1+2)$ as 9", ""),
    ("Substituting gives equation in $x_1$", "Substituting gives equation in $x_1$", ""),
    ("Mean of $\\frac{1}{n}\\sum_{i=1}^{n} X_i$ over many samples", "Mean of over many samples",
     "\\frac{1}{n}\\sum_{i=1}^{n} X_i"),
])
def test_context_and_formulas_leave_the_title(raw, title, formula):
    cleaned = naming.clean_title(raw)
    assert cleaned.title == title and cleaned.formula == formula


def test_titles_that_still_need_a_rewrite_are_flagged_and_a_bad_model_title_is_refused(tmp_path):
    assert "overview" in naming.clean_title("Why the CLT matters").flags
    assert naming.check_title("Using the previous answer, flip it")
    assert naming.check_title("Reversing conditional probabilities") == []
    w = World(tmp_path)
    gid = w.idea("Read line 8: the scaled centred sample mean", "Z = (X̄ - mu)/(sigma/sqrt(n)) is standard.")
    w.sync()
    w.organise({"ideas": [placed(gid, "Standardisation of the sample mean", "Sample mean")], "concepts": [],
                "relations": []})
    idea = w.kmap.read()["ideas"][gid]
    assert idea["title"] == "Standardisation of the sample mean"
    assert "Read line 8: the scaled centred sample mean" in idea["aliases"]
    gid2 = w.idea("Line 3 again", "Another claim entirely.")
    w.sync()
    report, _ = w.organise({"ideas": [placed(gid2, "Line 3 of this question", "Sample mean")], "concepts": [],
                            "relations": []})
    assert report["refused_titles"] == 1 and w.kmap.read()["ideas"][gid2]["title"] == "Line 3 again"


def test_aliases_and_acronyms_name_the_same_concept():
    assert naming.same_name("CLT", "Central Limit Theorem")
    assert naming.same_name("Central limit theorem", "central Limit theorem")
    assert not naming.same_name("Bayes' theorem", "Conditional probability")


# ------------------------------------------------------------------ TEST 8: shared knowledge across subjects

def test_one_concept_can_sit_in_two_subjects_without_a_copy(tmp_path):
    w = World(tmp_path)
    a = w.idea("Laplace transform definition", "F(s) = ∫_0^∞ f(t) e^{-st} dt.")
    b = w.graph.add_idea("physics", "Laplace impedance", "In the s-domain an inductor has impedance sL.",
                         {"session": "c1", "message": 1})
    w.sync()
    w.organise({"ideas": [placed(a, "Definition of the Laplace transform", "Laplace transform", "DEFINITION")],
                "concepts": [{"title": "Laplace transform", "domain": "Mathematics", "subject": "Differential equations",
                              "topic": "Integral transforms"}], "relations": []})
    w.organise({"ideas": [placed(b, "Impedance in the s-domain", "Laplace Transform", "APPLICATION")],
                "concepts": [{"title": "Laplace Transform", "domain": "Engineering", "subject": "Circuit analysis",
                              "topic": "Transient analysis"}], "relations": []})
    data = w.kmap.read()
    live = [c for c in data["concepts"].values() if not c.get("merged_into")]
    assert len(live) == 1 and len(live[0]["topics"]) == 2
    tree = queries.hierarchy(w.snap())
    homes = [t["title"] for d in tree["domains"] for s in d["subjects"] for t in s["topics"] if live[0]["id"] in t["concepts"]]
    assert sorted(homes) == ["Integral transforms", "Transient analysis"]


# ------------------------------------------------------------------ TEST 9 and 10: steps and cycles

def _two(tmp_path):
    w = World(tmp_path)
    a = w.idea("Variance scaling", "Var(cX) = c^2 Var(X).")
    b = w.idea("Variance of independent sums", "For independent X, Y: Var(X+Y) = Var X + Var Y.")
    c = w.idea("Variance of the sample mean", "Var(X̄) = sigma^2/n.")
    return w, a, b, c


def test_a_circular_mandatory_prerequisite_is_refused_or_flagged(tmp_path):
    w, a, b, c = _two(tmp_path)
    w.chain([a], b)
    w.chain([b], a, session="s2")  # the graph lets this in; the map must not treat it as a prerequisite
    report = w.sync()
    assert report["steps_added"] == 1 and report["steps_flagged_cycle"] == 1
    data = w.kmap.read()
    assert relations.find_cycles(data) == []
    assert any(r["kind"] == "cycle" for r in data["reviews"].values())
    assert relations.add_relation(data, a, "REQUIRES", b, "x")[1] == "cycle"
    assert relations.add_step(data, c, [b])[1] == "added"
    assert relations.add_step(data, a, [c])[1] == "cycle"  # a -> c -> b -> a
    assert relations.add_relation(data, a, "REQUIRES", a, "x")[1] == "self"


def test_a_step_that_needs_two_ideas_keeps_both(tmp_path):
    w, a, b, c = _two(tmp_path)
    w.chain([a, b], c)
    w.sync()
    snap = w.snap()
    tree = queries.reasoning(snap, c)["trees"][0]
    assert len(tree["routes"]) == 1 and {p["id"] for p in tree["routes"][0]["premises"]} == {a, b}
    assert tree["routes"][0]["mode"] == "all"
    path = queries.learning_path(snap, c)
    assert [s["id"] for s in path["steps"]][-1] == c and {s["id"] for s in path["steps"][:2]} == {a, b}


def test_two_routes_to_one_idea_stay_alternatives(tmp_path):
    w, a, b, c = _two(tmp_path)
    w.chain([a, b], c)
    w.chain([b], c, session="s2")
    w.answer("Variance of independent sums", True, T0)
    w.answer("Variance of independent sums", True, T0 + 2 * DAY)
    w.sync()
    snap = w.snap(T0 + 2 * DAY)
    routes = queries.reasoning(snap, c)["trees"][0]["routes"]
    assert sorted(len(r["premises"]) for r in routes) == [1, 2]
    path = queries.learning_path(snap, c)
    goal = path["steps"][-1]
    assert goal["needs"] == ["Variance of independent sums"] and len(goal["alternatives"]) == 1


# ------------------------------------------------------------------ TEST 11, 20: merges and their undo

def test_a_merge_keeps_sources_evidence_and_links_and_can_be_undone(tmp_path):
    w, a, b, c = _two(tmp_path)
    dup = w.idea("Scaling a variable scales variance", "Scaling X by c multiplies its variance by c squared.",
                 session="s9")
    w.chain([dup, b], c)
    w.answer("Scaling a variable scales variance", True, T0)
    w.sync()
    with w.kmap.change() as data:
        entry = store.merge_ideas(data, a, dup, now=T0)
    snap = w.snap(T0 + 1)
    assert {s["session"] for s in snap.sources(a)} == {"s1", "s9"}
    assert snap.u[a]["answers"]["total"] == 1 and snap.u[dup]["answers"]["total"] == 0
    assert {p["id"] for r in queries.reasoning(snap, c)["trees"][0]["routes"] for p in r["premises"]} == {a, b}
    assert "Scaling a variable scales variance" in w.kmap.read()["ideas"][a]["aliases"]
    with w.kmap.change() as data:
        store.unmerge(data, entry["id"], now=T0 + 2)
    snap = w.snap(T0 + 3)
    assert snap.u[dup]["answers"]["total"] == 1 and snap.u[a]["answers"]["total"] == 0
    assert w.kmap.read()["ideas"][a]["aliases"] == [] and w.kmap.read()["ideas"][dup]["status"] == "active"


def test_a_duplicate_in_review_is_merged_only_when_the_student_says_so(tmp_path):
    w, a, b, c = _two(tmp_path)
    w.sync()
    with w.kmap.change() as data:
        rid = store.add_review(data, "duplicate", [a, b], "maybe")
        store.resolve_review(data, rid, "keep")
    assert w.kmap.read()["ideas"][b]["status"] == "active"
    gid = next(i for i in w.kmap.read()["ideas"] if i == b)
    report, _ = w.organise({"ideas": [placed(gid, "Variance of independent sums", "Variance",
                                             same_as=[{"id": a, "verdict": "same"}])], "concepts": [], "relations": []})
    assert report["merged"] == 0  # kept apart once is kept apart


# ------------------------------------------------------------------ TEST 12: deleting a lesson

def test_removing_one_lesson_keeps_knowledge_another_lesson_supports(tmp_path):
    w = World(tmp_path)
    shared = w.idea("Linearity", "E[X+Y] = E[X] + E[Y].", session="s1")
    w.idea("Linearity", "E[X+Y] = E[X] + E[Y].", session="s2")
    only = w.idea("Only once", "A claim only lesson one made.", session="s1")
    w.sync()
    w.graph.delete_source("s1")
    report = w.sync()
    data = w.kmap.read()
    assert data["ideas"][shared]["status"] == "active" and data["ideas"][only]["status"] == "archived"
    assert report["ideas_archived"] == 1 and only in data["ideas"]  # archived, never deleted
    w.idea("Only once", "A claim only lesson one made.", session="s3")
    assert w.sync()["ideas_restored"] == 1


# ------------------------------------------------------------------ TEST 13: migration integrity

def test_migration_keeps_every_answer_reachable_and_writes_only_the_map(tmp_path):
    w, a, b, c = _two(tmp_path)
    w.chain([a, b], c)
    w.answer("Variance scaling", True, T0)
    w.answer("Variance of the sample mean", False, T0 + 10)
    before = {n: (tmp_path / n).read_bytes() for n in ("graph.json", "knowledge.json")}
    dry = migrate.run(tmp_path, dry_run=True, now=T0)
    assert dry["ideas_added"] == 3 and not (tmp_path / migrate.MAP_FILE).exists()
    real = migrate.run(tmp_path, now=T0)
    assert (tmp_path / "backups").exists() and real["mapping"] == {a: a, b: b, c: c}
    assert {n: (tmp_path / n).read_bytes() for n in before} == before
    snap = w.snap(T0 + 20)
    assert snap.u[a]["state"] == "LEARNING" and snap.u[c]["state"] == "SHAKY"
    with w.kmap.change() as data:
        store.edit(data, "rename_idea", a, "Scaling and variance")
    again = migrate.run(tmp_path, now=T0 + 30)
    assert again["ideas_added"] == 0 and w.kmap.read()["ideas"][a]["title"] == "Scaling and variance"
    assert "Rollback" in migrate.summary(again)


def test_the_student_s_rename_survives_the_organiser(tmp_path):
    w, a, b, c = _two(tmp_path)
    w.sync()
    with w.kmap.change() as data:
        store.edit(data, "rename_idea", a, "My name for it")
    w.organise({"ideas": [placed(a, "Scaling of variance", "Variance")], "concepts": [], "relations": []})
    assert w.kmap.read()["ideas"][a]["title"] == "My name for it"


# ------------------------------------------------------------------ TEST 15, 16: explanations and diagnosis

def test_every_link_says_why_it_exists(tmp_path):
    w, a, b, c = _two(tmp_path)
    w.chain([a, b], c)
    w.sync()
    detail = queries.idea_detail(w.snap(), c)
    why = detail["routes"][0]["explanation"]
    assert "Variance scaling" in why and "Variance of independent sums" in why and "together lead to" in why
    assert detail["routes"][0]["sources"] == ["A lesson with no stated goal (s1)"]
    data = w.kmap.read()
    assert relations.add_relation(data, a, "EXPLAINS", c, "")[1] == "unexplained"
    key, why = relations.add_relation(data, a, "EXPLAINS", c, "Scaling is why the 1/n becomes 1/n^2.")
    assert why == "added" and data["relations"][key]["explanation"]


def test_an_unchecked_prerequisite_is_suspected_and_diagnosed_before_any_reteaching(tmp_path):
    w, a, b, c = _two(tmp_path)
    w.chain([a, b], c)
    w.answer("Variance of the sample mean", False, T0)
    w.answer("Variance of independent sums", False, T0)
    w.sync()
    report = queries.weakness(w.snap(T0 + 5), c)
    gaps = {g["id"]: g for g in report["gaps"]}
    assert gaps[a]["status"] == "suspected" and gaps[a]["action"] == "diagnose"
    assert gaps[b]["status"] == "confirmed" and gaps[b]["action"] == "repair"
    recs = queries.recommendations(w.snap(T0 + 5))
    assert [r["action"] for r in recs if r["id"] == a] == ["diagnose"]


# ------------------------------------------------------------------ TEST 19: model failure

@pytest.mark.parametrize("bad", [reply(text="no tool call"), reply(("organise", "{not json")),
                                 reply(("organise", {"ideas": "nope"}))])
def test_a_malformed_organiser_reply_changes_nothing_and_stays_pending(tmp_path, bad):
    w, a, b, c = _two(tmp_path)
    w.sync()
    before = w.kmap.read()
    report = organise.organise(w.kmap, {}, ScriptedModel([bad]), set())
    assert report["failed"] == 1 and w.kmap.read() == before and len(organise.pending(before)) == 3


def test_unknown_ids_and_types_are_refused_not_guessed(tmp_path):
    w, a, b, c = _two(tmp_path)
    w.sync()
    report, _ = w.organise({"ideas": [placed("ghost", "Ghost", "X"), placed(a, "Variance scaling", "Variance", "THEOREM")],
                            "concepts": [], "relations": [{"source": a, "type": "REQUIRES", "target": "ghost",
                                                           "why": "x"}]})
    data = w.kmap.read()
    assert report["unknown_ids"] == 2 and report["bad_types"] == 1 and data["ideas"][a]["type"] is None
    assert any(r["kind"] == "classification" for r in data["reviews"].values())
    assert "ghost" not in data["ideas"] and not data["relations"]


def test_an_answered_idea_is_never_set_aside(tmp_path):
    w, a, b, c = _two(tmp_path)
    w.sync()
    graph_ideas = {i["id"]: i for i in w.graph.view()["ideas"]}
    model = ScriptedModel([reply(("organise", {"ideas": [placed(a, "Variance scaling", "Variance", verdict="DISCARD"),
                                                         placed(b, "Variance of sums", "Variance", verdict="DISCARD")],
                                               "concepts": [], "relations": []}))])
    organise.organise(w.kmap, graph_ideas, model, evidenced={a})
    data = w.kmap.read()
    assert data["ideas"][a]["status"] == "active" and data["ideas"][b]["status"] == "set_aside"


def test_concepts_with_the_same_name_become_one_and_the_merge_undoes(tmp_path):
    w, a, b, c = _two(tmp_path)
    w.sync()
    with w.kmap.change() as data:
        x = store.add_concept(data, "Central limit theorem")
        data["concepts"]["c-other"] = {"id": "c-other", "title": "CLT", "aliases": [], "topics": [], "subjects": [],
                                       "by": {}}
        data["ideas"][a]["concepts"] = ["c-other"]
    report = organise.consolidate(w.kmap)
    data = w.kmap.read()
    assert report["merged_by_name"] == 1 and data["ideas"][a]["concepts"] == [x]
    with w.kmap.change() as data:
        store.unmerge(data, data["merges"][-1]["id"])
    assert w.kmap.read()["ideas"][a]["concepts"] == ["c-other"]


def test_search_finds_ideas_by_alias_and_concepts_by_name(tmp_path):
    w = World(tmp_path)
    gid = w.idea("Read line 8: the scaled centred sample mean", "Z is standard normal.")
    w.sync()
    w.organise({"ideas": [placed(gid, "Standardisation of the sample mean", "Sample mean")],
                "concepts": [{"title": "Sample mean", **STATS}], "relations": []})
    snap = w.snap()
    assert queries.search(snap, "scaled centred")[0]["id"] == gid
    assert any(h["kind"] == "concept" for h in queries.search(snap, "sample mean"))


# ------------------------------------------------------------------ the service the app calls

def test_the_service_serves_every_view_and_applies_corrections(tmp_path):
    from gecko.core.canon.service import KnowledgeService
    w, a, b, c = _two(tmp_path)
    w.chain([a, b], c)
    w.answer("Variance of independent sums", False, T0)
    svc = KnowledgeService(tmp_path, w.graph, w.record, lambda: {"s1": "Averages"})
    svc.sync()
    tree = svc.read("hierarchy", {})
    assert tree["exists"] and not tree["organised"] and tree["totals"]["ideas"] == 3
    concept = next(iter(tree["concepts"]))
    assert svc.read("concept", {"id": concept})["title"] == "From Averages"  # unorganised: grouped by lesson, said so
    for kind in ("idea", "path", "weakness", "reasoning"):
        assert svc.read(kind, {"id": c})
    assert svc.read("search", {"q": "scaling"})["hits"][0]["id"] == a
    assert any(r["action"] == "repair" for r in svc.read("next", {})["next"])
    svc.change("edit", {"op": "rename_idea", "target": a, "value": "Scaling a variance"})
    assert "Scaling a variance" in svc.read("idea", {"id": c})["routes"][0]["explanation"]  # renames carry into links
    merged = svc.change("merge", {"keep": a, "drop": b})
    assert svc.read("idea", {"id": a})["merged_from"]
    svc.change("unmerge", {"id": merged["id"]})
    assert not svc.read("idea", {"id": a})["merged_from"]
    with pytest.raises(KeyError):
        svc.read("nope", {})
    with pytest.raises(ValueError):
        svc.change("edit", {"op": "rename_idea", "target": a, "value": " "})


def test_the_bulk_lookup_matches_one_at_a_time(tmp_path):
    w, a, b, c = _two(tmp_path)
    w.graph.link("maths", {"my name for scaling": a}, by="you")
    pairs = [("maths", "Variance scaling"), ("maths", "my name for scaling"), ("maths", "unknown"), ("physics", "x")]
    assert w.graph.ideas_for(pairs) == {p: w.graph.idea_for(*p) for p in pairs}
