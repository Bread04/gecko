"""Tool specs and the toolbox: repair → validate → run (SPEC §5 point 9).

Student-facing tools (say, ask, hint, mark, conclude) are validated here but not run: the turn loop
passes them to the guard. State tools (commit_solution) and pack checkers run here.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable

from gecko.core.lesson import APPROACHES

STUDENT_FACING = {"say", "ask", "hint", "mark", "conclude", "offer_detour", "plan"}
CARD_PRIVATE = ("answer", "model_answer", "verify")  # kept by Gecko, never shown to the student


@dataclass
class Tool:
    name: str
    description: str
    parameters: dict  # JSON-schema subset: object / string / integer / number / boolean / array / enum
    run: Callable[[dict], str] | None = None  # None for student-facing and turn-loop-handled tools

    def spec(self) -> dict:
        return {"type": "function", "function": {"name": self.name, "description": self.description,
                                                 "parameters": self.parameters}}


def obj(required: list[str], **props) -> dict:
    return {"type": "object", "properties": props, "required": required}


S = {"type": "string"}
B = {"type": "boolean"}
GRADED = ("'answer' is the text of the one right choice, copied from 'choices': it stays private, the screen "
          "shuffles the choices, and code marks the student's answer against it. In maths, add 'verify' (a SymPy "
          "expression equal to the right choice) so the checker confirms it.")


def _ask(description: str, kinds: list[str], required: list[str], **extra) -> Tool:
    return Tool("ask", description, obj(["kind", "prompt", *required], kind={"type": "string", "enum": kinds},
                                        prompt=S, choices={"type": "array", "items": S}, concept=S, answer=S,
                                        verify=S, **extra))


# The Prober and the Teacher each see their own form of the card tool (SPEC §8.1): the Prober's has no
# map fields at all, so it can never tag a card to a lesson idea.
ASK_PROBE = _ask("Put one probe card to the student: 2-4 choices, exactly one right. " + GRADED, ["probe"],
                 ["choices", "answer", "concept"])
ASK_TEACH = _ask("Put one card to the student about one idea on the map ('node' is its id). A step runs: "
                 "predict card, then teach with say, then a check card (or recall / explain, answered in their "
                 "own words and judged against your private 'model_answer'). Set 'transfer' true on a check "
                 "that applies the idea in a new situation. " + GRADED,
                 ["predict", "check", "recall", "explain"], ["node"], node=S, transfer=B, model_answer=S)
ASK = _ask("Put a question card to the student. Probe, predict and check cards are graded: " + GRADED,
           ["predict", "check", "probe", "choice"], [])
CORE_TOOLS: dict[str, Tool] = {"ask:probe": ASK_PROBE, "ask:teach": ASK_TEACH} | {
    t.name: t
    for t in [
        Tool("say", "Show a message to the student. The only way plain words reach them. While teaching a step, "
                    "set 'approach': how this teaching shows the step.",
             obj(["text"], text=S, approach={"type": "string", "enum": APPROACHES})),
        ASK,
        Tool("hint", "Give a hint at one rung of the ladder: 0 point attention, 1 name pattern, 2 narrow the "
                     "family, 3 name the idea, 4 outline the move. Never more than one rung above the last hint.",
             obj(["rung", "text"], rung={"type": "integer", "enum": [0, 1, 2, 3, 4]}, text=S)),
        Tool("mark", "Mark one line of the student's working. An error mark needs 'correction', the correct "
                     "form of the line: the checker must confirm the line is wrong, and the correction is kept "
                     "private and protected from ever being shown.",
             obj(["line", "status"], line={"type": "integer"},
                 status={"type": "string", "enum": ["given", "ok", "error", "carried", "unsure"]}, correction=S)),
        Tool("conclude", "Close the problem when the student has reached the answer themselves.",
             obj(["outcome"], outcome={"type": "string", "enum": ["solved", "solved_with_hints", "moved_on",
                                                                  "gave_up"]})),
        Tool("offer_detour", "Offer to step away from the problem and learn a missing concept first. Shown as a "
                             "yes/no card; the problem stays open.", obj(["concept"], concept=S)),
        Tool("plan", "Show the student the lesson map: the smallest path of ideas from what they already hold up "
                     "to the goal. Each node is one idea in plain words; status is known (they hold it), gap (to "
                     "teach), now (the one idea being taught; its prerequisites are all known or taught), taught (every step on it passed its checks, the last one a transfer check) or goal. Each edge means 'understand from before to'. When the "
                     "student reads notes, set 'skipped' (true or false) on every idea: true when the notes need it "
                     "but never write it down, and 'line': the number of the notes line the idea explains. Every idea still to learn "
                     "has 'why': the question it answers, which the idea before it leaves open. The first map has a "
                     "'story': the route from what they hold to the goal, with one running example. Send the whole map every "
                     "time you update it.",
             obj(["nodes", "edges"],
                 nodes={"type": "array", "items": obj(["id", "idea", "status"], id=S, idea=S,
                        status={"type": "string", "enum": ["known", "gap", "now", "taught", "goal"]},
                        skipped={"type": "boolean"}, line={"type": "integer"}, why=S)},
                 edges={"type": "array", "items": obj(["from", "to"], **{"from": S, "to": S})}, story=S)),
        Tool("start_detour", "Start the detour you offered, only after the student said yes. Call it on its own: "
                             "Learn mode on that concept takes over at once and speaks next. Pass 'concept' when the student "
                             "asked in their own words to learn it (no card was offered).", obj([], concept=S)),
        Tool("probe_done", "End probing and hand over to the Teacher. 'strands' are the lines of ideas the goal "
                           "depends on; for each, 'edge' is where the student's understanding stops. Call it once, "
                           "with no card left unanswered.",
             obj(["strands"], strands={"type": "array", "items": obj(["strand", "edge"], strand=S, edge=S)},
                 summary=S)),
        Tool("grade", "Record your judgement of a recall or explain answer against your private model answer. "
                      "'note' says in one line what was right or missing.",
             obj(["correct"], correct=B, note=S)),
        Tool("end_detour", "End the detour and go back to the open problem.", obj([])),
        Tool("commit_solution", "Commit your own worked solution before guiding or checking. Never shown to "
                                "the student. 'verify' is an expression the subject checker can evaluate to "
                                "confirm the final answer; omit it if the problem cannot be checked. 'ideas' (Guide and Check): the 2-3 "
                                "foundation ideas your solution relies on, in plain words, for the warm-up.",
             obj(["final_answer", "steps"],
                 final_answer=obj([], values={"type": "array", "items": {"type": "number"}},
                                  expressions={"type": "array", "items": S}),
                 steps={"type": "array", "items": S}, verify=S,
                 ideas={"type": "array", "items": S})),
    ]
}


class ToolError(ValueError):
    pass


def parse_args(raw: str | dict) -> dict:
    if isinstance(raw, dict):
        return raw
    try:
        args = json.loads(raw or "{}")
    except json.JSONDecodeError as exc:
        raise ToolError(f"arguments are not valid JSON: {exc.msg}") from exc
    if isinstance(args, str):  # JSON wrapped in a string
        args = parse_args(args)
    if not isinstance(args, dict):
        raise ToolError("arguments must be a JSON object")
    return args


def _repair(schema: dict, value: Any) -> Any:
    """A JSON-encoded stand-in for the expected shape ('["a", "b"]' for a list, "2" for a number) is decoded.
    Anything else is left alone for validation to reject honestly."""
    if isinstance(value, str) and schema.get("type") in ("array", "object", "integer", "number", "boolean"):
        try:
            decoded = json.loads(value)
        except json.JSONDecodeError:
            return value
        expected = {"array": list, "object": dict, "integer": int, "number": (int, float), "boolean": bool}
        if isinstance(decoded, expected[schema["type"]]):
            return decoded
    return value


def validate(schema: dict, value: Any, path: str = "") -> Any:
    value = _repair(schema, value)
    t = schema.get("type")
    if t == "object":
        if not isinstance(value, dict):
            raise ToolError(f"{path or 'arguments'} must be an object")
        for req in schema.get("required", []):
            if req not in value:
                raise ToolError(f"missing required field '{path}{req}'")
        props = schema.get("properties", {})
        return {k: validate(props[k], v, f"{path}{k}.") if k in props else v for k, v in value.items()}
    if t == "array":
        if not isinstance(value, list):
            raise ToolError(f"{path.rstrip('.')} must be a list")
        return [validate(schema.get("items", {}), v, path) for v in value]
    if t == "integer" and not (isinstance(value, int) and not isinstance(value, bool)):
        raise ToolError(f"{path.rstrip('.')} must be a whole number")
    if t == "number" and not (isinstance(value, (int, float)) and not isinstance(value, bool)):
        raise ToolError(f"{path.rstrip('.')} must be a number")
    if t == "string" and not isinstance(value, str):
        raise ToolError(f"{path.rstrip('.')} must be text")
    if "enum" in schema and value not in schema["enum"]:
        raise ToolError(f"{path.rstrip('.')} must be one of {schema['enum']}")
    return value


class Toolbox:
    def __init__(self, tools: list[Tool]):
        self.tools = {t.name: t for t in tools}

    def specs(self) -> list[dict]:
        return [t.spec() for t in self.tools.values()]

    def prepare(self, name: str, raw: str | dict) -> dict:
        """Repaired, validated arguments, or ToolError with a message the model can act on."""
        if name not in self.tools:
            raise ToolError(f"unknown tool '{name}'; available: {', '.join(self.tools)}")
        return validate(self.tools[name].parameters, parse_args(raw))
