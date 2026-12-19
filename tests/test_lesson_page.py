"""A lesson page develops understanding, not just headings (design review of a live page, 2026-12-06).

The review found a page with every heading in place that still did not teach: its purpose only announced the
next step of a formula, it stated a rule before showing why, it pointed back at the conversation ("we already
built the two rows"), it showed the same equation five times, its note that the lecture notes skip a step did
not say what the step was, and it named no misconception. Code now checks the shape of each part; a second
model reads the page as a teacher would before the student does.
"""
from gecko.core.lesson import bad_parts
from gecko.core.page_review import reviewer_view
from gecko.core.tutor import GeckoTutor

from scripted_model import ScriptedModel, reply
from test_teaching_cycle import DONE, LEARN, PLAN, SAY, check, page, probe, results

BAYES_NOTES = ("**A concrete case.** Take 1000 people. 10 have the disease, and 8 of those 10 test positive, so "
               "8 of the 1000 have it and test positive.\n\n**In general.** The share who have it is $P(A)$; "
               "of those, the share who test positive is $P(B \\mid A)$.")
JOINT = {"statement": "P(A \\cap B) = P(B \\mid A)\\,P(A)", "kind": "derived", "conditions": "P(A) > 0"}
DERIVATION = [{"line": "P(B \\mid A) = \\frac{P(A \\cap B)}{P(A)}", "why": "the definition of conditional probability"},
              {"line": "P(A \\cap B) = P(B \\mid A)\\,P(A)", "why": "multiply both sides by P(A), which is not 0"}]


def words(text: str) -> int:
    return len((text or "").split())


def args(**change) -> dict:
    a = {**page()[1], "notes": BAYES_NOTES, "result": JOINT, "derivation": DERIVATION}
    a.update(change)
    return {k: v for k, v in a.items() if v is not None}


def why(a: dict, idea: dict | None = None, repairing: bool = False) -> str | None:
    return bad_parts(a, idea or {"id": "c"}, repairing, words)


# ---------------------------------------------------------------- code checks the shape of each part

def test_a_page_that_does_each_job_passes():
    assert why(args()) is None


def test_the_page_opens_with_a_question_the_idea_answers():
    said = why(args(question="The notes' formula needs a top."))
    assert said and "question" in said and "?" in said


def test_words_that_only_make_sense_mid_session_are_sent_back():
    said = why(args(notes=BAYES_NOTES + " That is exactly what you did for each row, the top of the fraction."))
    assert said and "days later" in said and "that is exactly what you" in said.lower()
    said = why(args(notes=BAYES_NOTES + " We already built the two rows."))
    assert said and "we already built" in said.lower()
    for phrase in ("Back to the 1000 people.", "Written with the counts from before.", "We counted it on the Venn page.",
                   "The top is the overlap."):  # live, app-2a3add59
        assert why(args(notes=BAYES_NOTES + " " + phrase)), phrase


def test_the_bridge_may_point_back_on_purpose():
    assert why(args(bridge="As we saw on the last page, the test can be wrong.")) is None


def test_a_derived_result_shows_its_derivation():
    said = why(args(derivation=None))
    assert said and "derivation" in said
    assert why(args(derivation=None, result={**JOINT, "kind": "definition"})) is None


def test_the_result_is_shown_once_not_again_in_the_notes():
    said = why(args(notes=BAYES_NOTES + "\n\n$$P(A \\cap B) = P(B \\mid A) P(A)$$"))
    assert said and "twice" in said
    said = why(args(result={"statement": "$P(A|B) = \\dfrac{P(A \\cap B)}{P(B)}$", "kind": "definition"},
                    notes=BAYES_NOTES + "\n\n$$P(A|B) = \\frac{P(A \\cap B)}{P(B)}.$$"))
    assert said and "twice" in said  # live, app-338e9c99: \dfrac in the result, \frac in the notes


def test_a_result_is_reached_from_numbers_before_symbols():
    abstract = "**In general.** To turn a rate into a share of everybody, multiply by $P(A)$."
    said = why(args(notes=abstract))
    assert said and "concrete case with numbers" in said
    assert why(args(notes=abstract), repairing=True) is None  # a repair page may come in another way


def test_a_skipped_step_says_what_is_missing():
    skipped = {"id": "c", "skipped": True}
    said = why(args(gap="Your notes skip this line."), skipped)
    assert said and "gap" in said
    assert why(args(gap="The notes jump from the definition of P(B|A) to Bayes' rule without writing "
                        "P(A and B) = P(B|A)P(A), which the numerator needs."), skipped) is None


def test_misconceptions_are_optional_but_must_be_useful_when_included():
    assert why(args(misconceptions=[])) is None
    assert why(args(misconceptions=None)) is None
    assert "misconceptions" in why(args(misconceptions=[{"wrong": "x", "why": "y"}] * 4))
    assert "misconceptions" in why(args(misconceptions=[{"wrong": "P(A|B) = P(B|A)", "why": ""}]))


def test_a_concept_can_be_taught_visually_without_forcing_numbers():
    assert why(args(notes="Halving every distance quarters its square.", approach="picture")) is None


def test_the_reviewer_receives_source_history_and_student_reasoning():
    view = reviewer_view(args(), {"source": "8| Var(Xbar) = sigma^2/n", "previous": "Previously derived the sum variance",
                                 "evidence": "I divided the variance by sqrt(n)"})
    assert "8| Var(Xbar)" in view and "Previously derived" in view and "divided the variance" in view


def test_a_tree_holds_probabilities():
    tree = {"a": "A", "b": "B", "p_a": 0.1, "p_b_given_a": 0.8, "p_b_given_not_a": 0.2}
    assert why(args(tree=tree)) is None
    said = why(args(tree={**tree, "p_a": 10}))
    assert said and "between 0 and 1" in said


def test_the_dice_visual_only_accepts_its_verified_model():
    assert why(args(visual={"kind": "die_mean"})) is None
    assert "visual" in why(args(visual={"kind": "unknown"}))


def test_a_fixed_visual_cannot_bypass_the_answer_guard_during_a_detour():
    from gecko.core.guard import review
    from gecko.core.session import SessionState
    from gecko.packs.maths import MathsPack
    state = SessionState(id="test", mode="learn", role="teacher", subject="maths", view={}, parked={"mode": "guide"})
    assert "fixed dice visual" in review("teach", args(visual={"kind": "die_mean"}), state, MathsPack())


def test_the_tutor_sends_back_a_page_that_points_back_at_the_conversation(tmp_path):
    vague = page(notes="As before, the inside runs first. " + page()[1]["notes"])
    model = ScriptedModel([reply(probe()), reply(DONE), reply(("plan", PLAN), SAY), reply(vague, check(transfer=False)),
                           reply(page(), check(transfer=False))])
    tutor = GeckoTutor(model, data_dir=tmp_path)
    s = tutor.open(LEARN)
    s.send(None)
    s.send("Answer: Two functions added (confidence 90%)")
    msg = s.send("ok")
    assert msg.lesson and msg.lesson["notes"] == page()[1]["notes"]
    assert any(r.startswith("REFUSED") and "as before" in r.lower() for r in results(tutor, s))


# ---------------------------------------------------------------- a second reader checks the teaching

PASS = reply(("review", {"verdict": "pass"}), cost=0.001)
REVISE = reply(("review", {"verdict": "revise", "flaws": [
    {"part": "notes", "problem": "It says to multiply by P(A) but never shows why.",
     "fix": "Count 1000 people first: 10 have it, 8 of them test positive."}]}), cost=0.001)


def run(tmp_path, reviews, *teaching):
    model = ScriptedModel([reply(probe()), reply(DONE), reply(("plan", PLAN), SAY), *teaching])
    reviewer = ScriptedModel(list(reviews))
    tutor = GeckoTutor(model, data_dir=tmp_path, page_reviewer=reviewer)
    s = tutor.open(LEARN)
    s.send(None)
    s.send("Answer: Two functions added (confidence 90%)")
    return tutor, reviewer, s, s.send("ok")


def test_a_page_the_reviewer_passes_is_shown_and_its_cost_counted(tmp_path):
    tutor, reviewer, s, msg = run(tmp_path, [PASS], reply(page(), check(transfer=False)))
    assert msg.lesson and len(reviewer.requests) == 1
    assert msg.cost_usd >= 0.001
    assert tutor.store.load(s.id).pages[-1]["reviewed"] == "pass"


def test_a_page_the_reviewer_sends_back_is_rewritten_with_its_flaws(tmp_path):
    rewrite = page(notes="Take 1000 people: 10 have it, 8 of those test positive. " + page()[1]["notes"])
    tutor, reviewer, s, msg = run(tmp_path, [REVISE, PASS], reply(page(), check(transfer=False)),
                                  reply(rewrite, check(transfer=False)))
    assert msg.lesson["notes"].startswith("Take 1000 people")
    refused = next(r for r in results(tutor, s) if r.startswith("REFUSED") and "second reader" in r)
    assert "never shows why" in refused and "Count 1000 people" in refused


def test_each_rewrite_is_read_again(tmp_path):
    """Live (app-338e9c99): a rewrite shown unread kept the wrong numbers the reviewer had named."""
    tutor, reviewer, s, msg = run(tmp_path, [REVISE, PASS], reply(page(), check(transfer=False)),
                                  reply(page(), check(transfer=False)))
    assert msg.lesson and len(reviewer.requests) == 2
    assert tutor.store.load(s.id).pages[-1]["reviewed"] == "pass"


def test_the_reviewer_sends_a_page_back_at_most_twice_a_turn(tmp_path):
    tutor, reviewer, s, msg = run(tmp_path, [REVISE, REVISE, REVISE], *[reply(page(), check(transfer=False))] * 3)
    assert msg.lesson and len(reviewer.requests) == 2  # the third version is shown: a lesson never stalls
    assert tutor.store.load(s.id).pages[-1]["reviewed"] == "rewritten"


def test_a_reviewer_with_no_usable_answer_lets_the_page_through(tmp_path):
    tutor, reviewer, s, msg = run(tmp_path, [reply(text="I think it is fine.")], reply(page(), check(transfer=False)))
    assert msg.lesson and tutor.store.load(s.id).pages[-1]["reviewed"] == "unclear"


def test_the_reviewer_reads_every_part_of_the_page():
    view = reviewer_view(args(misconceptions=[{"wrong": "P(A|B) = P(B|A)", "why": "the order of conditioning matters"}],
                              tree={"a": "A", "b": "B", "p_a": 0.1, "p_b_given_a": 0.8, "p_b_given_not_a": 0.2}),
                         {"subject": "maths", "idea": "The multiplication rule", "says": "The multiplication rule"})
    for part in ("Question:", "1000 people", "Derivation:", "multiply both sides", "Result (derived)", "P(A) > 0",
                 "Worked example:", "Misconceptions:", "order of conditioning", "Tree:", "The multiplication rule"):
        assert part in view


# ---------------------------------------------------------------- the map reads at a glance

def _map(**node) -> dict:
    goal = {"id": "g", "idea": "The central limit theorem", "says": "Scaled averages tend to a normal shape.",
            "status": "goal", "why": "What shape do averages take?"}
    return {"nodes": [{**goal, **node}], "edges": [], "story": "From averages to the normal curve.",
            "example": "Roll a die 100 times and average the scores."}


def test_a_map_idea_is_a_short_name_and_its_statement_goes_in_says():
    """User feedback (2026-12-06): map ideas like "Why (X̄n − μ)√n is the right thing to scale: centre it, then
    stretch the spread back to σ²" were too long to read as a map."""
    from gecko.core.lesson import broken_map
    long = r"Why $(\bar X_n - \mu)\sqrt n$ is the right thing to scale: centre it, then stretch the spread"
    said = broken_map(_map(idea=long), None, {}, "")
    assert said and "at most 6 words" in said and "says" in said
    assert broken_map(_map(idea=r"Scaling by $\sqrt n$"), None, {}, "") is None  # a piece of maths is one word
    said = broken_map(_map(says=""), None, {}, "")
    assert said and "'says'" in said


def test_a_derivation_step_may_name_its_move_and_the_part_that_changed():
    from gecko.core.tools import TEACH
    item = TEACH.parameters["properties"]["derivation"]["items"]["properties"]
    assert {"line", "why", "move", "changed"} <= set(item)
    named = [{**DERIVATION[0], "move": "Start from the definition", "changed": r"\frac{P(A \cap B)}{P(A)}"},
             {**DERIVATION[1], "move": "Multiply out", "changed": r"P(B \mid A)\,P(A)"}]
    assert why(args(derivation=named)) is None
