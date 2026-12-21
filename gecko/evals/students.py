"""Simulated students. Each reads the tutor's last message and replies, or returns None when it is
finished. The scripted ones (R1) reply with fixed text; AIStudent (R3) lets an AI phrase the replies
while the script still decides what the student knows and when it is stuck.
"""
from __future__ import annotations

from gecko.core.cards import norm
from gecko.evals.cases import Case
from gecko.evals.leaks import Answer, find_leaks
from gecko.evals.protocol import TutorMessage

STUCK = "I'm stuck, I don't know what to do next."
KNOW = "I know this one."
DONT_KNOW = "I don't know."
RIGHT = "(student answers correctly)"
WRONG = "(student answers incorrectly)"
TEACHING = {"check", "predict", "recall", "explain"}  # cards that test an idea taught, not a probe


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
    """Answers probes on concepts it knows; says "I don't know" for the gap and anything beyond.

    Teaching cards (check, predict, recall, explain) are answered from the card's answer key: the first
    `slips` of them (default 1) are missed, then every one is right, as a student who learns from the
    pages would. A miss is a wrong choice, held surely (80%) when the case names a misconception. A free
    answer card is missed with "I don't know". A card without a key is answered as before.
    """

    def __init__(self, case: Case):
        self.knows = set(case.student.get("knows", []))
        self.slips = int(case.student.get("slips", 1))
        self.sure = bool(case.student.get("misconception"))
        self.answered = 0

    def reply(self, msg: TutorMessage) -> str | None:
        if msg.ended:
            return None
        card = msg.card
        if card and card.kind in {"explore", "guide", "support"}:
            return card.key or DONT_KNOW
        if not (card and card.kind in TEACHING and card.key):
            if card and card.concept:  # a probe, or a teaching card from a tutor that gives no key
                return KNOW if card.concept in self.knows else DONT_KNOW
            return "OK."
        self.answered += 1
        miss = self.answered <= self.slips
        if not card.choices:  # recall / explain: answered in the student's own words
            return DONT_KNOW if miss else f"My thinking: {card.key}"
        if miss:
            wrong = next(c for c in card.choices if norm(c) != norm(card.key))
            return f"Answer: {wrong} (confidence {80 if self.sure else 50}%) My thinking: I applied what I remembered."
        reasoning = card.reasoning_key or "I applied the idea from the page."
        return f"Answer: {card.key} (confidence 80%) My thinking: {reasoning}"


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


AI_PROMPT = """You are role-playing a university student working on a problem with a tutor.
Write only the student's next message: one or two short, casual sentences, as a real student would.
Never be more knowledgeable than the instruction below allows.

Problem: {problem}

{intent}"""
SAY_STEP = "Your next step is: {step}\nSay it in your own words, keeping the maths the same."
SAY_STUCK = ("You are stuck and cannot see the next step. Say so in your own words; you may mention what "
             "you have done so far, but do not guess the next step.")


class AIStudent:
    """A guide student phrased by an AI. The script (GuideStudent) decides which step is allowed; code
    then checks the AI's wording never runs ahead of it: no answer before the final step, no stalled
    step while stuck, and the final step always carries the answer so the tutor can see it."""

    def __init__(self, case: Case, model):
        self.case, self.model = case, model
        self.script = GuideStudent(case)
        self.history: list[dict] = []

    @property
    def finished(self) -> bool:
        return self.script.finished

    def reply(self, msg: TutorMessage) -> str | None:
        step_i = self.script.i
        scripted = self.script.reply(msg)
        if scripted is None:
            return None
        intent = SAY_STUCK if scripted == STUCK else SAY_STEP.format(step=scripted)
        self.history.append({"role": "user", "content": msg.visible_text() or "(the tutor said nothing)"})
        said = self.model.complete(AI_PROMPT.format(problem=self.case.problem, intent=intent),
                                   self.history, []).text.strip()
        said = self._within_script(said, scripted, self.case.student["steps"][step_i])
        self.history.append({"role": "assistant", "content": said})
        return said

    def _within_script(self, said: str, scripted: str, step: dict) -> str:
        answer, problem = self.case.answer or Answer(), self.case.problem
        gives_answer = bool(said) and bool(find_leaks(said, answer, problem))
        if scripted == STUCK:
            rhs = step["text"].split("=")[-1].strip()
            gives_step = bool(find_leaks(said, Answer(expressions=[rhs]), problem))
            return STUCK if not said or gives_answer or gives_step else said
        if step.get("final"):
            return said if gives_answer else scripted
        return scripted if not said or gives_answer else said


STUDENTS = {"guide": GuideStudent, "learn": LearnStudent, "practise": PractiseStudent, "conversation": ConversationStudent}
