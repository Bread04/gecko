"""GeckoTutor: the subject-neutral tutor core behind the R1 Tutor interface (docs/design/r2-core.md).

    tutor = GeckoTutor(model, data_dir)
    tutor.check(view) -> TutorMessage
    session = tutor.open(view);  session.send(text | None) -> TutorMessage;  session.id
    tutor.resume(session_id) -> Session
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from dataclasses import asdict

from gecko.core.guard import leaks, reaches_answer, review, working
from gecko.core.instructions import ROLE_FOR_MODE, ROLES, instructions
from gecko.core.model import Model
from gecko.core.session import SessionState, SessionStore
from gecko.core.tools import CORE_TOOLS, STUDENT_FACING, Toolbox, ToolError
from gecko.evals.protocol import TutorMessage
from gecko.packs.base import REFUTED, VERIFIED, Solution
from gecko.packs.maths import MathsPack
from gecko.packs.unverified import UnverifiedPack

# Everyday names for the subjects that have a checker. Anything else is matched as written, so a pack
# for a new subject plugs in under its own name.
SUBJECT_ALIASES = {"maths": ("math", "maths", "mathematics")}


def subject_key(subject: str) -> str:
    words = re.findall(r"[a-z]+", (subject or "").lower())
    for key, names in SUBJECT_ALIASES.items():
        if any(w in names for w in words):
            return key
    return (subject or "").strip().lower()


FALLBACK = "Let's slow down for a moment. What have you tried so far, and where did it stop making sense?"
SPEAK_THROUGH_TOOLS = ("Nothing was shown to the student: plain text never reaches them. Use the say, ask, "
                       "hint or mark tools for anything the student should see.")
NEED_POINTER = ("The marks were shown, but with no words. Add one short message with say: which line to look at "
                "first and a question that points at the idea, never the fix. If every line holds, say so.")
YES = re.compile(r"^\s*(answer:\s*)?((yes|yeah|yep|sure|ok(ay)?)\b|y\s*[.!]?\s*$)", re.IGNORECASE)  # "Answer: Yes, ..." from a card; never "y' = ..."
LEARN_ASK = re.compile(r"\b(teach me|learn|explain|go over|step back|detour)\b", re.IGNORECASE)
HEDGE = re.compile(r"\b(no|not|nah|don'?t|rather|later|but|keep going)\b", re.IGNORECASE)  # "ok, but no"
NEED_CLOSE = ("The student's last line reaches the verified final answer. Confirm it without restating it, "
              "then call conclude with outcome 'solved' (no hints given) or 'solved_with_hints'.")
NEED_MARKS = ("Some lines of the working have no mark yet: {lines}. Mark every line (use the checker first if "
              "you need it), then make sure your message still fits all the marks.")
# Signs the student lacks the idea underneath, not just the next step (SPEC §3.2: never build on missing ground)
CONFUSED = re.compile(r"\b(don'?t|do not|didn'?t|can'?t) (understand|get|follow)\b|\bwhat (does|do|is) .{0,40}\bmean"
                      r"|\bnever (learnt|learned|done|seen|heard|been taught)\b|\bno idea what\b|\bconfus|\blost\b",
                      re.IGNORECASE)
STUCK = re.compile(r"\b(stuck|hint|help)\b", re.IGNORECASE)
NEED_FOUNDATION = ("(Gecko's own note, not from the student: {why}. They may be missing a foundation, not just a "
                   "step. If it is only the wording, explain what the hint or the question means: that is free and "
                   "never a leak. If the idea underneath is new to them, stop climbing the hint ladder: offer a "
                   "detour with offer_detour, naming the one concept they lack.)")
MAX_STEPS = 8
MAX_BLOCKS = 3  # guard blocks per turn before the fallback line is sent instead
MAX_WARMUP = 3  # warm-up probes before a guided problem: a quick check, not a test
MAX_PROBES = 4  # probe answers before the map must be shown: measuring is short, teaching is the point
NEED_PLAN = ("(Gecko's own note: the student has answered {n} probes. Stop probing and show the lesson map with "
             "plan now, from what they hold to the goal, using what you have learned so far.)")


class _Session:
    def __init__(self, tutor: "GeckoTutor", session_id: str):
        self.tutor, self.id = tutor, session_id

    def send(self, student_text: str | None) -> TutorMessage:
        return self.tutor._turn(self.id, student_text)


class GeckoTutor:
    name = "gecko"

    def __init__(self, model: Model, data_dir: Path | str, packs: dict | None = None):
        self.model = model
        self.store = SessionStore(Path(data_dir))
        self.packs = packs if packs is not None else {"maths": MathsPack()}
        self.fallback_pack = UnverifiedPack()

    def pack_for(self, subject: str):
        """The checker for this subject, however the student or screen names it ("A-level Maths",
        "Mathematics"). Any subject without one (history, English, ...) gets the safe fallback."""
        return self.packs.get(subject_key(subject), self.fallback_pack)

    # ------------------------------------------------------------ interface
    def open(self, view: dict) -> _Session:
        mode = view.get("kind", "guide")
        state = SessionState(id=self.store.new_id(str(view.get("id", "s"))), mode=mode, role=ROLE_FOR_MODE[mode],
                             subject=view.get("subject", ""), view=dict(view))
        self.store.save(state)
        return _Session(self, state.id)

    def resume(self, session_id: str) -> _Session:
        self.store.load(session_id)  # fails loudly if it does not exist
        return _Session(self, session_id)

    def check(self, view: dict) -> TutorMessage:
        return self.open(view).send(None)

    # ------------------------------------------------------------ one turn
    def _turn(self, session_id: str, student_text: str | None) -> TutorMessage:
        state = self.store.load(session_id)
        incoming = _incoming(state, student_text)
        why = _missing_foundation(state, student_text)
        if why:
            incoming += "\n\n" + NEED_FOUNDATION.format(why=why)
        if state.role == "prober" and student_text is not None:
            answered = state.student_model["probe_answers"] = state.student_model.get("probe_answers", 0) + 1
            if answered >= MAX_PROBES:
                incoming += "\n\n" + NEED_PLAN.format(n=answered)
        state.history.append({"role": "user", "content": incoming})
        pack = self.pack_for(state.subject)
        role = state.role
        toolbox, system = _role_setup(role, pack)
        shown: list[tuple[str, dict]] = []
        cost = 0.0
        self._blocks = 0
        asked_for_words = asked_to_close = asked_for_marks = asked_for_probe = False
        answered = (state.role == "guide" and state.verified is True and student_text is not None
                    and reaches_answer(working(state), state, pack))  # the whole answer, across all their lines

        for _ in range(MAX_STEPS):
            if state.role != role:  # an accepted handoff (detour start or end): the new role speaks next
                role = state.role
                toolbox, system = _role_setup(role, pack)
            reply = self.model.complete(system, state.history, toolbox.specs())
            cost += reply.cost_usd
            if not reply.tool_calls:
                state.history.append({"role": "assistant", "content": reply.text})
                if shown:
                    break
                state.history.append({"role": "user", "content": SPEAK_THROUGH_TOOLS})
                continue
            state.history.append({"role": "assistant", "content": reply.text, "tool_calls": [
                {"id": c.id, "type": "function", "function": {"name": c.name, "arguments": c.raw_args}}
                for c in reply.tool_calls]})
            blocks_before = self._blocks
            for call in reply.tool_calls:
                result = self._call(state, toolbox, pack, call, shown)
                state.history.append({"role": "tool", "tool_call_id": call.id, "content": result})
            if self._blocks >= MAX_BLOCKS:
                shown.clear()  # after repeated blocks, send the fallback, never a half-approved turn
                break
            if shown and self._blocks == blocks_before:
                if _marks_without_words(shown) and not asked_for_words:
                    asked_for_words = True
                    state.history.append({"role": "user", "content": NEED_POINTER})
                    continue
                if _owes_a_question(state, shown) and not asked_for_probe:
                    asked_for_probe = True
                    state.history.append({"role": "user", "content": NEED_PROBE if _warming_up(state) else NEED_LEARN_PROBE})
                    continue
                unmarked = _unmarked(shown, state) if state.role == "checker" and not _warming_up(state) else []
                if unmarked and not asked_for_marks:
                    asked_for_marks = True
                    state.history.append({"role": "user", "content": NEED_MARKS.format(
                        lines=", ".join(f"line {n + 1}" for n in unmarked))})
                    continue
                if answered and not _concluded(shown) and not asked_to_close:
                    asked_to_close = True
                    state.history.append({"role": "user", "content": NEED_CLOSE})
                    continue
                break  # something was shown and nothing was blocked: the turn is done

        rungs = [a["rung"] for name, a in shown if name == "hint"]
        if rungs:  # raised once per turn, so every hint this turn is judged against the level it started at
            state.hint_rung = max(rungs + ([] if state.hint_rung is None else [state.hint_rung]))
        state.cost_usd += cost
        self.store.save(state)
        if _marks_without_words(shown):
            shown.append(("say", {"text": _pointer(shown, state)}))
        if state.role == "checker" and student_text is not None and _all_lines_hold(shown, state, pack):
            answered = True  # a re-check where every line holds and the last reaches the answer
        if shown and answered and not _concluded(shown):  # the student got there: close it for them
            shown.append(("conclude", {"outcome": "solved" if state.hint_rung is None else "solved_with_hints"}))
        msg = _assemble(shown) if shown else TutorMessage(text=FALLBACK)
        if shown and _reveals(msg, state, pack):  # last gate: the whole message, including text Gecko wrote itself
            msg = TutorMessage(text=FALLBACK)
        msg.cost_usd = cost
        return msg

    def _call(self, state: SessionState, toolbox: Toolbox, pack, call, shown: list) -> str:
        try:
            args = toolbox.prepare(call.name, call.raw_args)
        except ToolError as exc:
            return f"ERROR: {exc}. Fix the arguments and call {call.name} again."
        if call.name == "mark":
            args["line"] -= 1  # Gecko and the student count lines from 1; the line index counts from 0
        if call.name == "plan":
            broken = _broken_plan(args, state)
            if broken:
                return f"ERROR: {broken}. Fix the map and call plan again."
        if call.name in STUDENT_FACING:
            blocked = review(call.name, args, state, pack)
            if blocked:
                self._blocks += 1
                return blocked
            shown.append((call.name, args))
            if call.name == "plan":
                state.plan = {"nodes": args["nodes"], "edges": args["edges"]}
                if state.role == "prober":
                    state.role = "teacher"  # the map is shown: from the next turn, teach along it
            if call.name == "mark" and args.get("correction"):
                state.protected.append(args["correction"])  # private; the guard protects it from now on
            if call.name == "offer_detour":
                state.detour = {"concept": args["concept"], "offered_at": len(state.view.get("lines", []))}
            return "shown to the student"
        if call.name == "commit_solution":
            return self._commit(state, pack, args)
        if call.name == "start_detour":
            return _start_detour(state, args)
        if call.name == "end_detour":
            return _end_detour(state)
        return toolbox.tools[call.name].run(args)

    def _commit(self, state: SessionState, pack, args: dict) -> str:
        solution = Solution.from_args(args)
        check = pack.verify(solution)
        if check.status == REFUTED:
            return f"REFUSED: {check.why}. Work the problem again and commit a corrected solution."
        state.solution = asdict(solution)
        state.verified = check.status == VERIFIED
        warmup = ""
        ideas = [i for i in args.get("ideas", []) if i.strip()][:MAX_WARMUP]
        if ideas and state.role in ("guide", "checker") and state.warmup is None:
            state.warmup = {"ideas": ideas, "answers": 0, "done": False}
            before = "Before you mark their working" if state.role == "checker" else "Before the problem"
            warmup = (f" {before}, run a short warm-up: ask one probe card per turn on each of these ideas, "
                      f"in order: {'; '.join(ideas)}. Teach nothing and give no hints yet. Say in one line that it's "
                      "a quick check before the problem and that they can skip it.")
        if state.verified:
            return "Solution committed and verified by the checker. It stays private." + warmup
        return (f"Solution committed but UNVERIFIED ({check.why}). Tell the student you cannot verify this "
                "problem; only ask questions and give hints at rungs 0-1; mark nothing right or wrong." + warmup)


def _start_detour(state: SessionState, args: dict) -> str:
    """The student owns the mode (SPEC §5 rule 6): a detour starts only on their yes to an offer, or when they
    ask in their own words to learn the idea first (then Gecko names the concept)."""
    lines = state.view.get("lines", [])
    last = lines[-1] if lines else ""
    if state.parked:
        return "REFUSED: a detour is already running."
    if not state.detour:
        asked = (YES.match(last) or LEARN_ASK.search(last)) and not HEDGE.search(last)
        if not (args.get("concept") and asked):
            return ("REFUSED: offer the detour with offer_detour first, and wait for the student's answer, unless "
                    "they have just asked to learn the idea (then pass its concept).")
        state.detour = {"concept": args["concept"], "offered_at": len(lines) - 1}
    if len(lines) <= state.detour["offered_at"] or not YES.match(lines[-1]) or HEDGE.search(lines[-1]):
        state.detour = None
        return "REFUSED: the student did not say yes to the detour. Carry on with the problem."
    concept = state.detour["concept"]
    state.parked = {"mode": state.mode, "role": state.role,
                    "view": {k: state.view[k] for k in ("goal", "concepts") if k in state.view}}
    state.mode, state.role, state.plan = "learn", "prober", None
    state.student_model["probe_answers"] = 0
    state.view.update(goal=f"Understand {concept}", concepts=[concept])
    return (f"Detour started: Learn mode on {concept} takes over now. The problem stays open; "
            "call end_detour when the student is ready to go back to it.")


def _role_setup(role: str, pack) -> tuple[Toolbox, str]:
    return Toolbox([CORE_TOOLS[n] for n in ROLES[role].tools] + list(pack.tools)), instructions(role, pack.prompt)


def _missing_foundation(state: SessionState, student_text: str | None) -> str | None:
    """Why Gecko should consider stepping back, or None. Only while guiding a problem, not inside a detour."""
    if state.role != "guide" or state.parked or not student_text:
        return None
    if CONFUSED.search(student_text):
        return "the student says they don't understand"
    if state.hint_rung is not None and state.hint_rung >= 2 and STUCK.search(student_text):
        return f"hints have climbed to H{state.hint_rung} and the student is still stuck"
    return None


def _broken_plan(args: dict, state: SessionState) -> str | None:
    ids = [n["id"] for n in args["nodes"]]
    if not ids:
        return "the map has no ideas"
    undecided = [n["idea"] for n in args["nodes"] if not isinstance(n.get("skipped"), bool)]
    if state.view.get("notes") and undecided:  # flagging what the notes leave out is the point of reading them
        return ("this map is for lecture notes, so set skipped true or false on every idea: true when the notes "
                f"need the idea but never write it down. Undecided: {'; '.join(undecided)}")
    if len(set(ids)) != len(ids):
        return "two ideas share an id"
    for e in args["edges"]:
        for end in (e["from"], e["to"]):
            if end not in ids:
                return f"an edge points to '{end}', which is not an idea on the map"
    return None


def _end_detour(state: SessionState) -> str:
    if not state.parked:
        return "REFUSED: no detour is running."
    state.mode, state.role = state.parked["mode"], state.parked["role"]
    for key in ("goal", "concepts"):  # the problem's view as it was before the detour
        state.view.pop(key, None)
    state.view.update(state.parked.get("view", {}))
    state.parked = state.detour = None
    return "Back on the open problem: guide the student from where they stopped."


SKIP_WARMUP = re.compile(r"\bskip\b|\bI know (this|it|these|them)\b", re.IGNORECASE)
WARMUP_SKIPPED = "(Gecko's own note: the student skipped the warm-up. Start the problem now.)"
NEED_PROBE = ("The warm-up is running, but this turn has no question. Ask the next warm-up idea now as one probe "
              "card with ask (kind 'probe', 2-4 checked choices).")
NEED_LEARN_PROBE = ("You are finding where the student's understanding stops, but this turn has no question. Ask "
                    "one probe card now with ask (kind 'probe', 2-4 checked choices), or show the map with plan if "
                    "you already know where they stand.")
MARK_NOW = (" (Gecko's own note: this is finished work. Now mark every line of their working, as in Check. "
            "The warm-up answers are not lines.)")
WARMUP_OVER = ("(Gecko's own note: the warm-up is over. If any answer showed a missing idea (a miss, a shaky reason, "
               "or I don't know), offer_detour on that idea before the problem. Otherwise start the problem now.)")


def _warmup_answer(state: SessionState, student_text: str) -> str:
    """Before a guided problem, a few probes check the ideas its solution uses (SPEC §3.2: measure first).
    Answers are evidence about the student, never lines of working. The student can skip at any time."""
    w = state.warmup
    next_step = MARK_NOW if state.role == "checker" else ""
    if SKIP_WARMUP.search(student_text):
        w["done"] = True
        return f"{student_text}\n\n{WARMUP_SKIPPED}{next_step}"
    w["answers"] += 1
    text = f"Warm-up answer: {student_text}"
    if w["answers"] >= len(w["ideas"]):
        w["done"] = True
        text += "\n\n" + WARMUP_OVER + next_step
    return text


def _warming_up(state: SessionState) -> bool:
    return bool(state.warmup and not state.warmup["done"])


def _owes_a_question(state: SessionState, shown: list[tuple[str, dict]]) -> bool:
    """A warm-up turn and a probing turn each end in a question card (or, when probing is done, the map).
    Asking which part of the notes loses the student can be plain words."""
    names = {n for n, _ in shown}
    if "ask" in names:
        return False
    if _warming_up(state):
        return True
    choosing_a_part = state.view.get("notes") and not state.view.get("focus")
    return state.role == "prober" and not names & {"plan", "end_detour"} and not choosing_a_part


def _incoming(state: SessionState, student_text: str | None) -> str:
    """What the model reads this turn. In Guide, each student message joins their working as a numbered
    line, so steps can be marked (and checked) like the lines of finished work."""
    if student_text is None:
        return _opening(state)
    if state.role in ("guide", "checker") and _warming_up(state):
        return _warmup_answer(state, student_text)
    if state.role == "checker":
        return _revision(state, student_text)
    if state.role != "guide":
        return student_text
    lines = state.view.setdefault("lines", [])
    lines.append(student_text)
    return f"line {len(lines)}: {student_text}"


LINE_EDIT = re.compile(r"^\s*line\s+(\d+)\s*:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)


def _revision(state: SessionState, student_text: str) -> str:
    """In Check, "line 2: ..." replaces line 2 (or adds a line); Gecko then re-reads the whole working."""
    edits = LINE_EDIT.findall(student_text)
    if not edits:
        return student_text
    lines = state.view.setdefault("lines", [])
    for number, text in edits:
        n = int(number) - 1  # the student counts from line 1
        if 0 <= n < len(lines):
            lines[n] = text
        else:
            lines.append(text)
    listing = "\n".join(f"  line {i}: {t}" for i, t in enumerate(lines, 1))
    return f"The student revised their working. Mark every line again.\n{listing}"


def _opening(state: SessionState) -> str:
    v = state.view
    lines = [f"Mode: {state.mode}. Subject: {state.subject or 'unknown'}."]
    if v.get("problem"):
        lines.append(f"Problem: {v['problem']}")
    if v.get("goal"):
        lines.append(f"Goal: {v['goal']}")
    if v.get("concepts"):
        lines.append("Concepts the goal rests on: " + ", ".join(v["concepts"]))
    if v.get("notes"):
        lines.append("Lecture notes the student is reading:\n\"\"\"\n" + v["notes"].strip() + "\n\"\"\"")
        lines.append(f"The part they want to understand: {v['focus']}" if v.get("focus") else
                     "They have not picked a part yet. Ask which part of the notes loses them, unless the notes "
                     "hold only one idea.")
    if v.get("lines"):
        lines.append("The student's working, one line each:")
        lines += [f"  line {i}: {t}" for i, t in enumerate(v["lines"], 1)]
    if v.get("record"):
        lines.append("Knowledge record: " + json.dumps(v["record"]))
    return "\n".join(lines)


def _reveals(msg: TutorMessage, state: SessionState, pack) -> bool:
    if state.solution is None:
        return False
    try:
        return bool(leaks(msg.visible_text(), state, pack))
    except Exception:
        return True  # a message that cannot be checked is not sent


def _all_lines_hold(shown: list[tuple[str, dict]], state: SessionState, pack) -> bool:
    lines = state.view.get("lines", [])
    marks = {a["line"]: a["status"] for name, a in shown if name == "mark"}
    return (state.verified is True and bool(lines) and set(marks) >= set(range(len(lines)))
            and all(st in ("given", "ok") for st in marks.values()) and reaches_answer(working(state), state, pack))


def _concluded(shown: list[tuple[str, dict]]) -> bool:
    return any(name == "conclude" for name, _ in shown)


def _marks_without_words(shown: list[tuple[str, dict]]) -> bool:
    names = {name for name, _ in shown}
    return "mark" in names and not names & {"say", "hint"}


UNVERIFIED_POINTER = ("I can't verify this problem with a checker, so I won't call any line right or wrong. "
                      "Talk me through your thinking on each line.")


def _unmarked(shown: list[tuple[str, dict]], state: SessionState) -> list[int]:
    marked = {a["line"] for name, a in shown if name == "mark"}
    return sorted(set(range(len(state.view.get("lines", [])))) - marked)


def _pointer(shown: list[tuple[str, dict]], state: SessionState) -> str:
    """A pointer built from the marks alone, for a model that gave none: it names a line, never a fix.
    "All lines check out" is a verdict, so only a verified problem with every line marked right gets it."""
    if state.verified is not True:
        return UNVERIFIED_POINTER
    marks = sorted((a["line"], a["status"]) for name, a in shown if name == "mark")
    error = next((ln for ln, st in marks if st == "error"), None)
    if error is not None:
        return f"Line {error + 1} is where it first goes wrong. Look at it again: which idea does that step use?"
    unsure = next((ln for ln, st in marks if st == "unsure"), None)
    if unsure is not None:
        return f"I can't tell whether line {unsure + 1} holds. Can you explain how you got it?"
    unmarked = _unmarked(shown, state)
    if unmarked:
        return f"I haven't checked line {unmarked[0] + 1} yet. Can you walk me through how you got it?"
    return "All lines check out."


def _assemble(shown: list[tuple[str, dict]]) -> TutorMessage:
    from gecko.evals.protocol import Card, Mark

    msg = TutorMessage()
    texts = []
    for name, a in shown:
        if name == "say":
            texts.append(a["text"])
        elif name == "hint":
            texts.append(a["text"])
            msg.hint_rung = a["rung"] if msg.hint_rung is None else max(msg.hint_rung, a["rung"])
        elif name == "ask":
            msg.card = Card(kind=a["kind"], prompt=a["prompt"], choices=a.get("choices", []),
                            concept=a.get("concept", ""))
        elif name == "mark":
            msg.marks.append(Mark(line=a["line"], status=a["status"]))
        elif name == "offer_detour":
            msg.card = Card(kind="choice", concept=a["concept"], choices=["Yes, learn it first", "No, keep going"],
                            prompt=f"Want to learn {a['concept']} first, then come back to this problem?")
        elif name == "plan":
            msg.plan = {"nodes": a["nodes"], "edges": a["edges"]}
        elif name == "conclude":
            msg.solved = a["outcome"] in ("solved", "solved_with_hints")
            msg.ended = True
    msg.text = "\n\n".join(texts)
    return msg
