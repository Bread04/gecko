"""Tool specs and the toolbox: repair → validate → run (SPEC §5 point 9).

Student-facing tools (say, ask, hint, mark, conclude) are validated here but not run: the turn loop
passes them to the guard. State tools (commit_solution) and pack checkers run here.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable

from gecko.core.lesson import APPROACHES, MISTAKES

STUDENT_FACING = {"say", "ask", "hint", "mark", "conclude", "offer_detour", "plan", "teach"}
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
ASK_REVIEW = _ask("Ask for a conceptual explanation in the student's own words without choices or hints. "
                  "Keep the criteria for a correct explanation private in model_answer.",
                  ["recall"], ["concept", "model_answer"], model_answer=S)
ASK_GOAL = Tool("ask", "Clarify the student's session outcome with 2-4 ungraded choices, tailored to their notes. "
                      "They may also reply freely. No right answer, confidence or grading.",
                obj(["kind", "prompt", "choices"], kind={"type": "string", "enum": ["choice"]},
                    prompt=S, choices={"type": "array", "items": S, "minItems": 2, "maxItems": 4}))
ASK_TEACH = _ask("Test one idea the student has just read on its page ('node' is its id): a check card, or a "
                 "recall / explain card answered in their own words and judged against your private "
                 "'model_answer'. It tests the idea on a new case, never copies the page, and never teaches. Set "
                 "'transfer' true on a check that applies the idea in a new situation. " + GRADED,
                 ["check", "recall", "explain"], ["node"], node=S, transfer=B, model_answer=S)
N = {"type": "number"}
TEACH = Tool(
    "teach",
    "Show the student one lesson page on the idea learning now ('node' is its id). The page teaches; the "
    "question card after it only tests. Each part has one job, and the page reads on its own a week later. "
    "'title': the idea in a few words. 'question': the problem on the running example that this idea answers, "
    "as a question the student wants answered. 'notes': one focused explanation in a representation that suits "
    "this student, usually concrete before abstract; markdown, maths in $...$. 'tree' (optional): a two-stage chance "
    "tree the student can explore. 'derivation' (when the result is derived, not defined): each line from a "
    "known fact to the result, with its reason, 'move' (the step's name in 1 to 4 words, such as 'Take the limit') "
    "and 'changed' (the part of the line that is new, copied exactly from it, highlighted on screen).'result': the formal statement, shown once, with 'kind' and the "
    "'conditions' it needs. 'symbols': optional definitions available on demand. 'example' (optional): "
    "a worked example, each step with what is done and why, and 'meaning': what the result says. "
    "'misconceptions' (optional): up to 3 relevant wrong ideas and why each fails, especially for repair. "
    "'visual' (optional): {kind: 'die_mean'} for an exact interactive sampling distribution of fair dice. "
    "Select parts that add understanding; never repeat calculations to fill headings. 'gap' (an idea the lecture notes "
    "skip): what the notes leave out and why it is needed. 'approach': how this page teaches. 'bridge' (every "
    "idea after the first): what the last idea gave, what is still missing, and how this idea fills it. "
    "'mistake' (a repair page after a missed check): what went wrong. 'stage': the stage of the running "
    "example's track this page develops, the current one or the next; a finished stage is never worked out again.",
    obj(["node", "title", "question", "notes", "approach"], node=S, title=S,
        question=S, notes=S, bridge=S, gap=S, stage=S,
        visual=obj(["kind"], kind={"type": "string", "enum": ["die_mean"]}),
        tree=obj(["a", "b", "p_a", "p_b_given_a", "p_b_given_not_a"], a=S, b=S, a_name=S, b_name=S, p_a=N,
                 p_b_given_a=N, p_b_given_not_a=N),
        derivation={"type": "array", "items": obj(["line", "why"], line=S, why=S, move=S, changed=S)},
        result=obj(["statement", "kind"], statement=S, conditions=S, format={"type": "string", "enum": ["prose", "math"]},
                   kind={"type": "string", "enum": ["definition", "derived", "rule"]}),
        symbols={"type": "array", "items": obj(["symbol", "meaning"], symbol=S, meaning=S, term=S)},
        example=obj(["problem", "steps", "meaning"], problem=S, meaning=S,
                    steps={"type": "array", "items": obj(["step", "why"], step=S, why=S)}),
        misconceptions={"type": "array", "items": obj(["wrong", "why"], wrong=S, why=S)},
        approach={"type": "string", "enum": APPROACHES},
        mistake={"type": "string", "enum": list(MISTAKES)}))
ASK = _ask("Put a question card to the student. Probe, predict and check cards are graded: " + GRADED,
           ["predict", "check", "probe", "choice"], [])
CORE_TOOLS: dict[str, Tool] = {"ask:goal": ASK_GOAL, "ask:probe": ASK_PROBE, "ask:teach": ASK_TEACH, "teach": TEACH} | {
    t.name: t
    for t in [
        Tool("set_goal", "Agree a concrete outcome supported by the student's own requested goal or latest reply, "
                         "then hand over to the Prober. Never invent their preference or accept a vague request.",
             obj(["outcome", "success_check", "student_words"], outcome=S, success_check=S, student_words=S)),
        Tool("say", "Show a short message to the student. The only way plain words reach them, outside a "
                    "lesson page.", obj(["text"], text=S)),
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
                     "to the goal. Each node is one idea: 'idea' is its short name (at most 6 words, like a "
                     "textbook heading: 'Variance of the sample mean'), and 'says' is the idea itself in one "
                     "sentence, shown at the top of its page; status is known (they hold it), check (a premise the "
                     "probe left untested: ask one check card on it before building on it; a pass makes it known, "
                     "a miss makes it a gap), gap (to teach), now (the one idea being taught; its prerequisites are all known or taught), taught (every step on it passed its checks, the last one a transfer check) or goal. Each edge means 'understand from before to'. When the "
                     "student reads notes, set 'skipped' (true or false) on every idea: true when the notes need it "
                     "but never write it down, and 'line': the number of the notes line the idea explains. Every idea still to learn "
                     "has 'why': the question it answers, which the idea before it leaves open. The first map has a "
                     "'story': the route from what they hold to the goal, and 'example': the running example, one "
                     "concrete problem in full that every page comes back to (it stays pinned on screen), and 'track': "
                     "the questions the running example answers in turn on the way to the goal, 2 to 8 stages "
                     "each with an 'id' (a short slug) and 'asks'. A later map may leave story, example and track "
                     "out (they carry on) or add stages after the finished ones. Send the "
                     "whole map every time you update it.",
             obj(["nodes", "edges"],
                 nodes={"type": "array", "items": obj(["id", "idea", "status"], id=S, idea=S,
                        status={"type": "string", "enum": ["known", "check", "gap", "now", "taught", "goal"]},
                        skipped={"type": "boolean"}, line={"type": "integer"}, why=S, says=S)},
                 edges={"type": "array", "items": obj(["from", "to"], **{"from": S, "to": S})}, story=S,
                 example=S, track={"type": "array", "items": obj(["id", "asks"], id=S, asks=S)})),
        Tool("start_detour", "Start the detour you offered, only after the student said yes. Call it on its own: "
                             "Learn mode on that concept takes over at once and speaks next. Pass 'concept' when the student "
                             "asked in their own words to learn it (no card was offered).", obj([], concept=S)),
        Tool("probe_done", "End probing and hand over to the Teacher. 'strands' are the lines of ideas the goal "
                           "depends on. For each: 'floor' is what the student reliably reasons from, 'ceiling' is "
                           "where their reasoning ran out, and 'untested' is what lies between that no probe tested "
                           "(leave it empty when nothing is untested). An untested boundary is neither a gap nor "
                           "proof of understanding. Call it once, with no card left unanswered.",
             obj(["strands"], strands={"type": "array", "items": obj(["strand", "floor", "ceiling"], strand=S,
                                                                     floor=S, ceiling=S, untested=S)},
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
