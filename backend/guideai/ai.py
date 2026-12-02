"""Optional AI layer: read a photo or screenshot of working.

Claude only transcribes. It copies the student's lines exactly, mistakes
included, and says roughly where each line is on the image (so the overlay
can point at it). SymPy does all the checking, so a wrong AI judgement can
never reach the student.

Needs ANTHROPIC_API_KEY. Without it, the app still works with typed working.
"""
from __future__ import annotations

import base64
import json
import os
import re

MODEL = os.environ.get("GUIDEAI_MODEL", "claude-sonnet-5-5")

PROMPT = """You are reading a student's calculus working from an image.

Copy it EXACTLY as written. Never correct, finish, simplify or judge anything.
If a line contains a mistake, copy the mistake.

Write maths as plain text a calculator understands:
- powers with ^, e.g. x^2, (2x+1)^5, e^(3x)
- functions with brackets, e.g. sin(3x), ln(x^2+1), sqrt(x)
- fractions with / and brackets, e.g. (2x)/(x^2+1)
- derivatives on the left as dy/dx, u', v'

Reply with JSON only, in this shape:
{"problem": "y = ...",            // the function being differentiated, or "" if not visible
 "lines": [{"text": "dy/dx = ...", "box": [x0, y0, x1, y1]}]}
"box" is where that line sits on the image, as fractions of width and height (0 to 1).
Put one step per item, top to bottom. Leave out crossed-out lines and anything that is not working."""


class AIUnavailable(RuntimeError):
    pass


def available() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY"))


def transcribe(image_bytes: bytes, media_type: str = "image/png") -> dict:
    if not available():
        raise AIUnavailable("No ANTHROPIC_API_KEY set. Type your working instead, or add a key (see README).")
    try:
        import anthropic
    except ImportError as exc:  # pragma: no cover
        raise AIUnavailable("The anthropic package is not installed.") from exc

    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=MODEL,
        max_tokens=1500,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {"type": "base64", "media_type": media_type,
                                             "data": base64.b64encode(image_bytes).decode()}},
                {"type": "text", "text": PROMPT},
            ],
        }],
    )
    text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    return parse_reply(text)


def parse_reply(text: str) -> dict:
    """Pull the JSON object out of the model's reply and tidy it."""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise AIUnavailable("Couldn't read the working from that image. Try a closer crop, or type it.")
    raw = re.sub(r"//[^\n]*", "", m.group(0))  # drop any comments copied from the prompt
    data = json.loads(raw)
    lines = []
    for item in data.get("lines", []):
        if isinstance(item, str):
            item = {"text": item}
        t = str(item.get("text", "")).strip()
        if not t:
            continue
        box = item.get("box")
        if not (isinstance(box, list) and len(box) == 4 and all(isinstance(v, (int, float)) for v in box)):
            box = None
        else:
            box = [max(0.0, min(1.0, float(v))) for v in box]
        lines.append({"text": t, "box": box})
    return {"problem": str(data.get("problem", "")).strip(), "lines": lines}
