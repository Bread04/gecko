"""When an idea is due for review, and what the student's record says about it (SPEC §8.2, R5, ADR 0011).

    state(events, now) -> {"state", "due", "gap", "solid"}

`events` are one concept's graded answers from the learner evidence (gecko/core/knowledge.py), any order.

- The first review is due a day after the idea is first answered.
- A map review requires a written response before teaching in a later session, at least a day later.
- A clean recall (right, not guessed, no hints) moves the gap along 1 -> 3 -> 7 -> 14 -> 30 days and makes
  the idea solid. A recall that needed hints keeps the gap it had.
- A miss, "I don't know" on a choice card, or a guess makes the idea shaky, back on the one-day gap, and no
  longer solid. It stays shaky until a recall on a later day.

The state is the first that holds: shaky, due (its day has come), solid, learning.
"""
from __future__ import annotations

DAY = 86400.0
GAPS = (1, 3, 7, 14, 30)  # days until the next review, growing with each clean recall


def retrieval(event: dict, previous: dict | None) -> bool:
    """Can this answer demonstrate retrieval? Correctness and help are evaluated separately."""
    if not previous or event["at"] - previous["at"] < DAY:
        return False
    if not event.get("kind"):
        # Older records stored a selection and free text in the same field. Never promote an
        # ambiguous pick. Bare outcome-only inputs retain the review scheduler's original contract.
        return event.get("picked") is None
    return bool(event["kind"] in ("recall", "explain") and event.get("before_teaching")
                and event.get("session") and event["session"] != previous.get("session")
                and (event.get("picked") or "").strip())


def clean_recall(event: dict, previous: dict | None) -> bool:
    return bool(event["correct"] and not event.get("guessed") and not event.get("hint_rung")
                and retrieval(event, previous))


def state(events: list[dict], now: float) -> dict:
    events = sorted(events, key=lambda e: e["at"])
    step, due, last, shaky, solid = 0, events[0]["at"] + GAPS[0] * DAY, None, False, False
    for e in events:
        if not e["correct"] or e.get("guessed"):  # a miss, "I don't know" or a guess starts again
            step, due, shaky, solid = 0, e["at"] + GAPS[0] * DAY, True, False
        elif retrieval(e, last):
            if clean_recall(e, last):
                step, solid = min(step + 1, len(GAPS) - 1), True
                shaky = False
            due = e["at"] + GAPS[step] * DAY
        last = e
    name = "shaky" if shaky else "due" if now >= due else "solid" if solid else "learning"
    return {"state": name, "due": due, "gap": GAPS[step], "solid": solid}
