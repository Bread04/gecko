"""What the four knowledge views read (design doc, "Views and navigation"). Pure functions over one Snapshot.

    Snapshot(data, graph_view, events, link, titles, now)   the map, the graph and the evidence, joined once
    hierarchy(s)               subjects > topics > concepts, with counts and concept-to-concept links (no ideas)
    concept_detail(s, id)      a concept's ideas, the steps among them, links out, prerequisite concepts
    idea_detail(s, id)         everything the idea panel shows
    learning_path(s, id)       prerequisites in teaching order: required routes, alternatives, supporting ideas
    weakness(s, id)            prerequisites sorted by evidence; the earliest gaps; suspected vs confirmed
    reasoning(s, id)           the steps that lead to an idea, as a tree of routes
    search(s, q)               ideas, concepts and topics by name, alias or claim, with their place
    recommendations(s)         what to do next, each with the reason

`link(subject, record_name)` names the graph idea a record name belongs to (KnowledgeGraph.idea_for). Merged
ideas speak through the idea they were merged into; a split idea keeps its own answers, and its parts start
unchecked. Counts are counts: no percentages and no invented confidence.
"""
from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

from gecko.core.canon import naming, schema, understanding
from gecko.core.canon.store import resolve, resolve_concept

UNSORTED = "u-"
LESSON_ARGUED = ", as the lesson argued it."
MAX_DEPTH = 8


def _source_key(s: dict) -> str:
    return s.get("session") or s.get("source") or ""


class Snapshot:
    def __init__(self, data: dict, graph_view: dict, events: list[dict], link, titles: dict | None = None,
                 now: float = 0.0):
        self.data, self.now, self.titles = data, now, titles or {}
        self.graph = {g["id"]: g for g in graph_view.get("ideas", [])}
        self.notes = {s["id"]: s.get("name", s["id"]) for s in graph_view.get("sources", [])}
        self.all = data["ideas"]
        self.merged_from: dict[str, list] = defaultdict(list)
        for other in self.all.values():
            if other.get("merged_into"):
                self.merged_from[resolve(data, other["id"])].append(other)
        self.visible = {i: v for i, v in self.all.items() if v.get("status", "active") == "active"
                        and v.get("role") != "supporting"}
        by_idea: dict[str, list] = defaultdict(list)
        names: dict[str, set] = defaultdict(set)
        cache = {}
        for e in events:
            pair = (e.get("subject", ""), e.get("concept", ""))
            if pair not in cache:
                cache[pair] = link(*pair)
            gid = cache[pair]
            if gid and gid in self.all:
                target = resolve(data, gid)
                by_idea[target].append(e)
                names[target].add(e.get("concept", ""))
        self.events, self.record_names = by_idea, names
        self.u = {i: understanding.assess(by_idea.get(i, []), now) for i in self.all}
        self.concept_of: dict[str, list] = {}
        self.members: dict[str, list] = defaultdict(list)
        for i, idea in self.visible.items():
            cs = [resolve_concept(data, c) for c in idea.get("concepts") or [] if resolve_concept(data, c) in data["concepts"]]
            if not cs:
                cs = [UNSORTED + (_source_key((self.sources(i) or [{}])[0]) or "none")]
            self.concept_of[i] = list(dict.fromkeys(cs))
            for c in self.concept_of[i]:
                self.members[c].append(i)
        self.steps = [s for s in data["steps"].values() if s.get("status") not in ("archived",)]
        # A REQUIRES or DERIVED_FROM relation ("source needs target") is a one-premise prerequisite: it is drawn,
        # walked and weighed like a reasoning step, not as a loose "related" line (review finding H1).
        held = {(resolve(data, s["conclusion"]), tuple(sorted(resolve(data, p) for p in s["premises"]))) for s in self.steps}
        for r in data["relations"].values():
            if r.get("type") in schema.MANDATORY and r.get("status") != "flagged":
                key = (resolve(data, r["source"]), (resolve(data, r["target"]),))
                if key[0] != key[1][0] and key not in held:
                    held.add(key)
                    self.steps.append({"id": "rel-" + r["id"], "conclusion": r["source"], "premises": [r["target"]],
                                       "mode": "all", "relation": r["type"], "explanation": r.get("explanation", ""),
                                       "sources": [], "status": r.get("status", "extracted"), "relation_id": r["id"]})
        self.into: dict[str, list] = defaultdict(list)
        self.out_of: dict[str, list] = defaultdict(list)
        for s in self.steps:
            c = self._shown(resolve(data, s["conclusion"]))
            ps = sorted({p for raw in s["premises"] for p in self._shown_all(resolve(data, raw))} - set(c))
            for conclusion in c:
                view = {**s, "conclusion": conclusion, "premises": ps}
                if not s.get("explanation") or s["explanation"].endswith(LESSON_ARGUED):
                    view["explanation"] = self._explain(ps, conclusion)  # current titles, so renames carry through
                self.into[conclusion].append(view)
                for p in ps:
                    self.out_of[p].append(view)
        self.relations = [r for r in data["relations"].values() if r.get("status") != "flagged"
                          and r.get("type") not in schema.MANDATORY]
        self._index: dict[str, Any] | None = None

    def _explain(self, premises: list[str], conclusion: str) -> str:
        names = [self.all[p]["title"] for p in premises if p in self.all]
        joined = " and ".join(names) if len(names) < 3 else ", ".join(names[:-1]) + " and " + names[-1]
        return f"{joined} {'together lead' if len(names) > 1 else 'leads'} to {self.all[conclusion]['title']}{LESSON_ARGUED}"

    # a split parent is drawn as its parts; anything else as itself
    def _shown_all(self, idea_id: str) -> list[str]:
        idea = self.all.get(idea_id) or {}
        if idea.get("status") == "split":
            return [k for k in idea.get("split_into", []) if k in self.visible]
        return [idea_id] if idea_id in self.visible else []

    def _shown(self, idea_id: str) -> list[str]:
        return self._shown_all(idea_id)

    def sources(self, idea_id: str) -> list[dict]:
        idea = self.all.get(idea_id) or {}
        if idea.get("origin") == "split":
            return self.sources(idea.get("parent", ""))
        own = list((self.graph.get(idea.get("graph_id") or idea_id) or {}).get("sources", []))
        for other in self.merged_from.get(idea_id, []):
            own += (self.graph.get(other.get("graph_id") or other["id"]) or {}).get("sources", [])
        return own

    def claim(self, idea_id: str) -> str:
        idea = self.all.get(idea_id) or {}
        return idea.get("claim") or (self.graph.get(idea.get("graph_id") or idea_id) or {}).get("claim", "")

    def source_label(self, s: dict) -> str:
        if s.get("source"):
            line = f", line {s['notes_line']}" if s.get("notes_line") else ""
            return f"Notes: {self.notes.get(s['source'], s['source'])}{line}"
        title = self.titles.get(s.get("session"))
        title = naming.clean_title(title).title if title else ""  # a lesson goal is named like an idea: no formula, no context
        return f"Lesson: {title}" if title else f"A lesson with no stated goal ({s.get('session', 'unknown')})"

    def concept_title(self, cid: str) -> str:
        if cid.startswith(UNSORTED):
            key = cid[len(UNSORTED):]
            label = self.titles.get(key) or self.notes.get(key)
            label = naming.clean_title(label).title if label else label
            return f"From {naming.plain(label)}" if label else "Not yet organised"
        return self.data["concepts"][cid]["title"]

    def path(self, cid: str) -> list[dict]:
        if cid.startswith(UNSORTED) or cid not in self.data["concepts"]:
            return [{"level": "subject", "id": "s-unsorted", "title": "Not yet organised"}]
        concept = self.data["concepts"][cid]
        out = []
        topic = self.data["topics"].get((concept.get("topics") or [None])[0] or "")
        subject = self.data["subjects"].get(topic["subject"] if topic else (concept.get("subjects") or [""])[0])
        domain = self.data["domains"].get(subject["domain"]) if subject else None
        for level, item in (("domain", domain), ("subject", subject), ("topic", topic)):
            if item:
                out.append({"level": level, "id": item["id"], "title": item["title"]})
        return out + [{"level": "concept", "id": cid, "title": concept["title"]}]

    def idea_brief(self, i: str) -> dict:
        idea, u = self.all[i], self.u.get(i) or understanding.assess([], self.now)
        return {"id": i, "title": idea["title"], "type": idea.get("type"), "formula": idea.get("formula", ""),
                "state": u["state"], "review": u["review"]["status"], "due": u["review"]["due"],
                "misconceptions": len(u["misconceptions"]), "concepts": self.concept_of.get(i, [])}


def _counts(s: Snapshot, ideas) -> dict:
    out = {"ideas": 0, "SOLID": 0, "LEARNING": 0, "SHAKY": 0, "UNCHECKED": 0, "due": 0, "misconceptions": 0}
    for i in set(ideas):
        u = s.u[i]
        out["ideas"] += 1
        out[u["state"]] += 1
        out["due"] += u["review"]["status"] == "due"
        out["misconceptions"] += bool(u["misconceptions"])
    out["attention"] = out["SHAKY"] + out["due"] + out["misconceptions"]
    return out


def hierarchy(s: Snapshot) -> dict:
    d = s.data
    concepts, sources_of = {}, {}
    for cid, ideas in s.members.items():
        srcs = {_source_key(x) for i in ideas for x in s.sources(i)} - {""}
        sources_of[cid] = srcs
        base = d["concepts"].get(cid, {})
        concepts[cid] = {"id": cid, "title": s.concept_title(cid), "aliases": base.get("aliases", [])[:6],
                         "counts": _counts(s, ideas), "sources": len(srcs), "unsorted": cid.startswith(UNSORTED),
                         "topics": base.get("topics", []), "subjects": base.get("subjects", [])}
    topics = defaultdict(list)
    loose = defaultdict(list)
    unsorted = []
    for cid, c in concepts.items():
        placed = [t for t in c["topics"] if t in d["topics"]]
        for t in placed:
            topics[t].append(cid)
        if not placed:
            subj = [x for x in c["subjects"] if x in d["subjects"]]
            if subj:
                for x in subj:
                    loose[x].append(cid)
            else:
                unsorted.append(cid)
    order = lambda ids: sorted(ids, key=lambda c: (-concepts[c]["counts"]["attention"], concepts[c]["title"].casefold()))

    def roll(cids):
        return _counts(s, [i for c in cids for i in s.members[c]])

    subjects = defaultdict(list)
    for t, cids in topics.items():
        subjects[d["topics"][t]["subject"]].append({"id": t, "title": d["topics"][t]["title"], "concepts": order(cids),
                                                    "counts": roll(cids)})
    domains = defaultdict(list)
    for sid in set(subjects) | set(loose):
        subj = d["subjects"][sid]
        tops = sorted(subjects.get(sid, []), key=lambda t: t["title"].casefold())
        all_c = [c for t in tops for c in t["concepts"]] + loose.get(sid, [])
        domains[subj.get("domain")].append({"id": sid, "title": subj["title"], "topics": tops,
                                            "loose": order(loose.get(sid, [])), "counts": roll(all_c)})
    tree = []
    for did, subs in domains.items():
        dom = d["domains"].get(did) or {"id": "d-none", "title": "Other"}
        subs.sort(key=lambda x: x["title"].casefold())
        tree.append({"id": dom["id"], "title": dom["title"], "subjects": subs,
                     "counts": roll([c for x in subs for t in x["topics"] for c in t["concepts"]] +
                                    [c for x in subs for c in x["loose"]])})
    tree.sort(key=lambda x: x["title"].casefold())
    if unsorted:
        tree.append({"id": "d-unsorted", "title": "Not yet organised", "unsorted": True, "counts": roll(unsorted),
                     "subjects": [{"id": "s-unsorted", "title": "Not yet organised", "topics": [],
                                   "loose": order(unsorted), "counts": roll(unsorted)}]})
    links: dict[tuple, int] = defaultdict(int)
    derived: dict[tuple, int] = defaultdict(int)
    for step in s.steps:
        for c_to in s._shown(resolve(d, step["conclusion"])):
            for raw in step["premises"]:
                for p in s._shown_all(resolve(d, raw)):
                    for a in s.concept_of.get(c_to, []):
                        for b in s.concept_of.get(p, []):
                            if a != b:
                                links[(a, b)] += 1
                                derived[(a, b)] += step.get("relation") == "DERIVED_FROM"
    # the typed links that are not prerequisites (explains, applies to, contrasts...), concept to concept, so
    # the map's application and cross-subject layers can draw them without loading every concept
    typed: dict[tuple, int] = defaultdict(int)
    for r in s.relations:
        src, tgt = resolve(d, r["source"]), resolve(d, r["target"])
        if src not in s.visible or tgt not in s.visible:
            continue
        for a in s.concept_of.get(src, []):
            for b in s.concept_of.get(tgt, []):
                if a != b:
                    typed[(a, b, r["type"])] += 1
    reviews = [r for r in d["reviews"].values() if r["status"] == "open"]
    return {"domains": tree, "concepts": concepts,
            "concept_links": [{"source": a, "target": b, "count": n, "type": "REQUIRES", "derived": derived[(a, b)]}
                              for (a, b), n in links.items()],
            "concept_relations": [{"source": a, "target": b, "type": kind, "count": n} for (a, b, kind), n in typed.items()],
            "totals": _counts(s, list(s.visible)),
            "reviews": len(reviews), "pending": sum(1 for i in s.visible if i not in d["organised"])}


def _relations_of(s: Snapshot, ids: set) -> list[dict]:
    out = []
    for r in s.relations:
        src, tgt = resolve(s.data, r["source"]), resolve(s.data, r["target"])
        if src in ids or tgt in ids:
            out.append({**r, "source": src, "target": tgt})
    return out


def concept_detail(s: Snapshot, cid: str) -> dict:
    cid = cid if cid.startswith(UNSORTED) else resolve_concept(s.data, cid)
    if cid not in s.members and cid not in s.data["concepts"]:
        raise KeyError("no such concept")
    ids = set(s.members.get(cid, []))
    steps: list[dict[str, Any]] = []
    outside: set[str] = set()
    seen: set[tuple] = set()
    for i in ids:
        for step in s.into.get(i, []) + s.out_of.get(i, []):
            key = (step["id"], step["conclusion"])
            if key in seen:
                continue
            seen.add(key)
            steps.append({k: step[k] for k in ("id", "conclusion", "premises", "relation", "explanation", "status", "mode")}
                         | {"relation_id": step.get("relation_id")}
                         | {"sources": [s.source_label(x) for x in step.get("sources", [])][:3]})
            outside |= ({step["conclusion"], *step["premises"]} - ids)
    rels = _relations_of(s, ids)
    outside |= {r["source"] for r in rels} | {r["target"] for r in rels}
    outside -= ids
    prereq: dict[str, int] = defaultdict(int)
    dependents: dict[str, int] = defaultdict(int)
    for step in steps:
        for p in step["premises"]:
            if step["conclusion"] in ids and p not in ids:
                for c in s.concept_of.get(p, []):
                    prereq[c] += 1
            if p in ids and step["conclusion"] not in ids:
                for c in s.concept_of.get(step["conclusion"], []):
                    dependents[c] += 1
    related: dict[tuple, int] = defaultdict(int)
    for r in rels:
        other = r["target"] if r["source"] in ids else r["source"]
        if other in ids:
            continue
        for c in s.concept_of.get(other, []):
            if c != cid:
                related[(c, r["type"])] += 1
    srcs: dict[str, dict] = {}
    for i in ids:
        for x in s.sources(i):
            srcs.setdefault(_source_key(x), {"label": s.source_label(x), "session": x.get("session"),
                                              "source": x.get("source")})
    base = s.data["concepts"].get(cid, {})
    return {"id": cid, "title": s.concept_title(cid), "aliases": base.get("aliases", []), "path": s.path(cid),
            "unsorted": cid.startswith(UNSORTED), "counts": _counts(s, ids),
            "ideas": sorted((s.idea_brief(i) | {"claim": s.claim(i)} for i in ids), key=lambda x: x["title"].casefold()),
            "outside": [s.idea_brief(i) | {"concept_titles": [s.concept_title(c) for c in s.concept_of.get(i, [])]}
                        for i in sorted(outside) if i in s.visible],
            "steps": steps, "relations": [{k: r[k] for k in ("id", "source", "target", "type", "explanation", "status")}
                                          for r in rels],
            "prerequisites": [{"id": c, "title": s.concept_title(c), "links": n} for c, n in prereq.items()],
            "dependents": [{"id": c, "title": s.concept_title(c), "links": n} for c, n in dependents.items()],
            "related": [{"id": c, "title": s.concept_title(c), "type": kind, "links": n}
                        for (c, kind), n in sorted(related.items(), key=lambda kv: (-kv[1], s.concept_title(kv[0][0])))],
            "formulas": [{"id": i, "title": s.all[i]["title"], "formula": s.all[i].get("formula", "")}
                         for i in sorted(ids, key=lambda i: s.all[i]["title"].casefold()) if s.all[i].get("formula")],
            "sources": list(srcs.values())}


def idea_detail(s: Snapshot, iid: str) -> dict:
    iid = resolve(s.data, iid)
    if iid not in s.all:
        raise KeyError("no such idea")
    idea, u = s.all[iid], s.u[iid]
    g = s.graph.get(idea.get("graph_id") or iid) or {}
    srcs, seen = [], set()
    for x in s.sources(iid):
        label = s.source_label(x)
        if label not in seen:
            seen.add(label)
            srcs.append({"label": label, "session": x.get("session"), "source": x.get("source"),
                         "line": x.get("notes_line")})
    title = lambda i: s.all[i]["title"] if i in s.all else i
    routes = [{"step": st["id"], "relation": st["relation"], "explanation": st["explanation"], "status": st["status"],
               "premises": [{"id": p, "title": title(p), "state": s.u[p]["state"]} for p in st["premises"]],
               "sources": [s.source_label(x) for x in st.get("sources", [])][:3]} for st in s.into.get(iid, [])]
    builds = [{"id": st["conclusion"], "title": title(st["conclusion"]), "step": st["id"],
               "together_with": [title(p) for p in st["premises"] if p != iid]} for st in s.out_of.get(iid, [])]
    rels = [{"id": r["id"], "type": r["type"], "explanation": r["explanation"], "status": r["status"],
             "other": r["target"] if r["source"] == iid else r["source"],
             "other_title": title(r["target"] if r["source"] == iid else r["source"]),
             "direction": "out" if r["source"] == iid else "in"} for r in _relations_of(s, {iid})]
    merged = [{"merge": m["id"], "title": title(m["merged"]), "by": m["by"], "reason": m["reason"]}
              for m in s.data["merges"] if m["kind"] == "idea" and m["kept"] == iid and not m.get("undone")]
    parent = idea.get("parent")
    recent = [{"prompt": e.get("prompt", ""), "correct": e.get("correct"), "guessed": e.get("guessed"),
               "hinted": bool(e.get("hint_rung")), "at": e["at"], "session": e.get("session")}
              for e in sorted(s.events.get(iid, []), key=lambda e: e["at"])[-8:]]
    return {"id": iid, "title": idea["title"], "type": idea.get("type"), "claim": s.claim(iid),
            "formula": idea.get("formula", ""), "assumptions": idea.get("assumptions", []),
            "objective": idea.get("objective", ""), "aliases": idea.get("aliases", []),
            "statements": g.get("statements", []), "pack": idea.get("pack", ""), "status": idea.get("status"),
            "concepts": [{"id": c, "title": s.concept_title(c), "path": s.path(c)} for c in s.concept_of.get(iid, [])],
            "understanding": u, "evidence": recent, "record_names": sorted(s.record_names.get(iid, [])),
            "routes": routes, "builds": builds, "relations": rels, "sources": srcs, "merged_from": merged,
            "split_from": {"id": parent, "title": title(parent), "answers": s.u[parent]["answers"]["total"]}
            if parent and parent in s.all else None,
            "supporting": [{"id": x["id"], "title": x["title"], "claim": s.claim(x["id"])} for x in s.all.values()
                           if x.get("role") == "supporting" and x.get("supports") == iid],
            "quality": idea.get("quality"), "by": idea.get("by", {})}


def _targets(s: Snapshot, target: str) -> list[str]:
    if target in s.members or target in s.data["concepts"]:
        cid = target if target.startswith(UNSORTED) else resolve_concept(s.data, target)
        return list(s.members.get(cid, []))
    t = resolve(s.data, target)
    if t not in s.all:
        raise KeyError("no such idea or concept")
    return s._shown_all(t) or [t]


def _route_score(s: Snapshot, step: dict) -> tuple:
    held = sum(s.u[p]["state"] == "SOLID" for p in step["premises"])
    return (-held, len(step["premises"]), step["id"])


def learning_path(s: Snapshot, target: str) -> dict:
    goals = _targets(s, target)
    order: list[str] = []
    depth: dict[str, int] = {}
    via: dict[str, str] = {}
    alternatives: dict[str, list] = {}
    visiting: set[str] = set()

    def walk(i: str, d: int):
        if i in depth or i in visiting or d > MAX_DEPTH:
            depth[i] = max(depth.get(i, 0), d) if i in depth else d
            return
        visiting.add(i)
        routes = sorted(s.into.get(i, []), key=lambda st: _route_score(s, st))
        if routes:
            via[i] = routes[0]["id"]
            if len(routes) > 1:
                alternatives[i] = [{"step": r["id"], "premises": [s.all[p]["title"] for p in r["premises"]]}
                                   for r in routes[1:]]
            for p in routes[0]["premises"]:
                walk(p, d + 1)
        visiting.discard(i)
        depth[i] = d
        order.append(i)

    for g in goals:
        walk(g, 0)
    in_path = set(order)
    supporting = []
    for r in s.relations:
        if r["type"] in ("EXPLAINS", "APPLIES_TO") and resolve(s.data, r["target"]) in in_path:
            src = resolve(s.data, r["source"])
            if src in s.visible and src not in in_path:
                supporting.append({**s.idea_brief(src), "supports": resolve(s.data, r["target"]), "why": r["explanation"]})
    steps = []
    for i in order:
        steps.append({**s.idea_brief(i), "depth": depth[i], "goal": i in goals, "required": True, "via": via.get(i),
                      "alternatives": alternatives.get(i, []),
                      "needs": [s.all[p]["title"] for st in s.into.get(i, []) if st["id"] == via.get(i) for p in st["premises"]]})
    return {"target": target, "steps": steps, "supporting": supporting,
            "note": "Foundations first. Where an idea has several routes, the one using what you already hold is "
                    "shown and the others are listed as alternatives."}


GAP_ORDER = {"weak": 0, "misconception": 1, "due": 2, "unchecked": 3}


def _gap(s: Snapshot, i: str) -> str | None:
    u = s.u[i]
    if u["state"] == "SHAKY":
        return "weak"
    if u["misconceptions"]:
        return "misconception"
    if u["review"]["status"] == "due":
        return "due"
    if u["state"] == "UNCHECKED":
        return "unchecked"
    return None


def weakness(s: Snapshot, target: str) -> dict:
    goals = _targets(s, target)
    found: dict[str, int] = {}
    parents: dict[str, set] = defaultdict(set)
    stack = [(g, 0) for g in goals]
    seen = set()
    while stack:
        i, d = stack.pop()
        if (i, d) in seen or d > MAX_DEPTH:
            continue
        seen.add((i, d))
        for st in s.into.get(i, []):
            for p in st["premises"]:
                parents[p].add(i)
                if p not in found or found[p] > d + 1:
                    found[p] = d + 1
                stack.append((p, d + 1))
    rows = []
    for i, d in found.items():
        kind = _gap(s, i)
        if kind is None:
            continue
        below = {p for st in s.into.get(i, []) for p in st["premises"]}
        earliest = not any(_gap(s, p) for p in below)
        rows.append({**s.idea_brief(i), "kind": kind, "distance": d, "earliest": earliest,
                     "status": "confirmed" if kind in ("weak", "misconception") else "suspected" if kind == "unchecked"
                     else "due",
                     "blocks": sorted(s.all[x]["title"] for x in parents[i] if x in s.all)[:4],
                     "action": {"weak": "repair", "misconception": "repair", "due": "review",
                                "unchecked": "diagnose"}[kind],
                     "why": {"weak": s.u[i].get("reason", "") + ".",
                             "misconception": "An answer showed a specific mistaken idea here.",
                             "due": "It is due for review; it may have faded.",
                             "unchecked": "Never checked. It might be a gap, or you may know it: a quick check "
                                          "will tell, before any reteaching."}[kind]})
    rows.sort(key=lambda r: (not r["earliest"], GAP_ORDER[r["kind"]], -r["distance"]))
    own = [{**s.idea_brief(g), "kind": _gap(s, g)} for g in goals]
    return {"target": target, "goals": own, "gaps": rows,
            "checked": len(found) - len(rows),
            "note": "A suspected gap is only a guess until a diagnostic question confirms it."}


def reasoning(s: Snapshot, target: str, depth: int = 4) -> dict:
    def tree(i: str, d: int, path: frozenset) -> dict:
        node: dict[str, Any] = s.idea_brief(i) | {"claim": s.claim(i), "routes": []}
        if d >= depth or i in path:
            node["truncated"] = bool(s.into.get(i)) and d >= depth
            return node
        for st in sorted(s.into.get(i, []), key=lambda st: _route_score(s, st)):
            node["routes"].append({"step": st["id"], "relation": st["relation"], "explanation": st["explanation"],
                                   "status": st["status"], "mode": "all",
                                   "sources": [s.source_label(x) for x in st.get("sources", [])][:3],
                                   "premises": [tree(p, d + 1, path | {i}) for p in st["premises"]]})
        return node
    return {"target": target, "trees": [tree(g, 0, frozenset()) for g in _targets(s, target)],
            "note": "Each route lists premises needed together. Several routes to one idea are alternatives."}


def chains(s: Snapshot, query: str = "", limit: int = 60) -> dict:
    """Ideas reached by reasoning, biggest chain first: each with how many ideas lead to it (up to four steps
    back), how many steps, how deep, and whether any step is a derivation. A lone prerequisite is not a chain.
    `query` keeps those whose title has every word (a typo allowed, as in search)."""
    want = _words(query)
    out: list[dict[str, Any]] = []
    for i in s.visible:
        if not s.into.get(i):
            continue
        seen, frontier, steps, derived, deep = {i}, [i], 0, False, 0
        for d in range(4):
            nxt = []
            for x in frontier:
                for st in s.into.get(x, []):
                    steps += 1
                    derived = derived or st["relation"] == "DERIVED_FROM"
                    for p in st["premises"]:
                        if p not in seen:
                            seen.add(p)
                            nxt.append(p)
            if not nxt:
                break
            deep, frontier = d + 1, nxt
        if len(seen) < 3 and not derived:
            continue
        words = set(_words(s.all[i]["title"]))
        if want and not all(_has(w, words, True) for w in want):
            continue
        concept = (s.concept_of.get(i) or [""])[0]
        out.append(s.idea_brief(i) | {"ideas": len(seen) - 1, "steps": steps, "depth": deep, "derived": derived,
                                      "concept_title": s.concept_title(concept) if concept else ""})
    out.sort(key=lambda c: (-c["ideas"], -c["depth"], naming.plain(c["title"]).lower()))
    return {"chains": out[:limit], "total": len(out)}


_WORD = re.compile(r"[a-z0-9]+")


def _words(text: str) -> list[str]:
    return _WORD.findall(naming.alias_key(naming.plain(text or "")))


def _initials(text: str) -> str:
    return "".join(w[0] for w in _words(text) if not w.isdigit())


def _near(a: str, b: str) -> bool:
    """One typo in a word of five letters or more (two from eight): "theorm" finds "theorem"."""
    if len(a) < 5 or abs(len(a) - len(b)) > 2:
        return False
    limit = 1 if len(a) < 8 else 2
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        row = [i]
        for j, cb in enumerate(b, 1):
            row.append(min(prev[j] + 1, row[j - 1] + 1, prev[j - 1] + (ca != cb)))
        if min(row) > limit:
            return False
        prev = row
    return prev[-1] <= limit


def _has(word: str, words: set[str], fuzzy: bool) -> bool:
    if word in words:
        return True
    if len(word) >= 2 and any(w.startswith(word) for w in words):
        return True
    return fuzzy and any(_near(word, w) for w in words)


def _index(s: Snapshot) -> list[tuple]:
    if s._index is None:
        rows = []
        for i, idea in s.visible.items():
            names = [idea["title"], *idea.get("aliases", [])]
            rows.append(("idea", i, idea["title"], [naming.alias_key(n) for n in names], {_initials(n) for n in names},
                         {w for n in names for w in _words(n)},
                         set(_words(s.claim(i))) | set(_words(idea.get("formula", "")))))
        for cid in s.members:
            title = s.concept_title(cid)
            names = [title, *s.data["concepts"].get(cid, {}).get("aliases", [])]
            rows.append(("concept", cid, title, [naming.alias_key(n) for n in names], {_initials(n) for n in names},
                         {w for n in names for w in _words(n)}, set()))
        for tp in s.data["topics"].values():
            rows.append(("topic", tp["id"], tp["title"], [naming.alias_key(tp["title"])], {_initials(tp["title"])},
                         set(_words(tp["title"])), set()))
        s._index = {"rows": rows}
    return s._index["rows"]


def search(s: Snapshot, query: str, limit: int = 25) -> list[dict]:
    return search_page(s, query, limit)["hits"]


def search_page(s: Snapshot, query: str, limit: int = 25) -> dict:
    """Ideas, concepts and topics by name, alias, initials ("IBP"), any word order ("integration parts"), a typo
    ("bayes theorm"), or words of the claim and formula ("u dv"). Concepts come before ideas at the same rank."""
    q = naming.alias_key(query)
    words = _words(query)
    if not q or not words:
        return {"hits": [], "total": 0}
    hits: list[tuple[int, int, str, tuple]] = []
    for kind, item_id, title, keys, initials, name_words, body_words in _index(s):
        if q in keys:  # the exact name first, whatever level it names
            rank = -1
        elif any(k.startswith(q) for k in keys):
            rank = 0
        elif any(q in k for k in keys) or (len(words) == 1 and 2 <= len(q) <= 6 and q.replace(" ", "") in initials):
            rank = 1
        elif all(_has(w, name_words, False) for w in words):
            rank = 2
        elif body_words and all(_has(w, name_words | body_words, False) for w in words):
            rank = 3
        elif all(_has(w, name_words, True) for w in words):
            rank = 4
        else:
            continue
        hits.append((rank, {"concept": 0, "topic": 1, "idea": 2}[kind], title.casefold(), (kind, item_id, title)))
    hits.sort(key=lambda h: h[:3])
    out = []
    for _, _, _, (kind, item_id, title) in hits[:limit]:
        if kind == "idea":
            c = (s.concept_of.get(item_id) or [None])[0]
            out.append({"kind": "idea", "id": item_id, "title": title, "concept": c, "path": s.path(c) if c else [],
                        "state": s.u[item_id]["state"], "formula": s.all[item_id].get("formula", "")})
        elif kind == "concept":
            out.append({"kind": "concept", "id": item_id, "title": title, "path": s.path(item_id)})
        else:
            tp = s.data["topics"][item_id]
            out.append({"kind": "topic", "id": item_id, "title": title, "subject": tp["subject"],
                        "path": [{"level": "subject", "id": tp["subject"],
                                  "title": s.data["subjects"].get(tp["subject"], {}).get("title", "")}]})
    return {"hits": out, "total": len(hits)}


def tutor_context(s: Snapshot, target: str) -> dict:
    """Bounded evidence from one viable route. Alternative proofs are not mandatory gaps."""
    steps = learning_path(s, target)["steps"]

    def describe(step: dict) -> dict:
        i = step["id"]
        return {"id": i, "title": step["title"][:160], "state": step["state"], "review": step["review"],
                "misconceptions": step["misconceptions"], "reason": s.u[i].get("reason", "")}

    goals = [r for r in steps if r["goal"]]
    prerequisites = [r for r in steps if not r["goal"]]
    prerequisites.sort(key=lambda r: GAP_ORDER.get(_gap(s, r["id"]) or "", 4))
    packs = {s.all[r["id"]].get("pack") for r in goals}
    return {"target": target, "targets": [describe(r) for r in goals[:8]],
            "prerequisites": [describe(r) for r in prerequisites[:12]],
            "pack": next(iter(packs)) if len(packs) == 1 else None}


def recommendations(s: Snapshot, limit: int = 8) -> list[dict]:
    dependents = defaultdict(int)
    for i in s.visible:
        dependents[i] = len({step["conclusion"] for step in s.out_of.get(i, [])})
    out = []
    shaky = sorted((i for i in s.visible if s.u[i]["state"] == "SHAKY"), key=lambda i: -dependents[i])
    for i in shaky:
        out.append({**s.idea_brief(i), "action": "repair",
                    "why": s.u[i]["reason"] + "." + (
                        f" {dependents[i]} other ideas depend on this." if dependents[i] > 1 else
                        " One other idea depends on this." if dependents[i] else "")})
        suspects = 0  # at most two quick checks per shaky idea: diagnose the likeliest, not a whole chapter
        for st in s.into.get(i, []):
            for p in st["premises"]:
                if suspects < 2 and s.u[p]["state"] == "UNCHECKED" and not any(o["id"] == p for o in out):
                    suspects += 1
                    out.append({**s.idea_brief(p), "action": "diagnose",
                                "why": f"A never-checked prerequisite of {s.all[i]['title']}: check it before "
                                       "reteaching anything."})
    due = sorted((i for i in s.visible if s.u[i]["review"]["status"] == "due" and s.u[i]["state"] != "SHAKY"),
                 key=lambda i: s.u[i]["review"]["due"] or 0)
    for i in due:
        out.append({**s.idea_brief(i), "action": "review",
                    "why": "Your scheduled review is due. Try recalling this without hints."})
    seen, unique = set(), []
    for r in out:
        if r["id"] not in seen:
            seen.add(r["id"])
            unique.append(r)
    return unique[:limit]


def labels() -> dict:
    return {"types": list(schema.IDEA_TYPES), "relations": list(schema.RELATION_TYPES),
            "states": list(schema.UNDERSTANDING), "review": list(schema.REVIEW_STATUS)}
