"""Duplicate resolution (docs/design/knowledge-graph-v2.md, "Duplicate resolution").

    tokens(idea)                         -> set       words and maths symbols of a title and claim
    similarity(a, b)                     -> float     token overlap, 0..1; a shortlist signal only
    shortlist(ideas, idea, k)            -> list      up to k held ideas worth comparing
    decide(candidate, held, verdict, migrating) -> (action, reason)   the hard rules, applied by code

`verdict` is what the organiser model said about a pair: same, enrich, related, different or unsure. Code
decides what happens: similarity alone never merges, and neither does the model's "same" when the two ideas
differ in type or assumptions, or one is a misconception.
"""
from __future__ import annotations

import re

from gecko.core.canon import naming

STOP = frozenset("the a an of to and or is are be by for in on at as it its this that with from into than then "
                 "when which each any all can has have not only also their there these those we you one two".split())
SHORTLIST_MIN = 0.22


def tokens(idea: dict) -> set:
    text = naming.plain(f"{idea.get('title') or idea.get('name') or ''} {idea.get('claim') or ''}").casefold()
    words = {w for w in re.findall(r"[a-z][a-z0-9]+", text) if len(w) > 2 and w not in STOP}
    words |= {w[:-1] for w in words if w.endswith("s") and len(w) > 4}
    symbols = set(re.findall(r"[=∫√σμ^|]", text))
    return words | symbols


def similarity(a: dict, b: dict) -> float:
    ta, tb = tokens(a), tokens(b)
    return len(ta & tb) / len(ta | tb) if ta and tb else 0.0


def shortlist(ideas: list[dict], idea: dict, k: int = 3) -> list[tuple[str, float]]:
    mine = tokens(idea)
    if not mine:
        return []
    scored = []
    for other in ideas:
        if other["id"] == idea["id"]:
            continue
        theirs = tokens(other)
        if not theirs or not (mine & theirs):
            continue
        score = len(mine & theirs) / len(mine | theirs)
        if score >= SHORTLIST_MIN:
            scored.append((other["id"], round(score, 3)))
    return sorted(scored, key=lambda s: -s[1])[:k]


def _assumptions(idea: dict) -> set:
    return {naming.alias_key(a) for a in idea.get("assumptions") or [] if str(a).strip()}


def decide(candidate: dict, held: dict, verdict: str, migrating: bool = False) -> tuple[str, str]:
    verdict = (verdict or "").strip().lower()
    if candidate.get("claim_key") and candidate.get("claim_key") == held.get("claim_key"):
        return "REUSE", "the same claim"
    if verdict in ("same", "enrich"):
        if candidate.get("type") and held.get("type") and candidate["type"] != held["type"]:
            return "LINK", "different types are different objectives"
        a, b = _assumptions(candidate), _assumptions(held)
        if a != b:
            return ("LINK", "different assumptions") if a and b else ("REVIEW", "assumptions stated for only one")
        if candidate.get("misconception") or held.get("misconception"):
            return "REVIEW", "a misconception is never merged into knowledge"
        if migrating:
            return "REVIEW", "migration never merges an uncertain pair on its own"
        return ("ENRICH", "another statement of held knowledge") if verdict == "enrich" else ("REUSE", "the same idea")
    if verdict == "related":
        return "LINK", "related but distinct"
    if verdict == "unsure":
        return "REVIEW", "the organiser was unsure"
    return "CREATE", "different knowledge"
