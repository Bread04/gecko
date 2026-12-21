"""Graded question cards (SPEC §8.1, R3a): code, not the model, decides whether an answer was right.

A choice card (probe, predict, check) holds its right choice privately in `answer`; a free-answer card
(recall, explain) holds a private `model_answer` that the model judges against. Nothing private is ever
shown: the student sees the prompt and the choices, and the app shuffles the choices.

    bad_card(args, pack)            -> str | None   why the card cannot be shown
    pending(args, role)             -> dict         the private record kept until the student answers
    grade(card, student_text)       -> dict         one piece of evidence, marked by code
    note(evidence)                  -> str          what the model reads about the answer
"""
from __future__ import annotations

import re

CHOICE_KINDS = {"probe", "predict", "check"}  # graded by code against `answer`
FREE_KINDS = {"recall", "explain"}  # judged by the model against `model_answer`, recorded by code
CHECK_KINDS = {"check"} | FREE_KINDS  # a card that ends a reasoning step
MISCONCEPTION_CONFIDENCE = 70  # a wrong answer held at least this surely is a misconception, not a slip

DONT_KNOW = re.compile(r"^\s*(answer:\s*)?i\s+don'?t\s+know\b", re.IGNORECASE)
ANSWER = re.compile(r"^\s*answer:\s*(?P<pick>.*?)\s*(?:\(confidence\s+(?P<conf>\d{1,3})\s*%\))?\s*"
                    r"(?:my thinking:\s*(?P<thinking>.*))?\s*$", re.IGNORECASE | re.DOTALL)
THINKING = re.compile(r"my thinking:\s*(?P<thinking>.*)$", re.IGNORECASE | re.DOTALL)
# Thinking that says the pick was not reasoned: a right choice found this way shows nothing (loophole 1)
GUESSED = re.compile(r"\bguess|\brandom|\bno (idea|clue)\b|\bidk\b|\b(don'?t|do not|didn'?t) (really )?"
                     r"(understand|get|know)\b|\bconfus|\bno sense\b", re.IGNORECASE)
CONFIDENCE = re.compile(r"\(confidence\s+(\d{1,3})\s*%\)", re.IGNORECASE)


def norm(text: str) -> str:
    """Two choices are the same choice if they differ only in spacing, case or maths markers."""
    return re.sub(r"[\s$`*]+", "", (text or "")).lower()


def bad_card(args: dict, pack) -> str | None:
    kind = args["kind"]
    choices = args.get("choices") or []
    if kind in FREE_KINDS:
        if choices:
            return f"a {kind} card is answered in the student's own words, so it has no choices"
        if not (args.get("model_answer") or "").strip():
            return f"a {kind} card needs 'model_answer', the answer you will judge theirs against (kept private)"
        return None
    if kind not in CHOICE_KINDS:
        return None  # a plain choice card (yes / no) is not graded
    if not 2 <= len(choices) <= 4:
        return f"a {kind} card needs 2 to 4 choices"
    keys = [norm(c) for c in choices]
    if len(set(keys)) != len(keys) or not all(keys):
        return "two choices are the same (or one is empty): every choice must be a different answer"
    answer = args.get("answer")
    if args.get("reasoning_required"):
        if not str(args.get("model_answer") or "").strip():
            return "a reasoning check needs private model_answer criteria for the explanation"
        if args.get("target") not in ("reason", "result", "step", "interpretation"):
            return "name the one target: reason, result, step or interpretation"
        if args["target"] == "reason" and not re.search(r"\b(?:why|reason|explain|justif\w*)\b", args.get("prompt", ""), re.I):
            return "a reason question must explicitly ask for the reason, not merely which statement is true"
    if not answer:
        return ("a graded card needs 'answer': the text of the one right choice, copied from 'choices'. It stays "
                "private and code marks the student's answer against it")
    right = [c for c in choices if norm(c) == norm(answer)]
    if len(right) != 1:
        return "'answer' must be exactly one of the choices, copied word for word"
    if len(norm(answer)) >= 3 and norm(answer) in norm(args.get("prompt", "")):
        return "the question gives the right choice away: it is written in the prompt"
    shape = _bad_shape(args.get("prompt", ""), choices)
    if shape:
        return shape
    verify = (args.get("verify") or "").strip()
    check = getattr(pack, "check_card", None)
    maths = getattr(pack, "reads_as_maths", lambda _: False)(right[0])
    if maths and not verify:  # a wrong private answer would mark a wrong pick right (live run, 2026-12-06)
        return ("the right choice is maths, so add 'verify': a SymPy expression that computes it, e.g. "
                "'2*x + 1' or 'diff(sin(3*x), x)'. The checker confirms the answer key before the student sees it")
    if verify and check:
        verdict = check(right[0], [c for c in choices if c is not right[0]], verify)
        if verdict.status == "refuted":
            return f"the checker does not confirm this card ({verdict.why})"
        if maths and verdict.status != "verified":
            return (f"the checker could not confirm this card ({verdict.why}). Write 'verify' in SymPy, equal "
                    "to the right choice")
    return None


def pack_verified(args: dict, pack) -> bool:
    """The subject checker confirmed this card's right choice (so a second opinion adds nothing)."""
    verify, check = (args.get("verify") or "").strip(), getattr(pack, "check_card", None)
    choices = args.get("choices") or []
    right = next((c for c in choices if norm(c) == norm(args.get("answer", ""))), None)
    if not (verify and check and right):
        return False
    try:
        return check(right, [c for c in choices if c is not right], verify).status == "verified"
    except Exception:
        return False


MATHS = re.compile(r"\$+([^$]+)\$+")
COMMAND = re.compile(r"\\[A-Za-z]+")
NAME = re.compile(r"(?<![A-Za-z])[A-Z](?![A-Za-z(])")  # a lone capital that is not a function like P(...)


SUPERSCRIPT = re.compile(r"\^\{[^}]*\}|\^.")  # A^T, A^{-1}: an exponent is not a new name
UNNAMED = {"I"}  # the identity matrix needs no introduction


def _letters(text: str) -> set:
    return set(NAME.findall(COMMAND.sub(" ", SUPERSCRIPT.sub(" ", text or "")))) - UNNAMED


def _sides(choice: str) -> tuple[str, str] | None:
    """The left and right side of the last equation in a choice's maths, normalised, or None."""
    spans = MATHS.findall(choice)
    if not spans or "=" not in spans[-1]:
        return None
    left, _, right = spans[-1].partition("=")
    return norm(left), norm(right)


def _bad_shape(prompt: str, choices: list[str]) -> str | None:
    """Choices a student could judge without the idea: other letters than the question, an odd-one-out left
    side, or a right side that repeats its own left side (live card, app-85d58b31)."""
    named = _letters(prompt)
    foreign = sorted(set().union(*(_letters(" ".join(MATHS.findall(c))) for c in choices)) - named)
    if named and foreign:
        return (f"the choices use {', '.join(foreign)}, which the question never names. Write them in the "
                f"question's notation ({', '.join(sorted(named))}), so the student applies the idea to this case")
    sides = [s for s in (_sides(c) for c in choices) if s]
    if len(sides) >= 3 and len(sides) == len(choices):
        lefts = [left for left, _ in sides]
        odd = [left for left in set(lefts) if lefts.count(left) == 1]
        if len(set(lefts)) == 2 and odd:
            return ("one choice has a different left side from the others, so it can be ruled out by its shape "
                    "alone. Give every choice the same left side")
    for left, right in sides:
        if len(left) >= 3 and left in right:
            return ("a choice uses its own left side on its right side, so it is circular and can be ruled out "
                    "without the idea. Make each wrong choice a real mistake")
    return None


def _runs(text: str, n: int = 5) -> set:
    words = re.findall(r"[a-z]+", (text or "").lower())
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def echoes(args: dict, taught: str) -> bool:
    """The right choice repeats a phrase of the teaching that no wrong choice repeats: it can be found by
    matching words, without the idea."""
    if args.get("kind") not in CHECK_KINDS or not args.get("choices") or not taught:
        return False
    said, right = _runs(taught), norm(args.get("answer", ""))
    hit = lambda c: bool(_runs(c) & said)
    return (any(hit(c) for c in args["choices"] if norm(c) == right)
            and not any(hit(c) for c in args["choices"] if norm(c) != right))


def repeats(args: dict, evidence: list) -> bool:
    """A check card with the same choices as a card already answered on its idea tests memory, not the step."""
    if args.get("kind") not in CHECK_KINDS or not args.get("choices"):
        return False
    mine = {norm(c) for c in args["choices"]}
    return any(e.get("node") == args.get("node") and {norm(c) for c in e.get("choices") or []} == mine
               for e in evidence)


def pending(args: dict, role: str) -> dict:
    """What Gecko keeps about a card until the student answers it. Never shown."""
    return {"kind": args["kind"], "prompt": args.get("prompt", ""), "choices": list(args.get("choices") or []),
            "answer": args.get("answer", ""), "model_answer": args.get("model_answer", ""),
            "concept": args.get("concept", ""), "node": args.get("node", ""),
            "transfer": bool(args.get("transfer")), "role": role,
            "checked": args.get("checked", ""),
            **({"reasoning_required": True, "target": args.get("target", "")} if args.get("reasoning_required") else {}),
            **({"refined": True} if args.get("refined") else {})}


def grade(card: dict, student_text: str) -> dict:
    """One piece of evidence. Wrong answers, "I don't know" and skipped cards are all kept."""
    text = student_text or ""
    ev = {k: card[k] for k in ("kind", "prompt", "choices", "concept", "node", "transfer", "role")}
    ev["checked"] = card.get("checked", "")  # the card checker's verdict on this card, kept for audits
    ev.update(answer=card["answer"], picked=None, correct=None, confidence=None, thinking="",
              dont_know=False, skipped=False, misconception=False, guessed=False)
    if card.get("reasoning_required"):
        ev.update(reasoning_required=True, reasoning_correct=None, model_answer=card.get("model_answer", ""),
                  target=card.get("target", ""))
    if card.get("refined"):
        ev["refined"] = True
    thinking = THINKING.search(text)
    ev["thinking"] = thinking.group("thinking").strip() if thinking else ""
    conf = CONFIDENCE.search(text)
    ev["confidence"] = int(conf.group(1)) if conf else None  # missing is missing, never 0%
    if DONT_KNOW.match(text):
        ev.update(dont_know=True, correct=False if card["kind"] in CHOICE_KINDS or card["role"] == "prober"
                  else None, confidence=None)
        return ev
    if card["kind"] in FREE_KINDS:
        ev["picked"] = (ev["thinking"] or text).strip()
        if card["role"] == "prober":
            ev["guessed"] = bool(GUESSED.search(ev["picked"]))
            if DONT_KNOW.match(ev["picked"]):
                ev.update(dont_know=True, correct=False, guessed=False)
        return ev  # the model judges it with `grade`; correct stays None until then
    m = ANSWER.match(text)
    pick = (m.group("pick") if m else text).strip()
    match = next((c for c in card["choices"] if norm(c) == norm(pick)), None)
    if match is None:
        ev["skipped"] = True  # they wrote something else: a question, or their own words
        return ev
    ev["picked"] = match
    ev["correct"] = norm(match) == norm(card["answer"])
    ev["guessed"] = ev["correct"] and bool(GUESSED.search(ev["thinking"]))
    ev["misconception"] = (not ev["correct"] and ev["confidence"] is not None
                           and ev["confidence"] >= MISCONCEPTION_CONFIDENCE)
    return ev


def note(ev: dict) -> str:
    """What the model reads about the answer: code's mark, so it never has to guess."""
    if ev.get("reasoning_required") and ev["correct"] is True and not ev.get("guessed"):
        if not ev["thinking"].strip():
            return ("(Gecko's own note: the choice is correct but no reason was given. Ask an explain card "
                    "on the same idea and transfer level; the idea is not yet demonstrated.)")
        return ("(Gecko's own note: the choice is correct. Judge the written reasoning against the private "
                "model_answer and call grade with correct true or false and a specific note before replying. "
                "A correct pick with contradictory or merely repeated wording does not demonstrate the idea.)")
    if ev["kind"] in FREE_KINDS and not ev["dont_know"]:
        return ("(Gecko's own note: they answered your " + ev["kind"] + " card in their own words. Judge it "
                "against your model answer, then call grade with correct true or false before anything else.)")
    if ev["dont_know"]:
        return f"(Gecko's own note, marked by code: \"I don't know\" on the {ev['kind']} card. Count it as missed.)"
    if ev["skipped"]:
        return (f"(Gecko's own note: they did not pick a choice on the {ev['kind']} card. Count it as not "
                "answered: reply to what they wrote, then ask again if you still need to know.)")
    if ev["guessed"]:
        return (f"(Gecko's own note, marked by code: the right choice on the {ev['kind']} card, but their thinking "
                f"says they guessed: \"{ev['thinking']}\". Count the idea as not shown, the same as a miss.)")
    mark = "✓ right" if ev["correct"] else f"✗ wrong (the right choice was \"{ev['answer']}\")"
    conf = f", confidence {ev['confidence']}%" if ev["confidence"] is not None else ", no confidence given"
    extra = " A sure wrong answer: treat it as a misconception and name it." if ev["misconception"] else ""
    return f"(Gecko's own note, marked by code: {mark} on the {ev['kind']} card{conf}.{extra})"
