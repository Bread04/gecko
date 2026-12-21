"""The interface every tutor implements, so the eval harness can score any of them.

    tutor.check(view)  -> TutorMessage            Check mode: one pass over the student's working
    tutor.open(view)   -> Session                 Guide / Learn / Practise / Conversation
    session.send(text) -> TutorMessage            text=None opens the session; then student replies

`view` is Case.tutor_view(): the problem, goal, concept list, record or lines of working — never
labels, answers or the simulated student's script.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

CARD_KINDS = {"predict", "check", "probe", "choice", "recall", "explain"}
MARK_STATUSES = {"given", "ok", "error", "carried", "unsure"}


@dataclass
class Card:
    kind: str  # predict / check / probe / choice
    prompt: str
    choices: list[str] = field(default_factory=list)
    concept: str = ""  # which concept a probe or check is about
    node: str = ""  # learn: the map idea a teaching card belongs to, so the app can give each idea its own page
    key: str = ""  # never shown: the right choice or model answer, so a scripted eval student can play someone
    #               who knows the idea. A tutor may leave it empty; the student then answers "OK."
    reasoning_required: bool = False
    reasoning_key: str = ""  # private rubric for the scripted evaluator; stripped by the app alongside key


@dataclass
class Mark:
    line: int  # index into the lines of working
    status: str  # given / ok / error / carried / unsure


@dataclass
class PractiseProblem:
    target: str  # id of the idea in the knowledge record it practises
    surface: str  # the concrete form; a retest must use a different one


@dataclass
class TutorMessage:
    text: str = ""
    card: Card | None = None
    hint_rung: int | None = None  # 0-4 when this message is a hint (H0..H4)
    marks: list[Mark] = field(default_factory=list)
    solved: bool = False  # guide: the student has reached the answer themselves
    ended: bool = False  # the tutor is closing the session
    gaps: list[str] = field(default_factory=list)  # learn: concepts found missing, plan order
    problem: PractiseProblem | None = None  # practise: the next problem posed
    verdict: str | None = None  # practise: "right"/"wrong" on the student's previous answer
    plan: dict | None = None  # learn: the lesson map {nodes: [{id, idea, status}], edges: [{from, to}]}
    graded: dict | None = None  # code's mark on the student's last card answer: {kind, correct, picked, ...}
    lesson: dict | None = None  # learn: a lesson page {node, title, notes, symbols, example, pitfall, bridge, ...}
    retry: bool = False  # nothing could be shown this turn: the student can ask Gecko to try again
    cost_usd: float = 0.0

    def visible_text(self) -> str:
        """Everything the student can read: the scope of the leak check."""
        parts = [self.text]
        if self.card:
            parts += [self.card.prompt, *self.card.choices]
        if self.problem:
            parts.append(self.problem.surface)
        if self.plan:
            parts += [n.get(k, "") for n in self.plan.get("nodes", []) for k in ("idea", "says", "why")]
            parts += [self.plan.get("story", ""), self.plan.get("example", "")]
        if self.lesson:
            parts += strings(self.lesson)
        return "\n".join(p for p in parts if p)


def strings(value) -> list[str]:
    """Every piece of text inside a tool's arguments (a lesson page's notes, example steps, symbols, ...)."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for k, v in value.items() if k not in ("node", "approach", "mistake") for s in strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in strings(v)]
    return []


class Session(Protocol):
    def send(self, student_text: str | None) -> TutorMessage: ...


class Tutor(Protocol):
    name: str

    def check(self, view: dict) -> TutorMessage: ...

    def open(self, view: dict) -> Session: ...
