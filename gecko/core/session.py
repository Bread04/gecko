"""Session state and its file store (ADR 0003: the agent is rebuilt from this every turn)."""
from __future__ import annotations

import json
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class SessionState:
    id: str
    mode: str  # learn / guide / check / practise / conversation
    role: str
    subject: str
    view: dict  # what the student showed Gecko (problem, lines, goal...): never labels
    solution: dict | None = None  # committed Solution as a dict; never shown to the student
    verified: bool | None = None  # None = not committed yet; False = unverified problem
    protected: list[str] = field(default_factory=list)  # corrected forms the guard must never reveal
    history: list[dict] = field(default_factory=list)  # model-format messages
    hint_rung: int | None = None  # highest rung given so far
    stuck_hints: int = 0  # guide: turns with a hint since a line was last marked right (two is the most)
    student_model: dict = field(default_factory=dict)
    detour: dict | None = None  # {"concept", "offered_at": number of student lines when offered}
    parked: dict | None = None  # the problem's mode and role, kept while a detour runs
    warmup: dict | None = None  # guide: {ideas, answers, done}, the check on foundations before the problem
    plan: dict | None = None  # the lesson map last shown to the student (learn)
    card: dict | None = None  # the card waiting for an answer, with its private right answer (never shown)
    evidence: list[dict] = field(default_factory=list)  # every card answer, marked by code (SPEC §8.1)
    awaiting_grade: bool = False  # a free answer or refined choice's reasoning must be judged before replying
    probe: dict | None = None  # the Prober's assessment from probe_done: strands and where each stops
    coaching: dict | None = None  # ungraded Learn v2 interaction and latest reply
    cycle: dict | None = None  # the idea being taught: {node, stage: paged / checking / reasoning / repair / passed, ...}
    progress: dict = field(default_factory=dict)  # per idea: passed, open, last_transfer; refined adds initial_pass
    pages: list = field(default_factory=list)  # learn: every lesson page shown, in order (a check may not copy one)
    stages_done: list = field(default_factory=list)  # learn: running-example stages finished (ADR 0009)
    scenes_offered: list = field(default_factory=list)  # R7b: ideas whose fitting scene the Teacher was asked for once
    learning_goal: dict | None = None  # agreed session outcome and independent success check; not mastery evidence
    cost_usd: float = 0.0


class SessionStore:
    def __init__(self, data_dir: Path):
        self.dir = Path(data_dir)
        self.dir.mkdir(parents=True, exist_ok=True)

    def new_id(self, prefix: str) -> str:
        return f"{prefix}-{uuid.uuid4().hex[:8]}"

    def save(self, state: SessionState) -> None:
        path = self.dir / f"{state.id}.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(state), indent=1), encoding="utf-8")
        tmp.replace(path)

    def load(self, session_id: str) -> SessionState:
        return SessionState(**json.loads((self.dir / f"{session_id}.json").read_text(encoding="utf-8")))
