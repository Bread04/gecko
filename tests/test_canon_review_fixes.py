"""Regression tests for the review of the knowledge map (docs/reviews/knowledge-map-review-2026-12-20.md).
Each test names the finding it guards."""
import json
import time

from gecko.core import known
from gecko.core.canon import organise, queries, relations, store
from gecko.core.canon.service import KnowledgeService
from gecko.core.graph import KnowledgeGraph
from gecko.core.knowledge import KnowledgeRecord

from test_canon import DAY, STATS, T0, World, placed


def _organised(w, ids_titles, concept="Bayes' theorem", rels=()):
    w.sync()
    w.organise({"ideas": [placed(i, t, concept) for i, t in ids_titles],
                "concepts": [{"title": concept, **STATS}], "relations": list(rels)})


# ------------------------------------------------------------------ C1, C2: the file layer at scale

def _big_folder(path, n=3000):
    ideas = {f"i{k:05d}": {"id": f"i{k:05d}", "subject": "maths", "name": f"Idea {k}", "names": [f"Alt {k}"],
                           "claim": f"Claim {k}.", "sources": [{"session": f"s{k % 50}", "message": 1}]} for k in range(n)}
    (path / "graph.json").write_text(json.dumps({"ideas": ideas, "chains": {}, "coverage": {}, "sources": {},
                                                 "concepts": {}}), encoding="utf-8")
    events = {f"e{k}": {"session": "s1", "concept": f"Idea {k}", "subject": "maths", "at": T0 - k, "correct": k % 3 > 0,
                        "guessed": False, "independent": False, "retention_check": False, "practice": False,
                        "prompt": "q", "thinking": "", "picked": None, "confidence": None, "hint_rung": None,
                        "misconception": False} for k in range(0, n, 2)}
    (path / "knowledge.json").write_text(json.dumps({"events": events}), encoding="utf-8")
    return KnowledgeGraph(path / "graph.json"), KnowledgeRecord(path / "knowledge.json")


def test_c1_bulk_lookup_gives_idea_for_answers_in_one_pass(tmp_path):
    graph, record = _big_folder(tmp_path)
    pairs = [(e["subject"], e["concept"]) for e in record.events()] + [("maths", "Alt 7"), ("maths", "nothing")]
    t0 = time.perf_counter()
    bulk = graph.ideas_for(pairs)
    assert time.perf_counter() - t0 < 2.0  # was minutes: every pair scanned every idea
    for pair in pairs[:40] + pairs[-2:]:
        assert bulk[pair] == graph.idea_for(*pair)
    assert bulk[("maths", "Alt 7")] == "i00007" and bulk[("maths", "nothing")] is None


def test_c1_a_cold_map_over_real_files_opens_in_seconds_not_minutes(tmp_path):
    graph, record = _big_folder(tmp_path)
    svc = KnowledgeService(tmp_path, graph, record)
    t0 = time.perf_counter()
    svc.sync()
    snap = svc.snapshot()
    assert time.perf_counter() - t0 < 5.0
    assert sum(len(v) for v in snap.events.values()) == len(record.events())


def test_c2_attach_reads_the_graph_once_for_the_whole_summary(tmp_path):
    graph, record = _big_folder(tmp_path, n=400)
    calls = {"bulk": 0}
    real = graph.ideas_for

    def counted(pairs):
        calls["bulk"] += 1
        return real(pairs)

    graph.ideas_for = counted
    graph.idea_for = lambda *a: (_ for _ in ()).throw(AssertionError("idea_for called per item"))
    items = known.attach(graph, record.summary())
    assert calls["bulk"] == 1 and len(items) == len(record.summary())
    assert all(i["idea"] for i in items)


# ------------------------------------------------------------------ H1: prerequisite relations are prerequisites

def test_h1_a_requires_relation_is_walked_and_drawn_as_a_prerequisite(tmp_path):
    w = World(tmp_path)
    base = w.idea("Conditional probability", "P(A|B) is the share of B inside A.")
    goal = w.idea("Bayes' theorem", "P(A|B) = P(B|A)P(A)/P(B).")
    _organised(w, [(base, "Conditional probability"), (goal, "Bayes' theorem")],
               rels=[{"source": goal, "type": "REQUIRES", "target": base, "why": "Bayes rewrites a conditional."}])
    snap = w.snap()
    assert [st["premises"] for st in snap.into[goal]] == [[base]]
    assert [s["id"] for s in queries.learning_path(snap, goal)["steps"]] == [base, goal]
    assert [g["id"] for g in queries.weakness(snap, goal)["gaps"]] == [base]
    detail = queries.concept_detail(snap, snap.concept_of[goal][0])
    assert any(st["relation_id"] and st["conclusion"] == goal for st in detail["steps"])
    assert not any(r["type"] == "REQUIRES" for r in detail["relations"])  # not also a loose dashed line


def test_h1_a_relation_that_repeats_a_step_is_not_counted_twice(tmp_path):
    w = World(tmp_path)
    base = w.idea("Base", "A base claim.")
    goal = w.idea("Goal", "A goal claim.")
    w.chain([base], goal)
    _organised(w, [(base, "Base claim"), (goal, "Goal claim")],
               rels=[{"source": goal, "type": "REQUIRES", "target": base, "why": "The goal uses the base."}])
    assert len(w.snap().into[goal]) == 1


# ------------------------------------------------------------------ H4: a corrected misconception is history

def test_h4_a_misconception_corrected_by_a_later_recall_is_no_longer_a_gap(tmp_path):
    first = understanding_of([(False, T0, True), (True, T0 + 2 * DAY, False)])
    assert first["misconceptions"] == [] and first["past_misconceptions"] == 1
    still = understanding_of([(True, T0, False), (False, T0 + DAY, True)])
    assert len(still["misconceptions"]) == 1 and still["past_misconceptions"] == 0
    same_day = understanding_of([(False, T0, True), (True, T0 + 600, False)])  # recall straight after is not recall
    assert len(same_day["misconceptions"]) == 1


def understanding_of(answers):
    from gecko.core.canon import understanding
    events = [{"correct": ok, "at": at, "misconception": mis, "guessed": False, "hint_rung": None} for ok, at, mis in answers]
    return understanding.assess(events, T0 + 3 * DAY)


# ------------------------------------------------------------------ H5: search finds what a student types

def test_h5_search_by_word_order_initials_typo_and_formula(tmp_path):
    w = World(tmp_path)
    ibp = w.idea("Integration by parts", "Integrate u dv as uv minus the integral of v du.")
    bayes = w.idea("Bayes", "The posterior is the prior times the likelihood over the evidence.")
    _organised(w, [(ibp, "Integration by parts formula")], concept="Integration by parts")
    w.organise({"ideas": [placed(bayes, "Bayes' theorem reverses a conditional", "Bayes' theorem")],
                "concepts": [{"title": "Bayes' theorem", **STATS}], "relations": []})
    snap = w.snap()
    first = lambda q: (queries.search(snap, q) or [{}])[0].get("title")
    assert first("integration parts") == "Integration by parts"  # words in any order, a word skipped
    assert first("IBP") == "Integration by parts"                 # initials
    assert first("bayes theorm") == "Bayes' theorem"              # one typo
    assert any(h["id"] == ibp for h in queries.search(snap, "u dv"))  # words of the claim or formula
    assert queries.search(snap, "zzzz") == []
    assert queries.search(snap, "conditional probability")[0]["kind"] == "topic"  # the exact name comes first
    page = queries.search_page(snap, "integration", limit=1)
    assert len(page["hits"]) == 1 and page["total"] >= 2


# ------------------------------------------------------------------ H2, H3: decisions a student can make

def test_h2_reviews_show_both_claims_and_put_exact_duplicates_first(tmp_path):
    w = World(tmp_path)
    a = w.idea("Softmax sums", "The softmax shares sum to 1.")
    b = w.idea("Shares sum", "For any number of classes the softmax shares sum to exactly 1.")
    c = w.idea("Product rule", "The derivative of uv is u'v + uv'.")
    d = w.idea("Power rule", "The derivative of x^n is n x^(n-1).")
    w.sync()
    w.organise({"ideas": [placed(a, "Softmax shares sum to one", "Softmax"), placed(b, "Softmax shares sum to one", "Softmax"),
                          placed(c, "Product rule for derivatives", "Derivative rules"),
                          placed(d, "Power rule for derivatives", "Derivative rules", type_="FORMULA")],
                "concepts": [{"title": "Softmax", **STATS}, {"title": "Derivative rules", **STATS}], "relations": []})
    with w.kmap.change() as data:
        store.add_review(data, "duplicate", [c, d], "similar wording", T0)
        store.add_review(data, "duplicate", [a, b], "similar wording", T0)
        store.add_review(data, "classification", [c], "type not recognised: 'DERIVATION'", T0)
    svc = KnowledgeService(tmp_path, w.graph, w.record)
    out = svc.read("reviews", {})
    first = out["reviews"][0]
    assert first["exact"] and set(first["items"]) == {a, b}
    assert first["claims"] == [w.snap().claim(i) for i in first["items"]] and all(first["places"])
    assert out["decide"] == 2 and out["checks"] == 1 and out["exact"] == [first["id"]]
    assert not next(r for r in out["reviews"] if set(r["items"]) == {c, d})["exact"]  # different types


def test_h3_merging_every_exact_duplicate_at_once_can_be_undone(tmp_path):
    w = World(tmp_path)
    pairs = [(w.idea(f"Fact {k}", f"Fact number {k} holds."), w.idea(f"Fact {k} again", f"Fact number {k} holds, again."))
             for k in range(3)]
    w.sync()
    w.organise({"ideas": [placed(i, f"Fact {k} holds", "Facts") for k, pair in enumerate(pairs) for i in pair],
                "concepts": [{"title": "Facts", **STATS}], "relations": []})
    with w.kmap.change() as data:
        for x, y in pairs:
            store.add_review(data, "duplicate", [x, y], "similar wording", T0)
    svc = KnowledgeService(tmp_path, w.graph, w.record)
    exact = svc.read("reviews", {})["exact"]
    assert len(exact) == 3
    svc.change("review_all", {"ids": exact, "resolution": "merge"})
    svc._cache = None
    assert len(w.snap().visible) == 3
    for m in list(w.kmap.read()["merges"]):
        svc.change("unmerge", {"id": m["id"]})
    assert len(w.snap().visible) == 6 and svc.read("reviews", {})["reviews"] == []


# ------------------------------------------------------------------ M4: related concepts and the formula sheet

def test_m4_a_concept_lists_concepts_linked_by_meaning_and_its_formulas(tmp_path):
    w = World(tmp_path)
    a = w.idea("Base rates", "A rare condition makes most positives false.")
    b = w.idea("Bayes formula", "P(A|B) = P(B|A)P(A)/P(B).")
    w.sync()
    w.organise({"ideas": [placed(a, "Rare conditions give false positives", "Base rates", type_="APPLICATION"),
                          placed(b, "Bayes' theorem formula", "Bayes' theorem", type_="FORMULA", formula="P(A|B)=\\frac{P(B|A)P(A)}{P(B)}")],
                "concepts": [{"title": "Base rates", **STATS}, {"title": "Bayes' theorem", **STATS}],
                "relations": [{"source": a, "type": "APPLIES_TO", "target": b, "why": "The base-rate effect applies Bayes."}]})
    snap = w.snap()
    bayes = queries.concept_detail(snap, snap.concept_of[b][0])
    assert [r["title"] for r in bayes["related"]] == ["Base rates"] and bayes["related"][0]["type"] == "APPLIES_TO"
    assert bayes["formulas"] == [{"id": b, "title": "Bayes' theorem formula", "formula": "P(A|B)=\\frac{P(B|A)P(A)}{P(B)}"}]


# ------------------------------------------------------------------ M8: "contrast" that says "same claim"

def test_m8_a_link_whose_reason_says_same_claim_becomes_a_duplicate_question(tmp_path):
    w = World(tmp_path)
    a = w.idea("Poisson counts add", "Independent Poisson counts add to a Poisson count.")
    b = w.idea("Sum of Poissons", "The sum of independent Poissons is Poisson.")
    w.sync()
    report, _ = w.organise({"ideas": [placed(a, "Poisson counts add", "Poisson sums"), placed(b, "Sum of Poissons is Poisson", "Poisson sums")],
                            "concepts": [{"title": "Poisson sums", **STATS}],
                            "relations": [{"source": a, "type": "CONTRASTS_WITH", "target": b,
                                           "why": "Identical claim in slightly different words."}]})
    data = w.kmap.read()
    assert not data["relations"]
    assert [r["kind"] for r in data["reviews"].values()] == ["duplicate"]
    assert relations.restates("CONTRASTS_WITH", "Same claim with the same assumptions.")
    assert not relations.restates("CONTRASTS_WITH", "One needs independence; the other does not.")
    assert not relations.restates("EXPLAINS", "Identical reasoning.")


def test_m8_recheck_flags_restating_links_already_held_once(tmp_path):
    data = {"relations": {"r1": {"id": "r1", "source": "a", "target": "b", "type": "CONTRASTS_WITH", "status": "extracted",
                                 "explanation": "Identical formula and condition."}}, "reviews": {}}
    assert relations.recheck(data, T0) == 1 and relations.recheck(data, T0) == 0
    assert data["relations"]["r1"]["status"] == "flagged" and len(data["reviews"]) == 1


def test_m8_the_organiser_sees_the_rule(tmp_path):
    assert "one claim reworded are the same idea" in organise.SYSTEM
