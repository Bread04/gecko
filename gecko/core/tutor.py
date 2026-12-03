"""GeckoTutor: the subject-neutral tutor core behind the R1 Tutor interface (docs/design/r2-core.md).

    tutor = GeckoTutor(model, data_dir)
    tutor.check(view) -> TutorMessage
    session = tutor.open(view);  session.send(text | None) -> TutorMessage;  session.id
    tutor.resume(session_id) -> Session
"""
from __future__ import annotations

import json
from pathlib import Path

from dataclasses import asdict

from gecko.core.guard import review
from gecko.core.instructions import ROLE_FOR_MODE, ROLES, instructions
from gecko.core.model import Model
from gecko.core.session import SessionState, SessionStore
from gecko.core.tools import CORE_TOOLS, STUDENT_FACING, Toolbox, ToolError
from gecko.evals.protocol import TutorMessage
from gecko.packs.base import REFUTED, VERIFIED, Solution
from gecko.packs.maths import MathsPack
from gecko.packs.unverified import UnverifiedPack

FALLBACK = "Let's slow down for a moment. What have you tried so far, and where did it stop making sense?"
SPEAK_THROUGH_TOOLS = ("Nothing was shown to the student: plain text never reaches them. Use the say, ask, "
                       "hint or mark tools for anything the student should see.")
MAX_STEPS = 8
MAX_BLOCKS = 3  # guard blocks per turn before the fallback line is sent instead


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
        return self.packs.get(subject, self.fallback_pack)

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
        state.history.append({"role": "user", "content": student_text if student_text is not None
                              else _opening(state)})
        pack = self.pack_for(state.subject)
        toolbox = Toolbox([CORE_TOOLS[n] for n in ROLES[state.role].tools] + list(pack.tools))
        system = instructions(state.role, pack.prompt)
        shown: list[tuple[str, dict]] = []
        cost = 0.0
        self._blocks = 0

        for _ in range(MAX_STEPS):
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
                break  # something was shown and nothing was blocked: the turn is done

        state.cost_usd += cost
        self.store.save(state)
        msg = _assemble(shown) if shown else TutorMessage(text=FALLBACK)
        msg.cost_usd = cost
        return msg

    def _call(self, state: SessionState, toolbox: Toolbox, pack, call, shown: list) -> str:
        try:
            args = toolbox.prepare(call.name, call.raw_args)
        except ToolError as exc:
            return f"ERROR: {exc}. Fix the arguments and call {call.name} again."
        if call.name in STUDENT_FACING:
            blocked = review(call.name, args, state, pack)
            if blocked:
                self._blocks += 1
                return blocked
            shown.append((call.name, args))
            if call.name == "mark" and args.get("correction"):
                state.protected.append(args["correction"])  # private; the guard protects it from now on
            if call.name == "hint":
                state.hint_rung = max(args["rung"], -1 if state.hint_rung is None else state.hint_rung)
            return "shown to the student"
        if call.name == "commit_solution":
            return self._commit(state, pack, args)
        return toolbox.tools[call.name].run(args)

    def _commit(self, state: SessionState, pack, args: dict) -> str:
        solution = Solution.from_args(args)
        check = pack.verify(solution)
        if check.status == REFUTED:
            return f"REFUSED: {check.why}. Work the problem again and commit a corrected solution."
        state.solution = asdict(solution)
        state.verified = check.status == VERIFIED
        if state.verified:
            return "Solution committed and verified by the checker. It stays private."
        return (f"Solution committed but UNVERIFIED ({check.why}). Tell the student you cannot verify this "
                "problem; only ask questions and give hints at rungs 0-1; mark nothing right or wrong.")


def _opening(state: SessionState) -> str:
    v = state.view
    lines = [f"Mode: {state.mode}. Subject: {state.subject or 'unknown'}."]
    if v.get("problem"):
        lines.append(f"Problem: {v['problem']}")
    if v.get("goal"):
        lines.append(f"Goal: {v['goal']}")
    if v.get("concepts"):
        lines.append("Concepts the goal rests on: " + ", ".join(v["concepts"]))
    if v.get("lines"):
        lines.append("The student's working, one line each:")
        lines += [f"  line {i}: {t}" for i, t in enumerate(v["lines"])]
    if v.get("record"):
        lines.append("Knowledge record: " + json.dumps(v["record"]))
    return "\n".join(lines)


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
        elif name == "conclude":
            msg.solved = a["outcome"] in ("solved", "solved_with_hints")
            msg.ended = True
    msg.text = "\n\n".join(texts)
    return msg
