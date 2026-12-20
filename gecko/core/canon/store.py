"""knowledge-map.json: the canonical layer above the knowledge graph (docs/design/knowledge-graph-v2.md).

    KnowledgeMap(path)
      .read() -> dict                          a copy of the whole map
      .change() -> context manager             read, change in place, written atomically on exit
    resolve(data, id)                          follow merge redirects to the idea that speaks for it
    place(data, domain, subject, topic, ...)   find or create each level by name, return the ids
    add_concept(data, title, topics, ...)      find (same name in the same topic) or create a concept
    merge_ideas / merge_concepts / unmerge     never delete: redirect, record, and undo exactly
    add_review / resolve_review                the queue of things the student decides
    edit(data, op, ...)                        renames and moves by the student, kept from later passes

The map holds organisation and links, not claims' sources or evidence: an idea that came from the graph keeps
the graph idea's id, and its claim, sources and answers are read through that id. Nothing here is ever removed
by code: merged, split and set-aside ideas stay, with a status and a way back.
"""
from __future__ import annotations

import contextlib
import copy
import hashlib
import json
import threading
import time
from pathlib import Path

from gecko.core.canon import naming

EMPTY = {"version": 1, "domains": {}, "subjects": {}, "topics": {}, "concepts": {}, "ideas": {}, "steps": {},
         "relations": {}, "reviews": {}, "merges": [], "organised": {}, "runs": []}


def empty() -> dict:
    return copy.deepcopy(EMPTY)


class KnowledgeMap:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.lock = threading.RLock()

    def exists(self) -> bool:
        return self.path.exists()

    def _load(self) -> dict:
        if not self.path.exists():
            return empty()
        data = json.loads(self.path.read_text(encoding="utf-8"))
        for key, value in EMPTY.items():
            data.setdefault(key, copy.deepcopy(value))
        return data

    def read(self) -> dict:
        with self.lock:
            return self._load()

    def write(self, data: dict) -> None:
        with self.lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            temporary.replace(self.path)

    @contextlib.contextmanager
    def change(self):
        """Read, let the caller change the map, write it back in one atomic replace. An exception writes nothing."""
        with self.lock:
            data = self._load()
            yield data
            self.write(data)


def _hid(prefix: str, *parts: str) -> str:
    return prefix + hashlib.sha1("\n".join(parts).encode("utf-8")).hexdigest()[:10]


def resolve(data: dict, idea_id: str) -> str:
    seen = set()
    while idea_id in data["ideas"] and data["ideas"][idea_id].get("merged_into") and idea_id not in seen:
        seen.add(idea_id)
        idea_id = data["ideas"][idea_id]["merged_into"]
    return idea_id


def resolve_concept(data: dict, concept_id: str) -> str:
    seen = set()
    while concept_id in data["concepts"] and data["concepts"][concept_id].get("merged_into") and concept_id not in seen:
        seen.add(concept_id)
        concept_id = data["concepts"][concept_id]["merged_into"]
    return concept_id


def _find(table: dict, title: str, **scope) -> str | None:
    for item in table.values():
        if item.get("merged_into") or any(item.get(k) != v for k, v in scope.items()):
            continue
        if any(naming.same_name(title, n) for n in [item["title"], *item.get("aliases", [])]):
            return item["id"]
    return None


def _level(data: dict, table: str, prefix: str, title: str, now: float, **scope) -> str | None:
    title = (title or "").strip()
    if not title:
        return None
    found = _find(data[table], title, **scope)
    if found:
        return found
    key = _hid(prefix, *[str(v) for v in scope.values()], naming.alias_key(title))
    data[table].setdefault(key, {"id": key, "title": title, "aliases": [], **scope, "by": {}, "created": now,
                                 "modified": now})
    return key


def place(data: dict, domain: str, subject: str, topic: str, now: float = 0.0) -> tuple:
    """Each level found by name within its parent, or made. A missing level stays None: no forced hierarchy."""
    d = _level(data, "domains", "d-", domain, now)
    s = _level(data, "subjects", "s-", subject, now, domain=d) if subject else None
    t = _level(data, "topics", "t-", topic, now, subject=s) if topic and s else None
    return d, s, t


def find_concept(data: dict, title: str) -> str | None:
    for c in data["concepts"].values():
        if not c.get("merged_into") and any(naming.same_name(title, n) for n in [c["title"], *c.get("aliases", [])]):
            return c["id"]
    return None


def add_concept(data: dict, title: str, topics: list | None = None, aliases: list | None = None,
                subject: str | None = None, now: float = 0.0) -> str:
    """One concept per name across the whole map: the Laplace transform met in maths and in circuits is one
    concept in two topics, not two concepts."""
    title = title.strip()
    key = find_concept(data, title)
    if key is None:
        key = _hid("c-", naming.alias_key(title))
        data["concepts"].setdefault(key, {"id": key, "title": title, "aliases": [], "topics": [],
                                          "subjects": [], "by": {}, "created": now, "modified": now})
    concept = data["concepts"][key]
    for alias in [*(aliases or []), title]:
        alias = str(alias).strip()
        if alias and alias != concept["title"] and alias not in concept["aliases"]:
            concept["aliases"].append(alias)
    for t in topics or []:
        if t and t not in concept["topics"]:
            concept["topics"].append(t)
    if subject and subject not in concept["subjects"]:
        concept["subjects"].append(subject)
    return key


def _record(data: dict, kind: str, kept: str, merged: str, by: str, now: float, reason: str, **extra) -> dict:
    entry = {"id": _hid("m-", kind, kept, merged, str(now), str(len(data["merges"]))), "kind": kind, "kept": kept,
             "merged": merged, "by": by, "at": now, "reason": reason, "undone": None, **extra}
    data["merges"].append(entry)
    return entry


def merge_ideas(data: dict, keep: str, drop: str, by: str = "you", now: float | None = None, reason: str = "") -> dict:
    now = time.time() if now is None else now
    keep, drop = resolve(data, keep), resolve(data, drop)
    if keep == drop or keep not in data["ideas"] or drop not in data["ideas"]:
        raise ValueError("merge needs two different ideas in the map")
    kept, gone = data["ideas"][keep], data["ideas"][drop]
    before = {"status": gone.get("status", "active"), "concepts": list(gone.get("concepts", [])),
              "kept_aliases": list(kept.get("aliases", [])), "kept_concepts": list(kept.get("concepts", []))}
    for alias in [gone["title"], *gone.get("aliases", [])]:
        if alias != kept["title"] and alias not in kept.setdefault("aliases", []):
            kept["aliases"].append(alias)
    for c in gone.get("concepts", []):
        if c not in kept.setdefault("concepts", []):
            kept["concepts"].append(c)
    gone["merged_into"], gone["status"], gone["modified"] = keep, "merged", now
    kept["modified"] = now
    return _record(data, "idea", keep, drop, by, now, reason, before=before)


def merge_concepts(data: dict, keep: str, drop: str, by: str = "you", now: float | None = None, reason: str = "") -> dict:
    now = time.time() if now is None else now
    keep, drop = resolve_concept(data, keep), resolve_concept(data, drop)
    if keep == drop or keep not in data["concepts"] or drop not in data["concepts"]:
        raise ValueError("merge needs two different concepts in the map")
    kept, gone = data["concepts"][keep], data["concepts"][drop]
    before = {"kept_aliases": list(kept["aliases"]), "kept_topics": list(kept["topics"]),
              "kept_subjects": list(kept.get("subjects", [])), "moved": []}
    for alias in [gone["title"], *gone["aliases"]]:
        if alias != kept["title"] and alias not in kept["aliases"]:
            kept["aliases"].append(alias)
    for t in gone["topics"]:
        if t not in kept["topics"]:
            kept["topics"].append(t)
    for s in gone.get("subjects", []):
        if s not in kept.setdefault("subjects", []):
            kept["subjects"].append(s)
    for idea in data["ideas"].values():
        if drop in idea.get("concepts", []):
            before["moved"].append([idea["id"], list(idea["concepts"])])
            idea["concepts"] = list(dict.fromkeys(keep if c == drop else c for c in idea["concepts"]))
    gone["merged_into"], gone["modified"], kept["modified"] = keep, now, now
    return _record(data, "concept", keep, drop, by, now, reason, before=before)


def unmerge(data: dict, merge_id: str, now: float | None = None) -> dict:
    """Undo one merge exactly: the redirect goes, and both sides get back what they had before it."""
    now = time.time() if now is None else now
    entry = next((m for m in data["merges"] if m["id"] == merge_id), None)
    if entry is None or entry.get("undone"):
        raise ValueError("no such merge, or already undone")
    before = entry.get("before", {})
    if entry["kind"] == "idea":
        kept, gone = data["ideas"][entry["kept"]], data["ideas"][entry["merged"]]
        gone.pop("merged_into", None)
        gone["status"], gone["concepts"] = before.get("status", "active"), before.get("concepts", gone.get("concepts", []))
        kept["aliases"], kept["concepts"] = before.get("kept_aliases", []), before.get("kept_concepts", [])
        gone["modified"] = kept["modified"] = now
    else:
        kept, gone = data["concepts"][entry["kept"]], data["concepts"][entry["merged"]]
        gone.pop("merged_into", None)
        kept["aliases"], kept["topics"] = before.get("kept_aliases", []), before.get("kept_topics", [])
        kept["subjects"] = before.get("kept_subjects", [])
        for idea_id, concepts in before.get("moved", []):
            if idea_id in data["ideas"]:
                data["ideas"][idea_id]["concepts"] = concepts
        gone["modified"] = kept["modified"] = now
    entry["undone"] = now
    return entry


def add_review(data: dict, kind: str, items: list[str], note: str = "", now: float = 0.0, **extra) -> str:
    key = _hid("r-", kind, *sorted(items))
    data["reviews"].setdefault(key, {"id": key, "kind": kind, "items": list(items), "note": note, "status": "open",
                                     "resolution": None, "created": now, **extra})
    return key


def resolve_review(data: dict, review_id: str, resolution: str, now: float | None = None) -> dict:
    """Close a review item. "merge" merges its two ideas (keeping the first); "keep" keeps them apart and is
    remembered, so the pair is not asked again; "restore" puts a set-aside idea back."""
    now = time.time() if now is None else now
    review = data["reviews"].get(review_id)
    if review is None:
        raise ValueError("no such review item")
    if resolution == "merge":
        if review["kind"] != "duplicate" or len(review["items"]) != 2:
            raise ValueError("only a duplicate pair can be merged")
        entry = merge_ideas(data, review["items"][0], review["items"][1], by="you", now=now, reason="review")
        review["merge"] = entry["id"]
    elif resolution == "restore":
        for idea_id in review["items"]:
            if data["ideas"].get(idea_id, {}).get("status") == "set_aside":
                data["ideas"][idea_id]["status"] = "active"
    elif resolution not in ("keep", "dismiss"):
        raise ValueError("resolution is merge, keep, restore or dismiss")
    review["status"], review["resolution"], review["resolved"] = "resolved", resolution, now
    return review


def edit(data: dict, op: str, target: str, value=None, now: float | None = None) -> dict:
    """The student's corrections. Each marks the field as set by "you", so no later organise pass changes it."""
    now = time.time() if now is None else now
    if op in ("rename_idea", "set_type", "move_idea"):
        item = data["ideas"].get(resolve(data, target))
        if item is None:
            raise ValueError("no such idea")
        if op == "rename_idea":
            title = str(value or "").strip()
            if not title:
                raise ValueError("a title cannot be empty")
            if item["title"] not in item.setdefault("aliases", []):
                item["aliases"].append(item["title"])
            item["title"], field = title, "title"
        elif op == "set_type":
            from gecko.core.canon.schema import idea_type
            kind = idea_type(value)
            if not kind:
                raise ValueError("unknown idea type")
            item["type"], field = kind, "type"
        else:
            concept = resolve_concept(data, str(value or ""))
            if concept not in data["concepts"]:
                raise ValueError("no such concept")
            item["concepts"], field = [concept], "concepts"
    elif op in ("rename_concept", "move_concept"):
        item = data["concepts"].get(resolve_concept(data, target))
        if item is None:
            raise ValueError("no such concept")
        if op == "rename_concept":
            title = str(value or "").strip()
            if not title:
                raise ValueError("a title cannot be empty")
            if item["title"] not in item["aliases"]:
                item["aliases"].append(item["title"])
            item["title"], field = title, "title"
        else:
            if value not in data["topics"]:
                raise ValueError("no such topic")
            item["topics"], field = [value], "topics"
    else:
        raise ValueError(f"unknown edit {op}")
    item.setdefault("by", {})[field] = "you"
    item["modified"] = now
    return item
