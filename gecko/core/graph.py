"""The knowledge graph (SPEC §3.5, §8.2, R5): what the student was taught, as ideas and reasoning chains.

    KnowledgeGraph(path)
      .observe(state)                                   -> list[str]  ids of ideas taught this session, recorded
      .add_idea(subject, name, claim, source)           -> str        the idea's id (an existing one if same claim)
      .add_chain(subject, premises, conclusion, source) -> str        the chain's id
      .view(subject=None)                               -> dict       {"ideas": [...], "chains": [...]}
      .uncovered(passages)                              -> list       teaching not yet read into the graph
      .merge(subject, found, passages, links)           -> dict       an extractor's record, resolved and written
      .add_source(name, subject)                        -> str        imported notes registered as a source
      .delete_idea(id) / .delete_source(key)            -> dict       what was removed
      .idea_for(subject, concept)                       -> str | None the idea a record concept names
      .unlinked(subject, concepts)                      -> list[str]  concepts still to be matched by a model
      .link(subject, {concept: idea id or None}, by)    -> None       decisions kept; by="you" is never overridden
      .positions() / .save_positions(dict)              -> dict       canvas layout, not meaning

An **idea** is one claim. Its name is a label for display, not its identity: two ideas with similar names stay
separate unless they state the same claim, and one claim met under two names stays one idea with both names.
A **reasoning chain** is a set of premises that together lead to one conclusion. Two chains with the same
conclusion are two routes ("A and B", or "D alone"), never pooled into one set.

The graph records what is true and how it connects, and where each piece came from (session and message, or
notes line). It holds no evidence about the student: no marks, no statuses, no due dates. Those live in the
learner evidence (gecko/core/knowledge.py), so an idea being in the graph never means the student knows it,
and deleting graph data never touches the evidence. It is stored on the student's computer as one plain JSON
file they can read.

Built after teaching, two ways. With a model, gecko/core/extract.py reads what the teacher showed the student
and the graph merges what it found (`merge`), independent of the lesson map; `coverage` records which teaching
has been read, so nothing is read twice and a failed read is retried. Without one (`observe`), an idea enters
when it turns taught, with the chain read from the lesson map's edges into it.

A **concept** is the name the learner evidence keeps answers under ("exp grows with the score"); an idea is a
claim. Each concept links to at most one idea, found by name in code or, failing that, by a model matcher whose
decision is kept (`concepts`), so the evidence and the graph meet in this one place. A link the student sets
or removes by hand (by="you") beats both the name match and the matcher, and is never asked again. The link table names ideas;
it holds no marks or statuses.

Deleting a source (a session or imported notes) removes what only that source supported; an idea also taught
elsewhere keeps its other sources. Deleting an idea removes the chains that use it.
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
    """One source counts once: a map-built entry once per session, an extracted one once per message or notes
    line."""
    if source.get("via") == "map":
        same = ("session", "via", "notes_line")
    else:
        same = ("session", "message", "source", "notes_line", "via")
    return any(all(s.get(k) == source.get(k) for k in same) for s in sources)


def _from(source: dict, key: str) -> bool:
    return source.get("session") == key or source.get("source") == key


EMPTY = {"ideas": {}, "chains": {}, "coverage": {}, "sources": {}, "concepts": {}}


def _norm(name: str) -> str:
    return re.sub(r"\s+", " ", (name or "").casefold()).strip()


class KnowledgeGraph:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.lock = threading.RLock()

    # ------------------------------------------------------------ storage
    def _read(self) -> dict:
        if not self.path.exists():
            return json.loads(json.dumps(EMPTY))
        graph = json.loads(self.path.read_text(encoding="utf-8"))
        for key, value in EMPTY.items():
            graph.setdefault(key, {} if isinstance(value, dict) else value)
        return graph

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
            s = {"session": state.id, "message": message, "via": "map"}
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

    # ------------------------------------------------------------ extraction
    def uncovered(self, passages: list) -> list:
        with self.lock:
            covered = self._read()["coverage"]
        return [p for p in passages if p.fingerprint not in covered]

    def merge(self, subject: str, found, passages: list, links: dict | None = None) -> dict:
        """Resolve each claim to an idea (same claim, or the auditor's link, or a new idea), then each chain to
        ideas. A chain with a missing end is dropped, not repaired. A chain whose premises include all of a
        shorter route's premises to the same conclusion adds nothing and is dropped. Coverage is marked last."""
        links = links or {}
        with self.lock:
            graph = self._read()
            resolved, ideas = {}, []
            for idea in found.ideas:
                source = dict(passages[idea["at"]].source) if passages else {}
                target = links.get(idea["ref"])
                if target and target in graph["ideas"] and claim_key(subject, idea["claim"]) not in graph["ideas"]:
                    held = graph["ideas"][target]
                    if idea["name"] and idea["name"] != held["name"] and idea["name"] not in held["names"]:
                        held["names"].append(idea["name"])
                    statements = held.setdefault("statements", [])
                    if idea["claim"] != held["claim"] and idea["claim"] not in statements:
                        statements.append(idea["claim"])  # the same claim in other words
                    if not _source_in(held["sources"], source):
                        held["sources"].append(source)
                    key = target
                else:
                    key = self._idea(graph, subject, idea["name"], idea["claim"], source)
                resolved[idea["ref"]] = key
                ideas.append(key)
            chains, dropped = [], 0
            for chain in found.chains:
                conclusion = resolved.get(chain["conclusion"])
                premises = [resolved.get(p) for p in chain["premises"]]
                if not conclusion or not premises or None in premises:
                    dropped += 1
                    continue
                at = next((i["at"] for i in found.ideas if i["ref"] == chain["conclusion"]), 0)
                key = self._chain(graph, subject, premises, conclusion, dict(passages[at].source) if passages else {})
                if key:
                    chains.append(key)
                else:
                    dropped += 1
            for conclusion in {graph["chains"][c]["conclusion"] for c in chains if c in graph["chains"]}:
                dropped += self._simplify(graph, conclusion)
            for p in passages:
                graph["coverage"][p.fingerprint] = p.source
            self._write(graph)
            return {"ideas": ideas, "chains": [c for c in chains if c in graph["chains"]], "dropped": dropped}

    @staticmethod
    def _simplify(graph: dict, conclusion: str) -> int:
        routes = [c for c in graph["chains"].values() if c["conclusion"] == conclusion]
        redundant = [c["id"] for c in routes
                     if any(o["id"] != c["id"] and set(o["premises"]) < set(c["premises"]) for o in routes)]
        for key in redundant:
            del graph["chains"][key]
        return len(redundant)

    def add_source(self, name: str, subject: str, source: str) -> str:
        with self.lock:
            graph = self._read()
            graph["sources"].setdefault(source, {"id": source, "name": name, "subject": subject})
            self._write(graph)
            return source

    # ------------------------------------------------------------ deleting
    def delete_idea(self, idea_id: str) -> dict:
        with self.lock:
            graph = self._read()
            if graph["ideas"].pop(idea_id, None) is None:
                return {"ideas": [], "chains": []}
            gone = [k for k, c in graph["chains"].items() if idea_id == c["conclusion"] or idea_id in c["premises"]]
            for key in gone:
                del graph["chains"][key]
            self._write(graph)
            return {"ideas": [idea_id], "chains": gone}

    def delete_source(self, key: str) -> dict:
        """Remove what a session or imported notes contributed. Knowledge also taught elsewhere stays."""
        with self.lock:
            graph = self._read()
            ideas, chains = [], []
            for table, removed in ((graph["ideas"], ideas), (graph["chains"], chains)):
                for item_id, item in list(table.items()):
                    if any(_from(s, key) for s in item["sources"]):
                        item["sources"] = [s for s in item["sources"] if not _from(s, key)]
                        if not item["sources"]:
                            del table[item_id]
                            removed.append(item_id)
            for chain_id, chain in list(graph["chains"].items()):
                if chain["conclusion"] not in graph["ideas"] or any(p not in graph["ideas"] for p in chain["premises"]):
                    del graph["chains"][chain_id]
                    chains.append(chain_id)
            graph["coverage"] = {f: s for f, s in graph["coverage"].items() if not _from(s, key)}
            graph["sources"].pop(key, None)
            self._write(graph)
            return {"ideas": ideas, "chains": chains}

    # ------------------------------------------------------------ concepts in the evidence -> ideas
    @staticmethod
    def _concept_key(subject: str, concept: str) -> str:
        return claim_key(subject, "concept:" + _norm(concept))

    @staticmethod
    def _by_name(graph: dict, subject: str, concept: str) -> str | None:
        want, same = _norm(concept), claim_key(subject, "")
        for idea in graph["ideas"].values():
            if claim_key(idea["subject"], "") == same and want in (_norm(n) for n in [idea["name"], *idea["names"]]):
                return idea["id"]
        return None

    def idea_for(self, subject: str, concept: str) -> str | None:
        with self.lock:
            graph = self._read()
        return self._idea_for(graph, subject, concept)

    def ideas_for(self, pairs) -> dict:
        """idea_for over many (subject, concept) pairs with one read of the file and one pass over the ideas:
        {pair: idea id or None}. Same answers as idea_for, pair by pair."""
        with self.lock:
            graph = self._read()
        names: dict[tuple, str] = {}
        for idea in graph["ideas"].values():  # the first idea holding a name wins, as in _by_name
            for n in [idea["name"], *idea["names"]]:
                names.setdefault((claim_key(idea["subject"], ""), _norm(n)), idea["id"])
        return {(s, c): self._idea_for(graph, s, c, names) for s, c in set(pairs)}

    def _idea_for(self, graph: dict, subject: str, concept: str, names: dict | None = None) -> str | None:
        linked = graph["concepts"].get(self._concept_key(subject, concept)) or {}
        if linked.get("by") == "you":  # the student's own correction comes first, even "no idea"
            return linked.get("idea") if linked.get("idea") in graph["ideas"] else None
        found = (names.get((claim_key(subject, ""), _norm(concept))) if names is not None
                 else self._by_name(graph, subject, concept))
        if found:
            return found
        return linked.get("idea") if linked.get("idea") in graph["ideas"] else None

    def unlinked(self, subject: str, concepts: list[str]) -> list[str]:
        """Concepts with no idea by name and no matcher decision yet. A "no match" decision is asked again once the
        subject holds more ideas than when it was made: the idea may have been taught since."""
        with self.lock:
            graph = self._read()
        same = claim_key(subject, "")
        held = sum(1 for i in graph["ideas"].values() if claim_key(i["subject"], "") == same)
        out = []
        for concept in dict.fromkeys(c for c in concepts if c and c.strip()):
            decided = graph["concepts"].get(self._concept_key(subject, concept))
            if (decided or {}).get("by") == "you" and (not decided.get("idea") or decided["idea"] in graph["ideas"]):
                continue  # set by hand: never re-matched (unless its idea was deleted)
            if self._by_name(graph, subject, concept):
                continue
            gone = decided is not None and decided.get("idea") and decided["idea"] not in graph["ideas"]
            stale = decided is not None and not decided.get("idea") and decided.get("seen", 0) < held
            if decided is None or gone or stale:
                out.append(concept)
        return out

    def link(self, subject: str, links: dict, by: str = "matcher") -> None:
        with self.lock:
            graph = self._read()
            same = claim_key(subject, "")
            held = {i["id"] for i in graph["ideas"].values() if claim_key(i["subject"], "") == same}
            for concept, idea in links.items():
                graph["concepts"][self._concept_key(subject, concept)] = {
                    "subject": subject, "concept": concept, "idea": idea if idea in held else None, "seen": len(held),
                    "by": by}
            self._write(graph)

    # ------------------------------------------------------------ layout (presentation only)
    def _layout(self) -> Path:
        return self.path.with_name(self.path.stem + ".positions.json")

    def positions(self) -> dict:
        path = self._layout()
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}

    def save_positions(self, positions: dict) -> None:
        with self.lock:
            kept = {**self.positions(), **{k: [float(v[0]), float(v[1])] for k, v in positions.items()
                                           if isinstance(v, (list, tuple)) and len(v) == 2}}
            path = self._layout()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(kept), encoding="utf-8")

    # ------------------------------------------------------------ reading
    def view(self, subject: str | None = None) -> dict:
        with self.lock:
            graph = self._read()
        if subject is None:
            return {"ideas": list(graph["ideas"].values()), "chains": list(graph["chains"].values()),
                    "sources": list(graph["sources"].values())}
        want = claim_key(subject, "")  # same subject spelling rules as the ideas
        ideas = [i for i in graph["ideas"].values() if claim_key(i["subject"], "") == want]
        ids = {i["id"] for i in ideas}
        return {"ideas": ideas, "chains": [c for c in graph["chains"].values() if c["conclusion"] in ids],
                "sources": [s for s in graph["sources"].values() if claim_key(s["subject"], "") == want]}
