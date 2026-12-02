"""Session log: one JSON line per event, plus the KPI summary from the proposal.

Every check stores the problem, the lines, the confidence the student gave,
the result and the mistake. Every hint stores its level. That is enough to
measure: problems solved without high-level hints, average hint level, and
"wrong but sure" (the strongest sign of a misconception).
"""
from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

LOG_PATH = Path(os.environ.get("GUIDEAI_LOG", Path(__file__).resolve().parent.parent / "data" / "sessions.jsonl"))
_lock = threading.Lock()


def log(event: str, **data) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    row = {"t": round(time.time(), 3), "event": event, **data}
    with _lock, LOG_PATH.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _rows() -> list[dict]:
    if not LOG_PATH.exists():
        return []
    out = []
    for line in LOG_PATH.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


def summary(session: str | None = None) -> dict:
    rows = [r for r in _rows() if session is None or r.get("session") == session]
    attempts: dict[tuple, dict] = {}
    for r in rows:
        key = (r.get("session"), r.get("problem"))
        a = attempts.setdefault(key, {"max_hint": 0, "solved": False, "checks": 0, "wrong_sure": 0, "mistakes": []})
        if r["event"] == "check":
            a["checks"] += 1
            if r.get("status") == "correct":
                a["solved"] = True
            if r.get("status") == "error":
                if r.get("mistake"):
                    a["mistakes"].append(r["mistake"])
                if r.get("confidence") == "sure":
                    a["wrong_sure"] += 1
        elif r["event"] == "hint":
            a["max_hint"] = max(a["max_hint"], int(r.get("level", 0)))
    tried = len(attempts)
    solved = [a for a in attempts.values() if a["solved"]]
    independent = [a for a in solved if a["max_hint"] <= 2]
    mistakes: dict[str, int] = {}
    for a in attempts.values():
        for m in a["mistakes"]:
            mistakes[m] = mistakes.get(m, 0) + 1
    return {
        "problems_tried": tried,
        "problems_solved": len(solved),
        "solved_without_high_hints": len(independent),
        "independent_rate": round(len(independent) / tried, 2) if tried else None,
        "average_max_hint": round(sum(a["max_hint"] for a in attempts.values()) / tried, 2) if tried else None,
        "wrong_but_sure": sum(a["wrong_sure"] for a in attempts.values()),
        "top_mistakes": sorted(mistakes.items(), key=lambda kv: -kv[1])[:5],
    }
