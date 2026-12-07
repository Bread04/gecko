"""R3a (SPEC §8.1): the teaching cycle held in code, through the whole GeckoTutor with a scripted model.

Graded cards, the Prober -> Teacher handoff, the minimal map, teach first (a page of notes and a worked
example, then a check on it), and when an idea turns taught. Each rule is behaviour the student or the
model can see.
"""
import dataclasses

from gecko.core.tutor import GeckoTutor

from scripted_model import ScriptedModel, keyed, reply

LEARN = {"id": "l1", "kind": "learn", "subject": "maths", "goal": "Understand the chain rule.",
         "concepts": ["chain-rule"]}
PLAN = {"nodes": [{"id": "f", "idea": "What a function does", "says": "A function takes an input to an output.", "status": "known"},
                  {"id": "c", "idea": "Composite functions", "says": "A composite function feeds one function into another.", "status": "now",
                   "why": "What does it mean to put one function inside another?"},
                  {"id": "g", "idea": "The chain rule", "says": "The chain rule", "status": "goal",
                   "why": "How fast does a function inside a function change?"}],
        "edges": [{"from": "f", "to": "c"}, {"from": "c", "to": "g"}],
        "story": "You know what a function does. Feed one into another and you get sin(3x); the chain rule "
                 "says how fast that changes. We follow sin(3x) the whole way.",
        "example": "y = sin(3x): how fast does y change when x changes?",
        "track": [{"id": "build", "asks": "How is sin(3x) built from two simpler functions?"},
                  {"id": "rate", "asks": "How fast does sin(3x) change when x changes?"}]}
TRACK = PLAN["track"]
STAGE_OF = {"c": "build", "g": "rate"}  # the stage of the running example each idea's page develops
DONE = ("probe_done", {"strands": [{"strand": "chain rule", "floor": "what a function does",
                                     "ceiling": "composite functions"}]})
SAY = ("say", {"text": "Here is the path from what you know."})
BRIDGE = ("say", {"text": "You can now build sin(3x) from two functions. What is still missing is how fast it "
                          "changes, and that is the chain rule."})


def make(tmp_path, *replies):
    model = ScriptedModel(list(replies))
    return GeckoTutor(model, data_dir=tmp_path), model


def probe(prompt="What is a composite function?", choices=("A function of a function", "Two functions added"),
          answer=None, concept="composite functions", **extra):
    return ("ask", keyed({"kind": "probe", "prompt": prompt, "choices": list(choices), "answer": answer or choices[0],
                          "concept": concept, **extra}))


def predict(node="c"):
    """A predict card: the old cycle's opener, now refused while teaching (teach first)."""
    return ("ask", keyed({"kind": "predict", "prompt": "If g(x) = 3x and f(u) = sin u, what is f(g(x))?",
                          "choices": ["sin 3x", "3 sin x"], "answer": "sin 3x", "node": node}))


def check(node="c", transfer=True, choices=("sin(x^2)", "sin x + x^2")):
    return ("ask", keyed({"kind": "check", "prompt": "For f(u) = sin u and g(x) = x^2, which is f(g(x))?",
                          "choices": list(choices), "answer": choices[0], "node": node, "transfer": transfer}))


NEW_CASE = ("e^(3x)", "e^3 + x")  # a second check on the same idea uses a new example
WORKED = {"problem": "Build f(g(x)) for g(x) = 3x and f(u) = sin u.",
          "steps": [{"step": "Start with the inside: g(x) = 3x.", "why": "The inside function runs first."},
                    {"step": "Feed its output into f: f(3x) = sin 3x.", "why": "f takes whatever g hands it."}],
          "meaning": "sin 3x is sin applied to 3x, not 3 times sin x."}
NOTES = ("A composite function feeds the output of one function into another. In f(g(x)) the inside "
         "function g runs first, and f works on whatever g gives it.")


QUESTION = "How do you build sin(3x) out of two simpler functions?"
WRONG = [{"wrong": "sin(3x) is 3 times sin x", "why": "the 3 multiplies x before sin acts, not after"}]


def page(node="c", notes=NOTES, approach="worked numbers", **extra):
    """A lesson page: the question it answers, the idea in notes, a worked example on the running example,
    and the wrong ideas students hold about it."""
    return ("teach", {"node": node, "title": "Composite functions", "question": QUESTION, "notes": notes,
                      "example": WORKED, "misconceptions": WRONG, "approach": approach,
                      "stage": STAGE_OF.get(node, "build"), **extra})


def repair(text="Smaller: first work out the inside, then put it into the outside.", approach="worked numbers",
           mistake="slip"):
    """A repair page after a missed check: it names the mistake it repairs and how it teaches."""
    return page(notes=text, approach=approach, mistake=mistake)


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
    recall = ("ask", {"kind": "recall", "prompt": "In your own words, what does a composite function do?", "node": "c",
                      "model_answer": "It feeds the output of the inside function into the outside one."})
    tutor, model, s = lesson(
        tmp_path,
        reply(page(), recall),
        reply(("say", {"text": "Close!"})),                      # refused: grade first
        reply(("grade", {"correct": True, "note": "has both parts"}), ("say", {"text": "Yes, both parts."}),
              check(choices=NEW_CASE)),
    )
    s.send("ok")
    msg = s.send("the inside one goes first and its answer goes into the outside one")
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
    assert state.role == "teacher" and state.probe["strands"][0]["ceiling"] == "composite functions"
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
    two = {"nodes": PLAN["nodes"] + [{"id": "h", "idea": "Another goal", "says": "Another goal", "status": "goal"}], "edges": PLAN["edges"]}
    assert "exactly one goal" in _map_error(tmp_path, two)


def test_a_map_cannot_loop(tmp_path):
    loop = {"nodes": PLAN["nodes"], "edges": PLAN["edges"] + [{"from": "g", "to": "c"}]}
    assert "loop" in _map_error(tmp_path, loop)


def test_every_idea_on_the_map_leads_to_the_goal(tmp_path):
    off = {"nodes": PLAN["nodes"] + [{"id": "x", "idea": "Integration by parts", "says": "Integration by parts", "status": "gap"}],
           "edges": PLAN["edges"]}
    assert "not on a path to the goal" in _map_error(tmp_path, off)


def test_known_ideas_sit_only_at_the_bottom(tmp_path):
    upside = {"nodes": [{"id": "f", "idea": "A function", "says": "A function", "status": "gap"},
                        {"id": "c", "idea": "A composite function", "says": "A composite function", "status": "known"},
                        {"id": "g", "idea": "The chain rule", "says": "The chain rule", "status": "goal"}], "edges": PLAN["edges"]}
    assert "bottom" in _map_error(tmp_path, upside)


# ---------------------------------------------------------------- teach first: a page, then its check

def test_an_idea_is_taught_with_a_page_before_any_question(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(check()), reply(page(), check()))
    msg = s.send("ok")
    assert msg.lesson["node"] == "c" and msg.lesson["example"] == WORKED and msg.card.kind == "check"
    refused = [r for r in model.tool_results() if r.startswith("REFUSED")]
    assert refused and "page" in refused[0]


def test_the_teacher_cannot_teach_through_a_predict_card(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(predict()), reply(page(), check()))
    msg = s.send("ok")
    assert msg.card.kind == "check"
    assert any(r.startswith("ERROR") and "kind" in r for r in model.tool_results())


def test_a_worked_example_is_optional_but_included_steps_need_reasons(tmp_path):
    no_example = ("teach", {k: v for k, v in page()[1].items() if k != "example"})
    no_why = page(example={**WORKED, "steps": [{"step": "Start with the inside."}]})
    tutor, model, s = lesson(tmp_path, reply(no_why), reply(no_example, check()))
    s.send("ok")
    errors = [r for r in model.tool_results() if r.startswith("ERROR")]
    assert len(errors) == 1 and "why" in errors[0]
    assert "example" not in tutor.store.load(s.id).pages[-1]


def test_a_focused_page_without_supplementary_sections_can_teach(tmp_path):
    focused = ("teach", {k: v for k, v in page()[1].items() if k not in ("example", "misconceptions")})
    tutor, model, s = lesson(tmp_path, reply(focused, check()))
    msg = s.send("ok")
    assert msg.lesson and msg.card
    assert not [r for r in model.tool_results() if r.startswith(("ERROR", "REFUSED"))]


def test_a_page_longer_than_one_page_is_sent_back(tmp_path):
    wall = " ".join(["The inside function runs first and its output feeds the outside function."] * 25)
    tutor, model, s = lesson(tmp_path, reply(page(notes=wall), check()), reply(page(), check()))
    msg = s.send("ok")
    assert msg.lesson["notes"] == NOTES
    assert any(r.startswith("REFUSED") and "words" in r for r in model.tool_results())


def test_maths_counts_as_one_word_on_a_page(tmp_path):
    maths = r"Here $$\frac{d}{dx} \sin(3x) = 3 \cos(3x) \cdot 1 + 0 + 0 + 0 + 0 + 0 + 0$$ " * 30
    tutor, model, s = lesson(tmp_path, reply(page(notes=maths), check()))
    assert s.send("ok").card.kind == "check"


def test_a_page_turn_ends_with_its_check(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(page()), reply(check()))
    msg = s.send("ok")
    assert msg.lesson and msg.card.kind == "check"
    assert "check" in sent(model) and "card" in sent(model)


def test_teaching_in_chat_is_kept_short_because_teaching_goes_on_a_page(tmp_path):
    chat = " ".join(["The inside function runs first and its output feeds the outside."] * 8)
    tutor, model, s = lesson(tmp_path, reply(("say", {"text": chat}), page(), check()), reply(page(), check()))
    msg = s.send("ok")
    assert msg.card.kind == "check" and chat not in msg.text
    assert any(r.startswith("REFUSED") and "page" in r for r in results(tutor, s))


def test_a_page_and_its_check_reach_the_student_together(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(page(), check()))
    msg = s.send("ok")
    assert NOTES in msg.visible_text() and WORKED["meaning"] in msg.visible_text()  # the leak check covers it
    assert tutor.store.load(s.id).cycle["stage"] == "checking"


# ---------------------------------------------------------------- a check tests the idea, not copying or sums

def test_a_check_whose_answer_is_copied_from_the_page_is_sent_back(tmp_path):
    copied = page(notes=NOTES + " For instance, with g(x) = x^2 inside sin you get sin(x^2).")
    tutor, model, s = lesson(tmp_path, reply(copied, check()), reply(check(choices=NEW_CASE)))
    msg = s.send("ok")
    assert msg.card.choices == list(NEW_CASE)
    refused = [r for r in model.tool_results() if r.startswith("REFUSED")]
    assert refused and "copied" in refused[0]


def test_a_check_whose_right_choice_echoes_the_page_is_sent_back(tmp_path):
    echo = ("ask", {"kind": "check", "prompt": "What happens in f(g(x))?", "node": "c", "transfer": True,
                    "choices": ["the inside function g runs first, and f works on its output", "the two are added"],
                    "answer": "the inside function g runs first, and f works on its output"})
    tutor, model, s = lesson(tmp_path, reply(page(), echo), reply(check()))
    msg = s.send("ok")
    assert msg.card.choices == ["sin(x^2)", "sin x + x^2"]
    assert any(r.startswith("REFUSED") and "wording" in r for r in model.tool_results())


def test_shared_wording_is_fine_when_the_wrong_choices_share_it_too(tmp_path):
    fair = ("ask", {"kind": "check", "prompt": "For f(u) = e^u and g(x) = x^2, which is f(g(x))?", "node": "c",
                    "transfer": True, "answer": "the inside function g runs first: e^(x^2)",
                    "choices": ["the inside function g runs first: e^(x^2)", "the inside function g runs first: (e^x)^2"]})
    tutor, model, s = lesson(tmp_path, reply(page(), fair))
    msg = s.send("ok")
    assert msg.card.kind == "check" and "e^(x^2)" in msg.card.choices[0]


def test_a_first_check_of_bare_numbers_tests_arithmetic_and_is_sent_back(tmp_path):
    sums = ("ask", {"kind": "check", "prompt": "With g(x) = 3x and f(u) = u + 1, what is f(g(2))?", "node": "c",
                    "transfer": False, "choices": ["7", "6"], "answer": "7", "verify": "3*2 + 1"})
    tutor, model, s = lesson(tmp_path, reply(page(), sums), reply(check()))
    msg = s.send("ok")
    assert msg.card.choices == ["sin(x^2)", "sin x + x^2"]
    assert any(r.startswith("REFUSED") and "arithmetic" in r for r in model.tool_results())


def test_a_check_that_repeats_an_answered_card_is_sent_back(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(page(), check(transfer=False)),
                             reply(check(transfer=True)), reply(check(transfer=True, choices=NEW_CASE)))
    s.send("ok")
    msg = s.send("Answer: sin(x^2) (confidence 80%) My thinking: x^2 goes inside sin")
    assert msg.card.choices == list(NEW_CASE)
    assert any(r.startswith("REFUSED") and "new example" in r for r in model.tool_results())


# ---------------------------------------------------------------- the cycle: miss -> repair page, pass -> transfer

def test_a_missed_check_is_taught_again_with_a_repair_page_before_the_next_check(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(page(), check()),
                             reply(check(choices=NEW_CASE)),                       # refused: repair first
                             reply(repair(), check(choices=NEW_CASE)))
    s.send("ok")
    msg = s.send("Answer: sin x + x^2 (confidence 50%)")
    assert msg.graded["correct"] is False and msg.lesson["mistake"] == "slip" and msg.card.choices == list(NEW_CASE)
    state = tutor.store.load(s.id)
    assert state.progress["c"] == {"passed": 0, "open": True, "last_transfer": False}
    assert any(r.startswith("REFUSED") and "repair page" in r for r in model.tool_results())


def test_a_repair_page_names_the_mistake_it_repairs(tmp_path):
    unnamed = page(notes="Smaller: first the inside, then the outside.")
    tutor, model, s = lesson(tmp_path, reply(page(), check()), reply(unnamed, check(choices=NEW_CASE)),
                             reply(repair(), check(choices=NEW_CASE)))
    s.send("ok")
    s.send("Answer: sin x + x^2 (confidence 50%)")
    assert any(r.startswith("REFUSED") and "mistake" in r for r in model.tool_results())


def test_a_passed_check_is_followed_by_a_transfer_check_without_a_new_page(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(page(), check(transfer=False)),
                             reply(("say", {"text": "Yes. Now a new case."}), check(transfer=False, choices=NEW_CASE)),
                             reply(("say", {"text": "Yes. Now a new case."}), check(transfer=True, choices=NEW_CASE)))
    s.send("ok")
    msg = s.send("Answer: sin(x^2) (confidence 80%) My thinking: x^2 goes inside sin")
    assert msg.card.choices == list(NEW_CASE) and msg.lesson is None
    assert any(r.startswith("REFUSED") and "transfer" in r for r in model.tool_results())
    assert "transfer" in sent(model)


def test_a_passed_idea_gets_no_second_page(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(page(), check(transfer=False)),
                             reply(page(), check(transfer=True, choices=NEW_CASE)),
                             reply(check(transfer=True, choices=NEW_CASE)))
    s.send("ok")
    msg = s.send("Answer: sin(x^2) (confidence 80%) My thinking: x^2 goes inside sin")
    assert msg.lesson is None and msg.card.choices == list(NEW_CASE)
    assert any(r.startswith("REFUSED") and "passed" in r for r in results(tutor, s))


# ---------------------------------------------------------------- when an idea turns taught

def _taught_map(status_c="taught"):
    nodes = [dict(n) for n in PLAN["nodes"]]
    nodes[1]["status"] = status_c
    return {"nodes": nodes, "edges": PLAN["edges"], "story": PLAN["story"]}


BRIDGE = ("You can now build sin(3x) from two functions. What is still missing is how fast it changes, and "
          "that is the chain rule.")


def test_an_idea_turns_taught_only_after_its_transfer_check_passes(tmp_path):
    tutor, model, s = lesson(
        tmp_path,
        reply(("plan", _taught_map()), page(), check()),             # too early: refused
        reply(("plan", _taught_map()), page("g", bridge=BRIDGE), check("g", choices=CASE_G)),
    )
    s.send("ok")
    msg = s.send("Answer: sin(x^2) (confidence 80%) My thinking: x^2 goes inside sin")
    assert msg.plan["nodes"][1]["status"] == "taught" and msg.lesson["node"] == "g"
    assert any(r.startswith("ERROR") and "cannot be marked taught" in r for r in results(tutor, s))


CASE_G = ("2x cos(x^2)", "cos(x^2)")


def test_a_passed_check_that_is_not_a_transfer_does_not_make_an_idea_taught(tmp_path):
    tutor, model, s = lesson(
        tmp_path,
        reply(page(), check(transfer=False)),
        reply(("plan", _taught_map()), page("g", bridge=BRIDGE), check("g", choices=CASE_G)),
        reply(check(choices=NEW_CASE)),
    )
    s.send("ok")
    s.send("Answer: sin(x^2) (confidence 80%) My thinking: x^2 goes inside sin")
    assert any(r.startswith("ERROR") and "transfer" in r for r in results(tutor, s))
    assert tutor.store.load(s.id).plan["nodes"][1]["status"] == "now"


def test_an_idea_that_was_a_gap_cannot_become_known(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(("plan", _taught_map("known")), page(), check()))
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
    no_key = ("ask", {"kind": "check", "prompt": "For f(u) = e^u and g(x) = 2x, which is f(g(x))?",
                      "choices": ["$e^{2x}$", "$2e^x$"], "answer": "$e^{2x}$", "node": "c", "transfer": True})
    tutor, model, s = lesson(tmp_path, reply(page(), no_key), reply(check()))
    msg = s.send("ok")
    assert msg.lesson["node"] == "c" and msg.card.choices == ["sin(x^2)", "sin x + x^2"]


def test_tool_call_markup_written_into_text_never_reaches_the_student(tmp_path):
    leaky = ("say", {"text": "Same rule, new function.\n\n<｜｜DSML｜｜ calls>\n"
                             "<｜｜DSML｜｜ parameter name=\"answer\">$e^{2x} + C$"})
    tutor, model = make(tmp_path, reply(leaky, probe()))
    msg = tutor.open(LEARN).send(None)
    assert msg.text == "Same rule, new function." and "e^{2x}" not in msg.visible_text()


# ---------------------------------------------------------------- the idea being learned

def test_a_map_with_ideas_to_learn_marks_one_as_learning_now(tmp_path):
    unmarked = {**PLAN, "nodes": [dict(n, status="gap") if n["id"] == "c" else n for n in PLAN["nodes"]]}
    tutor, model = make(tmp_path, reply(probe()), reply(DONE), reply(("plan", unmarked), ("plan", PLAN), SAY))
    s = tutor.open(LEARN)
    s.send(None)
    msg = s.send("Answer: Two functions added (confidence 90%)")
    assert msg.plan["nodes"][1]["status"] == "now"
    assert any(r.startswith("ERROR") and "now" in r for r in results(tutor, s))


def test_the_idea_learning_now_needs_its_foundations_held(tmp_path):
    early = {**PLAN, "nodes": [dict(PLAN["nodes"][0], status="gap"), PLAN["nodes"][1], PLAN["nodes"][2]]}
    tutor, model = make(tmp_path, reply(probe()), reply(DONE), reply(("plan", early), ("plan", PLAN), SAY))
    s = tutor.open(LEARN)
    s.send(None)
    s.send("Answer: Two functions added (confidence 90%)")
    assert tutor.store.load(s.id).plan["nodes"][0]["status"] == "known"
    assert any(r.startswith("ERROR") and "foundations" in r for r in results(tutor, s))


def test_a_page_teaches_the_idea_learning_now(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(page("g"), check("g", choices=CASE_G)), reply(page(), check()))
    msg = s.send("ok")
    assert msg.lesson["node"] == "c"
    assert any(r.startswith("REFUSED") and "learning now" in r for r in model.tool_results())


def test_a_teaching_card_says_which_idea_on_the_map_it_belongs_to(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(page(), check()))
    assert s.send("ok").card.node == "c"


# ---------------------------------------------------------------- one story, one running example

def test_the_first_map_tells_the_route_to_the_goal(tmp_path):
    no_route = {k: v for k, v in PLAN.items() if k != "story"}
    tutor, model = make(tmp_path, reply(probe()), reply(DONE), reply(("plan", no_route), ("plan", PLAN), SAY))
    s = tutor.open(LEARN)
    s.send(None)
    msg = s.send("Answer: Two functions added (confidence 90%)")
    assert msg.plan["story"] == PLAN["story"]
    assert any(r.startswith("ERROR") and "story" in r for r in results(tutor, s))


def test_the_first_map_names_the_running_example(tmp_path):
    no_example = {k: v for k, v in PLAN.items() if k != "example"}
    tutor, model = make(tmp_path, reply(probe()), reply(DONE), reply(("plan", no_example), ("plan", PLAN), SAY))
    s = tutor.open(LEARN)
    s.send(None)
    msg = s.send("Answer: Two functions added (confidence 90%)")
    assert msg.plan["example"] == PLAN["example"]
    assert any(r.startswith("ERROR") and "running example" in r for r in results(tutor, s))


def test_each_idea_to_learn_says_which_question_it_answers(tmp_path):
    no_why = {**PLAN, "nodes": [{k: v for k, v in n.items() if k != "why"} for n in PLAN["nodes"]]}
    tutor, model = make(tmp_path, reply(probe()), reply(DONE), reply(("plan", no_why), ("plan", PLAN), SAY))
    s = tutor.open(LEARN)
    s.send(None)
    s.send("Answer: Two functions added (confidence 90%)")
    errors = [r for r in results(tutor, s) if r.startswith("ERROR")]
    assert errors and "why" in errors[0] and "A function takes" not in errors[0]  # known ideas need no reason


def test_the_route_and_example_stay_when_the_map_is_updated_without_them(tmp_path):
    tutor, model, s = lesson(
        tmp_path, reply(page(), check()),
        reply(("plan", {k: v for k, v in _taught_map().items() if k != "story"}), page("g", bridge=BRIDGE),
              check("g", choices=CASE_G)))
    s.send("ok")
    msg = s.send("Answer: sin(x^2) (confidence 80%) My thinking: x^2 goes inside sin")
    assert msg.plan["story"] == PLAN["story"] and msg.plan["example"] == PLAN["example"]


def test_a_new_idea_opens_with_a_bridge_from_the_last_one(tmp_path):
    tutor, model, s = lesson(
        tmp_path, reply(page(), check()),
        reply(("plan", _taught_map()), page("g"), check("g", choices=CASE_G)),          # no bridge: refused
        reply(page("g", bridge=BRIDGE), check("g", choices=CASE_G)))
    s.send("ok")
    msg = s.send("Answer: sin(x^2) (confidence 80%) My thinking: x^2 goes inside sin")
    assert msg.lesson["bridge"] == BRIDGE and msg.card.node == "g"
    assert any(r.startswith("REFUSED") and "bridge" in r for r in model.tool_results())


def test_the_first_idea_needs_no_bridge_because_the_map_introduced_it(tmp_path):
    tutor, model, s = lesson(tmp_path, reply(page(), check()))
    assert s.send("ok").lesson["node"] == "c"


def test_a_formula_copied_from_the_page_in_other_typesetting_is_still_a_copy():
    """Live (app-52bc6405): the page boxed the formula in LaTeX; the check's right choice typed it plainly."""
    from gecko.core import lesson as L
    page_text = r"> **Joint, two ways:** $P(A \text{ and } B) = P(B|A)\,P(A) = P(A|B)\,P(B)$."
    card = {"answer": "P(A and B) = P(B|A)P(A) = P(A|B)P(B)"}
    assert L.copied(card, page_text)
    assert L.copied({"answer": r"$P(A \cap B) = P(B|A) \cdot P(A)$"}, "P(A and B) = P(B|A) P(A)")
    assert not L.copied({"answer": "P(R and W) = P(W|R)P(R)"}, page_text)
