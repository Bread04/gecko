"""Building the knowledge graph from what was taught (SPEC §8.2, R5): read the teaching, find its claims.

    passages(state)                                   -> list[Passage]  what the teacher said, message by message
    note_passages(text, source)                       -> list[Passage]  imported notes, a few lines at a time
    extract(model, subject, passages)                 -> Found          claims and reasoning chains, by local ref
    audit(model, subject, found, known)               -> dict           {ref: existing idea id} for claims held already
    build(graph, model, subject, passages, auditor)   -> Built          the whole pass, written to the graph

The graph does not depend on the lesson map (ideas from LearnHarness's design notes; ideas only, §9). After a
lesson, an extractor reads only what the teacher showed the student (lesson pages and spoken text, never the
student's own words, cards or refused drafts) and names each claim and each set of premises that together lead
to a conclusion. An auditor sees the new claims beside the ones the graph already holds, and says which are the
same claim in other words; it never sees the chains. Code then merges: it resolves each claim to an idea, drops
chains with a missing end, merges repeats, and drops a chain made redundant by a shorter route to the same
conclusion. Only then is the teaching marked covered, so a failed pass is retried, never half-counted.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

from gecko.core.lesson import _page_text
from gecko.core.tools import Tool, obj

MIN_UNCOVERED = 3000   # characters of uncovered teaching before a lesson is read in the background
BATCH = 6000           # characters of teaching read in one extractor call; a message is never split
MAX_IDEAS = 14         # per batch: a lesson page teaches one or two claims, not twenty
MAX_KNOWN = 160        # existing ideas the auditor compares against, newest first
STR = {"type": "string"}


@dataclass
class Passage:
    text: str
    source: dict          # {"session", "message"} or {"source", "notes_line"}
    fingerprint: str = ""

    def __post_init__(self):
        where = json.dumps(self.source, sort_keys=True)  # per message: the same words in two lessons are two passages
        self.fingerprint = self.fingerprint or hashlib.sha1(f"{where}\n{self.text}".encode("utf-8")).hexdigest()[:16]


@dataclass
class Found:
    ideas: list = field(default_factory=list)    # {"ref", "name", "claim", "at"} ; at = index into passages
    chains: list = field(default_factory=list)   # {"premises": [ref], "conclusion": ref}
    cost_usd: float = 0.0
    ok: bool = True


@dataclass
class Built:
    ideas: list = field(default_factory=list)    # ids written or reached
    chains: list = field(default_factory=list)
    dropped: int = 0                             # chains with a missing end, or redundant
    covered: int = 0                             # passages marked covered
    cost_usd: float = 0.0
    error: str = ""


# ------------------------------------------------------------------ sources

def _page_prose(args: dict) -> str:
    lines = [args.get("title", "")]
    for part, text in _page_text(args):
        if part == "worked example":
            continue  # one case's arithmetic applies an idea; it is not one (live run, 2026-12-07)
        if text and text.strip():
            lines.append(f"{part}: {text.strip()}")
    result = args.get("result") or {}
    if result.get("conditions"):
        lines.append(f"conditions: {result['conditions']}")
    return "\n".join(line for line in lines if line)


def passages(state) -> list[Passage]:
    """Teacher prose the student was shown: lesson pages and spoken text, each kept with its message number.
    A call code refused (REFUSED / ERROR) never reached the student, so it is not teaching."""
    history = getattr(state, "history", None) or []
    results = {m.get("tool_call_id"): str(m.get("content") or "") for m in history if m.get("role") == "tool"}
    out = []
    for index, message in enumerate(history):
        if message.get("role") != "assistant":
            continue
        for call in message.get("tool_calls") or []:
            fn = call.get("function") or {}
            if fn.get("name") not in ("teach", "say"):
                continue
            if results.get(call.get("id"), "").startswith(("REFUSED", "ERROR")):
                continue
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except json.JSONDecodeError:
                continue
            text = _page_prose(args) if fn["name"] == "teach" else str(args.get("text") or "")
            if len(text.strip()) >= 40:  # "Right." teaches no claim
                out.append(Passage(text.strip(), {"session": state.id, "message": index}))
    return out


def note_passages(text: str, source: str, lines_per: int = 6) -> list[Passage]:
    """Imported notes, read a few lines at a time, each passage pointing at its first notes line."""
    lines = (text or "").splitlines()
    out = []
    for start in range(0, len(lines), lines_per):
        chunk = "\n".join(lines[start:start + lines_per]).strip()
        if chunk:
            out.append(Passage(chunk, {"source": source, "notes_line": start + 1}))
    return out


def batches(items: list[Passage], size: int = BATCH) -> list[list[Passage]]:
    out: list[list[Passage]] = []
    current: list[Passage] = []
    used = 0
    for p in items:
        if current and used + len(p.text) > size:
            out.append(current)
            current, used = [], 0
        current.append(p)
        used += len(p.text)
    return out + ([current] if current else [])


# ------------------------------------------------------------------ the extractor

EXTRACT_SYSTEM = """You read teaching that a student was shown, and record the claims it taught, as a knowledge \
graph. Read only what is written: do not add claims the text does not make.

An idea is ONE claim, stated in one plain sentence that can be true or false on its own ("For independent \
X and Y, Var(X + Y) = Var X + Var Y."), with a short name of at most 6 words for display. Keep maths in $...$.
Not an idea: a topic ("Variance"); a question; anything true only of one example or its numbers ("In the \
1000-person example, P(B) = 0.011", "Chess given tennis is 12/42"). If an example shows a general point, \
record the general point ("When an illness is rare, healthy people who test positive can outnumber sick \
ones"). A warning about a common mistake is an idea when it states what is true ("P(A|B) is not P(A and B)").

A reasoning chain is a set of premises that TOGETHER lead to one conclusion, as the teaching argued it. If \
the text gives two separate arguments for the same conclusion, record two chains. Only record a chain the \
text actually argues; leave an idea unlinked rather than guess.

Give each idea a short ref (a1, a2, ...) and the number of the passage it comes from. Call record once."""

RECORD = Tool("record", "Record the claims taught and the chains that link them.",
              obj(["ideas", "chains"],
                  ideas={"type": "array", "items": obj(["ref", "name", "claim", "passage"], ref=STR, name=STR,
                                                       claim=STR, passage={"type": "integer"})},
                  chains={"type": "array", "items": obj(["premises", "conclusion"],
                                                        premises={"type": "array", "items": STR}, conclusion=STR)}))


def _said(reply, name: str) -> dict | None:
    call = next((c for c in getattr(reply, "tool_calls", []) if c.name == name), None)
    if call is None:
        return None
    try:
        said = json.loads(call.raw_args) if isinstance(call.raw_args, str) else dict(call.raw_args)
    except (json.JSONDecodeError, TypeError):
        return None
    return said if isinstance(said, dict) else None


def extract(model, subject: str, items: list[Passage]) -> Found:
    shown = "\n\n".join(f"[passage {i}]\n{p.text}" for i, p in enumerate(items, 1))
    try:
        reply = model.complete(EXTRACT_SYSTEM, [{"role": "user", "content": f"Subject: {subject}\n\n{shown}"}],
                               [RECORD.spec()])
    except Exception:
        return Found(ok=False)
    said = _said(reply, "record")
    cost = getattr(reply, "cost_usd", 0.0)
    if said is None:
        return Found(cost_usd=cost, ok=False)
    ideas, refs = [], set()
    for idea in said.get("ideas") or []:
        if not isinstance(idea, dict):
            continue
        ref, claim = str(idea.get("ref") or "").strip(), str(idea.get("claim") or "").strip()
        if not ref or not claim or ref in refs or claim.endswith("?"):
            continue  # a question or an unnamed claim is not a claim the graph can hold
        at = idea.get("passage")
        at = at - 1 if isinstance(at, int) and 1 <= at <= len(items) else 0
        refs.add(ref)
        ideas.append({"ref": ref, "name": str(idea.get("name") or claim).strip(), "claim": claim, "at": at})
        if len(ideas) >= MAX_IDEAS:
            break
    chains = [{"premises": [str(p) for p in c.get("premises") or []], "conclusion": str(c.get("conclusion") or "")}
              for c in said.get("chains") or [] if isinstance(c, dict)]
    return Found(ideas, chains, cost)


# ------------------------------------------------------------------ the identity auditor

AUDIT_SYSTEM = """You keep a knowledge graph free of duplicate claims. You see new claims, and the claims the \
graph already holds. For each new claim that states THE SAME claim as one already held (same meaning, maybe \
other words or notation), link it to that one. An entry that is only a title or topic, not a claim, \
matches nothing. A claim about one example never matches a general claim. Similar is not the same: "variances add for independent \
variables" and "the variance of a sum has a covariance term" are different claims; a special case is not the \
general claim. When unsure, do not link. Call links once, with an empty list if none match."""

LINKS = Tool("links", "Link new claims to the same claims already held.",
             obj(["links"], links={"type": "array", "items": obj(["new", "same_as"], new=STR, same_as=STR)}))


def audit(model, subject: str, found: Found, known: list[dict]) -> tuple[dict, float]:
    if not found.ideas or not known:
        return {}, 0.0
    known = known[-MAX_KNOWN:]
    shown = ("New claims:\n" + "\n".join(f"{i['ref']}: {i['claim']}" for i in found.ideas)
             + "\n\nAlready held:\n" + "\n".join(f"{k['id']}: {k['claim']}" for k in known))
    try:
        reply = model.complete(AUDIT_SYSTEM, [{"role": "user", "content": f"Subject: {subject}\n\n{shown}"}],
                               [LINKS.spec()])
    except Exception:
        return {}, 0.0
    said = _said(reply, "links") or {}
    refs, ids = {i["ref"] for i in found.ideas}, {k["id"] for k in known}
    out = {}
    for link in said.get("links") or []:
        if isinstance(link, dict) and link.get("new") in refs and link.get("same_as") in ids:
            out[link["new"]] = link["same_as"]  # code keeps only links between claims that exist
    return out, getattr(reply, "cost_usd", 0.0)


# ------------------------------------------------------------------ the whole pass

def build(graph, model, subject: str, items: list[Passage], auditor=None) -> Built:
    """Read the teaching not yet covered, batch by batch; each batch is merged and then marked covered."""
    built = Built()
    fresh = graph.uncovered(items)
    for batch in batches(fresh):
        found = extract(model, subject, batch)
        built.cost_usd += found.cost_usd
        if not found.ok:
            built.error = "the extractor gave no usable record; this teaching stays uncovered and is read again later"
            continue
        links, cost = audit(auditor or model, subject, found, graph.view(subject)["ideas"])
        built.cost_usd += cost
        merged = graph.merge(subject, found, batch, links)
        built.ideas += merged["ideas"]
        built.chains += merged["chains"]
        built.dropped += merged["dropped"]
        built.covered += len(batch)
    return built


def worth_reading(graph, state) -> bool:
    """Enough uncovered teaching in this session to be worth an extractor call now."""
    return sum(len(p.text) for p in graph.uncovered(passages(state))) >= MIN_UNCOVERED




def source_id(name: str) -> str:
    """A stable id for imported notes, from their name: re-importing the same notes reaches the same source."""
    return "src-" + hashlib.sha1((name or "notes").strip().casefold().encode("utf-8")).hexdigest()[:10]


# ------------------------------------------------------------------ the concept matcher

MATCH_SYSTEM = """A tutor checks a student under short concept names ("exp grows with the score"). A knowledge graph holds the claims the lessons taught. For each concept, name the ONE claim in the graph it checks: the claim a student must hold to get that check right. If no claim in the graph is that idea, answer "none". A broader or narrower claim is not the same idea. Call matches once, with every concept."""

MATCHES = Tool("matches", "Link each concept to the claim it names, or none.",
               obj(["matches"], matches={"type": "array", "items": obj(["concept", "idea"], concept=STR, idea=STR)}))


def match_concepts(model, subject: str, concepts: list[str], ideas: list[dict]) -> tuple[dict | None, float]:
    """{concept: idea id} for the concepts matched; None when the matcher gave no usable answer."""
    if not concepts or not ideas:
        return {}, 0.0
    listed = "\n".join(f"- {c}" for c in concepts)
    claims = "\n".join(f"{i['id']}: {i['name']}: {i['claim']}" for i in ideas[-MAX_KNOWN:])
    shown = f"Concepts:\n{listed}\n\nClaims in the graph:\n{claims}"
    try:
        reply = model.complete(MATCH_SYSTEM, [{"role": "user", "content": f"Subject: {subject}\n\n{shown}"}],
                               [MATCHES.spec()])
    except Exception:
        return None, 0.0
    said = _said(reply, "matches")
    if said is None:
        return None, getattr(reply, "cost_usd", 0.0)
    ids, wanted = {i["id"] for i in ideas}, set(concepts)
    out = {m["concept"]: m["idea"] for m in said.get("matches") or []
           if isinstance(m, dict) and m.get("concept") in wanted and m.get("idea") in ids}
    return out, getattr(reply, "cost_usd", 0.0)


def link_record(graph, model, subject: str, concepts: list[str]) -> float:
    """Match the record's concepts that no name reaches. Every concept asked gets a decision, "none" included, so
    a concept is not asked again until the subject holds more ideas. A failed call decides nothing."""
    todo = graph.unlinked(subject, concepts)
    if not todo:
        return 0.0
    found, cost = match_concepts(model, subject, todo, graph.view(subject)["ideas"])
    if found is not None:
        graph.link(subject, {c: found.get(c) for c in todo})
    return cost
