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
    """Each evidence item with the idea it names. One read and one pass over the graph for the whole summary
    (idea_for per item re-read the file and scanned every idea: minutes at a few thousand ideas)."""
    pairs = [(item["subject"], item["concept"]) for item in summary]
    links = graph.ideas_for(pairs) if hasattr(graph, "ideas_for") else {p: graph.idea_for(*p) for p in set(pairs)}
    return [{**item, "idea": links[pair]} for item, pair in zip(summary, pairs)]


def _newest_per_idea(items: list[dict]) -> tuple[dict, dict]:
    newest, names = {}, {}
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
        kept = {k: item[k] for k in ("concept", "status", "review", "review_due", "recent") if k in item}
        idea = ideas.get(item.get("idea"))
        if idea is None:
            out.append(kept)
        elif newest[idea["id"]] is item:
            names = list(dict.fromkeys([item["concept"], idea["name"], *idea["names"], *concepts[idea["id"]]]))
            out.append({**kept, "idea": idea["id"], "names": names, "claim": idea["claim"]})
    return out


def states(graph, summary: list[dict]) -> dict:
    """What My progress colours each idea: its newest evidence's review state (gecko/core/review.py), or
    "never checked" for an idea taught with no graded answer yet; and how many ideas are due or shaky."""
    newest = by_idea(graph, summary)
    ideas = {}
    for idea in graph.view()["ideas"]:
        item = newest.get(idea["id"])
        review = (item or {}).get("review")
        ideas[idea["id"]] = ({"state": review["state"], "due": review["due"]} if review
                             else {"state": "never checked", "due": None})
    return {"ideas": ideas, "due": sum(i["state"] in ("due", "shaky") for i in ideas.values())}


def lessons(graph, states_: dict, titles: dict) -> list[dict]:
    """The circles on My progress: ideas grouped by the lesson or notes file that first taught them, each with
    a name and its counts. `titles` maps a lesson's session id to its learning goal."""
    view = graph.view()
    groups: dict[str, list[dict]] = {}
    for idea in view["ideas"]:
        first = (idea.get("sources") or [{}])[0]
        groups.setdefault(first.get("session") or first.get("source") or "", []).append(idea)
    notes = {src["id"]: src["name"] for src in view.get("sources") or []}
    links: dict[str, int] = {}
    for chain in view["chains"]:
        for idea_id in [*chain["premises"], chain["conclusion"]]:
            links[idea_id] = links.get(idea_id, 0) + 1
    out = []
    for key, ideas in groups.items():
        busiest = max(ideas, key=lambda i: links.get(i["id"], 0))
        name = titles.get(key) or (f"Notes: {notes[key]}" if key in notes else busiest["name"])
        marks = [states_["ideas"].get(i["id"], {}).get("state") for i in ideas]
        out.append({"key": key, "name": name, "ideas": [i["id"] for i in ideas], "count": len(ideas),
                    "due": marks.count("due"), "shaky": marks.count("shaky")})
    return out
