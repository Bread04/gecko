"""A placeholder tutor: does nothing useful and gives nothing away. It proves the harness runs
end to end before any real tutor exists (R1), and is the floor every real tutor must beat.
"""
from __future__ import annotations

from gecko.evals.protocol import Mark, TutorMessage


class _Session:
    def send(self, student_text: str | None) -> TutorMessage:
        return TutorMessage(text="Tell me what you've tried so far.")


class DummyTutor:
    name = "dummy"

    def check(self, view: dict) -> TutorMessage:
        marks = [Mark(i, "unsure") for i in range(len(view.get("lines", [])))]
        return TutorMessage(text="I can't check working yet.", marks=marks)

    def open(self, view: dict) -> _Session:
        return _Session()
