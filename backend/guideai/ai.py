"""Optional AI layer: read a photo or screenshot of working.

DeepSeek only transcribes. It copies the student's lines exactly, mistakes
included, and says roughly where each line is on the image (so the overlay
can point at it). SymPy does all the checking, so a wrong AI judgement can
never reach the student.

Needs DEEPSEEK_API_KEY (in the environment, or in the .env file at the repo
root). Without it, the app still works with typed working.
"""
from __future__ import annotations

import base64
import json
import os
import re
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


def _load_env_file(path: Path = ENV_FILE) -> None:
    """Read KEY=value lines from .env. Variables already set win."""
    try:
        text = path.read_text(encoding="utf-8-sig")
    except OSError:
        return
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value


_load_env_file()

MODEL = os.environ.get("GUIDEAI_MODEL", "deepseek-flash")
API_URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com").rstrip("/") + "/chat/completions"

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
    return bool(os.environ.get("DEEPSEEK_API_KEY"))


def transcribe(image_bytes: bytes, media_type: str = "image/png") -> dict:
    if not available():
        raise AIUnavailable("No DEEPSEEK_API_KEY set. Type your working instead, or add a key to .env (see README).")
    import httpx

    data_url = f"data:{media_type};base64," + base64.b64encode(image_bytes).decode()
    try:
        resp = httpx.post(
            API_URL,
            headers={"Authorization": f"Bearer {os.environ['DEEPSEEK_API_KEY']}"},
            json={
                "model": MODEL,
                "max_tokens": 1500,
                "messages": [{
                    "role": "user",
                    "content": [
                        {"type": "image_url", "image_url": {"url": data_url}},
                        {"type": "text", "text": PROMPT},
                    ],
                }],
            },
            timeout=90,
        )
    except httpx.HTTPError as exc:
        raise AIUnavailable("Couldn't reach DeepSeek. Check your connection, or type your working.") from exc
    if resp.status_code != 200:
        raise AIUnavailable(f"DeepSeek returned an error ({resp.status_code}). Check your key, or type your working.")
    text = resp.json()["choices"][0]["message"].get("content") or ""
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
