"""Typed relations and reasoning steps, validated (docs/design/knowledge-graph-v2.md, "Typed relations").

    add_step(data, conclusion, premises, ...)        -> (id | None, reason)  premises needed TOGETHER for a conclusion
    add_relation(data, source, type, target, ...)    -> (id | None, reason)  source TYPE target
    prerequisites(data, idea)                         -> list[dict]          the steps (routes) into an idea
    requires(data)                                    -> dict                idea -> every idea it directly needs
    find_cycles(data)                                 -> list[list[str]]     prerequisite cycles already present

Several steps to one conclusion are alternative routes: any one is enough. Inside one step every premise is
needed. Mandatory relations (REQUIRES, DERIVED_FROM) and steps may never close a cycle; a cycle found in data
that came from elsewhere is flagged, not silently dropped.
"""
from __future__ import annotations

import hashlib
import re

from gecko.core.canon import schema
from gecko.core.canon.store import resolve


def _id(prefix: str, *parts: str) -> str:
    return prefix + hashlib.sha1("|".join(parts).encode("utf-8")).hexdigest()[:12]


def _active(data: dict, idea_id: str) -> bool:
    idea = data["ideas"].get(idea_id)
    return bool(idea) and idea.get("status", "active") in ("active", "split")


def requires(data: dict, skip: str | None = None) -> dict:
    """idea -> the ideas it directly needs, from every step and mandatory relation (redirects followed)."""
    out: dict[str, set] = {}
    for step in data["steps"].values():
        if step["id"] == skip or step.get("status") in ("flagged", "archived"):
            continue
        c = resolve(data, step["conclusion"])
        out.setdefault(c, set()).update(resolve(data, p) for p in step["premises"])
    for rel in data["relations"].values():
        if rel["type"] in schema.MANDATORY and rel.get("status") != "flagged" and rel["id"] != skip:
            out.setdefault(resolve(data, rel["source"]), set()).add(resolve(data, rel["target"]))
    for key in out:
        out[key].discard(key)
    return out


def _reaches(graph: dict, start: str, goal: str) -> bool:
    seen, stack = set(), [start]
    while stack:
        node = stack.pop()
        if node == goal:
            return True
        if node in seen:
            continue
        seen.add(node)
        stack.extend(graph.get(node, ()))
    return False


def add_step(data: dict, conclusion: str, premises: list[str], relation: str = "REQUIRES", explanation: str = "",
             sources: list | None = None, status: str = "extracted", now: float = 0.0,
             step_id: str | None = None, flag_cycles: bool = False) -> tuple[str | None, str]:
    conclusion = resolve(data, conclusion)
    premises = sorted({resolve(data, p) for p in premises})
    if relation not in schema.STEP_RELATIONS:
        return None, "unknown relation"
    if not _active(data, conclusion) or any(not _active(data, p) for p in premises):
        return None, "unknown idea"
    if conclusion in premises:
        premises = [p for p in premises if p != conclusion]
    if not premises:
        return None, "no premises"
    key = step_id or _id("step-", ",".join(premises), conclusion)
    for step in data["steps"].values():
        if step["id"] != key and resolve(data, step["conclusion"]) == conclusion and \
                sorted(resolve(data, p) for p in step["premises"]) == premises:
            for s in sources or []:
                if s not in step["sources"]:
                    step["sources"].append(s)
            return step["id"], "duplicate"
    graph = requires(data, skip=key)
    cycle = any(_reaches(graph, p, conclusion) for p in premises)
    if cycle and not flag_cycles:
        return None, "cycle"
    held = data["steps"].get(key)
    if held:
        for s in sources or []:
            if s not in held["sources"]:
                held["sources"].append(s)
        return key, "exists"
    data["steps"][key] = {"id": key, "conclusion": conclusion, "premises": premises, "mode": "all",
                          "relation": relation, "explanation": explanation, "sources": list(sources or []),
                          "status": "flagged" if cycle else status, "flags": ["cycle"] if cycle else [],
                          "created": now, "modified": now}
    return key, "cycle-flagged" if cycle else "added"


def add_relation(data: dict, source: str, type_: str, target: str, explanation: str = "", sources: list | None = None,
                 status: str = "proposed", conditions: str = "", now: float = 0.0, by: str = "model"
                 ) -> tuple[str | None, str]:
    type_ = schema.relation_type(type_) or ""
    if not type_ or type_ == "PART_OF":
        return None, "unknown relation"  # membership is held as lists, not as edges
    source, target = resolve(data, source), resolve(data, target)
    if source == target:
        return None, "self"
    if not _active(data, source) or not _active(data, target):
        return None, "unknown idea"
    if by == "model" and not explanation.strip():
        return None, "unexplained"  # a link with no stated reason is a keyword match, not knowledge
    ends = sorted((source, target)) if type_ in schema.SYMMETRIC else [source, target]
    key = _id("rel-", type_, *ends)
    if key in data["relations"]:
        return key, "duplicate"
    if type_ in schema.ACYCLIC:
        graph = requires(data) if type_ in schema.MANDATORY else {}
        if type_ == "GENERALISES":
            for r in data["relations"].values():
                if r["type"] == "GENERALISES":
                    graph.setdefault(r["source"], set()).add(r["target"])
        if _reaches(graph, target, source):
            return None, "cycle"
        if type_ in schema.MANDATORY and _reaches(graph, source, target):
            return None, "redundant"  # already implied by a longer route
    data["relations"][key] = {"id": key, "source": ends[0], "target": ends[1], "type": type_,
                              "explanation": explanation.strip(), "sources": list(sources or []), "status": status,
                              "conditions": conditions, "by": by, "created": now, "modified": now}
    return key, "added"


def prerequisites(data: dict, idea_id: str) -> list[dict]:
    idea_id = resolve(data, idea_id)
    return [s for s in data["steps"].values() if resolve(data, s["conclusion"]) == idea_id]


def find_cycles(data: dict) -> list[list[str]]:
    graph = requires(data)
    cycles, state = [], {}

    def visit(node, path):
        state[node] = 1
        for nxt in graph.get(node, ()):
            if state.get(nxt) == 1:
                cycles.append(path[path.index(nxt):] + [nxt] if nxt in path else [node, nxt])
            elif not state.get(nxt):
                visit(nxt, path + [nxt])
        state[node] = 2

    for node in list(graph):
        if not state.get(node):
            visit(node, [node])
    return cycles


RESTATES = re.compile(r"\b(identical|the same (claim|idea|statement|fact)|same claim|restat\w*|says the same|"
                      r"in (slightly )?different words|reworded|rephras\w*|duplicate)\b", re.I)


def restates(rel_type: str, explanation: str) -> bool:
    """A "contrast" or "equivalent" link whose own reason says the two ideas are one claim reworded is a
    duplicate, not a relation (review finding M8: "Poisson counts add CONTRASTS_WITH Sum of Poissons is
    Poisson: identical claim in slightly different words")."""
    return rel_type in ("CONTRASTS_WITH", "EQUIVALENT_TO") and bool(RESTATES.search(explanation or ""))


def recheck(data: dict, now: float = 0.0) -> int:
    """Turn every live relation that restates into a flagged relation plus a duplicate review. Idempotent."""
    from gecko.core.canon import store
    n = 0
    for r in data["relations"].values():
        if r.get("status") != "flagged" and restates(r.get("type", ""), r.get("explanation", "")):
            r["status"] = "flagged"
            r.setdefault("flags", []).append("restates")
            store.add_review(data, "duplicate", [r["target"], r["source"]],
                             f"linked as {r['type'].lower().replace('_', ' ')}, but the reason says they are one "
                             f"claim: {r['explanation']}", now)
            n += 1
    return n
