"""Optional AI layer: read a photo or screenshot of working.

The AI only transcribes. It copies the student's lines exactly, mistakes
included, and says roughly where each line is on the image (so the overlay
can point at it). SymPy does all the checking, so a wrong AI judgement can
never reach the student.

Works with either key (set one):
  ANTHROPIC_API_KEY  -> Claude (default model claude-sonnet-5-5)
  DEEPSEEK_API_KEY   -> DeepSeek (default model deepseek-flash, which reads images)
Keys can also go in backend/.env, one per line: DEEPSEEK_API_KEY=sk-...
Without a key, the app still works with typed working.
"""
from __future__ import annotations

import base64
import json
import os
import re
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"
ROOT_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"  # also accepted: .env at the repo root
DEFAULT_MODELS = {"anthropic": "claude-sonnet-5-5", "deepseek": "deepseek-flash"}
DEEPSEEK_URL = os.environ.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com")


def load_env_file(path: Path = ENV_FILE) -> None:
    """Read KEY=VALUE lines from backend/.env (keys already set in the environment win)."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and value and not os.environ.get(key):
            os.environ[key] = value


load_env_file()
load_env_file(ROOT_ENV_FILE)  # backend/.env wins if both set the same key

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


def provider() -> str | None:
    """Which AI reads images: set GUIDEAI_PROVIDER to choose, otherwise whichever key is present."""
    chosen = os.environ.get("GUIDEAI_PROVIDER", "").strip().lower()
    if chosen in ("anthropic", "deepseek"):
        key = "ANTHROPIC_API_KEY" if chosen == "anthropic" else "DEEPSEEK_API_KEY"
        return chosen if os.environ.get(key) else None
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    if os.environ.get("DEEPSEEK_API_KEY"):
        return "deepseek"
    return None


def model() -> str | None:
    p = provider()
    return os.environ.get("GUIDEAI_MODEL") or (DEFAULT_MODELS[p] if p else None)


def available() -> bool:
    return provider() is not None


def transcribe(image_bytes: bytes, media_type: str = "image/png") -> dict:
    p = provider()
    if p is None:
        raise AIUnavailable("No AI key set. Put DEEPSEEK_API_KEY=... or ANTHROPIC_API_KEY=... in backend/.env "
                            "(see README), or type your working instead.")
    text = _deepseek(image_bytes, media_type) if p == "deepseek" else _anthropic(image_bytes, media_type)
    return parse_reply(text)


def _anthropic(image_bytes: bytes, media_type: str) -> str:
    try:
        import anthropic
    except ImportError as exc:  # pragma: no cover
        raise AIUnavailable("The anthropic package is not installed.") from exc
    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=model(),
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
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")


def _deepseek(image_bytes: bytes, media_type: str) -> str:
    """DeepSeek's OpenAI-compatible chat completions, with the image as a base64 data URL."""
    import httpx

    data_url = f"data:{media_type};base64,{base64.b64encode(image_bytes).decode()}"
    resp = httpx.post(
        f"{DEEPSEEK_URL.rstrip('/')}/chat/completions",
        headers={"Authorization": f"Bearer {os.environ['DEEPSEEK_API_KEY']}"},
        json={
            "model": model(),
            "temperature": 0,
            "max_tokens": 1500,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": PROMPT},
                    {"type": "image_url", "image_url": {"url": data_url, "detail": "original"}},
                ],
            }],
        },
        timeout=90,
    )
    if resp.status_code == 401:
        raise AIUnavailable("DeepSeek rejected the key. Check DEEPSEEK_API_KEY in backend/.env.")
    if resp.status_code == 402:
        raise AIUnavailable("Your DeepSeek account has no balance left. Top it up on platform.deepseek.com.")
    if resp.status_code >= 400:
        raise AIUnavailable(f"DeepSeek couldn't read the image (error {resp.status_code}).")
    return resp.json()["choices"][0]["message"]["content"] or ""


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
