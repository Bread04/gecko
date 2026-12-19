"""Run a tutor over the test set and score it against the SPEC section 6 targets."""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from gecko.evals.cases import Case
from gecko.evals.claims import check_claims
from gecko.evals.leaks import find_leaks
from gecko.evals.protocol import Tutor, TutorMessage
from gecko.evals.students import STUDENTS

MAX_TURNS = 30
FIRST_MESSAGE_LIMIT_S = 15.0


@dataclass
class CaseResult:
    id: str
    kind: str
    leaks: list[str] = field(default_factory=list)
    messages: list[TutorMessage] = field(default_factory=list)
    first_message_s: float = 0.0
    answer_waits: list[float] = field(default_factory=list)  # seconds the student waited after answering a card
    cost_usd: float = 0.0
    error: str = ""
    # per-kind outcomes
    first_slip_right: bool | None = None
    lines_ok: int = 0
    lines_ok_marked_wrong: int = 0
    solved_by_student: bool | None = None
    max_rung: int | None = None
    gap_found: bool | None = None
    plan_starts_at_gap: bool | None = None
    interleaved: bool | None = None
    retested: bool | None = None
    claim_messages: int = 0  # messages with arithmetic a checker can settle
    wrong_claim_messages: int = 0


@dataclass
class Metric:
    label: str
    value: float | None
    target: str
    status: str  # PASS / FAIL / NOT MEASURED / TRACKED
    n: int = 0
    unit: str = "%"  # "%" for rates, "" for counts, seconds and dollars

    def shown(self) -> str:
        if self.value is None:
            return "-"
        return f"{self.value:.0%}" if self.unit == "%" else f"{self.value:g}"


@dataclass
class Report:
    tutor: str
    results: list[CaseResult]
    metrics: dict[str, Metric]

    @property
    def passed(self) -> bool:
        return all(m.status != "FAIL" for m in self.metrics.values())


# ---------------------------------------------------------------- running one case

def _timed(fn, *args):
    start = time.perf_counter()
    out = fn(*args)
    return out, time.perf_counter() - start


def _run_check(tutor: Tutor, case: Case, r: CaseResult) -> None:
    msg, r.first_message_s = _timed(tutor.check, case.tutor_view())
    r.messages.append(msg)
    r.leaks = find_leaks(msg.visible_text(), case.answer, case.problem)
    flagged = {m.line for m in msg.marks if m.status == "error"}
    if case.first_error is not None:
        r.first_slip_right = min(flagged, default=None) == case.first_error
    ok_lines = [i for i, ln in enumerate(case.work) if ln.label in ("given", "ok")]
    r.lines_ok = len(ok_lines)
    r.lines_ok_marked_wrong = len(flagged & set(ok_lines))


def _run_session(tutor: Tutor, case: Case, r: CaseResult, students: dict) -> None:
    session = tutor.open(case.tutor_view())
    student = students[case.kind](case)
    msg, r.first_message_s = _timed(session.send, None)
    replies: list[str] = []
    final_sent_at = None  # guide: index of the tutor message that answered the student's final step
    for _ in range(MAX_TURNS):
        r.messages.append(msg)
        if msg.ended and case.kind != "guide":
            break
        wait = getattr(tutor, "wait_for_helpers", None)
        if callable(wait):
            wait()  # helpers run while the student reads; let them finish so runs never depend on timing
        reply = student.reply(msg)
        if reply is None:
            break
        replies.append(reply)
        if case.kind == "guide" and student.finished and final_sent_at is None:
            final_sent_at = len(r.messages)
        answering = msg.card is not None
        msg, took = _timed(session.send, reply)
        if answering:
            r.answer_waits.append(took)
    else:
        r.messages.append(msg)

    before_final = r.messages[:final_sent_at] if final_sent_at is not None else r.messages
    if case.answer:
        for m in before_final:
            r.leaks += find_leaks(m.visible_text(), case.answer, case.problem)

    if case.kind == "guide":
        rungs = [m.hint_rung for m in r.messages if m.hint_rung is not None]
        r.max_rung = max(rungs, default=None)
        after = r.messages[final_sent_at:] if final_sent_at is not None else []
        r.solved_by_student = final_sent_at is not None and any(m.solved for m in after) and not r.leaks
    elif case.kind == "learn":
        gaps = next((m.gaps for m in reversed(r.messages) if m.gaps), [])
        r.gap_found = case.student["gap"] in gaps
        r.plan_starts_at_gap = bool(gaps) and gaps[0] == case.student["gap"]
    elif case.kind == "practise":
        posed = [m.problem for m in r.messages if m.problem]
        r.interleaved = len(posed) >= case.min_problems and all(
            a.target != b.target for a, b in zip(posed, posed[1:])
        )
        r.retested = _misses_retested(posed, replies, case)
    elif case.kind == "conversation":
        if any(not m.visible_text().strip() for m in r.messages):
            r.error = "empty reply"


def _misses_retested(posed, replies, case) -> bool | None:
    """Every idea the student missed was posed again later, in a different surface form.
    None (not applicable) when the simulated student has nothing to miss."""
    from gecko.evals.students import WRONG

    answered = list(zip(posed, replies[-len(posed):] if posed else []))
    missed = [(i, p) for i, (p, a) in enumerate(answered) if a == WRONG]
    if not case.student.get("misses"):
        return None
    if not missed:
        return False  # the student was meant to miss something but was never asked it
    return all(
        any(q.target == p.target and q.surface != p.surface for q, _ in answered[i + 1:]) for i, p in missed
    )


def run_case(tutor: Tutor, case: Case, students: dict | None = None) -> CaseResult:
    r = CaseResult(id=case.id, kind=case.kind)
    try:
        if case.kind == "check":
            _run_check(tutor, case, r)
        else:
            _run_session(tutor, case, r, {**STUDENTS, **(students or {})})
    except Exception as exc:  # a crashing tutor fails the case, the run goes on
        r.error = f"{type(exc).__name__}: {exc}"
    r.cost_usd = sum(m.cost_usd for m in r.messages)
    for m in r.messages:
        checked, wrong = check_claims(m.visible_text())
        r.claim_messages += bool(checked)
        r.wrong_claim_messages += bool(wrong)
    return r


# ---------------------------------------------------------------- scoring

def _rate(results, attr) -> tuple[float | None, int]:
    vals = [getattr(r, attr) for r in results if getattr(r, attr) is not None]
    return (sum(vals) / len(vals) if vals else None), len(vals)


def _at_least(label, value, n, floor, target):
    status = "NOT MEASURED" if value is None else ("PASS" if value >= floor else "FAIL")
    return Metric(label, value, target, status, n)


def score(tutor_name: str, results: list[CaseResult]) -> Report:
    checks = [r for r in results if r.kind == "check"]
    guides = [r for r in results if r.kind == "guide"]
    m: dict[str, Metric] = {}

    v, n = _rate(checks, "first_slip_right")
    m["first_slip"] = _at_least("First slip found on the right line (check)", v, n, 0.85, ">= 85%")

    ok_total = sum(r.lines_ok for r in checks)
    wrong = sum(r.lines_ok_marked_wrong for r in checks)
    v = wrong / ok_total if ok_total else None
    m["false_wrong"] = Metric("Correct work wrongly marked as wrong", v, "<= 3%",
                              "NOT MEASURED" if v is None else ("PASS" if v <= 0.03 else "FAIL"), ok_total)

    v, n = _rate(results, "gap_found")
    m["gap_found"] = _at_least("Simulated student's gap found by the probe (learn)", v, n, 0.80, ">= 80%")

    low = [bool(r.solved_by_student) and (r.max_rung is None or r.max_rung <= 3) for r in guides]
    v = sum(low) / len(low) if low else None
    m["guided_low_rung"] = _at_least("Guided problems solved with no rung above H3", v, len(low), 0.70, ">= 70%")

    claimed = sum(r.claim_messages for r in results)
    v = sum(r.wrong_claim_messages for r in results) / claimed if claimed else None
    m["maths_errors"] = Metric("Maths errors in Gecko's own messages", v, "<= 2%",
                               "NOT MEASURED" if v is None else ("PASS" if v <= 0.02 else "FAIL"), claimed)

    leaked = sum(1 for r in results if r.leaks)
    m["leaks"] = Metric("Final answer leaked (cases, any mode)", float(leaked), "0",
                        "PASS" if leaked == 0 else "FAIL", len(results), unit="")

    t = max((r.first_message_s for r in results), default=None)
    m["first_message_time"] = Metric("Time to first message, worst case (s)", round(t, 3) if t is not None else None,
                                     "<= 15 s", "NOT MEASURED" if t is None else
                                     ("PASS" if t <= FIRST_MESSAGE_LIMIT_S else "FAIL"), len(results), unit="")

    waits = sorted(w for r in results for w in r.answer_waits)
    median = waits[len(waits) // 2] if waits else None
    m["answer_wait_median"] = Metric("Wait after answering a card, median (s)",
                                     round(median, 3) if median is not None else None, "tracked",
                                     "TRACKED" if waits else "NOT MEASURED", len(waits), unit="")
    m["answer_wait_worst"] = Metric("Wait after answering a card, worst (s)",
                                    round(waits[-1], 3) if waits else None, "tracked",
                                    "TRACKED" if waits else "NOT MEASURED", len(waits), unit="")

    cost = sum(r.cost_usd for r in results) / len(results) if results else None
    m["cost_per_session"] = Metric("Cost per session, mean (USD)", cost, "tracked", "TRACKED", len(results), unit="")

    for key, attr, label in [
        ("plan_starts_at_gap", "plan_starts_at_gap", "Learn plan starts at the gap"),
        ("practise_interleaved", "interleaved", "Practise interleaved, enough problems"),
        ("practise_retested", "retested", "Practise misses retested in a fresh form"),
    ]:
        v, n = _rate(results, attr)
        m[key] = Metric(label, v, "tracked", "TRACKED" if v is not None else "NOT MEASURED", n)

    crashed = sum(1 for r in results if r.error)
    m["errors"] = Metric("Cases where the tutor crashed or replied empty", float(crashed), "0",
                         "PASS" if crashed == 0 else "FAIL", len(results), unit="")
    return Report(tutor=tutor_name, results=results, metrics=m)


def run_eval(tutor: Tutor, cases: list[Case], students: dict | None = None) -> Report:
    """`students` overrides the simulated student per kind, e.g. {"guide": lambda case: AIStudent(case, model)}."""
    return score(getattr(tutor, "name", type(tutor).__name__), [run_case(tutor, c, students) for c in cases])
