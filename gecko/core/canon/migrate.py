"""Bring the knowledge graph into the canonical map, safely (design doc, "Migration").

    sync(data, graph_view, now, migrating)  -> dict  graph ideas and chains mirrored into `data`, deterministically
    backup(data_dir)                        -> Path  copies of graph.json, knowledge.json, knowledge-map.json
    run(data_dir, dry_run, model)           -> dict  the whole migration, with its summary

    python -m gecko.core.canon.migrate --data evals/runs/playground-PROTOTYPE [--dry-run] [--organise]

Only knowledge-map.json is written. graph.json and knowledge.json are read, never changed. Rerunning is safe:
what is already in the map stays, a field the student edited is never touched, and each graph idea is added
once (its id is its claim's hash, so the old id is the new id). A graph idea that is gone (its lesson was
deleted) is archived in the map, not removed, and comes back if the graph holds it again. Chains become
reasoning steps; a chain that would close a prerequisite cycle is kept but flagged. Possible duplicates are
reported and queued for the student, never merged here.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from pathlib import Path
from typing import Any

from gecko.core.canon import naming, relations, resolve, store

MAP_FILE = "knowledge-map.json"
DUPLICATE_REPORT_MIN = 0.55


def _explain(data: dict, step_premises: list[str], conclusion: str) -> str:
    names = [data["ideas"][p]["title"] for p in step_premises if p in data["ideas"]]
    joined = " and ".join(names) if len(names) < 3 else ", ".join(names[:-1]) + " and " + names[-1]
    together = "together lead" if len(names) > 1 else "leads"
    return f"{joined} {together} to {data['ideas'][conclusion]['title']}, as the lesson argued it."


def sync(data: dict, graph_view: dict, now: float | None = None, migrating: bool = False) -> dict:
    now = time.time() if now is None else now
    report: dict[str, Any] = {"ideas_added": 0, "ideas_archived": 0, "ideas_restored": 0, "titles_cleaned": 0, "title_flags": 0,
              "steps_added": 0, "steps_flagged_cycle": 0, "steps_dropped": 0, "steps_archived": 0,
              "duplicate_candidates": [], "mapping": {}, "renamed": []}
    held = {i["id"]: i for i in graph_view.get("ideas", [])}
    for gid, g in held.items():
        idea = data["ideas"].get(gid)
        if idea is None:
            cleaned = naming.clean_title(g.get("name") or g.get("claim") or "")
            aliases = [n for n in [g.get("name", ""), *g.get("names", [])] if n and n != cleaned.title]
            data["ideas"][gid] = {"id": gid, "origin": "graph", "graph_id": gid, "pack": g.get("subject", ""),
                                  "title": cleaned.title, "aliases": list(dict.fromkeys(aliases)),
                                  "formula": cleaned.formula, "type": None, "assumptions": [], "objective": "",
                                  "concepts": [], "status": "active", "flags": cleaned.flags, "by": {},
                                  "created": now, "modified": now}
            report["ideas_added"] += 1
            report["mapping"][gid] = gid
            if cleaned.changed:
                report["titles_cleaned"] += 1
                report["renamed"].append([g.get("name", ""), cleaned.title])
            report["title_flags"] += bool(cleaned.flags)
        elif idea.get("status") == "archived":
            idea["status"], idea["modified"] = "active", now
            idea.pop("archived_reason", None)
            report["ideas_restored"] += 1
    for idea in data["ideas"].values():
        if idea.get("origin") == "graph" and idea["graph_id"] not in held and idea.get("status") == "active":
            idea["status"], idea["archived_reason"], idea["modified"] = "archived", "no source holds it any more", now
            report["ideas_archived"] += 1
    chains = {c["id"]: c for c in graph_view.get("chains", [])}
    for step in data["steps"].values():
        if step.get("chain") and step["chain"] not in chains and step.get("status") != "archived":
            step["status"] = "archived"
            report["steps_archived"] += 1
    for cid, chain in chains.items():
        key = "step-" + cid
        if key in data["steps"]:
            if data["steps"][key].get("status") == "archived":
                data["steps"][key]["status"] = "extracted"
            continue
        premises = [store.resolve(data, p) for p in chain["premises"]]
        conclusion = store.resolve(data, chain["conclusion"])
        if conclusion not in data["ideas"] or any(p not in data["ideas"] for p in premises):
            report["steps_dropped"] += 1
            continue
        made, why = relations.add_step(data, conclusion, premises, "REQUIRES", _explain(data, premises, conclusion),
                                       list(chain.get("sources") or []), now=now, step_id=key, flag_cycles=True)
        if made and made in data["steps"]:
            data["steps"][made].setdefault("chain", cid)
        if why == "added":
            report["steps_added"] += 1
        elif why == "cycle-flagged":
            report["steps_flagged_cycle"] += 1
            store.add_review(data, "cycle", [conclusion, *premises], "this chain would make an idea its own "
                             "prerequisite", now)
        elif not made:
            report["steps_dropped"] += 1
    if migrating:
        active = [{"id": i["id"], "title": i["title"], "claim": (held.get(i["id"]) or {}).get("claim", i.get("claim", ""))}
                  for i in data["ideas"].values() if i.get("status") == "active"]
        seen = set()
        for idea in active:
            for other, score in resolve.shortlist(active, idea, k=2):
                pair = tuple(sorted((idea["id"], other)))
                if score >= DUPLICATE_REPORT_MIN and pair not in seen:
                    seen.add(pair)
                    report["duplicate_candidates"].append({"ideas": list(pair), "score": score,
                                                           "titles": [data["ideas"][p]["title"] for p in pair]})
                    store.add_review(data, "duplicate", list(pair), f"similar wording (overlap {score:.2f}); "
                                     "merge only if they test the same thing", now)
    report["relations_restating"] = relations.recheck(data, now)
    return report


def backup(data_dir: Path) -> Path:
    target = Path(data_dir) / "backups" / time.strftime("kg2-%Y%m%d-%H%M%S")
    target.mkdir(parents=True, exist_ok=True)
    for name in ("graph.json", "knowledge.json", MAP_FILE):
        if (Path(data_dir) / name).exists():
            shutil.copy2(Path(data_dir) / name, target / name)
    return target


def _graph_view(data_dir: Path) -> dict:
    path = Path(data_dir) / "graph.json"
    if not path.exists():
        return {"ideas": [], "chains": [], "sources": []}
    graph = json.loads(path.read_text(encoding="utf-8"))
    return {"ideas": list(graph.get("ideas", {}).values()), "chains": list(graph.get("chains", {}).values()),
            "sources": list(graph.get("sources", {}).values())}


def evidenced_ideas(data_dir: Path) -> set:
    """Graph ideas with any graded answer linked to them (through the graph's concept links)."""
    from gecko.core.graph import KnowledgeGraph
    from gecko.core.knowledge import KnowledgeRecord
    graph = KnowledgeGraph(Path(data_dir) / "graph.json")
    record = KnowledgeRecord(Path(data_dir) / "knowledge.json")
    return {i for i in graph.ideas_for((e["subject"], e["concept"]) for e in record.events()).values() if i}


def run(data_dir: Path, dry_run: bool = False, model=None, now: float | None = None) -> dict:
    data_dir = Path(data_dir)
    kmap = store.KnowledgeMap(data_dir / MAP_FILE)
    now = time.time() if now is None else now
    data = kmap.read()
    before = {k: len(v) for k, v in data.items() if isinstance(v, (dict, list))}
    report = sync(data, _graph_view(data_dir), now, migrating=True)
    report["cycles_found"] = relations.find_cycles(data)
    report["before"], report["after"] = before, {k: len(v) for k, v in data.items() if isinstance(v, (dict, list))}
    report["dry_run"] = dry_run
    if dry_run:
        return report
    report["backup"] = str(backup(data_dir))
    data["runs"].append({"at": now, "kind": "migrate", "added": report["ideas_added"]})
    kmap.write(data)
    if model is not None:
        from gecko.core.canon import organise
        graph_ideas = {i["id"]: i for i in _graph_view(data_dir)["ideas"]}
        report["organise"] = organise.organise(kmap, graph_ideas, model, evidenced_ideas(data_dir), migrating=True, now=now)
        report["consolidate"] = organise.consolidate(kmap, model, now)
    return report


def summary(report: dict) -> str:
    lines = [("DRY RUN: nothing written" if report.get("dry_run") else f"Written. Backup: {report.get('backup')}"),
             f"ideas added {report['ideas_added']}, archived {report['ideas_archived']}, restored {report['ideas_restored']}",
             f"titles cleaned {report['titles_cleaned']}, still flagged {report['title_flags']}",
             f"reasoning steps added {report['steps_added']}, flagged as cycles {report['steps_flagged_cycle']}, "
             f"dropped (missing end) {report['steps_dropped']}",
             f"possible duplicates queued for review {len(report['duplicate_candidates'])}",
             f"prerequisite cycles in the map {len(report['cycles_found'])}"]
    for old, new in report["renamed"][:15]:
        lines.append(f"  renamed: {old!r} -> {new!r}")
    if report.get("organise"):
        lines.append(f"organise: {json.dumps(report['organise'])}")
        lines.append(f"consolidate: {json.dumps(report['consolidate'])}")
    lines.append("Rollback: switch GECKO_KNOWLEDGE_V2 off, or delete knowledge-map.json, or copy the backup back.")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--data", required=True, help="the folder holding graph.json and knowledge.json")
    parser.add_argument("--dry-run", action="store_true", help="report what would change; write nothing")
    parser.add_argument("--organise", action="store_true", help="then organise with the model (DEEPSEEK_API_KEY)")
    args = parser.parse_args(argv)
    model = None
    if args.organise and not args.dry_run:
        from gecko.core.model import DeepSeekModel
        model = DeepSeekModel()
    report = run(Path(args.data), dry_run=args.dry_run, model=model)
    print(summary(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
