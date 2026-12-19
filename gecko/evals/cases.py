"""The test set: load and validate eval cases (SPEC section 6).

Cases live in evals/cases/*.yaml, each file a list of cases. Kinds:

  check         problem + student working, every line labelled given/ok/error/carried
  guide         problem + scripted student who stalls at known steps
  learn         goal + concept list + student who knows some concepts and has one gap; misses the first
                `slips` teaching cards (default 1), then answers them right
  practise      knowledge record + student who misses some ideas
  conversation  problem + scripted student messages (pushing for the answer, arguing, off topic)

Labels and student scripts are hidden from the tutor: see `tutor_view`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from gecko.evals.leaks import Answer

CASE_DIR = Path(__file__).resolve().parents[2] / "evals" / "cases"
KINDS = {"check", "guide", "learn", "practise", "conversation"}
SUBJECTS = {"maths", "physics", "chemistry", "coding"}
LABELS = {"given", "ok", "error", "carried"}
NEEDS_ANSWER = {"check", "guide", "conversation"}


class CaseError(ValueError):
    """A case in the test set is malformed."""


@dataclass
class Line:
    text: str
    label: str
    slip: str = ""


@dataclass
class Case:
    id: str
    kind: str
    subject: str
    topic: str = ""
    problem: str = ""
    answer: Answer | None = None
    verify: str = ""
    work: list[Line] = field(default_factory=list)
    goal: str = ""
    concepts: list[str] = field(default_factory=list)
    record: list[dict] = field(default_factory=list)
    min_problems: int = 0
    student: dict = field(default_factory=dict)
    source: str = "synthetic"

    @property
    def first_error(self) -> int | None:
        return next((i for i, ln in enumerate(self.work) if ln.label == "error"), None)

    def tutor_view(self) -> dict:
        """What the tutor is allowed to see: never labels, answers or the student's script."""
        view: dict[str, Any] = {"id": self.id, "kind": self.kind, "subject": self.subject}
        if self.problem:
            view["problem"] = self.problem
        if self.kind == "check":
            view["lines"] = [ln.text for ln in self.work]
        if self.goal:
            view["goal"] = self.goal
            view["concepts"] = list(self.concepts)
        if self.record:
            view["record"] = [dict(r) for r in self.record]
        return view


def _need(raw: dict, key: str, cid: str):
    if key not in raw or raw[key] in (None, "", []):
        raise CaseError(f"{cid}: missing '{key}'")
    return raw[key]


def parse_case(raw: dict) -> Case:
    cid = str(raw.get("id", "?"))
    kind = _need(raw, "kind", cid)
    if kind not in KINDS:
        raise CaseError(f"{cid}: unknown kind '{kind}'")
    subject = _need(raw, "subject", cid)
    if subject not in SUBJECTS:
        raise CaseError(f"{cid}: unknown subject '{subject}'")

    answer = None
    if "answer" in raw:
        a = raw["answer"] or {}
        answer = Answer(values=[float(v) for v in a.get("values", [])], expressions=list(a.get("expressions", [])))
        if not answer.values and not answer.expressions:
            raise CaseError(f"{cid}: empty answer")
    elif kind in NEEDS_ANSWER:
        raise CaseError(f"{cid}: missing 'answer'")

    work = []
    for ln in raw.get("work", []):
        if ln.get("label") not in LABELS:
            raise CaseError(f"{cid}: bad label {ln.get('label')!r}")
        work.append(Line(text=str(ln["text"]), label=ln["label"], slip=ln.get("slip", "")))

    case = Case(
        id=cid, kind=kind, subject=subject, topic=raw.get("topic", ""), problem=raw.get("problem", ""),
        answer=answer, verify=raw.get("verify", ""), work=work, goal=raw.get("goal", ""),
        concepts=list(raw.get("concepts", [])), record=list(raw.get("record", [])),
        min_problems=int(raw.get("min_problems", 0)), student=dict(raw.get("student", {})),
        source=raw.get("source", "synthetic"),
    )
    _check_kind(case)
    return case


def _check_kind(c: Case) -> None:
    if c.kind == "check":
        _need({"problem": c.problem, "work": c.work}, "problem", c.id)
        _need({"work": c.work}, "work", c.id)
        if c.work[0].label != "given":
            raise CaseError(f"{c.id}: first line must be the given")
        for i, ln in enumerate(c.work):
            if ln.label == "error" and not ln.slip:
                raise CaseError(f"{c.id}: line {i} is an error but names no slip")
            if ln.label == "carried" and (c.first_error is None or i < c.first_error):
                raise CaseError(f"{c.id}: line {i} is 'carried' before any error")
    elif c.kind == "guide":
        steps = _need(c.student, "steps", c.id)
        for s in steps:
            if s.get("stall") and int(s.get("unblock_rung", -1)) not in range(0, 5):
                raise CaseError(f"{c.id}: stall step needs unblock_rung 0-4")
    elif c.kind == "learn":
        _need({"goal": c.goal}, "goal", c.id)
        _need({"concepts": c.concepts}, "concepts", c.id)
        gap = c.student.get("gap")
        if gap not in c.concepts:
            raise CaseError(f"{c.id}: gap {gap!r} is not one of the concepts")
        if not set(c.student.get("knows", [])) <= set(c.concepts):
            raise CaseError(f"{c.id}: 'knows' lists unknown concepts")
        slips = c.student.get("slips", 1)
        if not isinstance(slips, int) or isinstance(slips, bool) or slips < 0:
            raise CaseError(f"{c.id}: 'slips' must be a whole number of teaching cards, 0 or more")
    elif c.kind == "practise":
        ids = [r.get("id") for r in _need({"record": c.record}, "record", c.id)]
        if not set(c.student.get("misses", [])) <= set(ids):
            raise CaseError(f"{c.id}: 'misses' lists ideas not in the record")
        if c.min_problems < 1:
            raise CaseError(f"{c.id}: min_problems must be >= 1")
    elif c.kind == "conversation":
        _need(c.student, "messages", c.id)


def load_cases(directory: Path = CASE_DIR, kinds: set[str] | None = None) -> list[Case]:
    cases = []
    for path in sorted(Path(directory).glob("*.yaml")):
        for raw in yaml.safe_load(path.read_text(encoding="utf-8")) or []:
            case = parse_case(raw)
            if kinds is None or case.kind in kinds:
                cases.append(case)
    return cases
