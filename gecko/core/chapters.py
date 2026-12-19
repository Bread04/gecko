"""Chapters (ADR 0009): one running example carried across the Learn sessions on the same notes.

    Chapters.key(view)    -> str | None   the chapter a session belongs to (None: it stands alone)
    Chapters(path)
      .get(key)           -> dict | None   {"key", "subject", "example", "story", "track", "done", "sessions"}
      .observe(state)     -> None          keep the session's example, story, track and finished stages

A chapter is every Learn session on the same notes in the same subject: a returning student opens the same notes
and carries on. Without notes, the agreed or typed goal names the chapter. A revisit of one idea stands alone.
The chapter keeps what the example has shown so far (its finished stages), not evidence about the student: that
stays in the learner evidence (gecko/core/knowledge.py). It is one plain JSON file on the student's computer.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
from pathlib import Path


def _norm(text: str | None) -> str:
    return re.sub(r"\s+", " ", (text or "").casefold()).strip()


class Chapters:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.lock = threading.RLock()

    @staticmethod
    def key(view: dict) -> str | None:
        if view.get("kind") != "learn" or view.get("review_concept"):
            return None
        source = view.get("notes") or (view.get("learning_goal") or {}).get("outcome") or view.get("session_goal") \
            or view.get("goal")
        if not _norm(source):
            return None
        subject = _norm(view.get("subject")) or "general"
        return f"{subject}:{hashlib.sha1(_norm(source).encode('utf-8')).hexdigest()[:12]}"

    def _read(self) -> dict:
        if not self.path.exists():
            return {}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def get(self, key: str | None) -> dict | None:
        if not key:
            return None
        with self.lock:
            return self._read().get(key)

    def observe(self, state) -> None:
        key = state.view.get("chapter_key")
        plan = state.plan or {}
        if not key or not plan.get("track"):
            return
        with self.lock:
            chapters = self._read()
            old = chapters.get(key, {})
            finished = set(old.get("done", [])) | set(state.stages_done)
            done = [s["id"] for s in plan["track"] if s["id"] in finished]  # in track order
            chapters[key] = {"key": key, "subject": state.subject, "example": plan.get("example", ""),
                             "story": plan.get("story", ""), "track": plan["track"], "done": done,
                             "sessions": old.get("sessions", []) + ([state.id] if state.id not in old.get(
                                 "sessions", []) else [])}
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(json.dumps(chapters, indent=1, ensure_ascii=False), encoding="utf-8")
            temporary.replace(self.path)
