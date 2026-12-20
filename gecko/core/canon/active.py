"""Opt-in curriculum projection. Approval installs a separate index without touching evidence."""
import argparse
import hashlib
import json
from pathlib import Path

from gecko.core import guard
from gecko.core.canon import curriculum, refinement, revision
from gecko.core.session import SessionState

FILENAME = "curriculum.json"


def signature(idea, claim):
    fields = [idea.get(k) for k in ("title", "concepts", "type", "assumptions", "formula", "objective")]
    return hashlib.sha256(json.dumps([*fields, claim], sort_keys=True).encode()).hexdigest()


def compact(groups):
    return [dict(id=g["anchor"], title=g["display_title"], objective=g["objective"], criterion=g["criterion"],
                 subject=g["subject"], ids=[i["id"] for i in g["ideas"]],
                 support=[groups[n]["anchor"] for n in g["support"]]) for g in groups]


def install(folder, baseline, plan, approved):
    def read(path):
        return json.loads(path.read_text(encoding="utf-8-sig"))

    data, graph = read(folder / "knowledge-map.json"), read(folder / "graph.json")
    groups = revision.revise(data, graph, read(baseline), read(plan))
    if groups != read(approved):
        raise ValueError("The approved draft differs from the regenerated review")
    fingerprints = {i["id"]: signature(data["ideas"][i["id"]], i["claim"]) for g in groups for i in g["ideas"]}
    result = dict(version=1, tasks=compact(groups), fingerprints=fingerprints)
    path = folder / FILENAME
    if path.exists() and read(path) == result:
        return
    with path.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)


def additions(snapshot, keys):
    """Draft only unseen records. Established objectives never absorb unapproved additions."""
    if not keys:
        return []
    data = {**snapshot.data, "ideas": {k: i for k, i in snapshot.visible.items() if k in keys}}
    graph = {"ideas": snapshot.graph}
    initial = curriculum.generate(data, graph)
    refined = refinement.refine(data, initial)
    return [dict(t, proposed=True) for t in compact(revision.revise(data, graph, refined))]


def project(snapshot, folder, pack_for):
    path = folder / FILENAME
    if not path.exists():
        return []
    saved = json.loads(path.read_text(encoding="utf-8"))
    if saved["version"] != 1:
        return []
    stamps = saved["fingerprints"]
    current = {k: signature(v, snapshot.claim(k)) for k, v in snapshot.visible.items()}
    tasks = [t for t in saved["tasks"] if all(k in current and current[k] == stamps[k] for k in t["ids"])]
    covered = {k for t in tasks for k in t["ids"]}
    tasks.extend(additions(snapshot, current.keys() - covered))
    result = []
    for task in tasks:
        subject = task["subject"]
        state = SessionState(id="curriculum", mode="learn", role="teacher", subject=subject, view={})
        text = "\n".join(task[k] for k in ("title", "objective", "criterion", "subject"))
        if guard.review("teach", {"text": text}, state, pack_for(subject)) is None:
            result.append(task)
    return result


def for_path(snapshot, tasks, steps):
    goals = {s["id"] for s in steps if s["goal"]}
    available = {t["id"]: t for t in tasks}
    main = [t for t in tasks if goals.intersection(t["ids"])]
    children = {k for t in main for k in t["support"] if k in available}

    def view(task):
        return {**task, "ideas": [snapshot.idea_brief(k) for k in task["ids"]]}

    return [{**view(t), "support": [view(available[k]) for k in t["support"] if k in available]}
            for t in main if t["id"] not in children]


def roadmap(snapshot, tasks):
    """Summarise guarded tasks and count distinct IDs without exposing lesson or answer text."""
    ids = {t["id"] for t in tasks}
    children = {k for t in tasks for k in t["support"] if k in ids}
    assigned = set()
    rows = []
    for task in tasks:
        keys = task["ids"]
        assigned.update(keys)
        rows.append({
            "id": task["id"], "title": task["title"], "subject": task["subject"],
            "concept": snapshot.concept_of[keys[0]][0], "count": len(keys),
            "support": [k for k in task["support"] if k in ids],
            "suggested": bool(task.get("proposed")),
        })
    return {
        "ideas": len(snapshot.visible), "concepts": len(snapshot.members), "assigned": len(assigned),
        "classified": sum(bool(i.get("type")) for i in snapshot.visible.values()),
        "duplicates": sum(r["kind"] == "duplicate" and r["status"] == "open"
                          for r in snapshot.data["reviews"].values()),
        "main": len(rows) - len(children), "support": len(children), "tasks": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("folder", "baseline", "plan", "approved"):
        parser.add_argument(field, type=Path)
    install(**vars(parser.parse_args()))
