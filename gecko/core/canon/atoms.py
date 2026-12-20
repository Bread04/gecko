"""Atomic-idea checks (docs/design/knowledge-graph-v2.md): one idea is one independently assessable objective.

    looks_compound(claim)        -> bool         a hint to the organiser that a claim may hold several objectives
    validate_split(parent, parts) -> list[dict]  the parts code accepts, each keeping the parent's assumptions

Code never splits a claim itself: where to cut a sentence is a judgement the organiser makes, and code checks it.
"""
from __future__ import annotations

import re

from gecko.core.canon import naming, schema

MIN_PARTS, MAX_PARTS = 2, 5
_VERBS = r"(?:has|have|is|are|equals?|gives?|approaches|tends to|converges|follows|becomes|means|requires)"


def looks_compound(claim: str) -> bool:
    text = naming.plain(claim)
    clauses = re.split(r";|,\s*(?:and\s+)?|\s+and\s+(?=" + _VERBS + r"\b)", text)
    verbs = len(re.findall(r"\b" + _VERBS + r"\b", text, re.I))
    formulas = len(re.findall(r"=", text))
    return (len([c for c in clauses if c.strip()]) >= 3 and (verbs >= 2 or formulas >= 2)) or formulas >= 3


def validate_split(parent: dict, parts) -> list[dict]:
    """Keep 2-5 distinct non-empty parts, each a claim of its own. Fewer than two usable parts: no split."""
    if not isinstance(parts, list):
        return []
    seen, out = set(), []
    parent_claim = naming.alias_key(parent.get("claim", ""))
    for part in parts[:MAX_PARTS]:
        if not isinstance(part, dict):
            continue
        claim = str(part.get("claim") or "").strip()
        key = naming.alias_key(claim)
        if not claim or key in seen or key == parent_claim or claim.endswith("?"):
            continue
        seen.add(key)
        title = str(part.get("title") or "").strip()
        if not title or naming.check_title(title):
            title = naming.clean_title(title or claim).title
        assumptions = [str(a) for a in (part.get("assumptions") or parent.get("assumptions") or []) if str(a).strip()]
        out.append({"title": title, "claim": claim, "type": schema.idea_type(part.get("type")),
                    "formula": str(part.get("formula") or "").strip(), "assumptions": assumptions})
    return out if len(out) >= MIN_PARTS else []
