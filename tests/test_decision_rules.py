"""Decision rules held in code (hardened design, "Decision rules"): what Gecko does next is not left to the prompt.

- A right pick whose thinking says the student guessed is not evidence: the step stays open.
- A missed check is diagnosed: the repair page names the mistake, and the mistake decides how it is taught
  (a concept mistake gets a picture, analogy, contrast or plain words; a procedure mistake gets worked steps).
- A step is taught a different way after a second miss, or when the student says they don't understand.
- A third miss, or a mistake that shows a missing foundation, steps back: a prerequisite joins the map first.
- In Guide, two hints that don't move the student are the last: then Gecko explains the idea or offers a detour.
"""
from scripted_model import reply
from test_teaching_cycle import (LEARN, NEW_CASE, PLAN, check, lesson, make, page, probe, repair, results, sent)
from test_tutor import GUIDE, SOLUTION, hint

CASE3 = ("cos(5x)", "cos 5 + x")
CASE4 = ("ln(x^3)", "ln 3 + x")


def _to_check(s):
    """The first page and its check are shown."""
    return s.send("ok")


# ---------------------------------------------------------------- a guess is not evidence

def test_a_right_pick_the_student_says_they_guessed_does_not_pass_the_step(tmp_path):
    tutor, model, s = lesson(
        tmp_path,
        reply(page(), check()),
        reply(repair("Feed the inside into the outside: whatever g gives, f works on.", approach="plain words",
                     mistake="concept"), check(choices=NEW_CASE)),
    )
    _to_check(s)
    msg = s.send("Answer: sin(x^2) (confidence 50%) My thinking: no idea, I just guessed")
    state = tutor.store.load(s.id)
    assert state.evidence[-1]["guessed"] is True
    assert state.progress["c"]["passed"] == 0 and state.progress["c"]["open"] is True
    assert "guess" in sent(model).lower()
    assert msg.card.kind == "check"


def test_a_probe_picked_by_a_guess_is_reported_as_not_shown(tmp_path):
    tutor, model = make(tmp_path, reply(probe()), reply(probe("What is f(3) if f(x) = x^2?", ("9", "6"))))
    s = tutor.open(LEARN)
    s.send(None)
    s.send("Answer: A function of a function (confidence 50%) My thinking: I don't really understand, random pick")
    assert tutor.store.load(s.id).evidence[0]["guessed"] is True
    assert "not shown" in sent(model)


def test_a_right_pick_with_real_reasoning_still_passes(tmp_path):
    tutor, _, s = lesson(tmp_path, reply(page(), check()))
    _to_check(s)
    s.send("Answer: sin(x^2) (confidence 80%) My thinking: x^2 goes inside sin")
    assert tutor.store.load(s.id).progress["c"]["passed"] == 1


# ---------------------------------------------------------------- the mistake decides how it is taught again

def test_a_page_names_its_approach(tmp_path):
    no_approach = ("teach", {k: v for k, v in page()[1].items() if k != "approach"})
    tutor, model, s = lesson(tmp_path, reply(no_approach), reply(page(), check()))
    msg = _to_check(s)
    assert msg.card.kind == "check"
    assert any(r.startswith("ERROR") and "approach" in r for r in model.tool_results())


def test_a_slip_can_be_repaired_the_same_way_with_a_smaller_step(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(page(), check()), reply(repair(), check(choices=NEW_CASE)))
    _to_check(s)
    msg = s.send("Answer: sin x + x^2 (confidence 50%)")
    assert msg.card.kind == "check"
    assert not any(r.startswith(("REFUSED", "ERROR")) for r in model.tool_results())


def test_a_concept_mistake_is_taught_with_a_picture_or_words_not_more_numbers(tmp_path):
    tutor, model, s = lesson(
        tmp_path, reply(page(), check()),
        reply(repair(approach="worked numbers", mistake="concept"), check(choices=NEW_CASE)),     # refused
        reply(repair("Two machines in a row: 3x, then sin.", approach="picture", mistake="concept"),
              check(choices=NEW_CASE)),
    )
    _to_check(s)
    msg = s.send("Answer: sin x + x^2 (confidence 90%) My thinking: you add the two functions")
    assert msg.lesson["approach"] == "picture"
    refused = [r for r in model.tool_results() if r.startswith("REFUSED")]
    assert "concept" in refused[0] and "picture" in refused[0]


def test_a_procedure_mistake_is_taught_with_worked_steps(tmp_path):
    tutor, model, s = lesson(
        tmp_path, reply(page(approach="picture"), check()),
        reply(repair(approach="analogy", mistake="procedure"), check(choices=NEW_CASE)),          # refused
        reply(repair(approach="worked numbers", mistake="procedure"), check(choices=NEW_CASE)),
    )
    _to_check(s)
    msg = s.send("Answer: sin x + x^2 (confidence 50%) My thinking: I knew the idea but wrote it out wrong")
    assert msg.lesson["approach"] == "worked numbers"
    assert any(r.startswith("REFUSED") and "procedure" in r for r in model.tool_results())


def test_a_second_miss_on_a_step_needs_a_new_way_of_teaching(tmp_path):
    tutor, model, s = lesson(
        tmp_path,
        reply(page(), check()),
        reply(repair(), check(choices=NEW_CASE)),
        reply(repair("Again: the inside runs first."), check(choices=CASE3)),                    # same way: refused
        reply(repair("Picture two machines in a row: 3x, then sin.", approach="picture"), check(choices=CASE3)),
    )
    _to_check(s)
    s.send("Answer: sin x + x^2 (confidence 50%)")
    msg = s.send("Answer: e^3 + x (confidence 50%)")
    assert msg.card.kind == "check" and msg.card.choices == list(CASE3)
    refused = [r for r in model.tool_results() if r.startswith("REFUSED")]
    assert "different way" in refused[0] and "worked numbers" in refused[0]
    assert "repair page" in refused[1]  # its card goes back with it: the step is not taught again yet
    assert tutor.store.load(s.id).cycle["approaches"] == ["worked numbers", "picture"]


def test_saying_you_dont_understand_asks_for_a_new_way_of_teaching(tmp_path):
    tutor, model, s = lesson(
        tmp_path,
        reply(page(), check()),
        reply(repair("The inside runs first."), check(choices=NEW_CASE)),                         # same way: refused
        reply(repair("Compare sin(3x) with 3 sin x.", approach="contrast", mistake="concept"), check(choices=NEW_CASE)),
    )
    _to_check(s)
    msg = s.send("I don't understand any of this")
    assert msg.card.kind == "check" and msg.lesson["approach"] == "contrast"
    assert "different way" in [r for r in model.tool_results() if r.startswith("REFUSED")][0]
    assert "don't understand" in "\n".join(m["content"] for m in model.requests[-1]["messages"] if m["role"] == "user")


# ---------------------------------------------------------------- stepping back

PREREQ_PLAN = {
    "nodes": [{"id": "f", "idea": "What a function does", "says": "A function takes an input to an output.", "status": "known"},
              {"id": "p", "idea": "Expressions as inputs", "says": "The input of a function can be an expression.", "status": "now",
               "why": "What happens when the input is not just x?"},
              {"id": "c", "idea": "Composite functions", "says": "A composite function feeds one function into another.", "status": "gap",
               "why": "What does it mean to put one function inside another?"},
              {"id": "g", "idea": "The chain rule", "says": "The chain rule", "status": "goal",
               "why": "How fast does a function inside a function change?"}],
    "edges": [{"from": "f", "to": "p"}, {"from": "p", "to": "c"}, {"from": "c", "to": "g"}]}
BACK = page("p", notes="sin can take any input, even 3x: whatever is in the brackets is worked out first.",
            bridge="Let's step back: before one function inside another, an input that is an expression.")


def _three_misses(tmp_path, *after):
    tutor, model, s = lesson(
        tmp_path,
        reply(page(), check()),
        reply(repair(), check(choices=NEW_CASE)),
        reply(repair("Two machines in a row: 3x, then sin.", approach="picture"), check(choices=CASE3)),
        *after,
    )
    _to_check(s)
    s.send("Answer: sin x + x^2 (confidence 50%)")
    s.send("Answer: e^3 + x (confidence 50%)")
    return tutor, model, s


def test_a_third_miss_steps_back_to_a_prerequisite_on_the_map(tmp_path):
    tutor, model, s = _three_misses(
        tmp_path,
        reply(repair("Compare sin(3x) with 3 sin x.", approach="contrast"), check(choices=CASE4)),  # refused
        reply(("plan", PREREQ_PLAN), BACK, check("p", choices=CASE4)),
    )
    msg = s.send("Answer: cos 5 + x (confidence 50%)")
    assert msg.plan is not None and msg.lesson["node"] == "p" and msg.card.node == "p"
    refused = [r for r in model.tool_results() if r.startswith("REFUSED")]
    assert refused and "step back" in refused[0]
    state = tutor.store.load(s.id)
    assert state.cycle["node"] == "p" and state.progress["c"]["open"] is True


def test_a_missing_foundation_steps_back_at_once(tmp_path):
    tutor, model, s = lesson(
        tmp_path,
        reply(page(), check()),
        reply(repair(mistake="foundation"), check(choices=NEW_CASE)),                              # refused
        reply(("plan", PREREQ_PLAN), BACK, check("p", choices=CASE4)),
    )
    _to_check(s)
    msg = s.send("Answer: sin x + x^2 (confidence 80%) My thinking: sin times x^2, what is an input?")
    assert msg.lesson["node"] == "p"
    refused = [r for r in model.tool_results() if r.startswith("REFUSED")]
    assert refused and "step back" in refused[0]


def test_stepping_back_needs_a_new_idea_before_the_stuck_one(tmp_path):
    same_map = {**PLAN, "nodes": [dict(n) for n in PLAN["nodes"]]}
    tutor, model, s = _three_misses(
        tmp_path,
        reply(("plan", same_map), BACK, check("p", choices=CASE4)),                              # no new idea
        reply(("plan", PREREQ_PLAN), BACK, check("p", choices=CASE4)),
    )
    msg = s.send("Answer: cos 5 + x (confidence 50%)")
    assert msg.card.node == "p"
    errors = [r for r in model.tool_results() if r.startswith("ERROR")]
    assert errors and "prerequisite" in errors[0]


# ---------------------------------------------------------------- guide: two hints, then teach

def test_after_two_hints_without_progress_gecko_explains_instead_of_a_third(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("say", {"text": "What do you see?"})),
        reply(hint(0)), reply(hint(1)),
        reply(hint(2)),                                                                  # refused
        reply(("say", {"text": "Here is the idea: a product of two functions needs the product rule."})),
    )
    s = tutor.open(GUIDE)
    s.send(None)
    s.send("I'm stuck.")
    s.send("Still stuck.")
    msg = s.send("Another hint please.")
    assert msg.hint_rung is None or msg.hint_rung == 1
    assert "product rule" in msg.text
    blocked = [r for r in model.tool_results() if r.startswith("BLOCKED")]
    assert blocked and "two hints" in blocked[0]


def test_a_line_marked_right_resets_the_hint_count(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("say", {"text": "What do you see?"})),
        reply(hint(0)), reply(hint(1)),
        reply(("mark", {"line": 3, "status": "ok"}), ("say", {"text": "Yes. What next?"})),
        reply(hint(2)),
    )
    s = tutor.open(GUIDE)
    s.send(None)
    s.send("I'm stuck.")
    s.send("Still stuck.")
    s.send("u = x^2, v = sin(3x)")
    msg = s.send("Stuck on the next part.")
    assert msg.hint_rung == 2
    assert not any(r.startswith("BLOCKED") for r in model.tool_results())
