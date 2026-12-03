"""The guard: every student-facing tool call passes here before it is shown (SPEC §5, ADR 0002).

    review(name, args, state, pack) -> None (ok) | str (block reason, returned to the model)

Pure: no I/O, no model calls. The rules SPEC §5 says belong in code live here.
"""
from __future__ import annotations

from gecko.core.session import SessionState
from gecko.packs.base import Solution, SubjectPack

PROBLEM_MODES = {"guide", "check", "conversation"}


def visible_text(name: str, args: dict) -> str:
    parts = [args.get("text", ""), args.get("prompt", ""), *args.get("choices", [])]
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
