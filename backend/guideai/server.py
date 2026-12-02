"""GUIDEAi prototype server: the engine over HTTP, plus the web app.

Run:  uvicorn guideai.server:app --port 8787   (from the backend folder)
Open: http://localhost:8787          (web app)
      http://localhost:8787/?mode=overlay   (compact layout the overlay uses)
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import ai, evidence
from .checker import check
from .hints import hint, nudge
from .parse import ParseError, parse_function
from .problems import bank, similar

WEB = Path(__file__).resolve().parents[2] / "web"
app = FastAPI(title="GUIDEAi prototype")


class Work(BaseModel):
    problem: str = Field(..., description="e.g. 'y = x^2 sin(3x)'")
    lines: list[str] = []
    session: str = "anon"
    problem_id: str | None = None
    confidence: str | None = None  # sure | unsure | guess | dont_know


class HintRequest(Work):
    level: int = 1


def _function(problem: str):
    try:
        return parse_function(problem)
    except ParseError as exc:
        raise HTTPException(400, f"I couldn't read the question. Try a form like y = x^2 sin(3x). ({exc})")


@app.get("/api/health")
def health():
    return {"ok": True, "ai": ai.available(), "provider": ai.provider(), "model": ai.model()}


@app.get("/api/problems")
def problems():
    return bank()


@app.get("/api/similar")
def similar_problem(family: str, avoid: str = ""):
    return similar(family, avoid)


@app.get("/api/graph")
def graph(problem: str):
    """Points of y = f(x) for the small figure beside the question (the function only, never its slope)."""
    import math
    from .parse import x
    f = _function(problem)
    xs, ys = [], []
    for i in range(161):
        xv = -3 + 6 * i / 160
        try:
            v = complex(f.subs(x, xv).evalf())
        except Exception:
            continue
        if abs(v.imag) < 1e-9 and math.isfinite(v.real):
            xs.append(round(xv, 4)); ys.append(round(v.real, 5))
    return {"x": xs, "y": ys}


@app.post("/api/check")
def check_work(w: Work):
    f = _function(w.problem)
    res = check(f, w.lines)
    evidence.log("check", session=w.session, problem=w.problem, problem_id=w.problem_id, lines=w.lines,
                 confidence=w.confidence, status=res.status, first_error=res.first_error, mistake=res.mistake)
    out = res.to_dict()
    from .buggy import BUGS
    out["mistake_label"] = BUGS[res.mistake]["label"] if res.mistake else None
    out["nudge"] = nudge(res)
    # Wrong and sure is the strongest sign of a misconception: say so gently.
    out["misconception_flag"] = bool(res.status == "error" and w.confidence == "sure")
    return out


@app.post("/api/hint")
def get_hint(h: HintRequest):
    f = _function(h.problem)
    res = check(f, h.lines)
    out = hint(f, res, h.level)
    evidence.log("hint", session=h.session, problem=h.problem, problem_id=h.problem_id,
                 level=out["level"], mistake=res.mistake, status=res.status)
    return out


@app.post("/api/transcribe")
async def transcribe(image: UploadFile = File(...)):
    data = await image.read()
    if len(data) > 15 * 1024 * 1024:
        raise HTTPException(413, "That image is too large.")
    demo = os.environ.get("GUIDEAI_DEMO_TRANSCRIPT")
    if demo:  # for demos and tests without an API key: a fixed reading of the screen
        return json.loads(Path(demo).read_text(encoding="utf-8"))
    try:
        return ai.transcribe(data, image.content_type or "image/png")
    except ai.AIUnavailable as exc:
        raise HTTPException(503, str(exc))
    except Exception as exc:  # network / API errors
        raise HTTPException(502, f"Couldn't read the image right now: {type(exc).__name__}. You can type your working instead.")


@app.get("/api/evidence")
def evidence_summary(session: str | None = None):
    return evidence.summary(session)


@app.get("/")
def index():
    return FileResponse(WEB / "index.html")


@app.get("/overlay")
def overlay_page():
    return FileResponse(WEB / "overlay.html")


app.mount("/", StaticFiles(directory=WEB), name="web")
