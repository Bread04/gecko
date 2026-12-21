"""PROTOTYPE, throwaway: try the R3 tutor on DeepSeek in the old v0.2 notebook interface, before the real app (R7).

    python -m gecko.playground_prototype        # then open http://localhost:8765/app  (general app with the services panel)
                                                # v0.2 notes page: /   debug view: /debug

Overlay (Electron, from v0.2): with the server running, in overlay/:  npm install, then
    $env:GUIDEAI_URL = "http://localhost:8765"; npm start      # Ctrl+Shift+Space marks the working on screen

The front end in web/ is the v0.2 page, unchanged (git tag v0.2-prototype). This file answers the same
/api calls that page made, but with the new Gecko core behind them:
  /api/check  -> a Gecko Check session over the lines written so far (marks: ok / error / carried / ?)
  /api/transcribe -> DeepSeek copies the working off a screenshot (overlay only)
  /api/hint   -> a Gecko Guide session kept per page session and problem (hint levels 1-5 = rungs H0-H4)
Not part of Gecko: no tests, sessions in evals/runs/playground-PROTOTYPE.
"""
from __future__ import annotations

import base64
import dataclasses
import email.policy
import json
import math
import mimetypes
import random
import os
import re
import threading
import time
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import sympy

from gecko.core.guard import reaches_answer
from gecko.core.model import DeepSeekModel, read_env
from gecko.core.graph import KnowledgeGraph
from gecko.core import extract, known, note_files, prior
from gecko.core.graph import claim_key
from gecko.core.canon import queries
from gecko.core.canon.service import KnowledgeService
from gecko.core.chapters import Chapters
from gecko.core.knowledge import KnowledgeRecord
from gecko.core.instructions import ROLES, SHARED
from gecko.core.tools import STUDENT_FACING
from gecko.core.tutor import FALLBACK, GeckoTutor, subject_key
from gecko.evals.leaks import _parse

PORT = int(os.environ.get("PORT", "8765"))  # the launcher may pick another free port
HERE = Path(__file__).parent
WEB = HERE / "web"
DATA = Path(read_env("GECKO_DATA_DIR") or Path(__file__).resolve().parents[2] / "evals" / "runs" / "playground-PROTOTYPE")  # a copy, for trying changes
knowledge = KnowledgeRecord(DATA / "knowledge.json")
chapters = Chapters(DATA / "chapters.json")  # ADR 0009: a running example carried across sessions on the same notes
graph = KnowledgeGraph(DATA / "graph.json")  # R5: ideas and chains taught, kept apart from the evidence
TEACHER_PREP = read_env("GECKO_TEACHER_PREP") == "1"  # R3b feature flags, off until the evals show they help
PLANNER = read_env("GECKO_PLANNER") == "1"
KNOWLEDGE_V2 = read_env("GECKO_KNOWLEDGE_V2") == "1"  # Knowledge Graph V2 page (ADR 0012); the lesson circles otherwise
tutor = GeckoTutor(DeepSeekModel(), data_dir=DATA, card_checker=DeepSeekModel(),  # R3b: a second call solves each card
                   page_reviewer=DeepSeekModel(),  # and a third reads each lesson page as a teacher would
                   teacher_prep=DeepSeekModel() if TEACHER_PREP else None,  # drafts the next page in the background
                   planner=DeepSeekModel() if PLANNER else None)  # proposes a revised map from each graded answer


extractor = DeepSeekModel()  # R5: reads what was taught into the graph, after the turn, off the student's path


class GraphWork:
    """Background graph building: one job per session or notes source at a time, never on the student's turn."""

    def __init__(self):
        self.lock, self.running, self.last = threading.Lock(), {}, {}

    def start(self, key: str, label: str, job) -> bool:
        with self.lock:
            if key in self.running:
                return False  # already being read: single flight
            self.running[key] = label

        def run():
            try:
                built = job()
                self.last = {"key": key, "label": label, "ideas": len(set(built.ideas)), "chains": len(set(built.chains)),
                             "dropped": built.dropped, "covered": built.covered, "error": built.error,
                             "cost_usd": round(built.cost_usd, 5), "at": time.time()}
            except Exception as error:  # a failed read leaves the teaching uncovered, to be read again
                self.last = {"key": key, "label": label, "error": f"{type(error).__name__}: {error}", "at": time.time()}
            finally:
                with self.lock:
                    self.running.pop(key, None)

        threading.Thread(target=run, daemon=True).start()
        return True

    def status(self) -> dict:
        with self.lock:
            return {"running": list(self.running.values()), "last": self.last}


graph_work = GraphWork()
kservice = KnowledgeService(DATA, graph, knowledge, lambda: lesson_titles(),
                            curriculum_pack=tutor.pack_for if KNOWLEDGE_V2 and read_env("GECKO_CURRICULUM") == "1" else None)


def organise_knowledge(migrating: bool = False) -> extract.Built:
    """V2: mirror the graph into the knowledge map and organise what is new (model), off the student's path."""
    report = kservice.organise(extractor, migrating=migrating)
    done = report.get("organise") or {}
    return extract.Built(ideas=[], cost_usd=float(done.get("cost_usd", 0.0)), error=done.get("error", ""))


def link_record(subjects) -> float:
    """Match the record's concepts to graph ideas for these subjects (names first, a model for the rest)."""
    summary, cost = knowledge.summary(), 0.0
    for subject in {claim_key(s, ""): s for s in subjects}.values():
        concepts = [i["concept"] for i in summary if claim_key(i["subject"], "") == claim_key(subject, "")]
        cost += extract.link_record(graph, extractor, subject, concepts)
    return cost


def then_link(job, subjects):
    """A graph job, then the record linked to whatever it added."""
    def run():
        built = job()
        built.cost_usd += link_record(subjects)
        if KNOWLEDGE_V2 and kservice.kmap.exists():  # new ideas join the knowledge map once it has been made
            built.cost_usd += organise_knowledge().cost_usd
        return built
    return run


def read_session(state) -> None:
    graph_work.start(state.id, f"lesson {state.id}", then_link(
        lambda: extract.build(graph, extractor, state.subject, extract.passages(state)), [state.subject]))


def link_new_concepts(state) -> None:
    concepts = [i["concept"] for i in knowledge.summary() if claim_key(i["subject"], "") == claim_key(state.subject, "")]
    if graph.unlinked(state.subject, concepts):  # a concept checked for the first time: find the idea it names
        graph_work.start("link-" + claim_key(state.subject, ""), "your record",
                         lambda: extract.Built(cost_usd=link_record([state.subject])))


def lesson_titles() -> dict:
    """The name of each saved lesson's circle on My progress: its lesson map's goal idea, else the goal the student
    gave ("Understand x" reads as "X"). The student's own words ("the notes") name a lesson less well than its map."""
    titles = {}
    for path in DATA.glob("app-*.json"):
        try:
            saved = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        mapped = next((n.get("idea") for n in (saved.get("plan") or {}).get("nodes", []) if n.get("status") == "goal"), "")
        goal = (mapped or (saved.get("learning_goal") or {}).get("outcome") or (saved.get("view") or {}).get("goal") or "").strip()
        if goal.lower().startswith("understand "):
            goal = goal[len("understand "):]
        if goal:
            titles[saved.get("id", path.stem)] = goal[0].upper() + goal[1:]
    return titles


def uncovered_sessions() -> list:
    out = []
    for path in sorted(DATA.glob("app-*.json")):
        try:
            state = tutor.store.load(path.stem)
        except Exception:
            continue  # an old session shape: skip it, keep the rest
        if graph.uncovered(extract.passages(state)):
            out.append(state)
    return out


def graph_call(path: str, body: dict) -> dict:
    if path == "/app/graph/extract":  # read lessons not yet read: one session, or all of them
        states = [tutor.store.load(body["id"])] if body.get("id") else uncovered_sessions()
        if not states:  # nothing new to read: still link the record to what the graph holds
            subjects = [i["subject"] for i in knowledge.summary()]
            started = graph_work.start("link-all", "your record", lambda: extract.Built(cost_usd=link_record(subjects)))
            return {"started": started, "lessons": 0}

        def all_of_them():
            total = extract.Built()
            for state in states:
                built = extract.build(graph, extractor, state.subject, extract.passages(state))
                for field in ("ideas", "chains"):
                    getattr(total, field).extend(getattr(built, field))
                total.dropped += built.dropped
                total.covered += built.covered
                total.cost_usd += built.cost_usd
                total.error = built.error or total.error
            return total
        started = graph_work.start("extract-all" if len(states) > 1 else states[0].id,
                                   f"{len(states)} lesson{'s' if len(states) != 1 else ''}",
                                   then_link(all_of_them, [s.subject for s in states]))
        return {"started": started, "lessons": len(states)}
    if path == "/app/graph/import":  # notes become graph ideas without a lesson
        name, text = (body.get("name") or "notes").strip(), body.get("text") or ""
        if not text.strip():
            return {"started": False, "detail": "the notes are empty"}
        subject = body.get("subject") or "maths"
        source = graph.add_source(name, subject, extract.source_id(name))
        started = graph_work.start(source, f"notes: {name}", then_link(
            lambda: extract.build(graph, extractor, subject, extract.note_passages(text, source)), [subject]))
        return {"started": started, "source": source}
    if path == "/app/graph/delete":
        if body.get("idea"):
            return graph.delete_idea(body["idea"])
        if body.get("source"):
            return graph.delete_source(body["source"])
        return {"ideas": [], "chains": []}
    if path == "/app/graph/link":  # the student corrects which idea a record name belongs to (idea None = none)
        if not (body.get("concept") or "").strip():
            raise ValueError("a link needs the record name it corrects")
        graph.link(body.get("subject") or "maths", {body["concept"]: body.get("idea") or None}, by="you")
        return {"idea": graph.idea_for(body.get("subject") or "maths", body["concept"])}
    if path == "/app/graph/positions":
        graph.save_positions(body.get("positions") or {})
        return {"ok": True}
    raise KeyError(path)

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


def statement(body: dict, subject: str = "maths") -> str:
    """The notes page is a differentiation drill and sends a bare 'y = ...'. The overlay sends the student's
    own question, which is used exactly as written: it can be any maths, or any subject."""
    text = body["problem"]
    if not body.get("as_written") and subject_key(subject) == "maths" and re.fullmatch(r"\s*y\s*=[^=]*", text) and not re.search(r"[A-Za-z]{4,}\s+[A-Za-z]{4,}", text):
        return f"Differentiate {text} with respect to x."
    return text


# ---------------------------------------------------------------- screen reading for the overlay

READ_PROMPT = """This is a screenshot of a student's work, in any subject (handwritten or typed): maths
working, a science answer, an essay paragraph, a history answer, a language exercise, code.

Copy what the student wrote, exactly. Keep every mistake, including spelling and grammar. Do not correct,
finish, simplify or judge anything.

Write any maths as plain text: powers with ^ (x^2, e^(3x)), functions with brackets (sin(3x), ln(x), sqrt(x)),
fractions with / and brackets ((2x)/(x^2+1)), subscripts with _ (x_1), matrices row by row as
[[0, 1], [1, 0]] and column vectors as [[2], [0]].

The question is everything the student was asked: a title, the given data ("A = ...", "x(0) = ...") and the
task ("Find ..."). Put all of it in "problem", never in "lines". Lines are only what the student wrote to
answer it.

First decide what the screenshot shows. It is "notes" when it is teaching material the student is reading
(lecture notes, slides, a textbook page) and no question is being answered. Otherwise it is "work".
For notes, copy all of the text in reading order into "notes", one line per line, and leave "problem" and
"lines" empty.

Reply with one JSON object and nothing else:
{"kind": "work or notes",
 "notes": "the notes' text, or \\"\\"",
 "subject": "one lowercase word for the subject: maths, physics, chemistry, biology, history, english, ...",
 "problem": "the question being answered, as written, or \\"\\" if it isn't on screen",
 "lines": [{"text": "one line of working", "box": [x0, y0, x1, y1]}]}
box is where that line is on the screenshot, as fractions of its width and height (0 to 1).
One item per line of working, top to bottom: for prose, one item per sentence. The question itself is not
a line of working.
Leave out crossed-out lines and anything that isn't the student's working."""


def read_upload(headers, body: bytes) -> tuple[bytes, str]:
    """The image from a multipart/form-data upload (field 'image')."""
    msg = BytesParser(policy=email.policy.HTTP).parsebytes(
        b"Content-Type: " + headers["Content-Type"].encode() + b"\r\n\r\n" + body)
    for part in msg.iter_parts():
        if part.get_param("name", header="content-disposition") == "image":
            return part.get_payload(decode=True), part.get_content_type()
    raise ValueError("no image in the upload")


def read_file_upload(headers, body: bytes) -> tuple[str, bytes]:
    """The file and its name from a multipart/form-data upload (field 'file')."""
    msg = BytesParser(policy=email.policy.HTTP).parsebytes(
        b"Content-Type: " + headers["Content-Type"].encode() + b"\r\n\r\n" + body)
    for part in msg.iter_parts():
        if part.get_param("name", header="content-disposition") == "file":
            return part.get_filename() or "notes", part.get_payload(decode=True) or b""
    raise ValueError("no file in the upload")


def notes_text(name: str, data: bytes) -> dict:
    """A notes file (PDF, PowerPoint, text) as text, read on this machine; the student checks it before importing."""
    try:
        text = note_files.text_from_file(name, data)
    except ValueError as exc:
        return {"error": f"{name}: {exc}"}
    return {"name": name, "text": text, "lines": sum(1 for line in text.splitlines() if line.strip())}


def api_transcribe(image: bytes, media_type: str) -> dict:
    url = f"data:{media_type};base64,{base64.b64encode(image).decode()}"
    reply = DeepSeekModel().complete(
        "You copy students' working from screenshots. Reply with JSON only.",
        [{"role": "user", "content": [{"type": "text", "text": READ_PROMPT},
                                      {"type": "image_url", "image_url": {"url": url}}]}], [])
    found = re.search(r"\{.*\}", reply.text or "", re.S)
    if not found:
        raise ValueError("couldn't read any working from the screen")
    data = json.loads(found.group(0))
    lines = []
    for item in data.get("lines", []):
        item = item if isinstance(item, dict) else {"text": str(item)}
        text, box = str(item.get("text", "")).strip(), item.get("box")
        if not text:
            continue
        ok = isinstance(box, list) and len(box) == 4 and all(isinstance(v, (int, float)) for v in box)
        lines.append({"text": text, "box": [max(0.0, min(1.0, float(v))) for v in box] if ok else None})
    subject = str(data.get("subject", "")).strip().lower() or "maths"
    notes = str(data.get("notes", "")).strip()
    kind = "notes" if data.get("kind") == "notes" and notes else "work"
    return {"subject": subject, "kind": kind, "notes": notes if kind == "notes" else "",
            "problem": str(data.get("problem", "")).strip(), "lines": lines if kind == "work" else []}


# ---------------------------------------------------------------- the old page's API, on the new core

def api_check(body: dict) -> dict:
    raw = list(body.get("lines", []))
    while raw and not raw[-1].strip():
        raw.pop()
    written = [(i, t) for i, t in enumerate(raw) if t.strip()]
    # Gecko and the page both count the working from line 1; a gap the student left stays a line
    subject = body.get("subject") or "maths"
    checked = tutor.pack_for(subject) is not tutor.fallback_pack
    view = {"id": "notes", "kind": "check", "subject": subject, "problem": statement(body, subject),
            "lines": [t if t.strip() else "(blank line)" for t in raw]}
    session = tutor.open(view)
    msg = session.send(None)
    marks = {m.line: m.status for m in msg.marks}  # m.line is the index into the working
    lines, carried, first_error = [], [], None
    for index, _ in written:
        status = {"given": "ok", "ok": "ok", "error": "error", "carried": "carried", "unsure": "unreadable"}.get(
            marks.get(index, ""), None)
        if status == "unreadable" and not checked:
            status = None  # nothing can check an essay, so "unsure" is every line: show only Gecko's questions
        if status == "error" and first_error is None:
            first_error = index
        if status == "carried":
            carried.append(index)
        if status:
            lines.append({"index": index, "status": status})
    state = tutor.store.load(session.id)
    finished = (first_error is None and written and all(l["status"] == "ok" for l in lines)
                and checked and reaches_answer("\n".join(t for _, t in written), state, tutor.pack_for(subject)))
    status = "error" if first_error is not None else "correct" if finished else "ok"
    return {"status": status, "first_error": first_error, "lines": lines, "carried": carried,
            "mistake": str(first_error), "nudge": {"checked": len(written), "text": msg.text or "Keep going."}}


def api_hint(body: dict) -> dict:
    subject = body.get("subject") or "maths"
    key = (body.get("session"), body["problem"], subject)
    lines = [t for t in body.get("lines", []) if t.strip()]
    working = "\n".join(lines) if lines else "(nothing written yet)"
    ask = f"My working so far:\n{working}\nI'm stuck. Can I have a hint?"
    if key not in hint_sessions:
        session = tutor.open({"id": "hint", "kind": "guide", "subject": subject,
                              "problem": statement(body, subject)})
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
                xs.append(round(x, 3))
                ys.append(y)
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


# ---------------------------------------------------------------- general app (/app): every service, traced

def trace(session_id: str, history_before: int, ms: int, msg) -> dict:
    """Which services ran this turn, in pipeline order, for the app's services panel."""
    s = tutor.store.load(session_id)
    pack = tutor.pack_for(s.subject)
    checked = pack is not tutor.fallback_pack
    new = s.history[history_before:]
    calls = {c["id"]: c["function"] for m in new for c in (m.get("tool_calls") or [])}
    model_calls = sum(1 for m in new if m["role"] == "assistant")
    pack_tools = {t.name for t in pack.tools}
    checker, guard, agent = [], [], []
    for m in new:
        if m["role"] != "tool":
            continue
        fn = calls.get(m["tool_call_id"], {})
        name, args, result = fn.get("name", "?"), fn.get("arguments", ""), m["content"]
        item = {"tool": name, "args": args[:400], "result": result[:500]}
        if name == "ask":  # An invalid call may also echo the private answer in its error.
            item.update(args="", result="")
        if name in pack_tools or name == "commit_solution":
            checker.append(item)
        elif name in STUDENT_FACING:
            item["passed"] = not result.startswith(("BLOCKED", "ERROR"))
            guard.append(item)
        else:
            agent.append(item)
    role = ROLES[s.role]
    return {
        "route": {"subject": s.subject or "(none)", "pack": pack.name, "checked": checked,
                  "why": (f"'{s.subject}' has a checker: the {pack.name} pack (SymPy) can prove each step"
                          if checked else f"no checker for '{s.subject}': safe mode, questions and H0–H1 hints, no verdicts")},
        "agent": {"mode": s.mode, "role": s.role, "model": getattr(tutor.model, "model", "?"),
                  "prompt": ["base", *role.pieces, *SHARED, f"{pack.name} pack"],
                  "tools": [*role.tools, *sorted(pack_tools)], "model_calls": model_calls, "other_tools": agent},
        "solution": {"verified": s.verified, "answer": ({"values": s.solution.get("values"), "expressions": s.solution.get("expressions")}
                                                         if s.solution else None)},
        "checker": checker,
        "guard": {"checks": guard, "blocked": sum(1 for g in guard if not g["passed"]),
                  "fallback": msg.text == FALLBACK, "protected": len(s.protected)},
        "delivered": {"text": bool(msg.text), "card": msg.card is not None, "marks": len(msg.marks),
                      "hint_rung": msg.hint_rung, "solved": msg.solved},
        "hint_rung": s.hint_rung, "ms": ms, "cost_usd": round(msg.cost_usd, 5), "session_cost_usd": round(s.cost_usd, 5),
    }


def app_call(path: str, body: dict) -> dict:
    started = time.perf_counter()
    if path == "/app/open":
        mode = body.get("mode") or ("check" if body.get("lines") else "guide")
        view = {"id": "app", "kind": mode, "subject": body.get("subject") or "maths", "problem": body.get("problem", "")}
        if mode == "learn":  # learning from lecture notes: the notes and the part that loses the student
            focus = body.get("focus", "").strip()
            view = {"id": "app", "kind": "learn", "subject": view["subject"], "notes": body.get("notes", ""),
                    "focus": focus, "session_goal": body.get("session_goal", "").strip(),
                    "goal": f"Understand {focus}" if focus else "Understand the notes"}
            if body.get("goal") and not view["notes"]:
                view["goal"] = body["goal"]
                if body.get("review_concept"):
                    view["review_concept"] = body["review_concept"]
                if KNOWLEDGE_V2 and body.get("map_target"):
                    # Only the id comes from the browser. Rebuild evidence from the current map.
                    try:
                        context = queries.tutor_context(kservice.snapshot(), body["map_target"])
                    except KeyError as exc:
                        raise ValueError("This item has changed. Refresh My Knowledge and select it again.") from exc
                    view["map_context"] = context
                    view["subject"] = context["pack"] or view["subject"]
        if mode == "check":
            view["lines"] = [ln for ln in body.get("lines", []) if ln.strip()]
        record = known.record_for(graph, knowledge.summary(), view["subject"])  # one item per idea, all its names (R5)
        settled = prior.solid(record)  # every solid idea, however old: it is never probed again (R5)
        view["record"] = settled + [item for item in record if item not in settled][:12]
        view["graph"] = [i["name"] for i in graph.view(view["subject"])["ideas"]][-40:]  # taught before, by name
        view["chapter_key"] = Chapters.key(view)
        if chapters.get(view["chapter_key"]):
            view["chapter"] = chapters.get(view["chapter_key"])
        session, before, text = tutor.open(view), 0, None
    else:
        session, text = tutor.resume(body["id"]), body["text"]
        before = len(tutor.store.load(body["id"]).history)
    msg = session.send(text)
    ms = int((time.perf_counter() - started) * 1000)
    state = tutor.store.load(session.id)
    progress = knowledge.observe(state)
    chapters.observe(state)
    if extract.worth_reading(graph, state):  # enough new teaching: read it into the graph in the background
        read_session(state)
    else:
        link_new_concepts(state)
    message = dataclasses.asdict(msg)
    if message["card"]:
        message["card"].pop("key", None)  # the scripted evaluation student alone needs this
        message["card"].pop("reasoning_key", None)
    return {"id": session.id, "message": message, "lines": state.view.get("lines", []),
            "knowledge": progress, "progress": state.progress,
            "learning_goal": state.learning_goal,
            "mode": state.mode, "role": state.role, "plan": state.plan, "warmup": state.warmup,
            "stages_done": state.stages_done,
            "probe": state.probe, "trail": [  # what the probes found, marked by code; never the right answers
                {k: e[k] for k in ("concept", "prompt", "correct", "confidence", "dont_know", "skipped", "misconception")}
                for e in state.evidence if e["kind"] == "probe" and e["role"] == "prober"],
            "detour": (state.view.get("concepts") or [None])[0] if state.parked else None,
            "trace": trace(session.id, before, ms, msg)}


def app_read(image: bytes, media_type: str) -> dict:
    started = time.perf_counter()
    found = api_transcribe(image, media_type)
    found["read"] = {"model": DeepSeekModel().model, "ms": int((time.perf_counter() - started) * 1000),
                     "kb": len(image) // 1024}
    return found


# ---------------------------------------------------------------- server

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        query = parse_qs(url.query)
        if url.path == "/api/health":
            return self._json({"ok": True, "ai": True})
        if url.path == "/app/progress":
            return self._json({"knowledge": known.attach(graph, knowledge.summary())})  # each with its idea
        if url.path == "/app/graph":  # the knowledge graph, optionally one subject: /app/graph?subject=maths
            marks = known.states(graph, knowledge.summary())  # R5: each idea's review state, and its lesson
            return self._json({**graph.view((query.get("subject") or [None])[0]), "positions": graph.positions(),
                               "work": graph_work.status(), "states": marks, "knowledge_v2": KNOWLEDGE_V2,
                               "lessons": known.lessons(graph, marks, lesson_titles())})
        if url.path.startswith("/app/knowledge/"):  # V2 views (gecko/core/canon/queries.py)
            flat = {k: v[0] for k, v in query.items()}
            try:
                out = kservice.read(url.path.rsplit("/", 1)[1], flat)
            except KeyError as error:
                return self._json({"detail": str(error)}, 404)
            return self._json({**out, "enabled": KNOWLEDGE_V2, "work": graph_work.status()})
        if url.path == "/app/graph/status":  # also says which My progress page to draw, without the whole graph
            return self._json({**graph_work.status(), "knowledge_v2": KNOWLEDGE_V2})
        if url.path == "/overlay":
            return self._send(200, (WEB / "overlay.html").read_bytes(), "text/html; charset=utf-8")
        if url.path == "/api/problems":
            return self._json([{"id": i, "family": f, "title": t, "text": x} for i, f, t, x in PROBLEMS])
        if url.path == "/api/graph":
            return self._json(api_graph(query))
        if url.path == "/api/similar":
            return self._json(api_similar(query))
        if url.path.startswith("/api/"):
            return self._json({"detail": "not in the prototype"}, 404)
        if url.path == "/app":
            return self._send(200, (HERE / "app.html").read_bytes(), "text/html; charset=utf-8")
        if url.path == "/debug":
            return self._send(200, (HERE / "debug.html").read_bytes(), "text/html; charset=utf-8")
        target = (WEB / (url.path.lstrip("/") or "index.html")).resolve()
        if WEB.resolve() not in target.parents or not target.is_file():
            return self._send(404, b"not found", "text/plain")
        self._send(200, target.read_bytes(), mimetypes.guess_type(target.name)[0] or "application/octet-stream")

    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"]))
        try:
            if self.path == "/app/read":
                return self._json(app_read(*read_upload(self.headers, raw)))
            if self.path == "/app/notes/text":
                return self._json(notes_text(*read_file_upload(self.headers, raw)))
            if self.path == "/api/transcribe":
                return self._json(api_transcribe(*read_upload(self.headers, raw)))
            body = json.loads(raw or "{}")
            if self.path == "/api/check":
                return self._json(api_check(body))
            if self.path == "/api/hint":
                return self._json(api_hint(body))
            if self.path == "/app/knowledge/organise":
                started = graph_work.start("organise", "your knowledge map",
                                           lambda: organise_knowledge(migrating=bool(body.get("migrate"))))
                return self._json({"started": started})
            if self.path.startswith("/app/knowledge/"):
                return self._json(kservice.change(self.path.rsplit("/", 1)[1], body))
            if self.path.startswith("/app/graph/"):
                return self._json(graph_call(self.path, body))
            if self.path.startswith("/app/"):
                return self._json(app_call(self.path, body))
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
    print(f"Gecko playground (PROTOTYPE) on http://localhost:{PORT}  (general app: /app, debug view: /debug)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
