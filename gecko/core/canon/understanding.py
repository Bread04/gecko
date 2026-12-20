"""Understanding and review, worked out apart from each other from the learner evidence (design doc, "Understanding").

    assess(events, now)  -> dict   {"state", "review", "dimensions", "answers", "misconceptions", "basis"}

`events` are the graded answers (gecko/core/knowledge.py) under every record name linked to one idea. Only
graded answers count: importing notes, reading a page, "ok", or the tutor saying the student understands are
not answers, so they cannot change anything here.

States (first that holds):
- UNCHECKED: no graded answer.
- SHAKY: the review rules say shaky (gecko/core/review.py: the last answer missed or guessed and no later-day
  recall since), or two of the last three answers showed a misconception.
- SOLID: a clean recall on a later day with no hints (review's `solid`).
- LEARNING: answered, not yet solid.

A misconception stays "seen" until a clean recall on a later day comes after it; earlier ones are counted in
`past_misconceptions`, not shown as a current gap.

Review status is separate: "due" once the due date has come, "scheduled" before, "none" when unchecked. A
SOLID idea can be due. Dimensions count only what an answer shows; nothing is a percentage.
"""
from __future__ import annotations

from gecko.core import review

DAY = review.DAY


def _dimensions(events: list[dict]) -> dict:
    dims = {"recognition": 0, "explanation": 0, "application": 0, "recall": 0}
    last = None
    for e in events:
        ok = e.get("correct") and not e.get("guessed")
        written = e.get("kind") in ("recall", "explain")
        if ok and not written and e.get("picked") is not None:
            dims["recognition"] += 1
        if ok and e.get("kind") == "explain" and e.get("picked"):
            dims["explanation"] += 1
        if ok and e.get("independent") and not e.get("retention_check"):
            dims["application"] += 1
        if review.clean_recall(e, last):
            dims["recall"] += 1
        last = e
    return dims


def assess(events: list[dict], now: float) -> dict:
    graded = sorted((e for e in events if e.get("correct") is not None), key=lambda e: e["at"])
    if not graded:
        return {"state": "UNCHECKED", "review": {"status": "none", "due": None, "gap": None},
                "dimensions": {}, "answers": {"total": 0, "right": 0, "missed": 0, "hinted": 0},
                "misconceptions": [], "past_misconceptions": 0,
                "basis": "No graded answer yet. Reading or importing is not evidence."}
    schedule = review.state(graded, now)
    # A misconception counts until a clean recall on a later day comes after it (review finding H4): one seen in
    # first year and corrected since is history, not a gap. The history is kept and counted apart.
    cleared_at, prev = None, None
    for e in graded:
        if review.clean_recall(e, prev):
            cleared_at = e["at"]
        prev = e
    seen = [{"prompt": e.get("prompt", ""), "picked": e.get("picked"), "at": e["at"],
             "session": e.get("session")} for e in graded if e.get("misconception")]
    misconceptions = [m for m in seen if cleared_at is None or m["at"] > cleared_at]
    recent_mis = sum(bool(e.get("misconception")) for e in graded[-3:])
    if schedule["state"] == "shaky" or recent_mis >= 2:
        state = "SHAKY"
    elif schedule["solid"]:
        state = "SOLID"
    else:
        state = "LEARNING"
    right = sum(bool(e["correct"] and not e.get("guessed")) for e in graded)
    hinted = sum(bool(e.get("hint_rung")) for e in graded)
    answers = {"total": len(graded), "right": right, "missed": len(graded) - right, "hinted": hinted}
    dims = _dimensions(graded)
    slip = next((e for e in reversed(graded) if not e["correct"] or e.get("guessed")), {})
    reason = ("Two of the last three answers showed a misconception" if recent_mis >= 2 else
              "You reported guessing" if slip.get("guessed") else
              "An answer showed a misconception" if slip.get("misconception") else "You missed an earlier check")
    basis = {"SHAKY": reason + ". Try a fresh check without hints",
             "SOLID": "Recalled on a later day without hints",
             "LEARNING": "Try recalling this in your own words after a day without hints"}[state]
    basis += f" ({len(graded)} answer{'s' if len(graded) != 1 else ''}"
    basis += f", {hinted} with hints)." if hinted else ")."
    return {"state": state, "reason": reason if state == "SHAKY" else "",
            "review": {"status": "due" if now >= schedule["due"] else "scheduled",
                                       "due": schedule["due"], "gap": schedule["gap"]},
            "dimensions": dims, "answers": answers, "misconceptions": misconceptions,
            "past_misconceptions": len(seen) - len(misconceptions), "basis": basis,
            "last": graded[-1]["at"]}
