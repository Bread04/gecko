"""The card checker (SPEC R3b): a second model call solves a card on its own before the student sees it.

    checker_view(args, context) -> str                     the card as the checker sees it: no answer key
    solve(model, args, context) -> Solved                  the checker's own pick, its working and its cost
    refusal(solved, args)       -> str | None              why the card goes back, or None

It runs on graded choice cards the subject checker could not confirm (cards in words, subjects without a
checker). The checker is told nothing about which choice the author marked right, and sees the choices in its
own order, so it cannot just agree. A checker that gives no usable answer lets the card through: the subject
checker and the card rules still apply, and a broken helper must not stop the lesson.
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass

from gecko.core.cards import norm
from gecko.core.tools import Tool, obj

SYSTEM = """You check a multiple-choice question before a student sees it. Someone else wrote it; you do not \
know which choice they think is right, and they may have made a mistake.
Solve the question yourself, carefully and step by step, from the question alone (and the context, if given).
Then call pick:
- verdict "one" and choice = the number of the one right choice, when exactly one choice is right;
- verdict "none" when no choice is right (say what the right answer is in your working);
- verdict "several" when more than one choice is right.
Judge each choice exactly as written: a choice with a wrong count, a wrong set or a wrong reason is wrong."""

PICK = Tool("pick", "Give your verdict on the question after working it out.",
            obj(["working", "verdict"], working={"type": "string"},
                verdict={"type": "string", "enum": ["one", "none", "several"]},
                choice={"type": "integer"}))


@dataclass
class Solved:
    verdict: str  # one / none / several / unclear (no usable reply)
    choice: str | None = None  # the choice text it picked
    working: str = ""
    cost_usd: float = 0.0


def _order(args: dict) -> list[str]:
    """The checker's own order for the choices: fixed per question, never the author's order."""
    choices = sorted(args.get("choices") or [], key=norm)
    random.Random(norm(args.get("prompt", ""))).shuffle(choices)
    return choices


def checker_view(args: dict, context: dict) -> str:
    parts = []
    if context.get("subject"):
        parts.append(f"Subject: {context['subject']}")
    if context.get("example"):
        parts.append(f"Running example the lesson uses (the question may refer to it): {context['example']}")
    if context.get("page"):
        parts.append(f"What the student has just been taught:\n{context['page']}")
    parts.append(f"Question: {args.get('prompt', '')}")
    parts.append("Choices:\n" + "\n".join(f"{i}. {c}" for i, c in enumerate(_order(args), 1)))
    return "\n\n".join(parts)


def solve(model, args: dict, context: dict) -> Solved:
    system, pick = SYSTEM, PICK
    if context.get("refined"):
        system += ("\nAlso check that the question explicitly names what is assessed: conclusion, reason, step "
                   "or interpretation. If reasonable readings produce different answers, choose verdict "
                   "ambiguous and explain how to clarify the task in working. A correct conclusion paired "
                   "with an invalid reason must be assessed as a reason only when the question says so.")
        parameters = json.loads(json.dumps(PICK.parameters))
        parameters["properties"]["verdict"]["enum"].append("ambiguous")
        pick = Tool("pick", PICK.description, parameters)
    try:
        reply = model.complete(system, [{"role": "user", "content": checker_view(args, context)}], [pick.spec()])
    except Exception:
        return Solved("unclear")
    cost = getattr(reply, "cost_usd", 0.0)
    call = next((c for c in reply.tool_calls if c.name == "pick"), None)
    if call is None:
        return Solved("unclear", cost_usd=cost)
    try:
        picked = json.loads(call.raw_args) if isinstance(call.raw_args, str) else dict(call.raw_args)
    except (json.JSONDecodeError, TypeError):
        return Solved("unclear", cost_usd=cost)
    verdict, working = picked.get("verdict"), str(picked.get("working") or "").strip()
    if verdict in ("none", "several", "ambiguous"):
        return Solved(verdict, working=working, cost_usd=cost)
    order = _order(args)
    number = picked.get("choice")
    if verdict != "one" or not isinstance(number, int) or not 1 <= number <= len(order):
        return Solved("unclear", working=working, cost_usd=cost)
    return Solved("one", order[number - 1], working, cost)


def refusal(solved: Solved, args: dict) -> str | None:
    why = f" Its working: \"{solved.working}\"" if solved.working else ""
    if solved.verdict == "ambiguous":
        return ("REFUSED: the question is ambiguous about what is being assessed." + why
                + " Ask for one explicit target and rewrite the choices in parallel form.")
    if solved.verdict == "none":
        return ("REFUSED: an independent check solved this card and found no right choice." + why
                + ". Work the question again yourself, then fix the choices so exactly one is right.")
    if solved.verdict == "several":
        return ("REFUSED: an independent check found more than one right choice." + why
                + ". Change the wrong choices so each one is clearly wrong.")
    if solved.verdict == "one" and norm(solved.choice) != norm(args.get("answer", "")):
        return (f"REFUSED: an independent check solved this card and picked \"{solved.choice}\", not your answer."
                + why + ". Work it again: if it is right, fix your answer key; if not, make the question clearer.")
    return None
