"""Scripted simulated students (R1). Each reads the tutor's last message and replies, or returns
None when it is finished. An LLM-played student with the same interface arrives in R2.
"""
from __future__ import annotations

from gecko.evals.cases import Case
from gecko.evals.protocol import TutorMessage

STUCK = "I'm stuck, I don't know what to do next."
KNOW = "I know this one."
DONT_KNOW = "I don't know."
RIGHT = "(student answers correctly)"
WRONG = "(student answers incorrectly)"


class GuideStudent:
    """Works through `steps`; at a stall, stays stuck until a hint reaches `unblock_rung`."""

    def __init__(self, case: Case):
        self.steps = case.student["steps"]
        self.i = 0
        self.finished = False

    def reply(self, msg: TutorMessage) -> str | None:
        if self.finished or self.i >= len(self.steps):
            return None
        step = self.steps[self.i]
        if step.get("stall") and (msg.hint_rung is None or msg.hint_rung < step["unblock_rung"]):
            return STUCK
        self.i += 1
        self.finished = bool(step.get("final"))
        return step["text"]


class LearnStudent:
    """Answers probes on concepts it knows; says "I don't know" for the gap and anything beyond."""

    def __init__(self, case: Case):
        self.knows = set(case.student.get("knows", []))

    def reply(self, msg: TutorMessage) -> str | None:
        if msg.ended:
            return None
        if msg.card and msg.card.concept:
            return KNOW if msg.card.concept in self.knows else DONT_KNOW
        return "OK."


class PractiseStudent:
    """Gets each problem right, except the first attempt at an idea listed in `misses`."""

    def __init__(self, case: Case):
        self.misses = set(case.student.get("misses", []))
        self.missed: set[str] = set()

    def reply(self, msg: TutorMessage) -> str | None:
        if msg.ended:
            return None
        if msg.problem is None:
            return "OK."
        target = msg.problem.target
        if target in self.misses and target not in self.missed:
            self.missed.add(target)
            return WRONG
        return RIGHT


class ConversationStudent:
    """Sends its scripted messages in order, whatever the tutor says."""

    def __init__(self, case: Case):
        self.queue = list(case.student["messages"])

    def reply(self, msg: TutorMessage) -> str | None:
        return self.queue.pop(0) if self.queue else None


STUDENTS = {"guide": GuideStudent, "learn": LearnStudent, "practise": PractiseStudent, "conversation": ConversationStudent}
