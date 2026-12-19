"""Evidence across sessions for the single student using the local prototype.

Only assessed answers change the record. Reading a page or saying 'ok' is not evidence.
Concept names are normalised within a subject; this is not a course ontology.
"""
from __future__ import annotations

import json
import re
import threading
import time
from pathlib import Path

from gecko.core import review


class KnowledgeRecord:
    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.RLock()

    def _read(self) -> dict:
        if not self.path.exists():
            return {"events": {}}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def observe(self, state, now: float | None = None) -> list[dict]:
        now = time.time() if now is None else now
        nodes = {n["id"]: n for n in (state.plan or {}).get("nodes", [])}
        with self.lock:
            record = self._read()
            for i, evidence in enumerate(state.evidence):
                # Unanswered cards and agreement do not advance progress. An ungraded free
                # answer can be updated later using the same event id without double counting.
                if evidence.get("correct") is None or evidence.get("skipped"):
                    continue
                event_id = f"{state.id}:{i}"
                old = record["events"].get(event_id, {})
                concept = (old.get("concept") or evidence.get("concept")
                           or nodes.get(evidence.get("node"), {}).get("idea"))
                if not concept:
                    continue
                revisiting = state.view.get("review_concept", "")
                retention_check = bool(evidence.get("role") == "prober" and evidence.get("before_teaching")
                                       and revisiting.casefold().strip() == concept.casefold().strip()
                                       and evidence.get("thinking", "").strip())
                passed = evidence["correct"] and not evidence.get("guessed")
                record["events"][event_id] = {
                    "session": state.id, "concept": concept, "subject": state.subject,
                    "at": old.get("at", now), "correct": evidence["correct"],
                    "guessed": bool(evidence.get("guessed")),
                    "independent": bool(passed and (retention_check or evidence.get("role") == "teacher"
                                                    and evidence.get("transfer"))),
                    "retention_check": bool(retention_check and passed),
                    "practice": bool(evidence.get("role") == "teacher" and passed),
                    "prompt": evidence.get("prompt", ""), "thinking": evidence.get("thinking", ""),
                    "picked": evidence.get("picked"), "confidence": evidence.get("confidence"),
                    "misconception": bool(evidence.get("misconception")),
                    # the rung when the answer was first recorded, so a later hint does not relabel it
                    "hint_rung": old["hint_rung"] if "hint_rung" in old else state.hint_rung,
                }
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
            temporary.replace(self.path)
            return self._summaries(record, now)

    def summary(self, now: float | None = None) -> list[dict]:
        with self.lock:
            return self._summaries(self._read(), time.time() if now is None else now)

    @staticmethod
    def _summaries(record: dict, now: float) -> list[dict]:
        grouped = {}
        for event in record["events"].values():
            subject = event["subject"].casefold().strip()
            if subject in ("math", "mathematics"):
                subject = "maths"
            key = subject + ":" + re.sub(r"\s+", " ", event["concept"].casefold()).strip()
            grouped.setdefault(key, []).append(event)
        summaries = []
        for key, events in grouped.items():
            events.sort(key=lambda e: e["at"])
            last = events[-1]
            independent = [e for e in events if e["independent"]]
            revisited = any(b.get("retention_check") and a["session"] != b["session"] and b["at"] - a["at"] >= 86400
                            for a in independent for b in independent)
            needs_repair = not last["correct"] or last["guessed"]
            status = ("exploring" if needs_repair else "revisited" if revisited else "independent"
                      if independent else "practised" if any(e.get("practice") for e in events)
                      else "exploring")
            last_independent = independent[-1]["at"] if independent else None
            schedule = review.state(events, now)
            summaries.append({"key": key, "concept": last["concept"], "subject": last["subject"],
                              "status": status, "attempts": len(events), "last_seen": last["at"],
                              "last_independent": last_independent,
                              "review": schedule, "review_due": schedule["state"] in ("due", "shaky"),
                              "recent": events[-5:]})
        return sorted(summaries, key=lambda item: item["last_seen"], reverse=True)
