"""Agree a session outcome before diagnosing understanding of uploaded notes."""
from __future__ import annotations

import re


def vague(text: str) -> bool:
    """Reject obvious acknowledgements/broad requests; semantic judgement stays with the clarifier."""
    text = re.sub(r"[^\w\s]", "", text.casefold()).strip()
    text = re.sub(r"^(?:i (?:want|need|would like) to|please|to)\s+", "", text)
    return bool(re.fullmatch(
        r"(?:ok|okay|yes|sure|anything|everything|all(?: of it)?|not sure|i dont know|"
        r"(?:learn|understand|study|revise|read)(?: (?:all|everything|it|this|that|these|the|my|of|notes|better|more))*|"
        r"(?:prepare|study|revise)(?: for)?(?: my| the)? (?:exam|exams|test|tests)|"
        r"(?:exam|revision|help|help me|help me choose))", text)) or not text


def agree(state, args: dict, shown: list) -> str:
    if state.role != "goal_setter" or state.learning_goal:
        return "REFUSED: a goal is already agreed for this session."
    if any(name == "ask" for name, _ in shown):
        return "REFUSED: wait for the student's goal choice before agreeing the outcome."
    quote = args["student_words"].strip()
    replies = state.student_model.get("goal_replies", [])
    sources = replies[-1:] if replies else [state.view.get("session_goal", "")]
    # Never turn a topic in the source notes, or an invented preference, into the student's goal.
    if not quote or not any(quote.casefold() in source.casefold() for source in sources if source):
        return "REFUSED: student_words must quote their requested outcome or latest goal reply, not the notes. Ask a goal choice."
    if vague(quote) or any(vague(source) for source in sources) or vague(args["outcome"]):
        return "REFUSED: that request is still broad. Ask which concrete outcome they want, with 2 to 4 choices."
    if not args["success_check"].strip():
        return "REFUSED: say what the student will do independently to check this outcome."
    state.learning_goal = {"outcome": args["outcome"].strip(), "success_check": args["success_check"].strip(),
                           "student_words": quote}
    state.view["goal"] = state.learning_goal["outcome"]
    state.role = "prober"
    return (f"Session goal agreed: {state.learning_goal['outcome']}\n"
            f"Success check: {state.learning_goal['success_check']}\n"
            "You are the Prober now. Diagnose only the ideas this outcome needs; do not treat the goal choice as knowledge evidence.")
