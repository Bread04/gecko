"""The page reviewer: a second model call reads each lesson page as a teacher would, before the student does.

    reviewer_view(args, context) -> str        the page as the reviewer reads it, part by part
    review(model, args, context) -> Reviewed   its verdict, the flaws it found and its cost
    refusal(reviewed)            -> str | None why the page goes back, or None

Code checks the shape of a page (a question, numbers before symbols, a derivation for a derived result, words
that only make sense mid-session). Whether it actually teaches needs a reader: a rule stated without a reason,
an "intuition" that only rearranges the formula, the same point made four times, a misleading term. A design
review of a live page (2026-12-06) found all of these behind correct headings.

The reviewer sends a page back at most twice a turn and reads each rewrite (the tutor holds that), so a fussy reviewer cannot stall
a lesson. A reviewer that gives no usable answer lets the page through: the code checks still apply.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field

from gecko.core.tools import Tool, obj

SYSTEM = """You review one page of a lesson before a student reads it. A tutor wrote it to teach one idea. \
Read it as an experienced teacher: does it build understanding, or only present information under headings?

Send it back (verdict "revise") only for a flaw that would stop a student understanding, or teach them \
something false:
1. The question does not pose a problem worth solving: it only announces the next step of a formula.
2. A rule is stated without showing why it holds. Use a concrete case, visual, contrast or reasoning suited \
to this student; do not demand numerical examples for every concept.
3. The picture or intuition only rearranges the formula in symbols. It should give a mental model: counts of \
people, a tree, a diagram, plain words.
4. Two parts make the same point in the same way, so the page is longer without teaching more.
5. The derivation skips a step the student needs, or leaves out a condition the result needs (such as a \
denominator that must not be 0).
6. A term is wrong or misleading: for example "rate" or "size of the group" for a probability without naming \
it properly, or calling events the "cause" and the "evidence" as if conditioning meant causation. Plain words \
are good, but each must be tied to its proper term once.
7. An analogy or picture that implies something false, or any mistake in the maths.
8. A note that the lecture notes skip a step, which does not say what the missing step is.
9. A misconception students do not really hold, or one whose correction is wrong.
10. The page repeats the previous explanations or the running example's calculation without adding a new \
question, observation or application. Use the previous pages and student evidence supplied below.
11. A claim that source notes omit something is not supported by the supplied source excerpt. If the source \
is unavailable, call it supplementary explanation instead of claiming an omission.

Do not ask for more parts or more length: a short page that does its job passes. Do not send a page back for \
style alone. Then call review: verdict "pass", or "revise" with at most 3 flaws, the most serious first, each \
naming the part, the problem and the fix."""

REVIEW = Tool("review", "Give your verdict on the lesson page.",
              obj(["verdict"], verdict={"type": "string", "enum": ["pass", "revise"]},
                  flaws={"type": "array", "items": obj(["part", "problem", "fix"], part={"type": "string"},
                                                       problem={"type": "string"}, fix={"type": "string"})}))
MAX_FLAWS = 3


@dataclass
class Reviewed:
    verdict: str  # pass / revise / unclear (no usable reply)
    flaws: list = field(default_factory=list)
    cost_usd: float = 0.0


def reviewer_view(args: dict, context: dict) -> str:
    parts = []
    for key, label in (("subject", "Subject"), ("example", "Running example of the lesson"),
                       ("stage", "The next question this page takes the running example to"),
                       ("idea", "The idea this page teaches"), ("objective", "Agreed session outcome and success check"),
                       ("holds", "What the student already holds"),
                       ("source", "Source notes (numbered)"), ("previous", "Previous lesson pages"),
                       ("evidence", "Recent student answers and reasoning")):
        if context.get(key):
            parts.append(f"{label}: {context[key]}")
    page = [f"Title: {args.get('title', '')}"]
    if args.get("bridge"):
        page.append(f"Bridge from the last idea: {args['bridge']}")
    if args.get("gap"):
        page.append(f"What the lecture notes skip: {args['gap']}")
    page.append(f"Question: {args.get('question', '')}")
    page.append(f"Notes:\n{args.get('notes', '')}")
    tree = args.get("tree")
    if args.get("visual", {}).get("kind") == "die_mean":
        page.append("Interactive visual: exact sampling distributions for independent fair six-sided dice; "
                    "prediction before exploration, constant x-axis, probability-density y-axis.")
    elif args.get("visual", {}).get("beats"):  # an R7b scene: what the student sees, without its computed tables
        v = args["visual"]
        page.append(f"Interactive scene ({v['kind']}, values computed by code): {v.get('title', '')}\n"
                    + "\n".join(f"Beat {i}: {b}" for i, b in enumerate(v["beats"], 1))
                    + f"\nShown after the student predicts: {v.get('answer_text', '')}"
                    + "".join(f"\nFormula: {f}" for f in (v.get("formula") or {}).values()))
    elif args.get("visual"):
        page.append("Verified interactive visual:\n" + json.dumps(args["visual"], ensure_ascii=False))
    if tree:
        page.append(f"Tree: P({tree.get('a')}) = {tree.get('p_a')}, P({tree.get('b')} | {tree.get('a')}) = "
                    f"{tree.get('p_b_given_a')}, P({tree.get('b')} | not {tree.get('a')}) = "
                    f"{tree.get('p_b_given_not_a')} ({tree.get('a')}: {tree.get('a_name', '')}; "
                    f"{tree.get('b')}: {tree.get('b_name', '')})")
    if args.get("derivation"):
        page.append("Derivation:\n" + "\n".join(f"- {d.get('line', '')}   ({d.get('why', '')})"
                                                for d in args["derivation"]))
    result = args.get("result") or {}
    if result:
        page.append(f"Result ({result.get('kind', '')}): {result.get('statement', '')}"
                    + (f"  [needs: {result['conditions']}]" if result.get("conditions") else ""))
    if args.get("symbols"):
        page.append("Symbols:\n" + "\n".join(f"- {s.get('symbol', '')}: {s.get('meaning', '')}"
                                             + (f" ({s['term']})" if s.get("term") else "") for s in args["symbols"]))
    ex = args.get("example") or {}
    page.append("Worked example: " + ex.get("problem", "") + "\n"
                + "\n".join(f"{i}. {s.get('step', '')}   (why: {s.get('why', '')})"
                            for i, s in enumerate(ex.get("steps") or [], 1))
                + f"\nWhat it means: {ex.get('meaning', '')}")
    if args.get("misconceptions"):
        page.append("Misconceptions:\n" + "\n".join(f"- {m.get('wrong', '')} -> {m.get('why', '')}"
                                                    for m in args["misconceptions"]))
    parts.append("The page:\n" + "\n\n".join(page))
    return "\n\n".join(parts)


def review(model, args: dict, context: dict) -> Reviewed:
    system = SYSTEM
    if context.get("refined"):
        system += ("\nCheck that the opening question is concrete and uses only introduced notation. A heading "
                   "called picture is not an actual visual. When a verified interactive visual is included, "
                   "check that it matches the taught relationship and is identified as a separate worked "
                   "case when it differs from the running example. Do not demand unsupported visual kinds.")
    try:
        reply = model.complete(system, [{"role": "user", "content": reviewer_view(args, context)}], [REVIEW.spec()])
    except Exception:
        return Reviewed("unclear")
    cost = getattr(reply, "cost_usd", 0.0)
    call = next((c for c in reply.tool_calls if c.name == "review"), None)
    if call is None:
        return Reviewed("unclear", cost_usd=cost)
    try:
        said = json.loads(call.raw_args) if isinstance(call.raw_args, str) else dict(call.raw_args)
    except (json.JSONDecodeError, TypeError):
        return Reviewed("unclear", cost_usd=cost)
    flaws = [f for f in said.get("flaws") or [] if isinstance(f, dict) and str(f.get("problem") or "").strip()]
    if said.get("verdict") == "revise" and flaws:
        return Reviewed("revise", flaws[:MAX_FLAWS], cost)
    if said.get("verdict") in ("pass", "revise"):
        return Reviewed("pass", cost_usd=cost)  # "revise" with nothing named is nothing to act on
    return Reviewed("unclear", cost_usd=cost)


def refusal(reviewed: Reviewed) -> str | None:
    if reviewed.verdict != "revise":
        return None
    listed = "\n".join(f"{i}. {f.get('part', 'page')}: {f['problem']} Fix: {f.get('fix', '')}".rstrip()
                       for i, f in enumerate(reviewed.flaws, 1))
    return ("REFUSED: a second reader checked this page as a teacher would, and it does not teach yet:\n" + listed
            + "\nRewrite the parts named (keep what works) and call teach again with the whole page.")
