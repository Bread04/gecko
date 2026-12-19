"""The guard: every student-facing tool call passes here before it is shown (SPEC §5, ADR 0002).

    review(name, args, state, pack) -> None (ok) | str (block reason, returned to the model)

Pure: no I/O, no model calls. The rules SPEC §5 says belong in code live here.
"""
from __future__ import annotations

from typing import cast

from gecko.core.session import SessionState
from gecko.packs.base import VERIFIED, Solution, SubjectPack, protected_answer

PROBLEM_MODES = {"guide", "check", "conversation"}
MAX_STUCK_HINTS = 2  # hints in a row with no line marked right: after these, Gecko teaches instead


def visible_text(name: str, args: dict) -> str:
    if name == "teach":  # a lesson page: every word on it is checked
        from gecko.evals.protocol import strings
        return "\n".join(p for p in strings(args) if p)
    parts = [args.get("text", ""), args.get("prompt", ""), args.get("concept", ""), *args.get("choices", []),
             *(n.get(k, "") for n in args.get("nodes", []) for k in ("idea", "says", "why")),
             args.get("story", ""), args.get("example", ""),
             *(s.get("asks", "") for s in args.get("track") or [])]  # every word of a map is on screen
    return "\n".join(p for p in parts if p)


def review(name: str, args: dict, state: SessionState, pack: SubjectPack) -> str | None:
    if name == "teach" and args.get("visual") and state.parked:
        return ("BLOCKED: the fixed dice visual includes worked numerical results. In a detour from an open "
                "problem, teach using a different example in notes so every displayed value can be guarded.")
    if state.mode in PROBLEM_MODES and state.verified is None:
        return ("BLOCKED: commit your own solution with commit_solution before showing the student anything "
                "about this problem.")

    if name == "hint":
        last = -1 if state.hint_rung is None else state.hint_rung
        if args["rung"] > last + 1:
            return (f"BLOCKED: hints climb one rung at a time; the last hint was H{last} (none yet if -1), so "
                    f"this one may be at most H{last + 1}. Give a less revealing hint.")
        if state.verified is False and args["rung"] > 1:
            return ("BLOCKED: this is an unverified problem, so hints stop at rung 1. Ask a question instead, or "
                    "tell the student what you cannot check.")
        if state.role == "guide" and state.stuck_hints >= MAX_STUCK_HINTS:
            return ("BLOCKED: two hints have not moved the student, so a third will not either. Stop the hint "
                    "ladder: explain the idea behind this step directly with say (the idea, never the result), or "
                    "offer a detour with offer_detour if the idea is new to them.")

    if name == "mark" and state.verified is False and args["status"] in ("ok", "error", "carried"):
        return ("BLOCKED: this is an unverified problem, so you may not mark work right or wrong. Use 'unsure', "
                "or ask the student to explain the line.")

    if name == "conclude" and args["outcome"] in ("solved", "solved_with_hints"):
        if state.verified is False:
            return ("BLOCKED: this is an unverified problem, so you cannot call it solved: that would be a verdict "
                    "you cannot check. Ask the student how they could check it, or close it as 'moved_on'.")
        if not _student_wrote_answer(state, pack):
            return ("BLOCKED: the student has not written the final answer yet, so the problem is not solved. "
                    "Keep guiding; close it only once their own words reach the answer.")

    if name == "mark":
        count = len(state.view.get("lines", []))
        if not 0 <= args["line"] < count:
            return (f"BLOCKED: there is no line {args['line'] + 1} in the student's working: its lines are numbered "
                    f"1 to {count}.")

    if name == "mark" and args["status"] == "error" and state.verified:
        blocked = _confirm_error(args, state, pack)
        if blocked:
            return blocked

    if state.solution is not None:
        try:
            leaked = leaks(visible_text(name, args), state, pack)
        except Exception:  # fail safe: a message the guard cannot check is never shown
            return "BLOCKED: this message could not be checked for leaks. Rephrase it more simply."
        if leaked:
            return (f"BLOCKED: this reveals the answer or a corrected step ({', '.join(leaked[:3])}). The student "
                    "must be able to do that reasoning themselves. Rewrite it without the result.")
    return None


def leaks(text: str, state: SessionState, pack: SubjectPack) -> list[str]:
    """What `text` gives away of the private answer. A value the student already wrote in their own working
    is no secret, so Gecko can quote their line back ("you have 2(3) + y = 7") without that counting."""
    solution = Solution(**cast(dict, state.solution))  # both callers check state.solution is not None first
    leaked = pack.reveals(text, solution, state.protected, state.view.get("problem", ""))
    if not leaked:
        return []
    theirs = [t for line in state.view.get("lines", []) for t in _safe_reveals(pack, line, solution, state)]
    return [t for t in leaked if not any(_same_token(t, s) for s in theirs)]


def _safe_reveals(pack: SubjectPack, line: str, solution: Solution, state: SessionState) -> list[str]:
    try:
        return pack.reveals(line, solution, [], state.view.get("problem", ""))
    except Exception:
        return []


def _same_token(a: str, b: str) -> bool:
    try:
        return abs(float(a) - float(b)) <= 1e-9 * max(1.0, abs(float(b)))
    except ValueError:
        return a.replace(" ", "") == b.replace(" ", "")


def _confirm_error(args: dict, state: SessionState, pack: SubjectPack) -> str | None:
    """Marking correct work wrong is the worst mistake (SPEC §6), so an error mark needs the checker."""
    lines = state.view.get("lines", [])
    if not args.get("correction"):
        return ("BLOCKED: an error mark needs 'correction', the correct form of the line, so the checker can "
                "confirm the line is wrong. Add it, or mark the line 'unsure'.")
    try:
        verdict = pack.judge_error(lines[args["line"]], args["correction"], Solution(**cast(dict, state.solution)))  # None: caught below
    except Exception:
        verdict = None
    if verdict is not None and verdict.status == VERIFIED:
        return None
    why = verdict.why if verdict is not None else "the checker failed"
    return (f"BLOCKED: the checker does not confirm line {args['line'] + 1} is wrong ({why}). Never mark correct "
            "work wrong: mark it 'ok' if it holds, or 'unsure' and ask the student to explain it. If it really "
            "is wrong, write 'correction' as maths the checker can read.")


def _student_wrote_answer(state: SessionState, pack: SubjectPack) -> bool:
    """The leak detector, pointed at the student: their own lines reveal the answer once they reach it."""
    return reaches_answer(working(state), state, pack)


def working(state: SessionState) -> str:
    """Everything the student has written for this problem, one line each."""
    return "\n".join(state.view.get("lines", []))


def reaches_answer(text: str, state: SessionState, pack: SubjectPack) -> bool:
    """Does this student text contain the WHOLE committed final answer? With several values (x = 3, y = 1),
    every one must be there: one of them is not the answer."""
    if state.solution is None:
        return False
    solution = Solution(**state.solution)
    try:
        found = pack.reveals(text, solution, [], state.view.get("problem", ""))
    except Exception:
        return False
    values = protected_answer(solution, []).values
    if not values:
        return bool(found)
    return all(any(_same_token(t, str(v)) for t in found) for v in values)
