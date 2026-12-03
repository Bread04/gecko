"""Seam: GeckoTutor through the R1 Tutor interface, driven by a scripted model.

Every rule of the core (tools-only output, solve first, the guard, the hint ladder, unverified
problems, argument repair, sessions) is pinned down here as behaviour the student or harness can see.
"""
from gecko.core.tutor import FALLBACK, GeckoTutor

from scripted_model import ScriptedModel, reply

LEARN = {"id": "l1", "kind": "learn", "subject": "maths", "goal": "Differentiate x^2 sin(3x).",
         "concepts": ["power-rule", "chain-rule"]}


def make(tmp_path, *replies):
    model = ScriptedModel(list(replies))
    return GeckoTutor(model, data_dir=tmp_path), model


# ---------------------------------------------------------------- slice 1: only tools reach the student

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
    assert msg.text == FALLBACK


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
        reply(hint(1)),                                                          # turn 2: H1 ok
        reply(hint(3)), reply(hint(2)),                                          # turn 3: H3 refused, H2 ok
    )
    s = tutor.open(GUIDE)
    assert s.send(None).hint_rung == 0
    assert s.send("I'm stuck.").hint_rung == 1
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
        reply(("mark", {"line": 0, "status": "error"})),
        reply(("say", {"text": "I can't verify this one, so let's reason it through together."})),
        reply(hint(0)), reply(hint(1)), reply(hint(2)), reply(hint(1, "Count the oxygens on each side.")),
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
        reply(("mark", {"line": 0, "status": "ok"}), ("say", {"text": "Line 0 holds up."})),
    ])
    tutor = GeckoTutor(model, data_dir=tmp_path, packs={"echo": EchoPack()})
    msg = tutor.open({"id": "e1", "kind": "check", "subject": "echo", "problem": "p", "lines": ["2+2=4"]}).send(None)
    assert msg.text == "Line 0 holds up." and msg.marks[0].status == "ok"
    assert "Echo pack" in model.requests[0]["system"]
    assert "echo_check" in [t["function"]["name"] for t in model.requests[0]["tools"]]
    assert model.tool_results()[0] == "checked: 2 + 2 = 4"


# ---------------------------------------------------------------- slice 4: check marks, corrections protected

CHECK = {"id": "c1", "kind": "check", "subject": "maths", "problem": "Differentiate y = x^2 sin(3x).",
         "lines": ["y = x^2 sin(3x)", "u = x^2, v = sin(3x)", "v' = cos(3x)", "y' = 2x sin(3x) + x^2 cos(3x)"]}


def test_check_marks_every_line_and_never_shows_the_correction(tmp_path):
    marks = [("mark", {"line": 0, "status": "given"}), ("mark", {"line": 1, "status": "ok"}),
             ("mark", {"line": 2, "status": "error", "correction": "3*cos(3*x)"}),
             ("mark", {"line": 3, "status": "carried"})]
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
import json


def test_sloppy_model_arguments_are_repaired(tmp_path):
    double_encoded = json.dumps(json.dumps({"text": "Hello."}))
    tutor, _ = make(
        tmp_path,
        reply(("say", double_encoded),
              ("ask", {"kind": "choice", "prompt": "Which rule?", "choices": '["product", "chain"]'})),
    )
    msg = tutor.open(LEARN).send(None)
    assert msg.text == "Hello."
    assert msg.card.choices == ["product", "chain"]


def test_invalid_arguments_come_back_as_errors_the_model_can_fix(tmp_path):
    tutor, model = make(
        tmp_path,
        reply(("ask", {"kind": "quiz", "prompt": "What is a derivative?"})),
        reply(("ask", {"kind": "probe", "prompt": "What is a derivative?", "concept": "power-rule"})),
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
