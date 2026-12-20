"""TEST 17: the canonical layer stays usable at 100, 1,000 and 5,000 ideas (synthetic, deterministic).

Bounds are generous (a slow CI machine must pass); the real numbers are printed with -s and recorded in
docs/implementation/knowledge-graph-v2-progress.md. The page never draws ideas at the overview: the hierarchy
payload holds concepts and counts only, and a concept's detail holds that concept's ideas.
"""
import json
import random
import time

import pytest

from gecko.core.canon import queries

DAY = 86400.0
NOW = 1_800_000_000.0


def world(n: int, seed: int = 7):
    rnd = random.Random(seed)
    ideas, graph_ideas, steps, events = {}, [], {}, []
    concepts, topics, subjects = {}, {}, {"s-0": {"id": "s-0", "title": "Subject", "domain": "d-0"}}
    per = 12
    for t in range(max(1, n // (per * 8))):
        topics[f"t-{t}"] = {"id": f"t-{t}", "title": f"Topic {t}", "subject": "s-0"}
    for c in range(-(-n // per)):
        concepts[f"c-{c}"] = {"id": f"c-{c}", "title": f"Concept {c}", "aliases": [], "topics": [f"t-{c % len(topics)}"],
                              "subjects": ["s-0"], "by": {}}
    for i in range(n):
        iid = f"i{i:05d}"
        graph_ideas.append({"id": iid, "subject": "maths", "name": f"Idea {i}", "names": [], "claim": f"Claim number {i}.",
                            "sources": [{"session": f"s{i % 200}", "message": i % 30}]})
        ideas[iid] = {"id": iid, "origin": "graph", "graph_id": iid, "title": f"Idea {i}", "aliases": [], "status": "active",
                      "concepts": [f"c-{i // per}"], "type": "PRINCIPLE", "by": {}}
        if i > 2 and rnd.random() < 0.6:
            premises = sorted({f"i{rnd.randrange(max(0, i - 40), i):05d}" for _ in range(rnd.choice((1, 2)))})
            steps[f"step-{i}"] = {"id": f"step-{i}", "conclusion": iid, "premises": premises, "mode": "all",
                                  "relation": "REQUIRES", "explanation": "", "sources": [], "status": "extracted"}
        if rnd.random() < 0.3:
            events.append({"session": "s1", "concept": f"Idea {i}", "subject": "maths", "at": NOW - rnd.random() * 20 * DAY,
                           "correct": rnd.random() < 0.7})
    data = {"version": 1, "domains": {"d-0": {"id": "d-0", "title": "Domain"}}, "subjects": subjects, "topics": topics,
            "concepts": concepts, "ideas": ideas, "steps": steps, "relations": {}, "reviews": {}, "merges": [],
            "organised": {i: NOW for i in ideas}, "runs": []}
    link = {f"Idea {i}": f"i{i:05d}" for i in range(n)}
    return data, {"ideas": graph_ideas, "chains": [], "sources": []}, events, (lambda s, c: link.get(c))


@pytest.mark.parametrize("n,budget", [(100, 1.0), (1000, 3.0), (5000, 12.0)])
def test_queries_stay_fast_and_payloads_stay_small(n, budget):
    data, graph_view, events, link = world(n)
    t0 = time.perf_counter()
    snap = queries.Snapshot(data, graph_view, events, link, {}, NOW)
    t_snap = time.perf_counter() - t0
    t0 = time.perf_counter()
    tree = queries.hierarchy(snap)
    t_tree = time.perf_counter() - t0
    payload = len(json.dumps(tree))
    last = f"i{n - 1:05d}"
    t0 = time.perf_counter()
    detail = queries.concept_detail(snap, data["ideas"][last]["concepts"][0])
    queries.idea_detail(snap, last)
    queries.weakness(snap, last)
    queries.learning_path(snap, last)
    queries.reasoning(snap, last)
    queries.search(snap, "idea 49")
    t_views = time.perf_counter() - t0
    print(f"\n{n} ideas: snapshot {t_snap * 1000:.0f} ms, hierarchy {t_tree * 1000:.0f} ms ({payload // 1024} KB), "
          f"concept+idea+weakness+path+reasoning+search {t_views * 1000:.0f} ms")
    assert t_snap + t_tree + t_views < budget
    assert len(detail["ideas"]) <= 12  # one concept's ideas, never the whole map
    assert last not in json.dumps(tree)  # the overview carries concepts and counts, never the ideas themselves
    assert tree["totals"]["ideas"] == n
