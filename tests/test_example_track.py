"""The running example's track and the chapter it belongs to (ADR 0009).

The first lesson map gives the running example a track: the questions it answers in turn, from what the student
holds to the goal. Every page names the stage it develops. Code refuses a page that goes back to a finished stage
or jumps ahead, so each use of the example adds something new. A stage finishes when the check on its page passes.
A chapter keeps the example, the story and the finished stages between sessions on the same notes, so a returning
student picks up where they stopped instead of starting the story again.
"""
from gecko.core import lesson
from gecko.core.chapters import Chapters
from gecko.core.tutor import GeckoTutor
from scripted_model import ScriptedModel, reply
from test_teaching_cycle import (BRIDGE, CASE_G, DONE, LEARN, PLAN, SAY, TRACK, _taught_map, check, lesson as
                                 start_lesson, make, page, probe, results)

THREE = TRACK + [{"id": "speed", "asks": "How fast is sin(3x) changing at x = 0?"}]


def refusals(tutor, s) -> list[str]:
    return [r for r in results(tutor, s) if r.startswith(("ERROR", "REFUSED"))]


def map_error(tmp_path, bad) -> str:
    tutor, model = make(tmp_path, reply(DONE), reply(("plan", bad)), reply(("plan", PLAN), SAY))
    tutor.open(LEARN).send(None)
    return model.tool_results()[1]


# ---------------------------------------------------------------- the track on the map

def test_the_first_map_gives_the_running_example_a_track(tmp_path):
    no_track = {k: v for k, v in PLAN.items() if k != "track"}
    assert "track" in map_error(tmp_path, no_track)


def test_each_stage_of_the_track_asks_a_question():
    bad = {**PLAN, "track": [TRACK[0], {"id": "rate", "asks": " "}]}
    assert "asks" in lesson.bad_track(bad, None, [])
    twice = {**PLAN, "track": [TRACK[0], dict(TRACK[0])]}
    assert "twice" in lesson.bad_track(twice, None, [])
    assert lesson.bad_track(PLAN, None, []) is None


def test_a_later_map_keeps_the_track_it_does_not_repeat(tmp_path):
    tutor, model, s = start_lesson(tmp_path, reply(("plan", _taught_map("now")), page(), check()))
    s.send("ok")
    assert tutor.store.load(s.id).plan["track"] == TRACK


def test_a_finished_stage_stays_on_the_track_as_it_was():
    dropped = {**PLAN, "track": TRACK[1:]}
    assert "finished" in lesson.bad_track(dropped, PLAN, ["build"])
    reworded = {**PLAN, "track": [{"id": "build", "asks": "Something else?"}, TRACK[1]]}
    assert "finished" in lesson.bad_track(reworded, PLAN, ["build"])
    longer = {**PLAN, "track": TRACK + [THREE[2]]}
    assert lesson.bad_track(longer, PLAN, ["build"]) is None


# ---------------------------------------------------------------- each page moves the example on

def test_a_page_names_the_stage_it_develops():
    assert "stage" in lesson.bad_stage({"node": "c"}, TRACK, [])
    assert "not on the track" in lesson.bad_stage({"stage": "nowhere"}, TRACK, [])


def test_a_page_cannot_go_back_to_a_finished_stage():
    assert "finished" in lesson.bad_stage({"stage": "build"}, TRACK, ["build"])
    assert lesson.bad_stage({"stage": "rate"}, TRACK, ["build"]) is None


def test_a_page_develops_the_current_stage_or_the_next_one():
    assert lesson.bad_stage({"stage": "build"}, THREE, []) is None
    assert lesson.bad_stage({"stage": "rate"}, THREE, []) is None
    assert "jumps ahead" in lesson.bad_stage({"stage": "speed"}, THREE, [])


def test_when_every_stage_is_finished_the_track_is_extended_first():
    assert "extend" in lesson.bad_stage({"stage": "rate"}, TRACK, ["build", "rate"])


def test_a_page_without_its_stage_is_sent_back(tmp_path):
    tutor, model, s = start_lesson(tmp_path, reply(page(stage=None), check()), reply(page(), check()))
    msg = s.send("ok")
    assert msg.lesson["stage"] == "build"
    assert any("stage" in r for r in refusals(tutor, s))


def test_a_stage_finishes_when_the_check_on_its_page_passes(tmp_path):
    tutor, model, s = start_lesson(tmp_path, reply(page(), check()))
    s.send("ok")
    assert tutor.store.load(s.id).stages_done == []
    s.send("Answer: sin(x^2) (confidence 80%) My thinking: x^2 goes inside sin")
    assert tutor.store.load(s.id).stages_done == ["build"]


def test_a_missed_check_leaves_its_stage_open(tmp_path):
    tutor, model, s = start_lesson(tmp_path, reply(page(), check()))
    s.send("ok")
    s.send("Answer: sin x + x^2 (confidence 50%)")
    assert tutor.store.load(s.id).stages_done == []


def test_the_next_idea_cannot_redo_the_finished_stage(tmp_path):
    tutor, model, s = start_lesson(
        tmp_path, reply(page(), check()),
        reply(("plan", _taught_map()), page("g", stage="build", bridge=BRIDGE), check("g", choices=CASE_G)),
        reply(page("g", bridge=BRIDGE), check("g", choices=CASE_G)))
    s.send("ok")
    msg = s.send("Answer: sin(x^2) (confidence 80%) My thinking: x^2 goes inside sin")
    assert msg.lesson["node"] == "g" and msg.lesson["stage"] == "rate"
    assert any("finished" in r for r in refusals(tutor, s))


# ---------------------------------------------------------------- a chapter carries across sessions

NOTES = {**LEARN, "notes": "1. A composite function feeds one function into another.\n2. The chain rule.",
         "learning_goal": {"outcome": "Differentiate sin(3x)", "success_check": "Differentiate sin(5x) alone"}}


def test_sessions_on_the_same_notes_share_a_chapter():
    assert Chapters.key(NOTES) == Chapters.key({**NOTES, "id": "other", "focus": "line 2"})
    assert Chapters.key(NOTES) != Chapters.key({**NOTES, "notes": "Different notes."})
    assert Chapters.key({**NOTES, "review_concept": "chain rule"}) is None
    assert Chapters.key({"kind": "guide", "subject": "maths", "problem": "x"}) is None


def test_a_chapter_keeps_the_example_and_every_finished_stage(tmp_path):
    tutor, model, s = start_lesson(tmp_path, reply(page(), check()))
    s.send("ok")
    s.send("Answer: sin(x^2) (confidence 80%) My thinking: x^2 goes inside sin")
    state = tutor.store.load(s.id)
    state.view["chapter_key"] = "maths:abc"
    chapters = Chapters(tmp_path / "chapters.json")
    chapters.observe(state)
    chapters.observe(state)  # seeing the same session again adds nothing twice
    saved = chapters.get("maths:abc")
    assert saved["example"] == PLAN["example"] and saved["story"] == PLAN["story"]
    assert saved["track"] == TRACK and saved["done"] == ["build"] and saved["sessions"] == [s.id]
    state.stages_done = ["rate", "build"]
    chapters.observe(state)
    assert chapters.get("maths:abc")["done"] == ["build", "rate"]  # kept in track order


def _returning(tmp_path, *replies):
    chapter = {"example": PLAN["example"], "story": PLAN["story"], "track": TRACK, "done": ["build"]}
    model = ScriptedModel(list(replies))
    tutor = GeckoTutor(model, data_dir=tmp_path)
    s = tutor.open({**NOTES, "chapter_key": "maths:abc", "chapter": chapter})
    return tutor, model, s


RETURN_MAP = {"nodes": [dict(PLAN["nodes"][0], skipped=False, line=1),
                        dict(PLAN["nodes"][1], status="known", skipped=False, line=1),
                        dict(PLAN["nodes"][2], skipped=False, line=2)],
              "edges": PLAN["edges"]}  # on lecture notes: no story, example or track, so the chapter's carry on


def test_a_returning_student_picks_up_the_chapter_where_they_stopped(tmp_path):
    tutor, model, s = _returning(tmp_path, reply(DONE), reply(("plan", RETURN_MAP), SAY))
    msg = s.send(None)
    state = tutor.store.load(s.id)
    assert state.stages_done == ["build"]
    assert msg.plan["example"] == PLAN["example"] and msg.plan["track"] == TRACK
    told = model.requests[0]["system"] + str(model.requests[0]["messages"])
    assert "continues a chapter" in told and "name a stage by its question" in told


def test_a_returning_map_keeps_the_chapters_running_example(tmp_path):
    other = {**RETURN_MAP, "example": "y = e^(2x): how fast does y change?"}
    tutor, model, s = _returning(tmp_path, reply(DONE), reply(("plan", other), ("plan", RETURN_MAP), SAY))
    s.send(None)
    assert any("running example" in r and "chapter" in r for r in refusals(tutor, s))


def test_a_stage_finished_in_an_earlier_session_is_not_taught_again(tmp_path):
    tutor, model, s = _returning(tmp_path, reply(DONE), reply(("plan", RETURN_MAP), SAY),
                                 reply(page("g", stage="build"), check("g", choices=CASE_G)),
                                 reply(page("g"), check("g", choices=CASE_G)))
    s.send(None)
    msg = s.send("ok")
    assert msg.lesson["stage"] == "rate"
    assert any("finished" in r for r in refusals(tutor, s))


# ---------------------------------------------------------------- a stage passed over (live: app-7443a1b1)

def test_a_stage_the_example_moved_past_counts_as_finished():
    """The first stage was settled by a premise check with no page; the first page developed the second stage.
    Once that passes, the example has moved past both, so a later map keeps the track and no page goes back."""
    assert lesson.finished(THREE, ["rate"]) == ["build", "rate"]
    assert lesson.bad_track({**PLAN, "track": THREE}, {"track": THREE}, ["rate"]) is None
    assert "finished" in lesson.bad_stage({"stage": "build"}, THREE, ["rate"])
    assert lesson.bad_stage({"stage": "speed"}, THREE, ["rate"]) is None


def test_finishing_a_later_stage_finishes_the_ones_before_it(tmp_path):
    tutor, model, s = start_lesson(tmp_path, reply(page(stage="rate"), check()))
    s.send("ok")
    s.send("Answer: sin(x^2) (confidence 80%) My thinking: x^2 goes inside sin")
    assert tutor.store.load(s.id).stages_done == ["build", "rate"]


def test_a_track_keeps_a_stage_still_to_come():
    """Live (app-7443a1b1): a later map cut the track to its finished stages, so the next page had nowhere to go."""
    cut = {**PLAN, "track": TRACK}
    assert "still to come" in lesson.bad_track(cut, PLAN, ["rate"])
    assert lesson.bad_track({**PLAN, "track": THREE}, PLAN, ["rate"]) is None


def test_once_the_goal_has_passed_a_map_needs_no_stage_to_come(tmp_path):
    tutor, model, s = start_lesson(tmp_path)
    state = tutor.store.load(s.id)
    state.progress["g"] = {"passed": 1, "open": False, "last_transfer": True}
    state.stages_done = ["build", "rate"]
    tutor.store.save(state)
    model.replies.append(reply(("plan", PLAN), SAY))
    s.send("ok")
    assert not refusals(tutor, s)
