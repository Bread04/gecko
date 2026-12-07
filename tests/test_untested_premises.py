"""Untested premises (ADR 0008): the Prober hands over, on each strand, the floor the student reasons from, the
ceiling where their reasoning runs out, and what it left untested between them. The map marks an untested
premise `check` until a check settles it: a pass makes it known, a miss makes it a gap to teach. An untested
boundary is neither a gap nor proof of understanding, so nothing is built on it before it is checked.
"""
from scripted_model import keyed, reply
from test_teaching_cycle import LEARN, PLAN, SAY, check, make, page, probe, results

TESTED = {"strand": "chain rule", "floor": "what a function does", "ceiling": "composite functions"}
UNTESTED = {**TESTED, "untested": "whether they can differentiate sin u"}


def done(*strands):
    return ("probe_done", {"strands": list(strands) or [UNTESTED]})


def node(id, idea, status, says=None, why="Why is this needed next?"):
    return {"id": id, "idea": idea, "says": says or f"{idea}.", "status": status, "why": why}


def premise_map(d="check", c="now"):
    """f known, d (the derivative of sin) untested, c (composite functions) learning now, the goal needs both."""
    return {"nodes": [node("f", "What a function does", "known"), node("d", "Derivative of sin", d),
                      node("c", "Composite functions", c), node("g", "The chain rule", "goal")],
            "edges": [{"from": "f", "to": "c"}, {"from": "c", "to": "g"}, {"from": "d", "to": "g"}],
            "story": PLAN["story"], "example": PLAN["example"], "track": PLAN["track"]}


def premise_card(choices=("cos u", "-cos u")):
    return ("ask", keyed({"kind": "check", "prompt": "Which is the derivative of sin u with respect to u?",
                          "choices": list(choices), "answer": choices[0], "node": "d", "transfer": False}))


def lesson(tmp_path, *teaching):
    """The probe is answered, the Prober hands over with an untested premise, and the map is shown."""
    tutor, model = make(tmp_path, reply(probe()), reply(done()), reply(("plan", premise_map()), SAY), *teaching)
    s = tutor.open(LEARN)
    s.send(None)
    s.send("Answer: A function of a function (confidence 80%) My thinking: one goes inside the other")
    return tutor, model, s


def refusals(tutor, s) -> list[str]:
    return [r for r in results(tutor, s) if r.startswith(("ERROR", "REFUSED"))]


# ---------------------------------------------------------------- the Prober's hand-over

def test_probe_done_hands_over_the_floor_the_ceiling_and_what_is_untested(tmp_path):
    tutor, model, s = lesson(tmp_path)
    state = tutor.store.load(s.id)
    assert state.probe["strands"] == [UNTESTED]
    handover = next(r for r in results(tutor, s) if "Teacher now" in r)
    assert "what a function does" in handover and "composite functions" in handover
    assert "whether they can differentiate sin u" in handover and "check" in handover


def test_every_strand_needs_a_floor_and_a_ceiling(tmp_path):
    no_floor = done({"strand": "chain rule", "floor": " ", "ceiling": "composite functions"})
    tutor, model = make(tmp_path, reply(no_floor), reply(done(TESTED)), reply(("plan", PLAN), SAY))
    s = tutor.open(LEARN)
    s.send(None)
    refused = refusals(tutor, s)
    assert refused and "floor" in refused[0]
    assert tutor.store.load(s.id).role == "teacher"


def test_a_first_map_after_untested_premises_marks_them_check(tmp_path):
    tutor, model = make(tmp_path, reply(done()), reply(("plan", PLAN), ("plan", premise_map()), SAY))
    s = tutor.open(LEARN)
    msg = s.send(None)
    assert msg.plan["nodes"][1]["status"] == "check"
    refused = refusals(tutor, s)
    assert refused and "untested" in refused[0] and "check" in refused[0]


def test_a_probe_that_tested_everything_needs_no_check_idea(tmp_path):
    tutor, model = make(tmp_path, reply(done(TESTED)), reply(("plan", PLAN), SAY))
    assert tutor.open(LEARN).send(None).plan == PLAN


# ---------------------------------------------------------------- nothing is built on an unchecked premise

def test_the_idea_learning_now_cannot_rest_on_an_unchecked_premise(tmp_path):
    on_sand = premise_map()
    on_sand["edges"] = on_sand["edges"] + [{"from": "d", "to": "c"}]
    tutor, model = make(tmp_path, reply(done()), reply(("plan", on_sand), ("plan", premise_map()), SAY))
    tutor.open(LEARN).send(None)
    refused = [r for r in model.tool_results() if r.startswith("ERROR")]
    assert refused and "check" in refused[0] and "Derivative of sin" in refused[0]


def test_ideas_to_learn_may_wait_while_their_premise_is_checked(tmp_path):
    waiting = premise_map(c="gap")
    waiting["edges"] = waiting["edges"] + [{"from": "d", "to": "c"}]
    tutor, model = make(tmp_path, reply(done()), reply(("plan", waiting), SAY))
    assert tutor.open(LEARN).send(None).plan == waiting


def test_only_an_idea_new_to_the_map_can_be_marked_check(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(("plan", premise_map(c="check")), page(), check()))
    s.send("ok")
    assert any("check" in r and "new" in r for r in refusals(tutor, s))
    assert tutor.store.load(s.id).plan["nodes"][2]["status"] == "now"


# ---------------------------------------------------------------- a check settles the premise

def test_a_premise_is_checked_with_a_question_and_no_page(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(premise_card()))
    msg = s.send("ok")
    assert msg.card.node == "d" and msg.lesson is None
    assert not refusals(tutor, s)


def test_a_passed_premise_check_turns_it_known(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(premise_card()), reply(("plan", premise_map(d="known")), page(), check()))
    s.send("ok")
    msg = s.send("Answer: cos u (confidence 90%) My thinking: the slope of sin is cos")
    assert msg.plan["nodes"][1]["status"] == "known" and msg.lesson["node"] == "c"
    assert not refusals(tutor, s)


def test_a_premise_cannot_turn_known_before_its_check_passes(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(("plan", premise_map(d="known")), page(), check()))
    s.send("ok")
    assert any("Derivative of sin" in r and "check" in r for r in refusals(tutor, s))
    assert tutor.store.load(s.id).plan["nodes"][1]["status"] == "check"


def test_a_missed_premise_check_makes_it_a_gap_to_teach(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(premise_card()),
                             reply(("plan", premise_map(d="known")), ("plan", premise_map(d="gap")), SAY))
    s.send("ok")
    msg = s.send("Answer: -cos u (confidence 60%)")
    assert msg.graded["correct"] is False and msg.plan["nodes"][1]["status"] == "gap"
    assert any("cannot become known" in r or "check" in r for r in refusals(tutor, s))


def test_a_passed_premise_needs_no_transfer_check(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(premise_card()),
                             reply(premise_card(("cos u", "tan u"))),
                             reply(("plan", premise_map(d="known")), page(), check()))
    s.send("ok")
    s.send("Answer: cos u (confidence 90%) My thinking: the slope of sin is cos")
    refused = refusals(tutor, s)
    assert refused and "known" in refused[0]


# ---------------------------------------------------------------- code settles what the rules made a dead end

def poisson_map():
    """The map from a real session that never reached the student: the untested formula marked check, but it
    rests on ideas still to learn, and two premises to check that lead nowhere near the goal."""
    return {"nodes": [node("k", "Counts vary around the rate", "known"), node("a", "Adding counts adds means", "now"),
                      node("p", "Poisson formula for one count", "check"), node("x", "Stray premise", "check"),
                      node("g", "Poisson probabilities unaided", "goal")],
            "edges": [{"from": "k", "to": "a"}, {"from": "a", "to": "p"}, {"from": "p", "to": "g"}],
            "story": PLAN["story"], "example": PLAN["example"], "track": PLAN["track"]}


def test_a_check_resting_on_an_idea_still_to_learn_is_taught_and_the_map_is_shown(tmp_path):
    tutor, model = make(tmp_path, reply(done()), reply(("plan", poisson_map()), SAY))
    s = tutor.open(LEARN)
    msg = s.send(None)
    shown = {n["id"]: n["status"] for n in msg.plan["nodes"]}
    assert shown == {"k": "known", "a": "now", "p": "gap", "g": "goal"}  # taught, and the stray premise left off
    assert not refusals(tutor, s)
    told = next(r for r in results(tutor, s) if r.startswith("shown to the student. Code settled"))
    assert "Poisson formula for one count" in told and "Stray premise" in told


def test_when_the_idea_marked_now_rested_on_a_settled_premise_now_moves_to_where_teaching_can_start(tmp_path):
    rests = poisson_map()
    rests["nodes"][1]["status"] = "gap"
    rests["nodes"][2]["status"] = "check"
    rests["nodes"].insert(3, node("b", "Rate scales with time", "now"))
    rests["edges"] += [{"from": "p", "to": "b"}, {"from": "b", "to": "g"}]
    tutor, model = make(tmp_path, reply(done()), reply(("plan", rests), SAY))
    msg = tutor.open(LEARN).send(None)
    shown = {n["id"]: n["status"] for n in msg.plan["nodes"]}
    assert shown["a"] == "now" and shown["b"] == "gap" and shown["p"] == "gap"


def test_a_real_premise_to_check_is_left_as_check(tmp_path):
    tutor, model = make(tmp_path, reply(done()), reply(("plan", premise_map()), SAY))
    msg = tutor.open(LEARN).send(None)
    assert msg.plan == premise_map()


def test_a_lesson_turn_that_shows_nothing_says_so_and_offers_a_retry(tmp_path):
    from gecko.core.tutor import LESSON_STUCK
    broken = poisson_map()
    broken["edges"] = broken["edges"] + [{"from": "g", "to": "k"}]  # a loop: refused every time
    tutor, model = make(tmp_path, reply(done()), *[reply(("plan", broken)) for _ in range(12)])
    msg = tutor.open(LEARN).send(None)
    assert msg.text == LESSON_STUCK and msg.retry and msg.plan is None
