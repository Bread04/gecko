"""R3a (SPEC §8.1): the teaching cycle held in code, through the whole GeckoTutor with a scripted model.

Graded cards, the Prober -> Teacher handoff, the minimal map, one check per reasoning step, and when an
idea turns taught. Each rule is behaviour the student or the model can see.
"""
import dataclasses

from gecko.core.tutor import GeckoTutor

from scripted_model import ScriptedModel, reply

LEARN = {"id": "l1", "kind": "learn", "subject": "maths", "goal": "Understand the chain rule.",
         "concepts": ["chain-rule"]}
PLAN = {"nodes": [{"id": "f", "idea": "A function takes an input to an output", "status": "known"},
                  {"id": "c", "idea": "A composite function feeds one function into another", "status": "now",
                   "why": "What does it mean to put one function inside another?"},
                  {"id": "g", "idea": "The chain rule", "status": "goal",
                   "why": "How fast does a function inside a function change?"}],
        "edges": [{"from": "f", "to": "c"}, {"from": "c", "to": "g"}],
        "story": "You know what a function does. Feed one into another and you get sin(3x); the chain rule "
                 "says how fast that changes. We follow sin(3x) the whole way."}
DONE = ("probe_done", {"strands": [{"strand": "chain rule", "edge": "composite functions"}]})
SAY = ("say", {"text": "Here is the path from what you know."})
BRIDGE = ("say", {"text": "You can now build sin(3x) from two functions. What is still missing is how fast it "
                          "changes, and that is the chain rule."})


def make(tmp_path, *replies):
    model = ScriptedModel(list(replies))
    return GeckoTutor(model, data_dir=tmp_path), model


def probe(prompt="What is a composite function?", choices=("A function of a function", "Two functions added"),
          answer=None, concept="composite functions", **extra):
    return ("ask", {"kind": "probe", "prompt": prompt, "choices": list(choices), "answer": answer or choices[0],
                    "concept": concept, **extra})


def predict(node="c"):
    return ("ask", {"kind": "predict", "prompt": "If g(x) = 3x and f(u) = sin u, what is f(g(x))?",
                    "choices": ["sin 3x", "3 sin x"], "answer": "sin 3x", "node": node})


def check(node="c", transfer=True, choices=("sin(x^2)", "sin x + x^2")):
    return ("ask", {"kind": "check", "prompt": "Which of these is a composite function?",
                    "choices": list(choices), "answer": choices[0], "node": node, "transfer": transfer})


NEW_CASE = ("e^(3x)", "e^3 + x")  # a second check on the same idea uses a new example


def teach(text="Feeding 3x into sin gives sin 3x: the inside runs first.", approach="worked numbers"):
    """Teaching inside a step names how it teaches, so a missed step can be taught a different way."""
    return ("say", {"text": text, "approach": approach})


def results(tutor, s) -> list[str]:
    """Every tool result in the saved session, including those of a turn's last reply."""
    return [m["content"] for m in tutor.store.load(s.id).history if m["role"] == "tool"]


def sent(model) -> str:
    return model.requests[-1]["messages"][-1]["content"]


def lesson(tmp_path, *teaching):
    """A learn session where the probe is answered, the Prober hands over and the map is shown."""
    tutor, model = make(tmp_path, reply(probe()), reply(DONE), reply(("plan", PLAN), SAY), *teaching)
    s = tutor.open(LEARN)
    s.send(None)
    s.send("Answer: Two functions added (confidence 90%) My thinking: you add them")
    return tutor, model, s


# ---------------------------------------------------------------- graded cards

def test_code_marks_a_probe_answer_and_tells_the_model(tmp_path):
    tutor, model = make(tmp_path, reply(probe()), reply(probe("What is f(3) if f(x) = x^2?", ("9", "6"))))
    s = tutor.open(LEARN)
    s.send(None)
    msg = s.send("Answer: A function of a function (confidence 80%) My thinking: one inside the other")
    assert msg.graded["correct"] is True
    assert "✓ right" in sent(model)
    ev = tutor.store.load(s.id).evidence[0]
    assert ev["picked"] == "A function of a function" and ev["confidence"] == 80
    assert ev["thinking"] == "one inside the other"


def test_a_sure_wrong_answer_is_recorded_as_a_misconception(tmp_path):
    tutor, model = make(tmp_path, reply(probe()), reply(probe("What is f(3) if f(x) = x^2?", ("9", "6"))))
    s = tutor.open(LEARN)
    s.send(None)
    msg = s.send("Answer: Two functions added (confidence 90%)")
    assert msg.graded["correct"] is False
    note = sent(model)
    assert "✗ wrong" in note and "misconception" in note
    assert tutor.store.load(s.id).evidence[0]["misconception"] is True


def test_dont_know_and_skipped_cards_are_kept_as_evidence(tmp_path):
    tutor, model = make(tmp_path, reply(probe()), reply(probe("What is f(3) if f(x) = x^2?", ("9", "6"))),
                        reply(("say", {"text": "Good question."}), probe("Pick one.", ("a", "b"))))
    s = tutor.open(LEARN)
    s.send(None)
    s.send("Answer: I don't know")
    s.send("What does f(3) mean?")
    first, second = tutor.store.load(s.id).evidence
    assert first["dont_know"] is True and first["correct"] is False and first["confidence"] is None
    assert second["skipped"] is True and second["correct"] is None


def test_a_missing_confidence_is_recorded_as_missing_not_zero(tmp_path):
    tutor, _ = make(tmp_path, reply(probe()), reply(probe("Pick one.", ("a", "b"))))
    s = tutor.open(LEARN)
    s.send(None)
    s.send("Answer: A function of a function")
    assert tutor.store.load(s.id).evidence[0]["confidence"] is None


def test_the_right_choice_never_reaches_the_student(tmp_path):
    tutor, _ = make(tmp_path, reply(probe()))
    msg = tutor.open(LEARN).send(None)
    assert "answer" not in dataclasses.asdict(msg.card)
    assert msg.card.choices == ["A function of a function", "Two functions added"]


def test_bad_cards_are_sent_back_before_the_student_sees_them(tmp_path):
    bad = [
        probe(choices=("same", "Same ")),                                  # two identical choices
        ("ask", {"kind": "probe", "prompt": "Q?", "choices": ["a", "b"], "answer": "c", "concept": "x"}),
        probe("Is it a function of a function or two functions added?"),   # the prompt gives it away
        probe(choices=("a", "b", "c", "d", "e")),                          # too many
        probe(choices=("only one",)),                                      # too few
    ]
    tutor, model = make(tmp_path, *[reply(b) for b in bad], reply(probe()))
    msg = tutor.open(LEARN).send(None)
    assert msg.card.choices == ["A function of a function", "Two functions added"]
    errors = model.tool_results()[:5]
    assert all(e.startswith("ERROR") for e in errors), errors
    assert "same" in errors[0] and "exactly one" in errors[1] and "gives the right choice away" in errors[2]


def test_the_maths_checker_confirms_a_cards_right_choice(tmp_path):
    wrong_key = probe("What is d/dx of x^3?", ("3*x**2", "x**2"), answer="x**2", verify="diff(x**3, x)")
    two_right = probe("What is d/dx of x^3?", ("3*x**2", "3*x*x"), verify="diff(x**3, x)")
    good = probe("What is d/dx of x^3?", ("3*x**2", "x**2"), verify="diff(x**3, x)")
    tutor, model = make(tmp_path, reply(wrong_key), reply(two_right), reply(good))
    msg = tutor.open(LEARN).send(None)
    assert msg.card.choices == ["3*x**2", "x**2"]
    first, second = model.tool_results()[:2]
    assert "checker does not confirm" in first and "two choices are right" in second


def test_a_free_answer_must_be_judged_before_gecko_replies(tmp_path):
    recall = ("ask", {"kind": "recall", "prompt": "In your own words, what does the chain rule do?", "node": "c",
                      "model_answer": "It differentiates the outside, then multiplies by the inside's derivative."})
    tutor, model, s = lesson(
        tmp_path,
        reply(predict()),
        reply(teach(), recall),
        reply(("say", {"text": "Close!"})),                      # refused: grade first
        reply(("grade", {"correct": True, "note": "has both parts"}), ("say", {"text": "Yes, both parts."}),
              predict("g")),
    )
    s.send("ok")
    s.send("Answer: sin 3x (confidence 70%)")
    msg = s.send("you take the outside derivative and times by the inside one")
    assert msg.text == "Yes, both parts."
    assert any(r.startswith("REFUSED") and "grade" in r for r in model.tool_results())
    state = tutor.store.load(s.id)
    assert state.evidence[-1]["correct"] is True and state.progress["c"]["passed"] == 1


# ---------------------------------------------------------------- Prober -> Teacher

def test_probe_done_hands_over_to_the_teacher_who_shows_the_map_in_the_same_turn(tmp_path):
    tutor, model = make(tmp_path, reply(probe()), reply(DONE), reply(("plan", PLAN), SAY))
    s = tutor.open(LEARN)
    s.send(None)
    msg = s.send("Answer: Two functions added (confidence 90%)")
    assert msg.plan == PLAN and msg.text == SAY[1]["text"]
    state = tutor.store.load(s.id)
    assert state.role == "teacher" and state.probe["strands"][0]["edge"] == "composite functions"
    names = {t["function"]["name"] for t in model.requests[-1]["tools"]}
    assert "plan" in names and "probe_done" not in names
    ask = next(t for t in model.requests[-1]["tools"] if t["function"]["name"] == "ask")
    assert "node" in ask["function"]["parameters"]["properties"]


def test_the_prober_cannot_tag_a_card_to_the_map_or_show_one(tmp_path):
    tutor, model = make(tmp_path, reply(probe()))
    tutor.open(LEARN).send(None)
    tools = {t["function"]["name"]: t for t in model.requests[0]["tools"]}
    assert "plan" not in tools and "probe_done" in tools
    assert "node" not in tools["ask"]["function"]["parameters"]["properties"]


def test_probe_done_is_refused_while_a_card_is_unanswered(tmp_path):
    tutor, model = make(tmp_path, reply(probe(), DONE))
    s = tutor.open(LEARN)
    s.send(None)
    assert any("unanswered" in r for r in results(tutor, s))
    assert tutor.store.load(s.id).role == "prober"


def test_the_teacher_reads_this_students_answers_so_teaching_can_differ(tmp_path):
    def teacher_reads(path, answer):
        tutor, model = make(path, reply(probe()), reply(DONE), reply(("plan", PLAN), SAY))
        s = tutor.open(LEARN)
        s.send(None)
        s.send(answer)
        return next(m["content"] for m in model.requests[-1]["messages"] if m.get("role") == "tool"
                    and "Teacher now" in m["content"])

    sure_wrong = teacher_reads(tmp_path / "a", "Answer: Two functions added (confidence 95%)")
    right = teacher_reads(tmp_path / "b", "Answer: A function of a function (confidence 80%)")
    assert "✗" in sure_wrong and "misconception" in sure_wrong and "Two functions added" in sure_wrong
    assert "✓" in right and "misconception" not in right


def test_a_teacher_turn_with_no_map_is_sent_back_for_one(tmp_path):
    tutor, model = make(tmp_path, reply(probe()), reply(DONE), reply(SAY), reply(("plan", PLAN)))
    s = tutor.open(LEARN)
    s.send(None)
    msg = s.send("Answer: I don't know")
    assert msg.plan == PLAN
    assert "lesson map" in "\n".join(m["content"] for m in model.requests[-1]["messages"] if m["role"] == "user")


# ---------------------------------------------------------------- the minimal map

def _map_error(tmp_path, bad):
    tutor, model = make(tmp_path, reply(DONE), reply(("plan", bad)), reply(("plan", PLAN)))
    tutor.open(LEARN).send(None)
    return model.tool_results()[1]


def test_a_map_needs_exactly_one_goal(tmp_path):
    two = {"nodes": PLAN["nodes"] + [{"id": "h", "idea": "Another goal", "status": "goal"}], "edges": PLAN["edges"]}
    assert "exactly one goal" in _map_error(tmp_path, two)


def test_a_map_cannot_loop(tmp_path):
    loop = {"nodes": PLAN["nodes"], "edges": PLAN["edges"] + [{"from": "g", "to": "c"}]}
    assert "loop" in _map_error(tmp_path, loop)


def test_every_idea_on_the_map_leads_to_the_goal(tmp_path):
    off = {"nodes": PLAN["nodes"] + [{"id": "x", "idea": "Integration by parts", "status": "gap"}],
           "edges": PLAN["edges"]}
    assert "not on a path to the goal" in _map_error(tmp_path, off)


def test_known_ideas_sit_only_at_the_bottom(tmp_path):
    upside = {"nodes": [{"id": "f", "idea": "A function", "status": "gap"},
                        {"id": "c", "idea": "A composite function", "status": "known"},
                        {"id": "g", "idea": "The chain rule", "status": "goal"}], "edges": PLAN["edges"]}
    assert "bottom" in _map_error(tmp_path, upside)


# ---------------------------------------------------------------- one check per reasoning step

def test_a_step_starts_with_a_predict_card(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(check()), reply(predict()))
    msg = s.send("ok")
    assert msg.card.kind == "predict"
    assert any(r.startswith("REFUSED") and "predict" in r for r in model.tool_results())


def test_a_check_card_comes_after_the_teaching(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(predict()), reply(check()), reply(teach(), check()))
    s.send("ok")
    msg = s.send("Answer: sin 3x (confidence 60%)")
    assert msg.card.kind == "check" and msg.text
    assert any(r.startswith("REFUSED") and "teach the step" in r for r in model.tool_results())


def test_a_new_step_waits_for_the_open_steps_check(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(predict()), reply(teach(), predict("g")), reply(check()))
    s.send("ok")
    msg = s.send("Answer: sin 3x (confidence 60%)")
    assert msg.card.kind == "check"
    assert any(r.startswith("REFUSED") and "still open" in r for r in model.tool_results())


def test_a_missed_check_keeps_the_step_open_for_a_repair(tmp_path):
    tutor, model, s = lesson(
        tmp_path,
        reply(predict()), reply(teach(), check()),
        reply(predict("g")),                                                   # refused: repair first
        reply(teach("The inside function goes into the outside one."), check(choices=NEW_CASE)),
    )
    s.send("ok")
    s.send("Answer: sin 3x (confidence 60%)")
    msg = s.send("Answer: sin x + x^2 (confidence 50%)")
    assert msg.graded["correct"] is False and msg.card.kind == "check"
    state = tutor.store.load(s.id)
    assert state.progress["c"] == {"passed": 0, "open": True, "last_transfer": False}
    assert any(r.startswith("REFUSED") and "still open" in r for r in model.tool_results())


def test_a_teaching_turn_without_a_card_is_sent_back(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(("say", {"text": "Let's begin."})), reply(predict()))
    msg = s.send("ok")
    assert msg.card.kind == "predict"
    assert "ends with one card" in sent(model)


# ---------------------------------------------------------------- when an idea turns taught

def _taught_map(status_c="taught"):
    nodes = [dict(n) for n in PLAN["nodes"]]
    nodes[1]["status"] = status_c
    return {"nodes": nodes, "edges": PLAN["edges"], "story": PLAN["story"]}


def test_an_idea_turns_taught_only_after_its_transfer_check_passes(tmp_path):
    tutor, model, s = lesson(
        tmp_path,
        reply(("plan", _taught_map()), predict()),               # too early: refused
        reply(predict()),
        reply(teach(), check()),
        reply(("plan", _taught_map()), predict("g")),
    )
    s.send("ok")
    s.send("Answer: sin 3x (confidence 60%)")
    msg = s.send("Answer: sin(x^2) (confidence 80%)")
    assert msg.plan["nodes"][1]["status"] == "taught"
    assert any(r.startswith("ERROR") and "cannot be marked taught" in r for r in results(tutor, s))


def test_a_passed_check_that_is_not_a_transfer_does_not_make_an_idea_taught(tmp_path):
    tutor, model, s = lesson(
        tmp_path,
        reply(predict()), reply(teach(), check(transfer=False)),
        reply(("plan", _taught_map()), predict("c")), reply(predict("c")),
    )
    s.send("ok")
    s.send("Answer: sin 3x (confidence 60%)")
    s.send("Answer: sin(x^2) (confidence 80%)")
    assert any(r.startswith("ERROR") and "transfer" in r for r in results(tutor, s))
    assert tutor.store.load(s.id).plan["nodes"][1]["status"] == "now"


def test_an_idea_that_was_a_gap_cannot_become_known(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(("plan", _taught_map("known")), predict()), reply(predict()))
    s.send("ok")
    assert any(r.startswith("ERROR") and "cannot become known" in r for r in results(tutor, s))


def test_a_map_shown_without_words_is_sent_back_for_a_sentence(tmp_path):
    tutor, model = make(tmp_path, reply(probe()), reply(DONE), reply(("plan", PLAN)), reply(SAY))
    s = tutor.open(LEARN)
    s.send(None)
    msg = s.send("Answer: I don't know")
    assert msg.plan == PLAN and msg.text == SAY[1]["text"]
    assert "no words" in sent(model)


def test_a_refused_card_is_fixed_within_the_same_turn(tmp_path):
    no_key = ("ask", {"kind": "predict", "prompt": "What is f(g(x)) for g = 3x, f = sin?",
                      "choices": ["sin 3x", "3 sin x"], "node": "c"})
    tutor, model, s = lesson(tmp_path, reply(("say", {"text": "We start with composite functions."}), no_key),
                             reply(predict()))
    msg = s.send("ok")
    assert msg.text == "We start with composite functions." and msg.card.kind == "predict"


def test_a_transfer_check_can_follow_a_passed_step_without_a_new_predict(tmp_path):
    tutor, model, s = lesson(
        tmp_path,
        reply(predict()), reply(teach(), check(transfer=False)),
        reply(("say", {"text": "Now a new case."}), check(transfer=True, choices=NEW_CASE)),
        reply(("plan", _taught_map()), ("say", {"text": "That idea is yours."}), predict("g")),
    )
    s.send("ok")
    s.send("Answer: sin 3x (confidence 60%)")
    first = s.send("Answer: sin(x^2) (confidence 80%)")
    assert first.card.kind == "check"
    msg = s.send("Answer: e^(3x) (confidence 90%)")
    assert msg.plan["nodes"][1]["status"] == "taught"
    assert tutor.store.load(s.id).progress["c"] == {"passed": 2, "open": False, "last_transfer": True}


def test_a_transfer_check_cannot_open_an_idea_with_no_passed_step(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(check(transfer=True)), reply(predict()))
    msg = s.send("ok")
    assert msg.card.kind == "predict"
    assert any(r.startswith("REFUSED") and "predict" in r for r in results(tutor, s))


def test_tool_call_markup_written_into_text_never_reaches_the_student(tmp_path):
    leaky = ("say", {"text": "Same rule, new function.\n\n<｜｜DSML｜｜ calls>\n"
                             "<｜｜DSML｜｜ parameter name=\"answer\">$e^{2x} + C$"})
    tutor, model = make(tmp_path, reply(leaky, probe()))
    msg = tutor.open(LEARN).send(None)
    assert msg.text == "Same rule, new function." and "e^{2x}" not in msg.visible_text()


def test_a_check_that_repeats_the_predict_card_is_sent_back(tmp_path):
    same = ("ask", {**predict()[1], "kind": "check", "prompt": "Quick re-check: what is f(g(x))?"})
    tutor, model, s = lesson(tmp_path, reply(predict()), reply(teach(), same), reply(check()))
    s.send("ok")
    msg = s.send("Answer: sin 3x (confidence 60%)")
    assert msg.card.choices == ["sin(x^2)", "sin x + x^2"]
    assert any(r.startswith("REFUSED") and "new example" in r for r in model.tool_results())


# ---------------------------------------------------------------- the idea being learned, and cards that echo

def test_a_map_with_ideas_to_learn_marks_one_as_learning_now(tmp_path):
    unmarked = {"nodes": [dict(n, status="gap") if n["id"] == "c" else n for n in PLAN["nodes"]], "edges": PLAN["edges"]}
    tutor, model = make(tmp_path, reply(probe()), reply(DONE), reply(("plan", unmarked), ("plan", PLAN), SAY))
    s = tutor.open(LEARN)
    s.send(None)
    msg = s.send("Answer: Two functions added (confidence 90%)")
    assert msg.plan["nodes"][1]["status"] == "now"
    assert any(r.startswith("ERROR") and "now" in r for r in results(tutor, s))


def test_the_idea_learning_now_needs_its_foundations_held(tmp_path):
    early = {"nodes": [dict(PLAN["nodes"][0], status="gap"), PLAN["nodes"][1], PLAN["nodes"][2]],  # c now, f not held
             "edges": PLAN["edges"]}
    tutor, model = make(tmp_path, reply(probe()), reply(DONE), reply(("plan", early), ("plan", PLAN), SAY))
    s = tutor.open(LEARN)
    s.send(None)
    s.send("Answer: Two functions added (confidence 90%)")
    assert tutor.store.load(s.id).plan["nodes"][0]["status"] == "known"
    assert any(r.startswith("ERROR") and "foundations" in r for r in results(tutor, s))


def test_a_new_step_opens_on_the_idea_learning_now(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(predict("g")), reply(predict()))
    s.send("ok")
    cycle = tutor.store.load(s.id).cycle
    assert (cycle["node"], cycle["stage"]) == ("c", "predicted")
    assert any(r.startswith("REFUSED") and "learning now" in r for r in model.tool_results())


def test_a_check_whose_right_choice_echoes_the_teaching_is_sent_back(tmp_path):
    echo = ("ask", {"kind": "check", "prompt": "Which is a composite function?", "node": "c", "transfer": True,
                    "choices": ["the inside function runs first, then the outside one", "the two functions are added"],
                    "answer": "the inside function runs first, then the outside one"})
    tutor, model, s = lesson(tmp_path, reply(predict()),
                             reply(teach("In f(g(x)) the inside function runs first, then the outside one."), echo),
                             reply(check()))
    s.send("ok")
    msg = s.send("Answer: sin 3x (confidence 60%)")
    assert msg.card.choices == ["sin(x^2)", "sin x + x^2"]
    assert any(r.startswith("REFUSED") and "wording" in r for r in model.tool_results())


def test_shared_wording_is_fine_when_the_wrong_choices_share_it_too(tmp_path):
    fair = ("ask", {"kind": "check", "prompt": "For f(u) = e^u and g(x) = x^2, which is f(g(x))?", "node": "c",
                    "transfer": True, "answer": "the inside function runs first: e^(x^2)",
                    "choices": ["the inside function runs first: e^(x^2)", "the inside function runs first: (e^x)^2"]})
    tutor, model, s = lesson(tmp_path, reply(predict()),
                             reply(teach("In f(g(x)) the inside function runs first, then the outside one."), fair))
    s.send("ok")
    msg = s.send("Answer: sin 3x (confidence 60%)")
    assert msg.card.kind == "check" and "e^(x^2)" in msg.card.choices[0]


def test_a_teaching_card_says_which_idea_on_the_map_it_belongs_to(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(predict()))
    assert s.send("ok").card.node == "c"


def test_a_teaching_turn_longer_than_a_short_page_is_sent_back(tmp_path):
    wall = " ".join(["The inside function runs first and its output feeds the outside function."] * 14)
    tutor, model, s = lesson(tmp_path, reply(predict()), reply(teach(wall), check()), reply(teach(), check()))
    s.send("ok")
    msg = s.send("Answer: sin 3x (confidence 60%)")
    assert msg.text == "Feeding 3x into sin gives sin 3x: the inside runs first."
    assert any(r.startswith("REFUSED") and "120 words" in r for r in model.tool_results())


def test_maths_counts_as_one_word_toward_the_limit(tmp_path):
    maths = r"Here $$\frac{d}{dx} \sin(3x) = 3 \cos(3x) \cdot 1 + 0 + 0 + 0 + 0 + 0 + 0$$ " * 20
    tutor, model, s = lesson(tmp_path, reply(predict()), reply(teach(maths), check()))
    s.send("ok")
    msg = s.send("Answer: sin 3x (confidence 60%)")
    assert msg.card.kind == "check" and not any("120 words" in r for r in model.tool_results())


# ---------------------------------------------------------------- one story from the start to the goal

def test_the_first_map_tells_the_route_to_the_goal(tmp_path):
    no_route = {k: v for k, v in PLAN.items() if k != "story"}
    tutor, model = make(tmp_path, reply(probe()), reply(DONE), reply(("plan", no_route), ("plan", PLAN), SAY))
    s = tutor.open(LEARN)
    s.send(None)
    msg = s.send("Answer: Two functions added (confidence 90%)")
    assert msg.plan["story"] == PLAN["story"]
    assert any(r.startswith("ERROR") and "story" in r for r in results(tutor, s))


def test_each_idea_to_learn_says_which_question_it_answers(tmp_path):
    no_why = {**PLAN, "nodes": [{k: v for k, v in n.items() if k != "why"} for n in PLAN["nodes"]]}
    tutor, model = make(tmp_path, reply(probe()), reply(DONE), reply(("plan", no_why), ("plan", PLAN), SAY))
    s = tutor.open(LEARN)
    s.send(None)
    s.send("Answer: Two functions added (confidence 90%)")
    errors = [r for r in results(tutor, s) if r.startswith("ERROR")]
    assert errors and "why" in errors[0] and "A function takes" not in errors[0]  # known ideas need no reason


def test_the_route_stays_when_the_map_is_updated_without_it(tmp_path):
    tutor, model, s = lesson(
        tmp_path, reply(predict()), reply(teach(), check()),
        reply(("plan", {k: v for k, v in _taught_map().items() if k != "story"}), BRIDGE, predict("g")))
    s.send("ok")
    s.send("Answer: sin 3x (confidence 60%)")
    msg = s.send("Answer: sin(x^2) (confidence 80%)")
    assert msg.plan["story"] == PLAN["story"]


def test_a_new_idea_opens_with_a_bridge_from_the_last_one(tmp_path):
    tutor, model, s = lesson(
        tmp_path, reply(predict()), reply(teach(), check()),
        reply(("plan", _taught_map()), predict("g")),                  # no bridge: refused
        reply(BRIDGE, predict("g")))
    s.send("ok")
    s.send("Answer: sin 3x (confidence 60%)")
    msg = s.send("Answer: sin(x^2) (confidence 80%)")
    assert msg.card.kind == "predict" and msg.text == BRIDGE[1]["text"]
    assert any(r.startswith("REFUSED") and "bridge" in r for r in model.tool_results())


def test_the_first_idea_needs_no_bridge_because_the_map_introduced_it(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(predict()))
    assert s.send("ok").card.kind == "predict"
