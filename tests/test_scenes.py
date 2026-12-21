"""R7b teaching scenes: the Teacher fills a template spec, the maths pack computes every value (ADR 0016)."""
import copy
import json

import pytest

from gecko.core.guard import review
from gecko.core.model import ToolCall
from gecko.core.session import SessionState
from gecko.core.tutor import GeckoTutor
from gecko.packs.maths import MathsPack
from scripted_model import ScriptedModel
from test_teaching_cycle import PLAN, page

BEATS = ["Two arrows: u and v.", "Scale them.", "Add them. The gold arrow goes from start to finish.",
         "Predict: choose a and b so that w lands on the ring."]
SLICE_BEATS = ["Here is a saddle. Turn it.", "Hold y fixed. Slice.", "The cut is a curve. Move the point.",
               "Predict: where along the slice is the slope zero?"]


def vectors(**changes):
    spec = dict(kind="vector_sum", title="Scale two arrows. Add them.", u=[2, 0.5], v=[-0.5, 1.5],
                target=[2.75, 1.5], beats=BEATS)
    spec.update(changes)
    return spec


def saddle(**changes):
    spec = dict(kind="surface_slice", title="Slice a saddle.", z="(x**2 - y**2)/2", hold="y", at=0,
                beats=SLICE_BEATS)
    spec.update(changes)
    return spec


def scenes():
    return MathsPack(scenes=True)


# ---------------------------------------------------------------- vector_sum

def test_vector_sum_solves_the_target_exactly():
    scene = scenes().lesson_visual(vectors())
    assert scene["kind"] == "vector_sum"
    assert scene["answer"] == {"a": 1.5, "b": 0.5}  # 1.5·(2, 0.5) + 0.5·(−0.5, 1.5) = (2.75, 1.5)
    assert scene["u"] == [2.0, 0.5] and scene["v"] == [-0.5, 1.5] and scene["target"] == [2.75, 1.5]
    assert scene["beats"] == BEATS
    assert "a = 1.5" in scene["answer_text"] and "b = 0.5" in scene["answer_text"]  # shown after the check, so guarded
    lo, hi = scene["slider"]["min"], scene["slider"]["max"]
    assert lo <= 1.5 <= hi and lo <= 0.5 <= hi


@pytest.mark.parametrize("change, why", [
    (dict(v=[1, 0.25]), "parallel"),                   # u and v point the same way: no unique a, b
    (dict(target=[30, 30]), "reach"),               # needs a, b far outside the sliders
    (dict(u=[0, 0]), "zero"),
    (dict(u=[2, "1; drop"]), "number"),
    (dict(beats=BEATS[:3]), "4"),
    (dict(beats=BEATS[:3] + [""]), "4"),
    (dict(title="x" * 200), "title"),
    (dict(html="<script>alert(1)</script>"), "html"),  # only the template's own fields
])
def test_vector_sum_refuses_a_spec_it_cannot_verify(change, why):
    with pytest.raises(ValueError, match=why):
        scenes().lesson_visual(vectors(**change))


# ---------------------------------------------------------------- surface_slice

def test_surface_slice_computes_the_surface_the_cut_and_every_slope():
    scene = scenes().lesson_visual(saddle())
    assert scene["kind"] == "surface_slice"
    xs, zs, slopes = scene["slice"]["x"], scene["slice"]["z"], scene["slice"]["slope"]
    assert len(xs) == len(zs) == len(slopes) == 81 and xs[0] == -2 and xs[-1] == 2
    for x, z, s in zip(xs, zs, slopes):
        assert z == pytest.approx(x * x / 2, abs=1e-9)   # the cut at y = 0
        assert s == pytest.approx(x, abs=1e-9)           # ∂z/∂x = x
    grid = scene["grid"]
    assert len(grid["z"]) == 17 and all(len(row) == 17 for row in grid["z"])
    assert grid["z"][0][8] == pytest.approx((0 - 4) / 2)  # row = y index, column = x index: (x=0, y=−2)
    assert scene["answer"] == {"x": 0.0}
    assert "\\partial" in scene["formula"]["derivative"] and scene["formula"]["surface"]
    assert "x = 0" in scene["answer_text"]


def test_surface_slice_holds_y_at_the_chosen_value():
    scene = scenes().lesson_visual(saddle(z="x**2 - 2*x + y", at=1))
    assert scene["answer"] == {"x": 1.0}
    assert scene["slice"]["z"][scene["slice"]["x"].index(0)] == pytest.approx(1.0)  # z(0, 1) = 1


@pytest.mark.parametrize("change, why", [
    (dict(z="__import__('os').system('echo hi')"), "only"),  # never evaluated as code
    (dict(z="x.__class__"), "only"),
    (dict(z="exp(x) + y"), "flat"),        # the slope e^x is never zero
    (dict(z="x**3 - 3*x"), "flat"),         # zero at x = ±1: the prediction needs one answer
    (dict(z="1/x"), "finite"),
    (dict(z="x*w"), "only"),
    (dict(hold="x"), "hold"),
    (dict(at=5), "at"),
    (dict(beats=SLICE_BEATS[:2]), "4"),
])
def test_surface_slice_refuses_a_spec_it_cannot_verify(change, why):
    with pytest.raises(ValueError, match=why):
        scenes().lesson_visual(saddle(**change))


# ---------------------------------------------------------------- the switch and the tutor

def test_scenes_are_off_unless_switched_on(monkeypatch):
    monkeypatch.delenv("GECKO_SCENES", raising=False)
    assert MathsPack().scene_kinds == ()
    with pytest.raises(ValueError):
        MathsPack().lesson_visual(vectors())
    monkeypatch.setenv("GECKO_SCENES", "1")
    assert set(MathsPack().scene_kinds) == {"vector_sum", "surface_slice"}


def test_the_teacher_is_offered_scenes_only_when_they_are_on(tmp_path):
    on = GeckoTutor(ScriptedModel([]), tmp_path / "on", packs={"maths": MathsPack(scenes=True)})
    off = GeckoTutor(ScriptedModel([]), tmp_path / "off", packs={"maths": MathsPack(scenes=False)})
    tools, prompt = on._setup("teacher", on.packs["maths"], "s")
    visual = tools.tools["teach"].parameters["properties"]["visual"]
    assert {"vector_sum", "surface_slice"} <= set(visual["properties"]["kind"]["enum"])
    assert {"u", "v", "target", "z", "hold", "at", "beats", "title"} <= set(visual["properties"])
    assert "surface_slice" in prompt
    tools, prompt = off._setup("teacher", off.packs["maths"], "s")
    assert tools.tools["teach"].parameters["properties"]["visual"]["properties"]["kind"]["enum"] == ["die_mean"]
    assert "surface_slice" not in prompt


def _teach(tutor, pack, sid, args):
    toolbox, _ = tutor._setup("teacher", pack, sid)
    tutor._blocks = 0
    state = tutor.store.load(sid)
    return tutor._run(state, toolbox, pack, ToolCall("v", "teach", json.dumps(args)), []), state


def _lesson(tmp_path, pack):
    tutor = GeckoTutor(ScriptedModel([]), tmp_path, packs={"maths": pack})
    state = SessionState(id="scene", mode="learn", role="teacher", subject="maths", view={},
                         plan=copy.deepcopy(PLAN), pages=[])
    state.cycle = None
    tutor.store.save(state)
    return tutor


def test_a_lesson_page_carries_the_computed_scene(tmp_path):
    pack = scenes()
    tutor = _lesson(tmp_path, pack)
    args = page(visual=saddle())[1]
    result, state = _teach(tutor, pack, "scene", args)
    assert not str(result).startswith(("REFUSED", "BLOCKED", "ERROR")), result
    shown = state.pages[-1]["visual"]  # the page as the student sees it, kept with the lesson
    assert shown["kind"] == "surface_slice" and len(shown["slice"]["slope"]) == 81  # computed, not the spec


def test_a_scene_the_pack_cannot_verify_goes_back_to_the_teacher(tmp_path):
    pack = scenes()
    tutor = _lesson(tmp_path, pack)
    result, _ = _teach(tutor, pack, "scene", page(visual=saddle(z="exp(x)"))[1])
    assert result.startswith("REFUSED") and "flat" in result


def test_scenes_are_refused_when_switched_off(tmp_path):
    pack = MathsPack(scenes=False)
    tutor = _lesson(tmp_path, pack)
    result, _ = _teach(tutor, pack, "scene", page(visual=saddle())[1])
    assert result.startswith(("REFUSED", "ERROR")) and "die_mean" in result


def test_a_scene_cannot_be_shown_in_a_detour():
    state = SessionState(id="d", mode="learn", role="teacher", subject="maths", view={}, parked={"mode": "guide"})
    assert review("teach", page(visual=scenes().lesson_visual(vectors()))[1], state, scenes())


def test_a_scene_that_reveals_the_open_problems_answer_is_blocked(tmp_path):
    pack = scenes()
    tutor = _lesson(tmp_path, pack)
    state = tutor.store.load("scene")
    state.solution = dict(values=[1.5], expressions=[], steps=[], verify="1.5")
    state.verified = True
    tutor.store.save(state)
    result, _ = _teach(tutor, pack, "scene", page(visual=vectors())[1])
    assert result.startswith("BLOCKED") and "1.5" in result  # the answer text "a = 1.5" is read like any text


def test_the_page_reviewer_reads_the_scene_in_words_not_its_tables():
    from gecko.core.page_review import reviewer_view
    view = reviewer_view(page(visual=scenes().lesson_visual(saddle()))[1], {})
    assert "Beat 4: Predict: where along the slice is the slope zero?" in view
    assert "slope of the slice is zero at x = 0" in view and "\\partial" in view
    assert "-1.95" not in view  # the 81-point slope table stays out of the reviewer's reading


def test_the_browser_fixture_matches_what_the_pack_builds():
    """tests/scenes.test.cjs draws these scenes; regenerate the file if a template's output changes."""
    from pathlib import Path
    from gecko.packs.maths_scenes import build
    saved = json.loads((Path(__file__).parent / "fixtures" / "scenes.json").read_text(encoding="utf-8"))
    assert saved == {"vector_sum": build(vectors()), "surface_slice": build(saddle())}


# ---------------------------------------------------------------- the nudge: code says when a scene fits
# A live session (2026-12-21) taught partial derivatives in ten pages and never used the optional scene.
# The pack names the scene that fits an idea; the first page on that idea without one goes back once.

SLICE_IDEA = {"id": "slice", "idea": "Fixing one variable slices surface",
              "says": "Holding $y$ fixed in $z=f(x,y)$ turns the surface into an ordinary curve.", "status": "now"}
PARTIAL_IDEA = {"id": "partial", "idea": "Partial derivative as slice slope",
                "says": "$\\partial f/\\partial x$ is the slope of the slice curve when $y$ is held constant.",
                "status": "goal"}
VECTOR_IDEA = {"id": "combo", "idea": "Linear combinations",
               "says": "Scaling two vectors and adding them reaches new vectors.", "status": "now"}
PROBABILITY_IDEA = {"id": "restrict", "idea": "Conditioning narrows the group",
                    "says": "When we condition on an event, we count inside the smaller group.", "status": "now"}


@pytest.mark.parametrize("idea, kind", [
    (SLICE_IDEA, "surface_slice"), (PARTIAL_IDEA, "surface_slice"),
    (VECTOR_IDEA, "vector_sum"), (PROBABILITY_IDEA, None), (PLAN["nodes"][1], None)])
def test_the_pack_names_the_scene_that_fits_an_idea(idea, kind):
    assert scenes().scene_for(idea) == kind


def test_no_scene_fits_when_scenes_are_off():
    assert MathsPack(scenes=False).scene_for(PARTIAL_IDEA) is None


def _on(tmp_path, idea, **state_changes):
    pack = scenes()
    tutor = GeckoTutor(ScriptedModel([]), tmp_path, packs={"maths": pack})
    plan = copy.deepcopy(PLAN)
    plan["nodes"][1] = dict(idea)
    state = SessionState(id="nudge", mode="learn", role="teacher", subject="maths", view={}, plan=plan,
                         pages=[], **state_changes)
    toolbox, _ = tutor._setup("teacher", pack, state.id)
    tutor._blocks = 0
    send = lambda args: tutor._run(state, toolbox, pack, ToolCall("v", "teach", json.dumps(args)), [])
    return send, state


def test_a_page_on_a_scene_idea_without_a_scene_goes_back_once(tmp_path):
    send, state = _on(tmp_path, SLICE_IDEA)
    first = send(page(node="slice")[1])
    assert first.startswith("REFUSED") and "surface_slice" in first
    second = send(page(node="slice")[1])  # the Teacher may still judge words better: it is a nudge, once
    assert not second.startswith(("REFUSED", "BLOCKED", "ERROR")), second
    assert state.pages and "visual" not in state.pages[-1]


def test_a_page_on_a_scene_idea_with_its_scene_is_not_sent_back(tmp_path):
    send, state = _on(tmp_path, SLICE_IDEA)
    result = send(page(node="slice", visual=saddle())[1])
    assert not result.startswith(("REFUSED", "BLOCKED", "ERROR")), result
    assert state.pages[-1]["visual"]["kind"] == "surface_slice"


def test_an_idea_no_scene_fits_is_never_sent_back(tmp_path):
    send, _ = _on(tmp_path, PROBABILITY_IDEA)
    result = send(page(node="restrict")[1])
    assert not result.startswith(("REFUSED", "BLOCKED", "ERROR")), result


def test_no_nudge_in_a_detour(tmp_path):  # scenes are blocked in a detour, so asking for one would loop
    send, _ = _on(tmp_path, SLICE_IDEA, parked={"mode": "guide", "role": "guide"})
    result = send(page(node="slice")[1])
    assert "surface_slice" not in result
