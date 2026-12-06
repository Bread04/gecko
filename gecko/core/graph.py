"""The knowledge graph (SPEC §3.5, §8.2, R5): what the student was taught, as ideas and reasoning chains.

    KnowledgeGraph(path)
      .observe(state)                                   -> list[str]  ids of ideas taught this session, recorded
      .add_idea(subject, name, claim, source)           -> str        the idea's id (an existing one if same claim)
      .add_chain(subject, premises, conclusion, source) -> str        the chain's id
      .view(subject=None)                               -> dict       {"ideas": [...], "chains": [...]}
      .lookup(subject, name)                            -> dict       {"names": [...], "claim": ...} or {}

An **idea** is one claim. Its name is a label for display, not its identity: two ideas with similar names stay
separate unless they state the same claim, and one claim met under two names stays one idea with both names.
A **reasoning chain** is a set of premises that together lead to one conclusion. Two chains with the same
conclusion are two routes ("A and B", or "D alone"), never pooled into one set.

The graph records what is true and how it connects, and where each piece came from (session and message, or
notes line). It holds no evidence about the student: no marks, no statuses, no due dates. Those live in the
learner evidence (gecko/core/knowledge.py), so an idea being in the graph never means the student knows it,
and deleting graph data never touches the evidence. It is stored on the student's computer as one plain JSON
file they can read.

Built after teaching: an idea enters the graph when it turns taught in a lesson (its last passed check was a
transfer check), with the chain that led to it: the ideas it was built on in that lesson.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
from pathlib import Path

from gecko.core.lesson import is_taught

TYPESET = [(re.compile(r"\\[dt]frac"), r"\\frac"), (re.compile(r"\\left|\\right|\\[,;:! ]"), ""),
           (re.compile(r"\\(?:text|mathrm|operatorname)\{([^}]*)\}"), r"\1")]


def claim_key(subject: str, claim: str) -> str:
    """The identity of a claim: the same words and maths, whatever the spacing, case or typesetting."""
    text = claim or ""
    for pattern, repl in TYPESET:
        text = pattern.sub(repl, text)
    text = re.sub(r"[\s$`*]+", "", text).casefold().rstrip(".")
    subject = re.sub(r"\s+", " ", (subject or "").casefold()).strip()
    subject = "maths" if subject in ("math", "mathematics") else subject
    return hashlib.sha1(f"{subject}\n{text}".encode("utf-8")).hexdigest()[:12]


def _source_in(sources: list, source: dict) -> bool:
    same = ("session", "notes_line") if source.get("notes_line") is not None else ("session",)
    return any(all(s.get(k) == source.get(k) for k in same) for s in sources)


class KnowledgeGraph:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.lock = threading.RLock()

    # ------------------------------------------------------------ storage
    def _read(self) -> dict:
        if not self.path.exists():
            return {"ideas": {}, "chains": {}}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def _write(self, graph: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(graph, ensure_ascii=False, indent=1), encoding="utf-8")
        temporary.replace(self.path)

    # ------------------------------------------------------------ building
    @staticmethod
    def _idea(graph: dict, subject: str, name: str, claim: str, source: dict) -> str:
        claim = (claim or name or "").strip()
        key = claim_key(subject, claim)
        idea = graph["ideas"].setdefault(key, {"id": key, "subject": subject, "name": (name or claim).strip(),
                                               "names": [], "claim": claim, "sources": []})
        name = (name or "").strip()
        if name and name != idea["name"] and name not in idea["names"]:
            idea["names"].append(name)  # the same claim met under another label
        if not _source_in(idea["sources"], source):
            idea["sources"].append(source)
        return key

    @staticmethod
    def _chain(graph: dict, subject: str, premises: list[str], conclusion: str, source: dict) -> str | None:
        premises = sorted(set(p for p in premises if p != conclusion))
        if not premises:
            return None  # a first idea rests on nothing the graph holds: no chain to record
        key = hashlib.sha1(("|".join(premises) + "->" + conclusion).encode()).hexdigest()[:12]
        chain = graph["chains"].setdefault(key, {"id": key, "subject": subject, "premises": premises,
                                                 "conclusion": conclusion, "sources": []})
        if not _source_in(chain["sources"], source):
            chain["sources"].append(source)
        return key

    def add_idea(self, subject: str, name: str, claim: str, source: dict) -> str:
        with self.lock:
            graph = self._read()
            key = self._idea(graph, subject, name, claim, source)
            self._write(graph)
            return key

    def add_chain(self, subject: str, premises: list[str], conclusion: str, source: dict) -> str | None:
        with self.lock:
            graph = self._read()
            missing = [i for i in [*premises, conclusion] if i not in graph["ideas"]]
            if missing:
                raise KeyError(f"a chain links ideas already in the graph; unknown: {', '.join(missing)}")
            key = self._chain(graph, subject, premises, conclusion, source)
            self._write(graph)
            return key

    def observe(self, state) -> list[str]:
        """Record each idea taught in this session, with the chain of ideas it was built on. Safe to call
        after every turn: what is already recorded from this session is not added again."""
        plan = getattr(state, "plan", None) or {}
        nodes = {n["id"]: n for n in plan.get("nodes", [])}
        taught = [i for i in nodes if is_taught((getattr(state, "progress", None) or {}).get(i))]
        if not taught:
            return []
        notes = bool((getattr(state, "view", None) or {}).get("notes"))
        message = len(getattr(state, "history", None) or [])

        def source(node: dict) -> dict:
            s = {"session": state.id, "message": message}
            if notes and isinstance(node.get("line"), int):
                s["notes_line"] = node["line"]
            return s

        def add(graph: dict, node: dict) -> str:
            return self._idea(graph, state.subject, node.get("idea", ""), node.get("says") or node.get("idea", ""),
                              source(node))

        recorded = []
        with self.lock:
            graph = self._read()
            for node_id in taught:
                conclusion = add(graph, nodes[node_id])
                premises = [add(graph, nodes[e["from"]]) for e in plan.get("edges", [])
                            if e["to"] == node_id and e["from"] in nodes]
                self._chain(graph, state.subject, premises, conclusion, source(nodes[node_id]))
                recorded.append(conclusion)
            self._write(graph)
        return recorded

    # ------------------------------------------------------------ reading
    def lookup(self, subject: str, name: str) -> dict:
        """The idea met under this name in this subject: all its names and its claim, or {} when unknown.
        Lets evidence kept under one name reach the same idea met later under another."""
        want = re.sub(r"\s+", " ", (name or "").casefold()).strip()
        for idea in self.view(subject)["ideas"]:
            names = [idea["name"], *idea["names"]]
            if want in (re.sub(r"\s+", " ", n.casefold()).strip() for n in names):
                return {"names": names, "claim": idea["claim"]}
        return {}

    def view(self, subject: str | None = None) -> dict:
        with self.lock:
            graph = self._read()
        if subject is None:
            return {"ideas": list(graph["ideas"].values()), "chains": list(graph["chains"].values())}
        want = claim_key(subject, "")  # same subject spelling rules as the ideas
        ideas = [i for i in graph["ideas"].values() if claim_key(i["subject"], "") == want]
        ids = {i["id"] for i in ideas}
        return {"ideas": ideas, "chains": [c for c in graph["chains"].values() if c["conclusion"] in ids]}
