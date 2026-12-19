"""What earlier sessions settled (SPEC §3.5, §8.2, R5): a returning student is not probed again on solid ideas.

    solid(record)                    -> list[dict]   the record's solid ideas: recalled unaided at a later session
    probes_solid(args, record)       -> str | None   why a probe card on a solid idea is sent back
    reteaches_solid(args, record)    -> str | None   why a map that would teach a solid idea again is sent back
    note(record)                     -> str          what the Prober and the Teacher read about them

Only **solid** ideas are skipped, as the review rules define solid (gecko/core/review.py): the first clean
recall at least a day after the idea was taught. An idea taught in an earlier session but never recalled since is not
solid: recall straight after teaching overstates learning, so it is checked again, and that unaided check
is the delayed recall that can make it solid. A later miss turns a solid idea back (the evidence decides,
gecko/core/knowledge.py), and it is probed again.

`record` is the learner evidence the app hands the session: one item per concept, with its status, and
(from the knowledge graph) the other names and the claim the same idea has been met under. An idea matches
by any of its names, or by its claim, so "Spread of the average" is the same idea as "Variance of the sample
mean" once the graph knows they state one claim.
"""
from __future__ import annotations

import re

from gecko.core.graph import claim_key

SOLID = {"solid", "revisited"}  # the evidence's word for a clean unaided recall at a later session


def _name(text: str) -> str:
    return re.sub(r"[^\w$\\^]+", " ", (text or "").casefold()).strip()


def _is_solid(item: dict) -> bool:
    if "review" in item:  # the review rules decide (gecko/core/review.py, ADR 0011)
        return bool(item["review"].get("solid"))
    return item.get("status") in SOLID  # a record handed over without the review rules' reading


def solid(record: list | None) -> list[dict]:
    return [r for r in record or [] if _is_solid(r) and r.get("concept")]


def _match(record: list | None, subject: str, names: list[str], claim: str = "") -> dict | None:
    wanted = {_name(n) for n in names if n and n.strip()}
    key = claim_key(subject, claim) if claim else None
    for item in solid(record):
        theirs = {_name(item["concept"]), *(_name(n) for n in item.get("names") or [])}
        if wanted & theirs or (key and item.get("claim") and claim_key(subject, item["claim"]) == key):
            return item
    return None


def probes_solid(args: dict, record: list | None, subject: str = "") -> str | None:
    hit = _match(record, subject, [args.get("concept", "")])
    if not hit:
        return None
    return (f"the record shows '{hit['concept']}' is solid: the student recalled it unaided at a later session. "
            "Do not probe it again; take it as held, and probe an idea the goal needs that the record does not "
            "settle")


def reteaches_solid(args: dict, record: list | None, subject: str = "") -> str | None:
    again = [n["idea"] for n in args.get("nodes", []) if n.get("status") in ("gap", "now", "check")
             and _match(record, subject, [n.get("idea", "")], n.get("says", ""))]
    if not again:
        return None
    return (f"the record shows these ideas are solid, so the map starts from them instead of teaching them "
            f"again: {'; '.join(again)}. Mark them known")


def note(record: list | None) -> str:
    held = [r["concept"] for r in solid(record)]
    if not held:
        return ""
    return ("Solid in the record (recalled unaided at a later session): " + "; ".join(held)
            + ". Do not probe these; on the map they are known. Code sends back a probe or a map that ignores this.")
