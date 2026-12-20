import json

import pytest

from gecko.core.canon import active, curriculum, refinement, revision
from gecko.core.canon.service import KnowledgeService
from test_canon import STATS, World, placed


def setup_path(folder):
    world = World(folder)
    a = world.idea("Shared background", "The archive contains letters.")
    b = world.idea("Main point", "The writer describes a journey.")
    world.sync()
    world.organise({"ideas": [placed(a, "Read a letter", "Archive"), placed(b, "Interpret an account", "Journey")],
                    "concepts": [{"title": name, **STATS} for name in ("Archive", "Journey")], "relations": []})
    graph = json.loads(world.graph.path.read_text(encoding="utf-8"))
    data = world.kmap.read()
    baseline = refinement.refine(data, curriculum.generate(data, graph))
    specs = [dict(ids=[a], title="Background", objective="Identify a letter", criterion="Name the writer",
                  reason="Used here", support_for=[b]),
             dict(ids=[b], title="Main", objective="Interpret a journey", criterion="Quote the source",
                  reason="One task")]
    approved = revision.revise(data, graph, baseline, specs)
    paths = [folder / name for name in ["base", "plan", "approved"]]
    for path, obj in zip(paths, (baseline, specs, approved), strict=True):
        path.write_text(json.dumps(obj))
    return world, a, b, paths


def test_install_is_exact_and_reversible(tmp_path):
    w, a, b, paths = setup_path(tmp_path)
    service = KnowledgeService(tmp_path, w.graph, w.record, curriculum_pack=lambda _: None)
    old = service.read("path", {"id": b})
    before = {p: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    active.install(tmp_path, *paths)
    active.install(tmp_path, *paths)
    assert all(p.read_bytes() == content for p, content in before.items())
    path = service.read("path", {"id": b})
    assert path["steps"] == old["steps"]
    task, = path["objectives"]
    assert task["title"] == "Main" and task["support"][0]["ids"] == [a]
    assert task["ideas"][0]["state"] == "UNCHECKED"
    assert service.read("path", {"id": a})["objectives"][0]["title"] == "Background"
    assert "objectives" not in KnowledgeService(tmp_path, w.graph, w.record).read("path", {"id": b})
    (tmp_path / active.FILENAME).write_text("bad file")
    assert service.read("path", {"id": b})["steps"] == old["steps"]


def test_refuse_unapproved_or_existing_file(tmp_path):
    _, _, _, paths = setup_path(tmp_path)
    saved = tmp_path / active.FILENAME
    saved.write_text("{}")
    with pytest.raises(FileExistsError):
        active.install(tmp_path, *paths)
    paths[-1].write_text("[]")
    with pytest.raises(ValueError, match="differs"):
        active.install(tmp_path, *paths)
    assert saved.read_text() == "{}"


def test_new_subject_draft_preserves_approval_and_respects_guard(tmp_path, monkeypatch):
    w, a, b, paths = setup_path(tmp_path)
    active.install(tmp_path, *paths)
    before = (tmp_path / active.FILENAME).read_bytes()
    new = w.idea("Colour", "Yellow and blue are two colours.", subject="Painting")
    w.sync()
    svc = KnowledgeService(tmp_path, w.graph, w.record, curriculum_pack=lambda _: None)
    assert svc.read("path", {"id": new})["objectives"][0]["proposed"]
    assert svc.read("path", {"id": b})["objectives"][0]["title"] == "Main"
    assert (tmp_path / active.FILENAME).read_bytes() == before
    monkeypatch.setattr(active.guard, "review", lambda *args: "blocked")
    assert active.project(w.snap(), tmp_path, lambda _: None) == []


def test_changed_member_cannot_reuse_old_criterion(tmp_path):
    w, a, b, paths = setup_path(tmp_path)
    active.install(tmp_path, *paths)
    with w.kmap.change() as data:
        data["ideas"][b]["title"] = "A different title"
    tasks = active.project(w.snap(), tmp_path, lambda _: None)
    assert not any(t["criterion"] == "Quote the source" for t in tasks)
    assert any(b in t["ids"] and t["proposed"] for t in tasks)


def test_roadmap_reports_live_tasks_without_private_material(tmp_path):
    world, a, b, paths = setup_path(tmp_path)
    active.install(tmp_path, *paths)
    svc = KnowledgeService(tmp_path, world.graph, world.record, curriculum_pack=lambda _: None)
    before = {p: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    overview = svc.read("roadmap", {})
    assert overview["main"] == overview["support"] == 1
    assert overview["ideas"] == overview["assigned"] == 2
    assert overview["concepts"] == 2
    item = next(t for t in overview["tasks"] if t["id"] == b)
    assert item["support"] == [a] and not item["suggested"]
    assert svc.read("path", {"id": item["concept"]})["objectives"][0]["id"] == b
    assert "Quote the source" not in json.dumps(overview)
    assert all(p.read_bytes() == content for p, content in before.items())
    disabled = KnowledgeService(tmp_path, world.graph, world.record).read("roadmap", {})
    assert disabled["tasks"] == [] and disabled["assigned"] == 0 and disabled["ideas"] == 2
