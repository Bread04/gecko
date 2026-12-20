"""The canonical layer as the app uses it: one object over the data folder (design doc, "Views and navigation").

    KnowledgeService(data_dir, graph, record, titles)
      .snapshot()                      the map, graph and evidence joined; cached until a file changes (or 60 s)
      .read(kind, query)               hierarchy | roadmap | concept | idea | path | weakness | reasoning | search | next
      .change(kind, body)              edit | review | unmerge | merge  (the student's corrections)
      .sync()                          mirror the graph into the map (code only, cheap, idempotent)
      .organise(model, migrating)      sync, then organise pending ideas and consolidate concepts (model)

Reads never write. Every change goes through store.KnowledgeMap.change (one atomic write) and clears the cache.
"""
from __future__ import annotations

import time
from pathlib import Path

from gecko.core.canon import active, migrate, naming, organise, queries, resolve, store


class KnowledgeService:
    def __init__(self, data_dir: Path, graph, record, titles=lambda: {}, *, curriculum_pack=None):
        self.dir = Path(data_dir)
        self.graph, self.record, self.titles = graph, record, titles
        self.kmap = store.KnowledgeMap(self.dir / migrate.MAP_FILE)
        self._cache: tuple | None = None
        self.curriculum_pack = curriculum_pack
        self._curriculum: tuple | None = None

    def _stamp(self) -> tuple:
        files = (self.graph.path, self.record.path, self.kmap.path)
        return tuple(p.stat().st_mtime_ns if p.exists() else 0 for p in files)

    def snapshot(self, now: float | None = None) -> queries.Snapshot:
        now = time.time() if now is None else now
        stamp = self._stamp()
        if self._cache and self._cache[0] == stamp and now - self._cache[1] < 60:
            return self._cache[2]
        events = self.record.events()
        links = self.graph.ideas_for((e.get("subject", ""), e.get("concept", "")) for e in events)  # one file read
        snap = queries.Snapshot(self.kmap.read(), self.graph.view(), events, lambda s, c: links.get((s, c)),
                                self.titles(), now)
        self._cache = (stamp, now, snap)
        return snap

    def _tasks(self, snapshot):
        if not self.curriculum_pack:
            return []
        try:
            stamp = (self.dir / active.FILENAME).stat().st_mtime_ns
            cache = self._curriculum
            if not cache or cache[0] is not snapshot or cache[1] != stamp:
                cache = (snapshot, stamp, active.project(snapshot, self.dir, self.curriculum_pack))
                self._curriculum = cache
            return cache[2]
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            return []

    def read(self, kind: str, query: dict) -> dict:
        s = self.snapshot()
        target = query.get("id", "")
        if kind == "hierarchy":
            out = queries.hierarchy(s)
            out["organised"] = bool(s.data["organised"])
            out["exists"] = self.kmap.exists()
            out["next"] = queries.recommendations(s)
            out["labels"] = queries.labels()
            return out
        if kind == "concept":
            return queries.concept_detail(s, target)
        if kind == "idea":
            return queries.idea_detail(s, target)
        if kind == "roadmap":
            return active.roadmap(s, self._tasks(s))
        if kind == "path":
            out = queries.learning_path(s, target)
            if self.curriculum_pack:
                try:
                    out["objectives"] = active.for_path(s, self._tasks(s), out["steps"])
                except (KeyError, TypeError, IndexError):
                    out["objectives"] = []
            return out
        if kind == "weakness":
            return queries.weakness(s, target)
        if kind == "reasoning":
            return queries.reasoning(s, target)
        if kind == "chains":
            return queries.chains(s, query.get("q", ""))
        if kind == "search":
            return queries.search_page(s, query.get("q", ""))
        if kind == "next":  # the review queue asks for more than the hierarchy's first few
            if query.get("scope") == "queue":
                return {"next": queries.recommendations(s, len(s.visible))}
            limit = max(1, min(int(query.get("limit") or 8), 300)) if str(query.get("limit") or "8").isdigit() else 8
            return {"next": queries.recommendations(s, limit)}
        if kind == "reviews":
            data = s.data
            items = [self._review_view(s, r) for r in data["reviews"].values() if r["status"] == "open"]
            # The student decides what only they can: is this the same idea? Gecko's own checks (a type it did not
            # recognise, a title it rewrote, a split it made) are listed apart and can be accepted together.
            items.sort(key=lambda r: (not r["exact"], r["group"] != "decide", -r["score"], r["created"]))
            merges = [m for m in data["merges"] if not m.get("undone")][-30:]
            return {"reviews": items, "merges": merges,
                    "decide": sum(r["group"] == "decide" for r in items),
                    "checks": sum(r["group"] == "check" for r in items),
                    "exact": [r["id"] for r in items if r["exact"]]}
        raise KeyError(f"unknown view {kind}")

    @staticmethod
    def _review_view(s: queries.Snapshot, r: dict) -> dict:
        data = s.data
        ideas = [data["ideas"][i] for i in r["items"] if i in data["ideas"]]
        out = {**r, "titles": [x["title"] for x in ideas],
               "claims": [s.claim(x["id"]) for x in ideas],
               "places": [", ".join(s.concept_title(c) for c in s.concept_of.get(x["id"], [])) for x in ideas],
               "group": "decide" if r["kind"] in ("duplicate", "set_aside", "cycle") else "check",
               "score": float(r.get("score") or 0), "exact": False}
        if r["kind"] == "duplicate" and len(ideas) == 2:
            a, b = ideas
            out["score"] = round(resolve.similarity({**a, "claim": s.claim(a["id"])}, {**b, "claim": s.claim(b["id"])}), 3)
            out["exact"] = (naming.alias_key(a["title"]) == naming.alias_key(b["title"])
                            and set(s.concept_of.get(a["id"], [])) == set(s.concept_of.get(b["id"], []))
                            and a.get("type") == b.get("type")
                            and resolve._assumptions(a) == resolve._assumptions(b)
                            and not a.get("misconception") and not b.get("misconception")
                            and a.get("status") == b.get("status") == "active")
        return out

    def change(self, kind: str, body: dict) -> dict:
        with self.kmap.change() as data:
            if kind == "edit":
                out = store.edit(data, body.get("op", ""), body.get("target", ""), body.get("value"))
            elif kind == "review":
                out = store.resolve_review(data, body.get("id", ""), body.get("resolution", ""))
            elif kind == "review_all":  # one decision for many items, each kept reversible (merges can be undone)
                ids = [str(i) for i in body.get("ids") or []][:200]
                out = {"resolved": [store.resolve_review(data, i, body.get("resolution", ""))["id"] for i in ids
                                    if data["reviews"].get(i, {}).get("status") == "open"]}
            elif kind == "unmerge":
                out = store.unmerge(data, body.get("id", ""))
            elif kind == "merge":
                out = store.merge_ideas(data, body.get("keep", ""), body.get("drop", ""), by="you", reason="by hand")
            else:
                raise KeyError(f"unknown change {kind}")
        self._cache = None
        return out

    def sync(self, migrating: bool = False) -> dict:
        with self.kmap.change() as data:
            report = migrate.sync(data, self.graph.view(), time.time(), migrating)
        self._cache = None
        return report

    def organise(self, model, migrating: bool = False) -> dict:
        """Sync, then organise what is pending. A first run is a migration: backup, and no automatic merges."""
        if migrating or not self.kmap.exists():
            report = migrate.run(self.dir, model=model)
        else:
            report = {"sync": self.sync()}
            graph_ideas = {i["id"]: i for i in self.graph.view()["ideas"]}
            evidenced = migrate.evidenced_ideas(self.dir)
            report["organise"] = organise.organise(self.kmap, graph_ideas, model, evidenced)
            report["consolidate"] = organise.consolidate(self.kmap, model)
        self._cache = None
        return report
