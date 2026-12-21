"""Ungraded turns before a Learn page. Keep these out of assessment evidence."""
import re

from gecko.core import lesson
from gecko.core.tools import S, Tool, obj

TOOL = Tool("coach", "Show one short explanation and one ungraded question. Wait for the reply.",
            obj(["node", "phase", "text", "prompt"], node=S, text=S, prompt=S, model_answer=S,
                phase={"type": "string", "enum": ["explore", "guide", "support"]}))

HELP = re.compile(r"^(?:ok(?:ay)?|yes|no|sure|continue|next|skip|idk|i get it|got it|i understand)[.! ]*$"
                  r"|\b(?:don'?t know|do not know|not sure|unsure|no idea|stuck|confused|explain again)\b", re.I)


def receive(step, text, lost):
    answer = re.sub(r"^(my thinking|answer):\s*", "", text.strip(), flags=re.I).replace("\u2019", "'")
    missing_reason = step["phase"] == "guide" and len(answer.split()) < 2
    step.update(reply=answer, needs_help=bool(lost or HELP.search(answer) or missing_reason or not answer))


def next_step(step):
    if not step:
        return "coach phase explore on the current idea"
    if "reply" not in step:
        return "wait for the learner's reply"
    if step["needs_help"]:
        return "coach phase support with a smaller example or a different representation"
    if step["phase"] == "guide":
        return "review their reasoning, then teach with insight if sound, otherwise coach phase support"
    return "coach phase guide using their reply, or support if confused"


def validate(step, args, plan):
    if not plan or lesson.learning_now(plan) != args["node"]:
        return "coach only the current idea on the agreed map"
    if step and ("reply" not in step or step["node"] != args["node"]):
        return "finish the current interaction first"
    allowed = {"explore"}
    if step:
        allowed = {"support"} if step["needs_help"] else {"guide", "support"}
    if args["phase"] not in allowed:
        return next_step(step)
    text, question = args["text"].strip(), args["prompt"].strip()
    if not 4 <= len(text.split()) <= 75 or "?" in text:
        return "give one concrete explanation in 4 to 75 words, keeping the question in prompt"
    if question.count("?") != 1 or not question.endswith("?") or not 3 <= len(question.split()) <= 35:
        return "ask one short, specific question ending in ?"
    if step and (question == step["prompt"] or text == step["text"]):
        return "respond to the learner with a different explanation and a fresh question"


def ready(step, node, quote):
    return (step and step["node"] == node and step["phase"] == "guide" and step.get("reply")
            and not step["needs_help"] and len(quote.split()) >= 2 and quote.casefold() in step["reply"].casefold())
