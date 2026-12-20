"""The graph-first My Knowledge workspace reads two things the old views did not: typed links between
concepts (for the application and cross-subject layers) and a review queue longer than the first five."""
from gecko.core.canon import queries
from gecko.core.canon.service import KnowledgeService

from test_canon import STATS, World, placed


def test_hierarchy_lists_typed_links_between_concepts(tmp_path):
    w = World(tmp_path)
    a = w.idea("Base rates", "A rare condition makes most positives false.")
    b = w.idea("Bayes formula", "P(A|B) = P(B|A)P(A)/P(B).")
    w.sync()
    w.organise({"ideas": [placed(a, "Rare conditions give false positives", "Base rates", type_="APPLICATION"),
                          placed(b, "Bayes' theorem formula", "Bayes' theorem", type_="FORMULA")],
                "concepts": [{"title": "Base rates", **STATS}, {"title": "Bayes' theorem", **STATS}],
                "relations": [{"source": a, "type": "APPLIES_TO", "target": b, "why": "The base-rate effect applies Bayes."}]})
    snap = w.snap()
    tree = queries.hierarchy(snap)
    ca, cb = snap.concept_of[a][0], snap.concept_of[b][0]
    assert tree["concept_relations"] == [{"source": ca, "target": cb, "type": "APPLIES_TO", "count": 1}]
    assert all("derived" in link for link in tree["concept_links"])


def test_prerequisite_links_say_how_many_steps_are_derivations(tmp_path):
    w = World(tmp_path)
    p = w.idea("Product rule", "(uv)' = u'v + uv'.")
    q = w.idea("Integration by parts", "int u dv = uv - int v du.")
    w.chain([p], q)
    w.sync()
    w.organise({"ideas": [placed(p, "Product rule", "Product rule"), placed(q, "Integration by parts", "Integration by parts")],
                "concepts": [{"title": "Product rule", **STATS}, {"title": "Integration by parts", **STATS}], "relations": []})
    tree = queries.hierarchy(w.snap())
    assert len(tree["concept_links"]) == 1 and tree["concept_links"][0]["derived"] in (0, 1)


def test_the_review_queue_can_ask_for_more_than_the_default(tmp_path):
    w = World(tmp_path)
    for k in range(12):
        w.idea(f"Idea {k}", f"Claim {k}.")
        w.answer(f"Idea {k}", False, 1_700_000_000 + k)
    w.sync()
    svc = KnowledgeService(tmp_path, w.graph, w.record)
    assert len(svc.read("next", {})["next"]) == 8
    assert len(svc.read("next", {"limit": "50"})["next"]) == 12
    assert len(svc.read("next", {"limit": "nonsense"})["next"]) == 8


def test_chains_list_ideas_reached_by_reasoning_longest_first(tmp_path):
    w = World(tmp_path)
    a = w.idea("Product rule", "(uv)' = u'v + uv'.")
    b = w.idea("Integrate both sides", "Integrating an identity keeps it true.")
    c = w.idea("Integration by parts", "int u dv = uv - int v du.")
    d = w.idea("Tabular integration", "Repeated parts in a table.")
    lone = w.idea("Power rule", "d/dx x^n = n x^(n-1).")
    w.chain([a, b], c)
    w.chain([c], d)
    w.sync()
    snap = w.snap()
    out = queries.chains(snap)
    titles = [ch["title"] for ch in out["chains"]]
    assert titles[0] == "Tabular integration"  # three ideas lead to it, two steps deep
    assert out["chains"][0]["ideas"] == 3 and out["chains"][0]["depth"] == 2
    assert "Integration by parts" in titles
    assert all(ch["id"] != lone for ch in out["chains"])  # nothing leads to it: not a chain
    assert [ch["title"] for ch in queries.chains(snap, "tabular")["chains"]] == ["Tabular integration"]
    assert queries.chains(snap, "nothing like this")["chains"] == []
    svc = KnowledgeService(tmp_path, w.graph, w.record)
    assert svc.read("chains", {"q": "parts"})["total"] >= 1
