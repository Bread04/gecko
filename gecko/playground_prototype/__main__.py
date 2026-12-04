"""PROTOTYPE, throwaway: try the R3 tutor on DeepSeek in the old v0.2 notebook interface, before the real app (R7).

    python -m gecko.playground_prototype        # then open http://localhost:8765  (debug view: /debug)

The front end in web/ is the v0.2 page, unchanged (git tag v0.2-prototype). This file answers the same
/api calls that page made, but with the new Gecko core behind them:
  /api/check  -> a Gecko Check session over the lines written so far (marks: ok / error / carried / ?)
  /api/hint   -> a Gecko Guide session kept per page session and problem (hint levels 1-5 = rungs H0-H4)
Not part of Gecko: no tests, sessions in evals/runs/playground-PROTOTYPE.
"""
from __future__ import annotations

import dataclasses
import json
import math
import mimetypes
import random
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import sympy

from gecko.core.guard import reaches_answer
from gecko.core.model import DeepSeekModel
from gecko.core.tutor import GeckoTutor
from gecko.evals.leaks import _parse

PORT = 8765
HERE = Path(__file__).parent
WEB = HERE / "web"
DATA = Path(__file__).resolve().parents[2] / "evals" / "runs" / "playground-PROTOTYPE"
tutor = GeckoTutor(DeepSeekModel(), data_dir=DATA)

PROBLEMS = [  # the v0.2 starter set
    ("p01", "power_chain", "Power of a bracket", "y = (2x + 1)^5"),
    ("p02", "product_trig", "Polynomial times trig", "y = x^2 sin(3x)"),
    ("p03", "product_exp", "Polynomial times exponential", "y = x^3 e^(2x)"),
    ("p04", "quotient", "Fraction of polynomials", "y = (x^2 + 1)/(x - 3)"),
    ("p05", "log_chain", "Log of a polynomial", "y = ln(x^2 + 1)"),
    ("p06", "exp_base", "Exponential with base a", "y = 2^(3x)"),
    ("p07", "exp_trig", "Exponential times trig", "y = e^(4x) cos(x)"),
    ("p08", "trig_power", "Power of a trig function", "y = (sin(x))^2"),
]
LEVELS = ["", "look here", "the pattern", "narrow it down", "the idea", "outline the move"]
TABS = ["Look here", "Pattern", "Narrow it", "The idea", "Outline"]
hint_sessions: dict[tuple, str] = {}


def statement(text: str) -> str:
    return f"Differentiate {text} with respect to x."


# ---------------------------------------------------------------- the old page's API, on the new core

def api_check(body: dict) -> dict:
    written = [(i, t) for i, t in enumerate(body.get("lines", [])) if t.strip()]
    view = {"id": "notes", "kind": "check", "subject": "maths", "problem": statement(body["problem"]),
            "lines": [body["problem"]] + [t for _, t in written]}  # the question is line 0: page and Gecko count alike
    session = tutor.open(view)
    msg = session.send(None)
    marks = {m.line - 1: m.status for m in msg.marks}
    lines, carried, first_error = [], [], None
    for k, (index, _) in enumerate(written):
        status = {"given": "ok", "ok": "ok", "error": "error", "carried": "carried", "unsure": "unreadable"}.get(
            marks.get(k, ""), None)
        if status == "error" and first_error is None:
            first_error = index
        if status == "carried":
            carried.append(index)
        if status:
            lines.append({"index": index, "status": status})
    state = tutor.store.load(session.id)
    finished = (first_error is None and written and all(l["status"] == "ok" for l in lines)
                and reaches_answer(written[-1][1], state, tutor.pack_for("maths")))
    status = "error" if first_error is not None else "correct" if finished else "ok"
    return {"status": status, "first_error": first_error, "lines": lines, "carried": carried,
            "mistake": str(first_error), "nudge": {"checked": len(written), "text": msg.text or "Keep going."}}


def api_hint(body: dict) -> dict:
    key = (body.get("session"), body["problem"])
    lines = [t for t in body.get("lines", []) if t.strip()]
    working = "\n".join(lines) if lines else "(nothing written yet)"
    ask = f"My working so far:\n{working}\nI'm stuck. Can I have a hint?"
    if key not in hint_sessions:
        session = tutor.open({"id": "hint", "kind": "guide", "subject": "maths", "problem": statement(body["problem"])})
        session.send(None)  # Gecko solves it privately and opens; the student's hint request comes next
        hint_sessions[key] = session.id
    session = tutor.resume(hint_sessions[key])
    msg = session.send(ask)
    rung = tutor.store.load(session.id).hint_rung
    level = 1 if rung is None else rung + 1
    choices = [{"label": c} for c in (msg.card.choices if msg.card else [])]
    text = msg.text or (msg.card.prompt if msg.card else "")
    if msg.card and msg.text and msg.card.prompt not in msg.text:
        text = f"{msg.text}\n\n{msg.card.prompt}"
    return {"level": level, "title": LEVELS[level], "tabs": TABS, "text": text, "choices": choices}


def api_graph(query: dict) -> dict:
    text = query.get("problem", [""])[0]
    expr = _parse(text.split("=", 1)[-1])
    xs, ys = [], []
    if expr is not None and expr.free_symbols <= {sympy.Symbol("x")}:
        f = sympy.lambdify(sympy.Symbol("x"), expr, "math")
        for k in range(121):
            x = -3 + k * 0.05
            try:
                y = float(f(x))
            except Exception:
                continue
            if math.isfinite(y) and abs(y) < 1e6:
                xs.append(round(x, 3)); ys.append(y)
    return {"x": xs, "y": ys}


def api_similar(query: dict) -> dict:
    avoid = query.get("avoid", [""])[0]
    pid, fam, title, text = random.choice([p for p in PROBLEMS if p[3] != avoid])
    return {"id": pid, "family": fam, "title": title, "text": text}


# ---------------------------------------------------------------- debug view (what the student never sees)

def behind(session_id: str, history_before: int) -> dict:
    s = tutor.store.load(session_id)
    new = s.history[history_before:]
    calls = {c["id"]: c["function"] for m in new for c in (m.get("tool_calls") or [])}
    steps = [{"tool": calls.get(m["tool_call_id"], {}).get("name", "?"),
              "args": calls.get(m["tool_call_id"], {}).get("arguments", ""), "result": m["content"]}
             for m in new if m["role"] == "tool"]
    return {"mode": s.mode, "role": s.role, "verified": s.verified, "solution": s.solution,
            "hint_rung": s.hint_rung, "protected": s.protected, "detour": s.detour,
            "cost_usd": round(s.cost_usd, 5), "steps": steps}


def debug_call(path: str, body: dict) -> dict:
    if path == "/debug/open":
        view = {"id": "play", "kind": body["mode"], "subject": body["subject"], "problem": body["problem"]}
        if body["mode"] == "check":
            view["lines"] = [ln for ln in body.get("lines", "").splitlines() if ln.strip()]
        session, before, text = tutor.open(view), 0, None
    else:
        session, text = tutor.resume(body["id"]), body["text"]
        before = len(tutor.store.load(body["id"]).history)
    msg = session.send(text)
    return {"id": session.id, "message": dataclasses.asdict(msg), "behind": behind(session.id, before)}


# ---------------------------------------------------------------- server

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == "/api/problems":
            return self._json([{"id": i, "family": f, "title": t, "text": x} for i, f, t, x in PROBLEMS])
        if url.path == "/api/graph":
            return self._json(api_graph(query))
        if url.path == "/api/similar":
            return self._json(api_similar(query))
        if url.path.startswith("/api/"):
            return self._json({"detail": "not in the prototype"}, 404)
        if url.path == "/debug":
            return self._send(200, (HERE / "debug.html").read_bytes(), "text/html; charset=utf-8")
        target = (WEB / (url.path.lstrip("/") or "index.html")).resolve()
        if WEB.resolve() not in target.parents or not target.is_file():
            return self._send(404, b"not found", "text/plain")
        self._send(200, target.read_bytes(), mimetypes.guess_type(target.name)[0] or "application/octet-stream")

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or "{}")
        try:
            if self.path == "/api/check":
                return self._json(api_check(body))
            if self.path == "/api/hint":
                return self._json(api_hint(body))
            if self.path.startswith("/debug/"):
                return self._json(debug_call(self.path, body))
            self._json({"detail": "unknown"}, 404)
        except Exception as exc:  # prototype: show the error on the page
            self._json({"detail": f"{type(exc).__name__}: {exc}", "error": f"{type(exc).__name__}: {exc}"}, 500)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj).encode("utf-8"), "application/json")

    def _send(self, code, data, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print(f"Gecko playground (PROTOTYPE) on http://localhost:{PORT}  (debug view: /debug)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
