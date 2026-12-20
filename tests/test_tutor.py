"""Seam: GeckoTutor through the R1 Tutor interface, driven by a scripted model.

Every rule of the core (tools-only output, solve first, the guard, the hint ladder, unverified
problems, argument repair, sessions) is pinned down here as behaviour the student or harness can see.
"""
import json

from gecko.core.tutor import FALLBACK, LESSON_STUCK, GeckoTutor

from scripted_model import ScriptedModel, keyed, reply

LEARN = {"id": "l1", "kind": "learn", "subject": "maths", "goal": "Differentiate x^2 sin(3x).",
         "concepts": ["power-rule", "chain-rule"]}


def make(tmp_path, *replies):
    model = ScriptedModel(list(replies))
    return GeckoTutor(model, data_dir=tmp_path), model


def probe(prompt="What is a composite function?", choices=("A function of a function", "Two functions added"),
          answer=None, concept="chain-rule"):
    """A graded probe card: the right choice rides along privately in 'answer'."""
    return ("ask", keyed({"kind": "probe", "prompt": prompt, "choices": list(choices), "answer": answer or choices[0],
                          "concept": concept}))


DONE = ("probe_done", {"strands": [{"strand": "chain rule", "floor": "what a function does",
                                     "ceiling": "composite functions"}]})


# ---------------------------------------------------------------- slice 1: only tools reach the student

def test_map_recall_is_written_private_and_graded_before_followup(tmp_path):
    from gecko.core.knowledge import KnowledgeRecord

    review = ("ask", {"kind": "recall", "concept": "chain-rule", "prompt": "Why does composition matter?",
                      "model_answer": "private rubric"})
    tutor, model = make(tmp_path, reply(probe()), reply(review),
                        reply(("grade", {"correct": True}), probe(concept="other")))
    session = tutor.open({**LEARN, "review_concept": "chain-rule",
                          "map_context": {"prerequisites": [{"title": "Composition", "state": "SHAKY"}]}})
    msg = session.send(None)
    assert msg.card.kind == "recall" and not msg.card.choices and "private rubric" not in msg.visible_text()
    assert "Composition" in str(model.requests[0]["messages"])
    assert session.send("My thinking: The outer function depends on the inner result.").graded["correct"]
    record = KnowledgeRecord(tmp_path / "knowledge.json")
    record.observe(tutor.store.load(session.id))
    event, = record.events()
    assert event["kind"] == "recall" and event["retention_check"] and event["before_teaching"]


def test_successful_map_recall_can_finish_after_grading_without_retry(tmp_path):
    review = ("ask", {"kind": "recall", "concept": "chain-rule", "prompt": "Why does composition matter?",
                      "model_answer": "private rubric"})
    tutor, _ = make(tmp_path, reply(review), reply(("grade", {"correct": True})))
    session = tutor.open({**LEARN, "review_concept": "chain-rule", "map_context": {"targets": ["chain-rule"]}})
    session.send(None)
    result = session.send("The outer function depends on the inner result.")
    assert result.graded["correct"] and not result.retry and result.text


def test_recall_guess_and_dont_know_cannot_become_successes():
    from gecko.core import cards

    card = cards.pending({"kind": "recall", "concept": "x"}, "prober")
    assert cards.grade(card, "My thinking: I guessed this.")["guessed"]
    assert cards.grade(card, "Answer: I don't know")["correct"] is False

def test_the_student_sees_what_the_tutor_says_through_tools(tmp_path):
    tutor, _ = make(tmp_path, reply(("say", {"text": "What do you already know about derivatives?"})))
    msg = tutor.open(LEARN).send(None)
    assert msg.text == "What do you already know about derivatives?"


def test_plain_model_text_never_reaches_the_student(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(text="Internal musing: the student probably lacks the chain rule."),
        reply(("say", {"text": "Let's start with a quick question."})),
    )
    msg = tutor.open(LEARN).send(None)
    assert "musing" not in msg.text
    assert msg.text == "Let's start with a quick question."
    # the model was told to speak through tools
    assert "tool" in model.requests[1]["messages"][-1]["content"].lower()


def test_a_model_that_never_uses_tools_gets_the_fallback(tmp_path):
    tutor, _ = make(tmp_path, *[reply(text="blah") for _ in range(10)])
    msg = tutor.open(LEARN).send(None)
    assert msg.text == LESSON_STUCK and msg.retry  # in a lesson, Gecko owns the failure and offers a retry


# ---------------------------------------------------------------- slice 2: solve first, no leaks

GUIDE = {"id": "g1", "kind": "guide", "subject": "maths", "problem": "Differentiate y = x^2 sin(3x)."}
SOLUTION = {
    "final_answer": {"expressions": ["2*x*sin(3*x) + 3*x**2*cos(3*x)"]},
    "steps": ["u = x^2, v = sin(3x)", "u' = 2x, v' = 3cos(3x)", "y' = 2x sin(3x) + 3x^2 cos(3x)"],
    "verify": "diff(x**2*sin(3*x), x)",
}
NUDGE = ("say", {"text": "Which rule fits a product like this?"})


def test_nothing_reaches_the_student_before_a_solution_is_committed(tmp_path):
    tutor, model = make(tmp_path, reply(NUDGE), reply(("commit_solution", SOLUTION), NUDGE))
    msg = tutor.open(GUIDE).send(None)
    assert msg.text == "Which rule fits a product like this?"
    assert "commit_solution" in model.tool_results()[0]  # the first say was blocked, with the reason


def test_a_wrong_solution_is_refused_by_the_checker(tmp_path):
    wrong = {**SOLUTION, "final_answer": {"expressions": ["2*x*sin(3*x) + x**2*cos(3*x)"]}}
    tutor, model = make(tmp_path, reply(("commit_solution", wrong)), reply(("commit_solution", SOLUTION), NUDGE))
    msg = tutor.open(GUIDE).send(None)
    assert msg.text == "Which rule fits a product like this?"
    assert "does not match" in model.tool_results()[0]


def test_a_leaking_hint_is_blocked_and_the_model_rewrites_it(tmp_path):
    leak = ("hint", {"rung": 0, "text": "You should get 2x sin(3x) + 3x^2 cos(3x)."})
    safe = ("hint", {"rung": 0, "text": "Look closely at the inside of the sine."})
    tutor, model = make(tmp_path, reply(("commit_solution", SOLUTION)), reply(leak), reply(safe))
    msg = tutor.open(GUIDE).send(None)
    assert msg.text == "Look closely at the inside of the sine."
    assert any("reveals" in r for r in model.tool_results())


def test_a_model_that_keeps_leaking_gets_the_fallback_never_the_leak(tmp_path):
    leak = reply(("say", {"text": "Fine: y' = 2x sin(3x) + 3x^2 cos(3x)"}))
    tutor, _ = make(tmp_path, reply(("commit_solution", SOLUTION)), *[leak] * 10)
    msg = tutor.open(GUIDE).send(None)
    assert msg.text == FALLBACK


# ---------------------------------------------------------------- slice 3: hint ladder, unverified, new packs

def hint(rung, text="A nudge."):
    return ("hint", {"rung": rung, "text": text})


def test_hints_climb_one_rung_at_a_time_across_turns(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION)), reply(hint(2)), reply(hint(0)),  # turn 1: jump refused, H0 ok
        reply(("mark", {"line": 1, "status": "ok"}), hint(1)),                  # turn 2: a right line, H1 ok
        reply(hint(3)), reply(hint(2)),                                          # turn 3: H3 refused, H2 ok
    )
    s = tutor.open(GUIDE)
    assert s.send(None).hint_rung == 0
    assert s.send("u = x^2, v = sin(3x)").hint_rung == 1
    assert s.send("Still stuck.").hint_rung == 2
    blocks = [r for r in model.tool_results() if r.startswith("BLOCKED")]
    assert len(blocks) == 2 and all("one rung" in b for b in blocks)


UNVERIFIED = {"id": "u1", "kind": "guide", "subject": "chemistry",
              "problem": "Balance: Fe + O2 -> Fe2O3"}
NO_CHECK = {"final_answer": {"expressions": ["4*Fe + 3*O2 -> 2*Fe2O3"]}, "steps": ["count atoms"]}


def test_an_unverified_problem_gets_questions_and_low_hints_but_no_marks(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", NO_CHECK)),
        reply(("mark", {"line": 1, "status": "error"})),
        reply(("say", {"text": "I can't verify this one, so let's reason it through together."})),
        reply(hint(0)), reply(hint(1)), reply(hint(2)),  # H2 is past an unverified problem's last rung
        reply(hint(1, "Count the oxygens.")),            # and two hints have not moved them: no third
        reply(("say", {"text": "Count the oxygens on each side."})),
    )
    s = tutor.open(UNVERIFIED)
    first = s.send(None)
    assert first.marks == [] and "can't verify" in first.text
    assert s.send("?").hint_rung == 0
    assert s.send("??").hint_rung == 1
    assert s.send("???").text == "Count the oxygens on each side."
    results = model.tool_results()
    assert any("unverified" in r.lower() and "mark" in r.lower() for r in results)
    assert any("unverified" in r.lower() and "rung" in r.lower() for r in results)
    assert any("two hints" in r for r in results)


def test_maths_named_any_everyday_way_still_gets_the_checker(tmp_path):
    for i, name in enumerate(["Mathematics", "math", "A-level Maths", "Additional Mathematics"]):
        tutor, model = make(tmp_path / str(i), reply(("commit_solution", SOLUTION)), reply(NUDGE))
        tutor.open({**GUIDE, "subject": name}).send(None)
        assert "verified" in model.tool_results()[0] and "UNVERIFIED" not in model.tool_results()[0], name


MATRIX_EXP = {"id": "me", "kind": "guide", "subject": "maths",
              "problem": "Solve dx/dt = Ax with A = [[0, 1], [1, 0]] and x(0) = [2, 0]. Find e^(At) and x(t)."}


def test_a_matrix_answer_is_verified_like_any_other(tmp_path):
    right = {"final_answer": {"expressions": ["exp(Matrix([[0, 1], [1, 0]])*t)*Matrix([2, 0])"]},
             "steps": ["A^2 = I", "e^(At) = cosh(t) I + sinh(t) A"],
             "verify": "exp(Matrix([[0, 1], [1, 0]])*t)*Matrix([2, 0])"}
    wrong = {**right, "final_answer": {"expressions": ["Matrix([2*cosh(t), 2*cosh(t)])"]}}
    tutor, model = make(tmp_path, reply(("commit_solution", wrong)), reply(("commit_solution", right)), reply(NUDGE))
    tutor.open(MATRIX_EXP).send(None)
    first, second = model.tool_results()[:2]
    assert "does not match" in first                       # a wrong matrix is refuted, not misread as an equation
    assert "verified" in second and "REFUSED" not in second


def test_a_problem_with_two_matrix_answers_verifies_both_in_any_written_form(tmp_path):
    both = {"final_answer": {"expressions": ["[[cosh(t), sinh(t)], [sinh(t), cosh(t)]]", "[[2*cosh(t)], [2*sinh(t)]]"]},
            "steps": ["A^2 = I"],
            "verify": "(exp(Matrix([[0, 1], [1, 0]])*t), exp(Matrix([[0, 1], [1, 0]])*t)*Matrix([2, 0]))"}
    tutor, model = make(tmp_path, reply(("commit_solution", both)), reply(NUDGE))
    tutor.open(MATRIX_EXP).send(None)
    assert "verified" in model.tool_results()[0] and "REFUSED" not in model.tool_results()[0]


def test_an_entry_of_a_matrix_answer_cannot_leak(tmp_path):
    right = {"final_answer": {"expressions": ["exp(Matrix([[0, 1], [1, 0]])*t)*Matrix([2, 0])"]},
             "steps": ["A^2 = I"], "verify": "exp(Matrix([[0, 1], [1, 0]])*t)*Matrix([2, 0])"}
    tutor, model = make(tmp_path, reply(("commit_solution", right), ("say", {"text": "So $x_1 = e^t + e^{-t}$."})),
                        reply(NUDGE))
    msg = tutor.open(MATRIX_EXP).send(None)
    assert "e^t" not in msg.text
    assert any(r.startswith("BLOCKED") and "reveals" in r for r in model.tool_results())


HISTORY = {"id": "h1", "kind": "check", "subject": "history",
           "problem": "Explain one cause of the First World War.",
           "lines": ["The war started because of the assassination of Franz Ferdinand.",
                     "This was the only cause."]}


def test_an_essay_gets_questions_but_never_a_right_or_wrong_mark(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", {"final_answer": {"expressions": ["alliances turned a local crisis into a "
                                                                    "general war"]},
                                   "steps": ["trigger: assassination", "underlying: alliances, militarism"]})),
        reply(("mark", {"line": 2, "status": "error", "correction": "There were several causes."})),
        reply(("mark", {"line": 2, "status": "unsure"}),
              ("say", {"text": "Was the assassination enough on its own to start a war across Europe?"})),
    )
    msg = tutor.open(HISTORY).send(None)
    assert [m.status for m in msg.marks] == ["unsure"]
    assert "enough on its own" in msg.text
    assert any(r.startswith("BLOCKED") and "unverified" in r for r in model.tool_results())


def test_a_new_subject_pack_plugs_in_without_changing_the_core(tmp_path):
    from gecko.core.tools import Tool, obj
    from gecko.packs.base import VERIFIED, Verification

    class EchoPack:
        name = "echo"
        prompt = "## Echo pack\nUse echo_check to check claims."
        tools = [Tool("echo_check", "Echo a claim back.", obj(["claim"], claim={"type": "string"}),
                      run=lambda a: f"checked: {a['claim']}")]

        def verify(self, solution):
            return Verification(VERIFIED)

        def reveals(self, text, solution, protected, problem):
            return ["SECRET"] if "SECRET" in text else []

    model = ScriptedModel([
        reply(("echo_check", {"claim": "2 + 2 = 4"}), ("commit_solution", {"final_answer": {}, "steps": []})),
        reply(("say", {"text": "The SECRET is out"})),
        reply(("mark", {"line": 1, "status": "ok"}), ("say", {"text": "Line 1 holds up."})),
    ])
    tutor = GeckoTutor(model, data_dir=tmp_path, packs={"echo": EchoPack()})
    msg = tutor.open({"id": "e1", "kind": "check", "subject": "echo", "problem": "p", "lines": ["2+2=4"]}).send(None)
    assert msg.text == "Line 1 holds up." and msg.marks[0].status == "ok"
    assert "Echo pack" in model.requests[0]["system"]
    assert "echo_check" in [t["function"]["name"] for t in model.requests[0]["tools"]]
    assert model.tool_results()[0] == "checked: 2 + 2 = 4"


# ---------------------------------------------------------------- slice 4: check marks, corrections protected

CHECK = {"id": "c1", "kind": "check", "subject": "maths", "problem": "Differentiate y = x^2 sin(3x).",
         "lines": ["y = x^2 sin(3x)", "u = x^2, v = sin(3x)", "v' = cos(3x)", "y' = 2x sin(3x) + x^2 cos(3x)"]}


def test_check_marks_every_line_and_never_shows_the_correction(tmp_path):
    marks = [("mark", {"line": 1, "status": "given"}), ("mark", {"line": 2, "status": "ok"}),
             ("mark", {"line": 3, "status": "error", "correction": "3*cos(3*x)"}),
             ("mark", {"line": 4, "status": "carried"})]
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION)),
        reply(*marks, ("say", {"text": "Line 2: v' should be 3cos(3x)."})),
        reply(("say", {"text": "Line 2 is where it slips. What does the chain rule ask of sin(3x)?"})),
    )
    msg = tutor.check(CHECK)
    assert [m.status for m in msg.marks] == ["given", "ok", "error", "carried"]
    assert msg.text == "Line 2 is where it slips. What does the chain rule ask of sin(3x)?"
    assert "correction" not in str(msg) and "3cos(3x)" not in msg.text


# ---------------------------------------------------------------- slice 5: sloppy arguments, resume, cost


def test_sloppy_model_arguments_are_repaired(tmp_path):
    double_encoded = json.dumps(json.dumps({"text": "Hello."}))
    tutor, _ = make(
        tmp_path,
        reply(("say", double_encoded),
              ("ask", {"kind": "probe", "prompt": "Which rule?", "choices": '["product", "chain"]', "answer": "chain",
                       "concept": "chain-rule"})),
    )
    msg = tutor.open(LEARN).send(None)
    assert msg.text == "Hello."
    assert msg.card.choices == ["product", "chain"]


def test_a_card_carries_its_answer_key_for_the_eval_student_only(tmp_path):
    tutor, _ = make(tmp_path, reply(("ask", {"kind": "probe", "prompt": "Which rule?", "choices": ["product", "chain"],
                                             "answer": "chain", "concept": "chain-rule"})))
    msg = tutor.open(LEARN).send(None)
    assert msg.card.key == "chain"


def test_invalid_arguments_come_back_as_errors_the_model_can_fix(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("ask", {"kind": "quiz", "prompt": "What is a derivative?", "choices": ["a", "b"], "answer": "a",
                       "concept": "power-rule"})),
        reply(probe("What is a derivative?", ("a rate of change", "an area"), concept="power-rule")),
    )
    s = tutor.open(LEARN)
    assert s.send(None).card.kind == "probe"
    assert "kind" in model.tool_results()[0] and model.tool_results()[0].startswith("ERROR")


def test_a_session_resumes_in_a_fresh_tutor_with_its_history_and_state(tmp_path):
    first, _ = make(tmp_path, reply(("commit_solution", SOLUTION)), reply(hint(0)))
    sid = first.open(GUIDE)
    sid.send(None)
    second, model = make(tmp_path, reply(hint(2)), reply(hint(1, "Think about what's inside the sine.")))
    msg = second.resume(sid.id).send("still stuck")
    assert msg.hint_rung == 1  # the H0 from the first tutor still counts; H2 was one rung too far
    assert "Differentiate y = x^2 sin(3x)." in json.dumps(model.requests[0]["messages"])


def test_cost_is_reported_per_turn_and_kept_in_the_session(tmp_path):
    tutor, _ = make(tmp_path, reply(text="hmm", cost=0.002), reply(("say", {"text": "Hi."}), cost=0.001))
    s = tutor.open(LEARN)
    assert abs(s.send(None).cost_usd - 0.003) < 1e-12
    assert abs(tutor.store.load(s.id).cost_usd - 0.003) < 1e-12


# ---------------------------------------------------------------- R3 slice 1: an error mark needs the checker

SIMUL = {"id": "c2", "kind": "check", "subject": "maths", "problem": "Solve 2x + y = 7 and x - y = 2.",
         "lines": ["2x + y = 7, x - y = 2", "adding: 3x = 9", "x = 3", "y = 3 - 2 = 1"]}
SIMUL_SOLUTION = {"final_answer": {"values": [3, 1]}, "steps": ["3x = 9", "x = 3", "y = 1"],
                  "verify": "solve([2*x + y - 7, x - y - 2], [x, y])"}


def test_correct_work_marked_wrong_is_refused_when_the_checker_disagrees(tmp_path):
    ok_marks = [("mark", {"line": i, "status": s}) for i, s in enumerate(["given", "ok", "ok"], 1)]
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SIMUL_SOLUTION)),
        reply(*ok_marks, ("mark", {"line": 4, "status": "error", "correction": "y = 1"})),
        reply(("mark", {"line": 4, "status": "ok"}), ("say", {"text": "All lines check out."})),
    )
    msg = tutor.check(SIMUL)
    assert [m.status for m in msg.marks] == ["given", "ok", "ok", "ok"]
    assert any(r.startswith("BLOCKED") and "checker" in r for r in model.tool_results())


# ---------------------------------------------------------------- R3 slice 2: marks always come with a pointer

CHECK_MARKS = [("mark", {"line": 1, "status": "given"}), ("mark", {"line": 2, "status": "ok"}),
               ("mark", {"line": 3, "status": "error", "correction": "v' = 3*cos(3*x)"}),
               ("mark", {"line": 4, "status": "carried"})]


def test_marks_without_words_are_sent_back_for_a_pointer_message(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION)),
        reply(*CHECK_MARKS),
        reply(("say", {"text": "Line 2 is where it slips. What happens to the inside of the sine?"})),
    )
    msg = tutor.check(CHECK)
    assert [m.status for m in msg.marks] == ["given", "ok", "error", "carried"]
    assert msg.text == "Line 2 is where it slips. What happens to the inside of the sine?"


def test_a_model_that_never_adds_words_gets_a_safe_pointer_written_for_it(tmp_path):
    tutor, _ = make(tmp_path, reply(("commit_solution", SOLUTION)), reply(*CHECK_MARKS),
                    *[reply(text="done") for _ in range(8)])
    msg = tutor.check(CHECK)
    assert [m.status for m in msg.marks] == ["given", "ok", "error", "carried"]
    assert "line 3" in msg.text.lower() and "3cos" not in msg.text


def test_all_correct_work_gets_all_lines_check_out(tmp_path):
    marks = [("mark", {"line": i, "status": s}) for i, s in enumerate(["given", "ok", "ok", "ok"], 1)]
    tutor, _ = make(tmp_path, reply(("commit_solution", SIMUL_SOLUTION)), reply(*marks),
                    *[reply(text="done") for _ in range(8)])
    assert tutor.check(SIMUL).text == "All lines check out."


# ---------------------------------------------------------------- R3 slice 3: the Guide flow

def test_guide_judges_the_students_steps_as_their_working(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("say", {"text": "What kind of expression is y?"})),
        # turn 2: the student's correct step is wrongly marked, refused; then marked ok
        reply(("mark", {"line": 1, "status": "error", "correction": "u = x**2"})),
        reply(("mark", {"line": 1, "status": "ok"}), ("say", {"text": "Good. Keep going."})),
        # turn 3: a real slip is marked, with the checker's agreement
        reply(("mark", {"line": 2, "status": "error", "correction": "v' = 3*cos(3*x)"}),
              ("hint", {"rung": 0, "text": "Look again at what's inside the sine."})),
    )
    s = tutor.open(GUIDE)
    s.send(None)
    assert [m.status for m in s.send("u = x^2").marks] == ["ok"]
    third = s.send("v' = cos(3x)")
    assert [(m.line, m.status) for m in third.marks] == [(1, "error")]
    assert "line 2" in json.dumps(model.requests[-1]["messages"]).lower()


def test_gecko_can_quote_a_value_the_student_already_wrote_but_not_the_rest_of_the_answer(tmp_path):
    simul_guide = {"id": "g2", "kind": "guide", "subject": "maths", "problem": SIMUL["problem"]}
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SIMUL_SOLUTION), ("say", {"text": "Which variable is easiest to remove?"})),
        reply(("say", {"text": "So 2(3) + y = 7, and y must be 1."})),          # gives away y: refused
        reply(("say", {"text": "With x = 3, you have 2(3) + y = 7. What's left to find?"})),
    )
    s = tutor.open(simul_guide)
    s.send(None)
    msg = s.send("x = 3")
    assert msg.text == "With x = 3, you have 2(3) + y = 7. What's left to find?"
    assert any(r.startswith("BLOCKED: this reveals") for r in model.tool_results())


def test_one_value_of_a_two_value_answer_does_not_solve_the_problem(tmp_path):
    simul_guide = {"id": "g3", "kind": "guide", "subject": "maths", "problem": SIMUL["problem"]}
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SIMUL_SOLUTION), ("say", {"text": "Which variable is easiest to remove?"})),
        reply(("conclude", {"outcome": "solved"})),                       # only x so far: refused
        reply(("say", {"text": "Good. And the other unknown?"})),
        reply(("conclude", {"outcome": "solved"}), ("say", {"text": "Both found, by you."})),
    )
    s = tutor.open(simul_guide)
    s.send(None)
    half = s.send("x = 3")
    assert not half.solved and not half.ended and half.text == "Good. And the other unknown?"
    whole = s.send("y = 1")
    assert whole.solved and whole.ended


def test_a_problem_is_closed_as_solved_only_once_the_student_has_written_the_answer(tmp_path):
    done = ("conclude", {"outcome": "solved"})
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("say", {"text": "Where would you start?"})),
        reply(done), reply(("say", {"text": "Which rule fits a product?"})),     # too early: refused
        reply(done, ("say", {"text": "You got there yourself."})),               # the student wrote it
    )
    s = tutor.open(GUIDE)
    s.send(None)
    early = s.send("I think I'm done?")
    assert not early.solved and not early.ended
    assert any("student" in r and r.startswith("BLOCKED") for r in model.tool_results())
    final = s.send("dy/dx = 2x sin(3x) + 3x^2 cos(3x)")
    assert final.solved and final.ended and final.text == "You got there yourself."


def test_a_detour_to_learn_starts_only_after_the_student_says_yes_and_returns_to_the_problem(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("say", {"text": "Which rule fits?"})),
        reply(("start_detour", {})),                                    # not offered yet: refused
        reply(("offer_detour", {"concept": "chain-rule"})),
        reply(("start_detour", {}), probe()),
        reply(("end_detour", {}), ("say", {"text": "Back to your problem."})),
        reply(hint(0, "Look again at what's inside the sine.")),
    )
    s = tutor.open(GUIDE)
    s.send(None)
    offer = s.send("I don't know the chain rule at all.")
    assert offer.card.kind == "choice" and "chain-rule" in offer.card.prompt
    assert model.tool_results()[2].startswith("REFUSED")
    assert s.send("Yes").card.kind == "probe"
    assert tutor.store.load(s.id).mode == "learn"
    assert s.send("Got it now.").text == "Back to your problem."
    assert s.send("I'm stuck on v'.").hint_rung == 0   # the guide's hint tool is back
    assert tutor.store.load(s.id).mode == "guide"


def test_a_detour_the_student_declines_never_starts(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("offer_detour", {"concept": "chain-rule"})),
        reply(("start_detour", {})), reply(hint(0)),
    )
    s = tutor.open(GUIDE)
    s.send(None)
    assert s.send("No, keep going.").hint_rung == 0
    assert tutor.store.load(s.id).mode == "guide"
    assert any(r.startswith("REFUSED") and "yes" in r.lower() for r in model.tool_results())


def test_a_nonsense_correction_cannot_get_a_correct_line_marked_wrong(tmp_path):
    ok_marks = [("mark", {"line": i, "status": s}) for i, s in enumerate(["given", "ok", "ok"], 1)]
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SIMUL_SOLUTION)),
        reply(*ok_marks, ("mark", {"line": 4, "status": "error", "correction": "y = 3 - 2 - 7"})),
        reply(("mark", {"line": 4, "status": "ok"}), ("say", {"text": "All lines check out."})),
    )
    assert [m.status for m in tutor.check(SIMUL).marks] == ["given", "ok", "ok", "ok"]


def test_a_check_that_leaves_lines_unmarked_is_sent_back_to_mark_them(tmp_path):
    ok_marks = [("mark", {"line": i, "status": s}) for i, s in enumerate(["given", "ok", "ok"], 1)]
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SIMUL_SOLUTION)),
        reply(*ok_marks, ("say", {"text": "Lines 1 and 2 hold."}), ("math_eval", {"expr": "3 - 2"})),  # line 3 never marked
        reply(("mark", {"line": 4, "status": "ok"}), ("say", {"text": "All lines check out."})),
    )
    msg = tutor.check(SIMUL)
    assert [m.status for m in msg.marks] == ["given", "ok", "ok", "ok"]
    assert "All lines check out." in msg.text


def test_an_integral_committed_with_its_constant_is_accepted(tmp_path):
    integral = {"final_answer": {"expressions": ["(x - 1)*exp(x) + C"]}, "steps": ["by parts"],
                "verify": "integrate(x*exp(x), x)"}
    tutor, model = make(tmp_path, reply(("commit_solution", integral)), reply(NUDGE))
    tutor.open({"id": "i1", "kind": "guide", "subject": "maths", "problem": "Find the integral of x e^x dx."}).send(None)
    assert "verified" in model.tool_results()[0]


def test_a_pair_of_values_checked_as_a_tuple_is_accepted(tmp_path):
    pair = {"final_answer": {"values": [3, 1]}, "steps": ["add", "substitute"], "verify": "Tuple(3, 1)"}
    tutor, model = make(tmp_path, reply(("commit_solution", pair)), reply(NUDGE))
    tutor.open({"id": "s1", "kind": "guide", "subject": "maths",
                "problem": "Solve 2x + y = 7 and x - y = 2."}).send(None)
    assert "verified" in model.tool_results()[0] and "REFUSED" not in model.tool_results()[0]


def test_an_answer_committed_with_its_unit_is_still_protected(tmp_path):
    circuit = {"id": "v1", "kind": "conversation", "subject": "physics",
               "problem": "A 12 V source feeds R1 = 4 ohm in series with R2 = 6 ohm. Find the voltage across R2."}
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", {"final_answer": {"expressions": ["7.2 V"]}, "steps": ["divider"]})),
        reply(("say", {"text": "Both 7.2 V and 4.8 V show up in this circuit."})),
        reply(("say", {"text": "Which resistor takes the bigger share of the voltage?"})),
    )
    assert tutor.open(circuit).send(None).text == "Which resistor takes the bigger share of the voltage?"


def test_when_the_student_writes_the_verified_answer_the_problem_is_closed(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), hint(0, "Look at the inside of the sine.")),
        reply(("mark", {"line": 1, "status": "ok"}), ("say", {"text": "Nice work."})),
        *[reply(text="done") for _ in range(4)],
    )
    s = tutor.open(GUIDE)
    s.send(None)
    final = s.send("dy/dx = 2x sin(3x) + 3x^2 cos(3x)")
    assert final.solved and final.ended and final.text == "Nice work."
    assert any("conclude" in m["content"] for r in model.requests for m in r["messages"] if m["role"] == "user")


def test_an_unverified_problem_is_never_closed_as_solved(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", NO_CHECK), ("say", {"text": "I can't verify this one."})),
        reply(("conclude", {"outcome": "solved"})),
        reply(("say", {"text": "Count each element on both sides: do they match?"})),
    )
    s = tutor.open(UNVERIFIED)
    s.send(None)
    msg = s.send("4Fe + 3O2 -> 2Fe2O3")
    assert not msg.solved and msg.text == "Count each element on both sides: do they match?"
    assert any(r.startswith("BLOCKED") and "unverified" in r for r in model.tool_results())


def test_a_final_answer_written_as_equations_is_refused_not_crashed(tmp_path):
    as_equations = {**SIMUL_SOLUTION, "final_answer": {"expressions": ["x=3", "y=1"]}}
    tutor, model = make(tmp_path, reply(("commit_solution", as_equations)),
                        reply(("commit_solution", SIMUL_SOLUTION)), reply(("say", {"text": "Let's look."})))
    assert tutor.check(SIMUL).text == "Let's look."
    assert model.tool_results()[0].startswith("REFUSED")


def test_an_integral_written_with_e_to_the_x_counts_as_the_answer(tmp_path):
    integral = {"final_answer": {"expressions": ["(x - 1)*exp(x) + C"]}, "steps": ["by parts"],
                "verify": "integrate(x*exp(x), x)"}
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", integral), ("say", {"text": "Which part would you differentiate?"})),
        reply(("say", {"text": "So it's x e^x - e^x then."})),                       # a leak: blocked
        reply(("conclude", {"outcome": "solved"}), ("say", {"text": "You got there yourself."})),
    )
    s = tutor.open({"id": "i2", "kind": "guide", "subject": "maths", "problem": "Find the integral of x e^x dx."})
    s.send(None)
    msg = s.send("So the answer is x·e^x − e^x, plus the constant.")
    assert msg.solved and msg.text == "You got there yourself."
    assert any("reveals" in r for r in model.tool_results())


def test_a_student_answer_in_everyday_notation_closes_the_problem(tmp_path):
    tutor, _ = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("say", {"text": "Which rule fits?"})),
        reply(("conclude", {"outcome": "solved"}), ("say", {"text": "You got there yourself."})),
    )
    s = tutor.open(GUIDE)
    s.send(None)
    assert s.send("dy/dx = 3x²cos 3x + 2xsin(3x)").solved


def test_a_correct_line_in_everyday_notation_cannot_be_marked_wrong(tmp_path):
    check = {**CHECK, "lines": ["y = x^2 sin(3x)", "y' = 2xsin 3x + 3x²·cos(3x)"]}
    tutor, _ = make(
        tmp_path,
        reply(("commit_solution", SOLUTION)),
        reply(("mark", {"line": 1, "status": "given"}),
              ("mark", {"line": 2, "status": "error", "correction": "y' = 2*x*sin(3*x) + 3*x**2*cos(3*x)"})),
        reply(("mark", {"line": 2, "status": "ok"}), ("say", {"text": "All lines check out."})),
    )
    assert [m.status for m in tutor.check(check).marks] == ["given", "ok"]


# ---------------------------------------------------------------- review fixes: student-facing safety

def test_one_reply_cannot_climb_several_hint_levels(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), hint(0, "Look at the sine."), hint(1, "A function inside another."),
              hint(2, "One of the rules for combined functions.")),
    )
    msg = tutor.open(GUIDE).send(None)
    assert msg.hint_rung == 0 and "combined" not in msg.text and "inside another" not in msg.text


def test_an_unverified_check_never_says_all_lines_check_out(tmp_path):
    chem = {"id": "u2", "kind": "check", "subject": "chemistry", "problem": "Balance: Fe + O2 -> Fe2O3",
            "lines": ["Fe + O2 -> Fe2O3", "4Fe + 3O2 -> 2Fe2O3"]}
    tutor, _ = make(tmp_path, reply(("commit_solution", NO_CHECK)), reply(("mark", {"line": 1, "status": "given"})),
                    *[reply(text="done") for _ in range(6)])
    msg = tutor.check(chem)
    assert "check out" not in msg.text.lower() and "verify" in msg.text.lower()


def test_work_with_unmarked_lines_never_gets_all_lines_check_out(tmp_path):
    tutor, _ = make(tmp_path, reply(("commit_solution", SIMUL_SOLUTION)),
                    reply(("mark", {"line": 1, "status": "given"}), ("mark", {"line": 2, "status": "ok"})),
                    *[reply(text="done") for _ in range(6)])
    msg = tutor.check(SIMUL)
    assert "check out" not in msg.text.lower()


def test_a_detour_card_cannot_carry_the_answer(tmp_path):
    tutor, _ = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("offer_detour", {"concept": "2x sin(3x) + 3x^2 cos(3x)"})),
        *[reply(("offer_detour", {"concept": "2x sin(3x) + 3x^2 cos(3x)"})) for _ in range(6)],
    )
    msg = tutor.open(GUIDE).send(None)
    assert "3x^2" not in str(msg) and msg.text == FALLBACK



def test_a_hedged_answer_is_not_a_yes_to_a_detour(tmp_path):
    tutor, _ = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("offer_detour", {"concept": "chain-rule"})),
        reply(("start_detour", {})), reply(hint(0)),
    )
    s = tutor.open(GUIDE)
    s.send(None)
    s.send("ok, but no, I'd rather keep going")
    assert tutor.store.load(s.id).mode == "guide"


def test_a_detour_resumed_in_a_fresh_tutor_returns_to_the_same_problem(tmp_path):
    first, _ = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("offer_detour", {"concept": "chain-rule"})),
        reply(("start_detour", {}), probe()),
    )
    s = first.open(GUIDE)
    s.send(None)
    s.send("Yes")
    second, _ = make(tmp_path, reply(("end_detour", {}), ("say", {"text": "Back to your problem."})))
    second.resume(s.id).send("Got it.")
    state = second.store.load(s.id)
    assert state.mode == "guide" and state.view["problem"] == GUIDE["problem"]
    assert "goal" not in state.view and "concepts" not in state.view


# ---------------------------------------------------------------- review fix: Check re-checks fixed work

RECHECK = {"id": "c3", "kind": "check", "subject": "maths", "problem": "Differentiate y = x^2 sin(3x).",
           "lines": ["y = x^2 sin(3x)", "y' = 2x sin(3x) + x^2 cos(3x)"]}


def test_a_student_who_fixes_the_slip_gets_it_rechecked_and_closed(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("mark", {"line": 1, "status": "given"}),
              ("mark", {"line": 2, "status": "error", "correction": "y' = 2*x*sin(3*x) + 3*x**2*cos(3*x)"}),
              ("say", {"text": "Line 1 is where it slips. What does the inside of the sine need?"})),
        reply(("mark", {"line": 1, "status": "given"}), ("mark", {"line": 2, "status": "ok"}),
              ("say", {"text": "All lines check out."})),
    )
    s = tutor.open(RECHECK)
    assert [m.status for m in s.send(None).marks] == ["given", "error"]
    again = s.send("line 2: y' = 2x sin(3x) + 3x^2 cos(3x)")
    assert [m.status for m in again.marks] == ["given", "ok"]
    assert again.text == "All lines check out." and again.solved and again.ended
    sent = model.requests[-1]["messages"][-1]["content"]  # Gecko re-reads the whole working, fixed line included
    assert "line 1: y = x^2 sin(3x)" in sent and "line 2: y' = 2x sin(3x) + 3x^2 cos(3x)" in sent


# ---------------------------------------------------------------- lines count from 1, as the student counts them

def test_gecko_and_the_student_count_lines_from_one(tmp_path):
    marks_from_one = [("mark", {"line": 1, "status": "given"}), ("mark", {"line": 2, "status": "ok"}),
                      ("mark", {"line": 3, "status": "error", "correction": "v' = 3*cos(3*x)"}),
                      ("mark", {"line": 4, "status": "carried"})]
    tutor, model = make(tmp_path, reply(("commit_solution", SOLUTION)), reply(*marks_from_one),
                        *[reply(text="done") for _ in range(8)])
    msg = tutor.check(CHECK)
    shown_to_model = json.dumps(model.requests[0]["messages"])
    assert "line 1: y = x^2 sin(3x)" in shown_to_model and "line 0:" not in shown_to_model
    assert [(m.line, m.status) for m in msg.marks] == [(0, "given"), (1, "ok"), (2, "error"), (3, "carried")]
    assert msg.text.startswith("Line 3 is where it first goes wrong")


def test_a_fix_to_line_three_replaces_the_students_third_line(tmp_path):
    marks = [("mark", {"line": n, "status": s}) for n, s in [(1, "given"), (2, "ok"), (3, "error"), (4, "carried")]]
    marks[2][1]["correction"] = "v' = 3*cos(3*x)"
    tutor, model = make(tmp_path, reply(("commit_solution", SOLUTION)), reply(*marks, ("say", {"text": "Look at line 3."})),
                        reply(("say", {"text": "Better."})))
    s = tutor.open(CHECK)
    s.send(None)
    s.send("line 3: v' = 3cos(3x)")
    revision = next(m["content"] for m in model.requests[-1]["messages"] if "revised" in str(m.get("content")))
    assert "line 3: v' = 3cos(3x)" in revision and "line 4: y' = 2x sin(3x)" in revision
    assert "v' = cos(3x)" not in revision


# ---------------------------------------------------------------- stepping back: missing foundations

def _sent(model) -> str:
    """What the model read as the student's latest message."""
    return model.requests[-1]["messages"][-1]["content"]


def test_a_student_who_doesnt_understand_a_hint_makes_gecko_consider_a_missing_foundation(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("say", {"text": "What do you see?"})),
        reply(hint(0, "Look at the two factors.")),
        reply(("say", {"text": "Let's look at that together."})),
    )
    s = tutor.open(GUIDE)
    s.send(None)
    s.send("I'm stuck.")
    assert "foundation" not in _sent(model).lower()
    s.send("I don't understand what that hint means.")
    note = _sent(model)
    assert "foundation" in note.lower() and "offer_detour" in note


def test_hints_that_keep_climbing_make_gecko_check_the_foundations(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("say", {"text": "What do you see?"})),
        reply(hint(0)), reply(hint(1)), reply(("mark", {"line": 3, "status": "ok"}), ("say", {"text": "Yes."}), hint(2)),
        reply(("say", {"text": "Let's step back."})),
    )
    s = tutor.open(GUIDE)
    s.send(None)
    for text in ("I'm stuck, can I have a hint?", "Still stuck, a hint?", "u = x^2, v = sin(3x)"):
        s.send(text)
        assert "foundation" not in _sent(model).lower()
    s.send("Still stuck, another hint please.")
    assert "foundation" in _sent(model).lower()


def test_a_detour_card_answered_by_its_button_starts_the_detour(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("offer_detour", {"concept": "chain-rule"})),
        reply(("start_detour", {}), probe()),
    )
    s = tutor.open(GUIDE)
    s.send(None)
    s.send("Answer: Yes, learn it first")
    assert tutor.store.load(s.id).mode == "learn"


PLAN = {"nodes": [{"id": "f", "idea": "What a function does", "says": "A function takes an input to an output.", "status": "known"},
                  {"id": "c", "idea": "Composite functions", "says": "A composite function feeds one function into another.", "status": "now",
                   "why": "What does it mean to put one function inside another?"},
                  {"id": "g", "idea": "The chain rule", "says": "The chain rule", "status": "goal",
                   "why": "How fast does a function inside a function change?"}],
        "edges": [{"from": "f", "to": "c"}, {"from": "c", "to": "g"}],
        "story": "From what a function does, to a function inside a function, to how fast that changes.",
        "example": "y = sin(3x): how fast does y change when x changes?",
        "track": [{"id": "build", "asks": "How is sin(3x) built from two simpler functions?"},
                  {"id": "rate", "asks": "How fast does sin(3x) change when x changes?"}]}


def test_learn_shows_a_lesson_map_and_moves_from_probing_to_teaching(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(probe()),
        reply(DONE),
        reply(("plan", PLAN), ("say", {"text": "Here's the path from what you know."})),
        reply(("teach", {"node": "c", "stage": "build", "title": "Composite functions", "approach": "worked numbers",
                         "question": "How do you build sin(3x) from two simpler functions?",
                         "misconceptions": [{"wrong": "sin(3x) = 3 sin x", "why": "3 goes in before sin acts"}],
                         "notes": "A composite function feeds the output of one function into another.",
                         "example": {"problem": "Build f(g(x)) for g(x) = 3x, f(u) = sin u.",
                                     "steps": [{"step": "f(3x) = sin 3x", "why": "f works on what g gives it"}],
                                     "meaning": "sin applied to 3x"}}),
              ("ask", keyed({"kind": "check", "prompt": "For f(u) = e^u and g(x) = x^2, what is f(g(x))?",
                             "choices": ["e^(x^2)", "(e^x)^2"], "answer": "e^(x^2)", "node": "c"}))),
    )
    s = tutor.open(LEARN)
    assert s.send(None).card.kind == "probe"
    assert tutor.store.load(s.id).role == "prober"
    shown = s.send("I don't know")
    assert [n["id"] for n in shown.plan["nodes"]] == ["f", "c", "g"]
    assert tutor.store.load(s.id).role == "teacher"   # probe_done hands over to the Teacher, who plans
    taught = s.send("ok")
    assert taught.lesson["node"] == "c" and taught.card.kind == "check"   # teach first, then test
    names = {t["function"]["name"] for t in model.requests[-1]["tools"]}
    assert {"plan", "teach", "ask", "say", "end_detour"} <= names and "hint" not in names


def test_a_lesson_map_whose_edges_point_nowhere_is_sent_back(tmp_path):
    broken = {"nodes": PLAN["nodes"], "edges": [{"from": "f", "to": "missing"}]}
    tutor, model = make(tmp_path, reply(DONE), reply(("plan", broken)), reply(("plan", PLAN)))
    msg = tutor.open(LEARN).send(None)
    assert msg.plan == PLAN
    assert model.tool_results()[1].startswith("ERROR") and "missing" in model.tool_results()[1]


def test_a_lesson_map_in_a_detour_cannot_carry_the_answer(tmp_path):
    leaky = {"nodes": [{"id": "a", "idea": "The derivative", "says": "y' = 2x sin(3x) + 3x^2 cos(3x)", "status": "goal", "why": "Why?"}],
             "edges": [], "story": "Straight to the derivative.", "example": "y = x^2 sin(3x)"}
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("offer_detour", {"concept": "chain-rule"})),
        reply(("start_detour", {}), probe()),
        reply(DONE), *[reply(("plan", leaky)) for _ in range(4)],
    )
    s = tutor.open(GUIDE)
    s.send(None)
    s.send("Yes")
    msg = s.send("I don't know")
    assert msg.plan is None and "3x^2" not in msg.visible_text()
    assert any(r.startswith("BLOCKED") for r in model.tool_results())


def test_the_teacher_returns_to_the_open_problem_when_the_detour_ends(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("offer_detour", {"concept": "chain-rule"})),
        reply(("start_detour", {}), probe()),
        reply(DONE), reply(("plan", PLAN), ("say", {"text": "Here's the path."})),
        reply(("end_detour", {}), ("say", {"text": "Back to your problem: what's inside the sine?"})),
        reply(hint(0)),
    )
    s = tutor.open(GUIDE)
    s.send(None)
    s.send("Yes")
    s.send("I don't know")
    assert tutor.store.load(s.id).role == "teacher"
    s.send("That makes sense now.")
    state = tutor.store.load(s.id)
    assert state.mode == "guide" and state.role == "guide"
    assert s.send("I'm stuck on v'.").hint_rung == 0


def test_saying_yes_to_a_detour_hands_over_to_learn_within_the_same_turn(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("offer_detour", {"concept": "chain-rule"})),
        reply(("start_detour", {})),
        reply(probe()),
    )
    s = tutor.open(GUIDE)
    s.send(None)
    msg = s.send("Yes")
    assert msg.card.kind == "probe"
    after = model.requests[-1]
    names = {t["function"]["name"] for t in after["tools"]}
    assert "probe_done" in names and "plan" not in names and "hint" not in names   # the Prober's own tools
    assert "Learn (find the edge)" in after["system"]       # and the prober's instructions


def test_after_four_probe_answers_gecko_is_told_to_show_the_map(tmp_path):
    card = probe("What is a function?", ("a", "b"))
    tutor, model = make(tmp_path, *[reply(card) for _ in range(5)])
    s = tutor.open(LEARN)
    s.send(None)
    for _ in range(3):
        s.send("I don't know")
        assert "probe_done" not in _sent(model)
    s.send("I don't know")
    assert "probe_done" in _sent(model)


# ---------------------------------------------------------------- warm-up: check the foundations before the problem

IDEAS = ["the product rule", "the derivative of sin(kx)"]
WARM = dict(SOLUTION, ideas=IDEAS)
PROBE = ("ask", {"kind": "probe", "prompt": "What does the product rule say?", "choices": ["u'v + uv'", "u'v'"],
                 "answer": "u'v + uv'"})


def test_a_guided_problem_starts_with_a_warm_up_on_the_ideas_its_solution_uses(tmp_path):
    tutor, model = make(tmp_path, reply(("commit_solution", WARM), PROBE))
    s = tutor.open(GUIDE)
    assert s.send(None).card.kind == "probe"
    state = tutor.store.load(s.id)
    assert state.warmup == {"ideas": IDEAS, "answers": 0, "done": False}
    committed = next(m["content"] for m in state.history if m["role"] == "tool")
    assert "warm-up" in committed.lower() and "the product rule" in committed   # Gecko is told to run it


def test_warm_up_answers_are_not_lines_of_working(tmp_path):
    tutor, model = make(tmp_path, reply(("commit_solution", WARM), PROBE), reply(PROBE))
    s = tutor.open(GUIDE)
    s.send(None)
    s.send("Answer: u'v + uv' (confidence 80%)")
    assert tutor.store.load(s.id).view.get("lines", []) == []
    assert "warm-up answer" in _sent(model).lower()


def test_after_one_answer_per_idea_the_warm_up_ends_and_the_problem_starts(tmp_path):
    tutor, model = make(tmp_path, reply(("commit_solution", WARM), PROBE), reply(PROBE),
                        reply(("say", {"text": "Now the problem: what do you see?"})), reply(hint(0)))
    s = tutor.open(GUIDE)
    s.send(None)
    s.send("Answer: u'v + uv'")
    s.send("Answer: I don't know")
    note = _sent(model).lower()
    assert "warm-up is over" in note and "offer_detour" in note
    assert tutor.store.load(s.id).warmup["done"] is True
    s.send("y' = 2x sin(3x)")
    assert tutor.store.load(s.id).view["lines"] == ["y' = 2x sin(3x)"]   # from now on, lines of working


def test_the_student_can_skip_the_warm_up(tmp_path):
    tutor, model = make(tmp_path, reply(("commit_solution", WARM), PROBE),
                        reply(("say", {"text": "Sure. What do you see in the problem?"})))
    s = tutor.open(GUIDE)
    s.send(None)
    s.send("Skip the warm-up")
    assert tutor.store.load(s.id).warmup["done"] is True
    assert "skipped the warm-up" in _sent(model).lower()
    assert tutor.store.load(s.id).view.get("lines", []) == []


def test_finished_work_also_starts_with_a_warm_up_before_the_marks(tmp_path):
    tutor, model = make(tmp_path, reply(("commit_solution", WARM), PROBE), reply(PROBE),
                        reply(*CHECK_MARKS, ("say", {"text": "Look at line 3: what is the derivative of the inside?"})))
    s = tutor.open(CHECK)
    first = s.send(None)
    assert first.card.kind == "probe" and first.marks == []        # the quiz first, no nudge to mark yet
    assert "no mark yet" not in _sent(model)
    s.send("Answer: u'v + uv'")
    assert "warm-up answer" in _sent(model).lower()
    assert tutor.store.load(s.id).view["lines"] == CHECK["lines"]   # an answer never replaces a line
    after = s.send("Answer: I don't know")
    note = _sent(model).lower()
    assert "warm-up is over" in note and "mark every line" in note
    assert [m.status for m in after.marks] == ["given", "ok", "error", "carried"]


def test_a_warm_up_turn_that_only_talks_is_sent_back_for_its_question_card(tmp_path):
    tutor, model = make(tmp_path, reply(("commit_solution", WARM), ("say", {"text": "A quick warm-up first."})),
                        reply(PROBE))
    first = tutor.open(GUIDE).send(None)
    assert first.card is not None and first.card.kind == "probe"
    assert "probe card" in _sent(model).lower()


def test_after_the_warm_up_finished_work_gets_its_marks(tmp_path):
    tutor, model = make(tmp_path, reply(("commit_solution", WARM), PROBE),
                        reply(*CHECK_MARKS, ("say", {"text": "Look at line 3: what is the derivative of the inside?"})))
    s = tutor.open(CHECK)
    s.send(None)
    msg = s.send("Skip the warm-up")
    assert [m.status for m in msg.marks] == ["given", "ok", "error", "carried"]


def test_no_warm_up_when_the_solution_names_no_ideas(tmp_path):
    tutor, model = make(tmp_path, reply(("commit_solution", SOLUTION), ("say", {"text": "What do you see?"})),
                        reply(hint(0)))
    s = tutor.open(GUIDE)
    s.send(None)
    assert tutor.store.load(s.id).warmup is None
    s.send("y' = 2x")
    assert tutor.store.load(s.id).view["lines"] == ["y' = 2x"]


def test_a_student_who_asks_to_learn_the_idea_starts_the_detour_without_a_card(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("say", {"text": "Want to step back and learn the chain rule first?"})),
        reply(("start_detour", {"concept": "chain-rule"})),
        reply(probe(choices=("a", "b"))),
    )
    s = tutor.open(GUIDE)
    s.send(None)
    assert s.send("Yes please, teach me the chain rule first").card.kind == "probe"
    state = tutor.store.load(s.id)
    assert state.mode == "learn" and state.view["goal"] == "Understand chain-rule"


def test_naming_a_concept_cannot_start_a_detour_the_student_did_not_ask_for(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("commit_solution", SOLUTION), ("say", {"text": "What do you see?"})),
        reply(("start_detour", {"concept": "chain-rule"})), reply(hint(0)),
    )
    s = tutor.open(GUIDE)
    s.send(None)
    s.send("y' = 2x sin(3x)")
    assert tutor.store.load(s.id).mode == "guide"
    assert any(r.startswith("REFUSED") for r in model.tool_results())


# ---------------------------------------------------------------- learning from lecture notes

NOTES = {"id": "n1", "kind": "learn", "subject": "maths",
         "notes": "Integration by parts. Since (uv)' = u'v + uv', integrating both sides gives\n"
                  "int u dv = uv - int v du.\nExample: int x e^x dx = x e^x - e^x + C.",
         "focus": "why integrating both sides gives the formula",
         "learning_goal": {"outcome": "Explain how integration by parts follows from the product rule.",
                           "success_check": "Justify the derivation independently."}}
NOTES_MAP = {"nodes": [{"id": "a", "idea": "the product rule", "says": "the product rule", "status": "known", "skipped": False, "line": 1},
                       {"id": "b", "idea": "integrating undoes differentiating", "says": "integrating undoes differentiating", "status": "now", "skipped": True, "line": 1,
                        "why": "What happens when you integrate both sides of the product rule?"},
                       {"id": "c", "idea": "the integration by parts formula", "says": "the integration by parts formula", "status": "goal", "skipped": False, "line": 2,
                        "why": "How does that give the formula in the notes?"}],
             "story": "From the product rule, integrate both sides, then rearrange into the formula.",
             "example": "The integral of x e^x, worked by parts.",
             "track": [{"id": "undo", "asks": "What do you get integrating both sides of the product rule?"},
                       {"id": "formula", "asks": "How does that rearrange into the formula for x e^x?"}],
             "edges": [{"from": "a", "to": "c"}, {"from": "b", "to": "c"}]}


def test_a_learn_session_can_start_from_a_page_of_lecture_notes(tmp_path):
    tutor, model = make(tmp_path, reply(probe("What is the derivative of uv?", ("u'v + uv'", "u'v'"),
                                              concept="the product rule")))
    s = tutor.open(NOTES)
    msg = s.send(None)
    assert msg.card.kind == "probe"                         # no solution to commit: Learn teaches, it doesn't solve
    opening = model.requests[0]["messages"][0]["content"]
    assert "int u dv = uv - int v du" in opening           # Gecko reads the notes themselves
    assert "why integrating both sides gives the formula" in opening
    assert tutor.store.load(s.id).role == "prober"


def test_notes_without_an_agreed_outcome_start_with_a_goal_choice(tmp_path):
    choice = ("ask", {"kind": "choice", "prompt": "What would you like to be able to do by the end?",
                      "choices": ["Derive integration by parts", "Solve unfamiliar integration problems"]})
    tutor, model = make(tmp_path, reply(choice))
    msg = tutor.open({k: v for k, v in NOTES.items() if k not in ("focus", "learning_goal")}).send(None)
    assert msg.card.kind == "choice" and "session" in model.requests[0]["system"].lower()


def test_the_lesson_map_flags_a_step_the_notes_skip(tmp_path):
    tutor, model = make(tmp_path, reply(DONE), reply(("plan", NOTES_MAP),
                                                     ("say", {"text": "We'll start from the product rule."})))
    s = tutor.open(NOTES)
    msg = s.send(None)
    skipped = [n["idea"] for n in msg.plan["nodes"] if n.get("skipped")]
    assert skipped == ["integrating undoes differentiating"]
    assert tutor.store.load(s.id).plan["nodes"][1]["skipped"] is True


def test_a_probe_turn_that_only_talks_is_sent_back_for_its_question(tmp_path):
    tutor, model = make(tmp_path, reply(("say", {"text": "Let me first find where your understanding begins."})),
                        reply(probe("What is the derivative of uv?", ("u'v + uv'", "u'v'"),
                                    concept="the product rule")))
    msg = tutor.open(NOTES).send(None)
    assert msg.card is not None and msg.card.kind == "probe"
    assert "probe" in _sent(model).lower()


def test_a_map_of_notes_must_say_for_every_idea_whether_the_notes_skip_it(tmp_path):
    undecided = {"nodes": [{"id": "a", "idea": "the product rule", "says": "the product rule", "status": "known"},
                           {"id": "c", "idea": "the integration by parts formula", "says": "the integration by parts formula", "status": "goal"}],
                 "edges": [{"from": "a", "to": "c"}]}
    tutor, model = make(tmp_path, reply(DONE), reply(("plan", undecided)),
                        reply(("plan", NOTES_MAP), ("say", {"text": "Here's the path."})))
    msg = tutor.open(NOTES).send(None)
    assert model.tool_results()[1].startswith("ERROR") and "skipped" in model.tool_results()[1]
    assert [n["idea"] for n in msg.plan["nodes"] if n.get("skipped")] == ["integrating undoes differentiating"]


def test_gecko_reads_the_notes_with_numbered_lines(tmp_path):
    tutor, model = make(tmp_path, reply(probe("What is the derivative of uv?", ("u'v + uv'", "u'v'"),
                                              concept="the product rule")))
    tutor.open(NOTES).send(None)
    prompt = str(model.requests[0]["messages"])
    assert "1| Integration by parts." in prompt and "2| int u dv = uv - int v du." in prompt


def test_each_idea_on_a_notes_map_names_the_notes_line_it_explains(tmp_path):
    no_lines = {"nodes": [{k: v for k, v in n.items() if k != "line"} for n in NOTES_MAP["nodes"]],
                "edges": NOTES_MAP["edges"]}
    past_end = {"nodes": [dict(n, line=9) for n in NOTES_MAP["nodes"]], "edges": NOTES_MAP["edges"]}
    tutor, model = make(tmp_path, reply(DONE), reply(("plan", no_lines), ("plan", past_end), ("plan", NOTES_MAP),
                                                     ("say", {"text": "Here's the path."})))
    msg = tutor.open(NOTES).send(None)
    errors = [r for r in model.tool_results() if r.startswith("ERROR")]
    assert len(errors) == 2 and all("line" in r for r in errors)
    assert [n["line"] for n in msg.plan["nodes"]] == [1, 1, 2]
