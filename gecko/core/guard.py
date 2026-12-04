"""The guard: every student-facing tool call passes here before it is shown (SPEC §5, ADR 0002).

    review(name, args, state, pack) -> None (ok) | str (block reason, returned to the model)

Pure: no I/O, no model calls. The rules SPEC §5 says belong in code live here.
"""
from __future__ import annotations

from gecko.core.session import SessionState
from gecko.packs.base import VERIFIED, Solution, SubjectPack

PROBLEM_MODES = {"guide", "check", "conversation"}


def visible_text(name: str, args: dict) -> str:
    parts = [args.get("text", ""), args.get("prompt", ""), args.get("concept", ""), *args.get("choices", [])]
    return "\n".join(p for p in parts if p)


def review(name: str, args: dict, state: SessionState, pack: SubjectPack) -> str | None:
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

    if name == "mark" and args["status"] == "error" and state.verified:
        blocked = _confirm_error(args, state, pack)
        if blocked:
            return blocked

    if state.solution is not None:
        try:
            leaked = pack.reveals(visible_text(name, args), Solution(**state.solution), state.protected,
                                  state.view.get("problem", ""))
        except Exception:  # fail safe: a message the guard cannot check is never shown
            return "BLOCKED: this message could not be checked for leaks. Rephrase it more simply."
        if leaked:
            return (f"BLOCKED: this reveals the answer or a corrected step ({', '.join(leaked[:3])}). The student "
                    "must be able to do that reasoning themselves. Rewrite it without the result.")
    return None


def _confirm_error(args: dict, state: SessionState, pack: SubjectPack) -> str | None:
    """Marking correct work wrong is the worst mistake (SPEC §6), so an error mark needs the checker."""
    lines = state.view.get("lines", [])
    if not args.get("correction"):
        return ("BLOCKED: an error mark needs 'correction', the correct form of the line, so the checker can "
                "confirm the line is wrong. Add it, or mark the line 'unsure'.")
    if not 0 <= args["line"] < len(lines):
        return f"BLOCKED: there is no line {args['line']} in the student's working."
    try:
        verdict = pack.judge_error(lines[args["line"]], args["correction"], Solution(**state.solution))
    except Exception:
        verdict = None
    if verdict is not None and verdict.status == VERIFIED:
        return None
    why = verdict.why if verdict is not None else "the checker failed"
    return (f"BLOCKED: the checker does not confirm line {args['line']} is wrong ({why}). Never mark correct "
            "work wrong: mark it 'ok' if it holds, or 'unsure' and ask the student to explain it. If it really "
            "is wrong, write 'correction' as maths the checker can read.")


def _student_wrote_answer(state: SessionState, pack: SubjectPack) -> bool:
    """The leak detector, pointed at the student: their own lines reveal the answer once they reach it."""
    return any(reaches_answer(line, state, pack) for line in state.view.get("lines", []))


def reaches_answer(text: str, state: SessionState, pack: SubjectPack) -> bool:
    """Does this student text contain the committed final answer?"""
    if state.solution is None:
        return False
    try:
        return bool(pack.reveals(text, Solution(**state.solution), [], state.view.get("problem", "")))
    except Exception:
        return False
