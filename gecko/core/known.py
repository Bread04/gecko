"""What the learner evidence says about each idea in the graph (SPEC §8.2, R5): the one place the two meet.

    attach(graph, summary)              -> list[dict]  each record item with the idea its concept names ("idea")
    record_for(graph, summary, subject) -> list[dict]  a session's record, one item per idea
    by_idea(graph, summary)             -> dict        {idea id: the record item that speaks for it}

The evidence keeps answers under a concept, the name a check used ("exp grows with the score"); the graph
keeps claims. Before this module, three places matched the two by name and mostly missed (2 of 13 on
2026-12-07), so a solid idea was re-probed and the graph showed no colour. Now the graph resolves each concept
to an idea (`KnowledgeGraph.idea_for`), and everything that asks what is known about an idea asks here.

When several concepts name one idea, the newest evidence speaks for it: a later miss under any of its names
means it is not solid. Every concept's name stays attached, so a probe worded like any of them is recognised.
"""
from __future__ import annotations

from gecko.core.graph import claim_key


def _same_subject(a: str, b: str) -> bool:
    return claim_key(a, "") == claim_key(b, "")


def attach(graph, summary: list[dict]) -> list[dict]:
    return [{**item, "idea": graph.idea_for(item["subject"], item["concept"])} for item in summary]


def _newest_per_idea(items: list[dict]) -> tuple[dict, dict]:
    newest: dict[str, dict] = {}
    names: dict[str, list[str]] = {}
    for item in sorted(items, key=lambda i: i.get("last_seen", 0), reverse=True):
        if item.get("idea"):
            newest.setdefault(item["idea"], item)
            names.setdefault(item["idea"], []).append(item["concept"])
    return newest, names


def by_idea(graph, summary: list[dict]) -> dict:
    return _newest_per_idea(attach(graph, summary))[0]


def record_for(graph, summary: list[dict], subject: str) -> list[dict]:
    """The record a session reads: one item per idea (its newest evidence, every name it was met under, its
    claim), then the concepts no idea in the graph names yet, as they are."""
    items = [i for i in attach(graph, summary) if _same_subject(i["subject"], subject)]
    ideas = {i["id"]: i for i in graph.view(subject)["ideas"]}
    newest, concepts = _newest_per_idea(items)
    out = []
    for item in sorted(items, key=lambda i: i.get("last_seen", 0), reverse=True):
        kept = {k: item[k] for k in ("concept", "status", "review_due", "recent")}
        idea = ideas.get(item.get("idea"))
        if idea is None:
            out.append(kept)
        elif newest[idea["id"]] is item:
            names = list(dict.fromkeys([item["concept"], idea["name"], *idea["names"], *concepts[idea["id"]]]))
            out.append({**kept, "idea": idea["id"], "names": names, "claim": idea["claim"]})
    return out
