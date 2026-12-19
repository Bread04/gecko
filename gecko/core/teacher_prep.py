"""Teacher prep (SPEC R3b, ADR 0010): while the student answers a transfer check, a helper drafts the next idea's
lesson page and check card, betting on a pass.

    next_idea(plan, current)        -> dict | None   the idea that turns now once `current` is taught
    draft(model, system, history, plan, current) -> Draft | None   the drafted page and card, or None
    offered(draft, state)           -> bool           the bet came true: offer the draft to the Teacher this turn
    still_wanted(draft, state)      -> bool           keep offering it: the Teacher may move on a turn later
    usable(draft, plan)             -> bool           the draft fits the map the Teacher has just shown

The helper never speaks to the student. The Teacher may adopt the draft with the use_prepared tool; the tutor then
runs it as an ordinary teach or ask call, so every page and card check, the reviewers and the guard still apply.
A draft that no longer fits (a miss, a changed map, an off-script reply) is dropped without a word.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from gecko.core.lesson import learning_now
from gecko.core.tools import CORE_TOOLS, Tool, Toolbox, ToolError, obj

HELD = ("known", "taught")
TO_LEARN = ("gap", "now", "goal")

USE_PREPARED = Tool(
    "use_prepared",
    "Show what a helper prepared ahead of time, instead of writing it yourself. 'what': 'map' for the proposed "
    "lesson map; 'page' for the next idea's page (after you have marked the last idea taught and this one now with "
    "plan), then 'card' for its check. It is checked like any map, page or card; if it is sent back, write your own.",
    obj(["what"], what={"type": "string", "enum": ["map", "page", "card"]}))

ASK = """You are preparing the Teacher's next turn ahead of time, while the student answers a transfer check on \
'{current}'. Assume they pass, so '{current}' turns taught and the next idea is '{idea}' (node {node}). Call teach \
once with the lesson page for '{idea}' (node {node}), with a bridge from '{current}' because it opens a new idea, \
then call ask once with its check card (kind check, node {node}). Follow every rule above. Show nothing else."""


@dataclass
class Draft:
    current: str  # the idea whose transfer check the student was answering
    node: str
    structure: str  # the map's ideas and arrows when drafted; statuses may change, the shape may not
    page: dict | None
    card: dict | None
    cost_usd: float = 0.0
    page_shown: bool = False
    card_used: bool = False


def structure(plan: dict | None) -> str:
    plan = plan or {}
    return json.dumps([sorted(n["id"] for n in plan.get("nodes", [])),
                       sorted((e["from"], e["to"]) for e in plan.get("edges", []))])


def next_idea(plan: dict | None, current: str) -> dict | None:
    """The first idea on the map still to learn whose every prerequisite is held once `current` is taught."""
    if not plan:
        return None
    ideas = plan["nodes"]
    held = {n["id"] for n in ideas if n["status"] in HELD} | {current}
    needs: dict[str, set] = {}
    for e in plan.get("edges", []):
        needs.setdefault(e["to"], set()).add(e["from"])
    return next((n for n in ideas if n["id"] != current and n["status"] in TO_LEARN
                 and needs.get(n["id"], set()) <= held), None)


def draft(model, system: str, history: list[dict], plan: dict, current: str) -> Draft | None:
    idea = next_idea(plan, current)
    if not idea:
        return None
    names = {n["id"]: n["idea"] for n in plan["nodes"]}
    ask = ASK.format(current=names.get(current, current), idea=idea["idea"], node=idea["id"])
    toolbox = Toolbox([CORE_TOOLS["teach"], CORE_TOOLS["ask:teach"]])
    reply = model.complete(system, [*history, {"role": "user", "content": ask}], toolbox.specs())
    found: dict[str, dict] = {}
    for call in reply.tool_calls:
        if call.name in ("teach", "ask") and call.name not in found:
            try:
                found[call.name] = toolbox.prepare(call.name, call.raw_args)
            except ToolError:
                continue
    page, card = found.get("teach"), found.get("ask")
    if not page or page.get("node") != idea["id"]:
        return None  # nothing usable: the Teacher writes its own page, as without prep
    if card and card.get("node") != idea["id"]:
        card = None
    return Draft(current=current, node=idea["id"], structure=structure(plan), page=page, card=card, cost_usd=reply.cost_usd)


def offered(d: Draft | None, state) -> bool:
    """The student has just passed the transfer check the draft bet on, and the map's shape is unchanged."""
    if not d or structure(state.plan) != d.structure:
        return False
    cycle, done = state.cycle or {}, state.progress.get(d.current, {})
    return cycle.get("node") == d.current and cycle.get("stage") == "passed" and bool(done.get("last_transfer"))


def still_wanted(d: Draft | None, state) -> bool:
    """Offer the draft again on a later turn. Live (2026-12-19): the Teacher marked the idea taught in the pass
    turn and showed the next page a turn later, the slowest turn of the lesson. A draft stays until its card is
    used, the map's shape changes, or the Teacher writes its own page for the idea."""
    if d is None or d.card_used or structure(state.plan) != d.structure:
        return False
    if offered(d, state):
        return True
    own_page = any(p.get("node") == d.node for p in state.pages) and not d.page_shown
    return learning_now(state.plan or {"nodes": []}) == d.node and not own_page


def usable(d: Draft | None, plan: dict | None) -> bool:
    if d is None:
        return False
    return structure(plan) == d.structure and learning_now(plan or {"nodes": []}) == d.node
