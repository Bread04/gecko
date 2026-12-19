"""The Planner (SPEC R3b, ADR 0010): after a graded answer in a lesson, a helper proposes a revised lesson map in
the background, offered to the Teacher a turn later.

    propose(model, system, history, plan, answer) -> Proposal | None   its revised map (plan None: no change)
    offered(proposal, plan)               -> bool              the map it revises is still the one shown

The helper never speaks to the student. The Teacher may adopt the proposal with use_prepared (what 'map'); the tutor
then runs it as an ordinary plan call, so every map check applies. A proposal made from a map that has since
changed, or followed by an off-script reply, is dropped without a word.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from gecko.core.tools import CORE_TOOLS, Toolbox, ToolError

ASK = """You are the Planner, helping the Teacher ahead of time. The student's latest answer is above: \
{answer}. Decide whether it changes the lesson map: what the student holds, an idea missing between what they \
hold and the goal, an idea's 'why' or 'says' that should meet what they showed, or the order of ideas. If it does, \
call plan once with the whole revised map, following every map rule above. If nothing should change, call no tool."""


@dataclass
class Proposal:
    based_on: str  # the map shown when the proposal was made
    plan: dict | None  # None: the Planner saw nothing to change (its cost still counts)
    cost_usd: float = 0.0


def shape(plan: dict | None) -> str:
    """The parts of a map a proposal may change: ideas (with their status and wording) and arrows."""
    plan = plan or {}
    return json.dumps({"nodes": plan.get("nodes", []), "edges": plan.get("edges", [])}, sort_keys=True)


def propose(model, system: str, history: list[dict], plan: dict | None, answer: str) -> Proposal | None:
    if not plan:
        return None
    toolbox = Toolbox([CORE_TOOLS["plan"]])
    reply = model.complete(system, [*history, {"role": "user", "content": ASK.format(answer=answer)}],
                           toolbox.specs())
    revised = None
    for call in reply.tool_calls:
        if call.name == "plan":
            try:
                args = toolbox.prepare("plan", call.raw_args)
            except ToolError:
                break
            revised = None if shape(args) == shape(plan) else args  # nothing would change: no proposal
            break
    return Proposal(based_on=shape(plan), plan=revised, cost_usd=reply.cost_usd)


def offered(p: Proposal | None, plan: dict | None) -> bool:
    return p is not None and p.plan is not None and p.based_on == shape(plan)
