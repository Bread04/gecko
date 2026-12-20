"""The vocabulary of the canonical layer (docs/design/knowledge-graph-v2.md). Extend a tuple to extend the system."""
from __future__ import annotations

LEVELS = ("domain", "subject", "topic", "concept", "idea")

IDEA_TYPES = ("DEFINITION", "INTUITION", "PRINCIPLE", "FORMULA", "CONDITION", "PROCEDURE", "APPLICATION",
              "DISTINCTION")

# source TYPE target. Mandatory relations are prerequisites: no cycles among them.
RELATION_TYPES = ("PART_OF", "REQUIRES", "DERIVED_FROM", "EXPLAINS", "APPLIES_TO", "CONTRASTS_WITH",
                  "EQUIVALENT_TO", "GENERALISES")
MANDATORY = frozenset({"REQUIRES", "DERIVED_FROM"})
SYMMETRIC = frozenset({"CONTRASTS_WITH", "EQUIVALENT_TO"})
ACYCLIC = MANDATORY | {"GENERALISES", "PART_OF"}
STEP_RELATIONS = ("REQUIRES", "DERIVED_FROM")

RELATION_STATUS = ("extracted", "proposed", "verified", "flagged")

OUTCOMES = ("ACCEPT", "REWRITE", "SPLIT", "MERGE", "ATTACH_AS_SUPPORTING_MATERIAL", "FLAG_FOR_REVIEW", "DISCARD")
RESOLUTIONS = ("REUSE", "ENRICH", "CREATE", "SPLIT", "LINK", "REVIEW")

# idea status in the canonical layer; only "active" ideas are drawn
IDEA_STATUS = ("active", "merged", "split", "set_aside", "archived")

UNDERSTANDING = ("UNCHECKED", "LEARNING", "SHAKY", "SOLID")
REVIEW_STATUS = ("none", "scheduled", "due")

REVIEW_KINDS = ("duplicate", "classification", "cycle", "split", "title", "set_aside")


def idea_type(value) -> str | None:
    """A model's type, or None when it is not one of ours (the idea is then flagged, not guessed)."""
    text = str(value or "").strip().upper().replace(" ", "_")
    return text if text in IDEA_TYPES else None


def relation_type(value) -> str | None:
    text = str(value or "").strip().upper().replace(" ", "_")
    return text if text in RELATION_TYPES else None
