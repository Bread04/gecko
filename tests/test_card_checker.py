"""Every graded maths card's answer key is confirmed by the checker before the student sees it.

A live Learn session showed a predict card whose private answer was wrong ("2x^2 + 1" for the inside of
(2x+1)^2), so the student's wrong pick was marked right. The checker could not read LaTeX choices at all,
so `verify` confirmed almost nothing. Now it reads them, and a card whose right choice is maths needs one.
"""
from gecko.core.tutor import GeckoTutor
from gecko.packs.base import REFUTED, VERIFIED
from gecko.packs.maths import MathsPack

from scripted_model import ScriptedModel, reply

PACK = MathsPack()
LEARN = {"id": "l1", "kind": "learn", "subject": "maths", "goal": "Understand the chain rule.",
         "concepts": ["chain-rule"]}


def card(right, wrong, verify=None, kind="probe"):
    args = {"kind": kind, "prompt": "Which one?", "choices": [right, *wrong], "answer": right, "concept": "inner"}
    if verify is not None:
        args["verify"] = verify
    return ("ask", args)


# ---------------------------------------------------------------- the checker reads choices as students see them

def test_the_checker_confirms_latex_choices():
    assert PACK.check_card("$2x + 1$", ["$2x^2 + 1$"], "2*x + 1").status == VERIFIED
    assert PACK.check_card(r"$3\cos(3x)$", [r"$\cos(3x)$"], "diff(sin(3*x), x)").status == VERIFIED
    assert PACK.check_card(r"$\dfrac{1}{2}$", ["$2$"], "Rational(1, 2)").status == VERIFIED
    assert PACK.check_card("$e^{3x}$", ["$e^3 + x$"], "exp(3*x)").status == VERIFIED


def test_the_checker_reads_the_maths_inside_a_worded_choice():
    assert PACK.check_card("the value $5$", ["the value $4$"], "2**2 + 1").status == VERIFIED
    assert PACK.check_card(r"Outer $f(u) = \sin u$, inner $u = 3x$",
                           [r"Outer $f(u) = \sin(3u)$, inner $u = x$"], "3*x").status == VERIFIED


def test_a_wrong_answer_key_is_refuted():
    verdict = PACK.check_card("$2x^2 + 1$", ["$2x + 1$"], "2*x + 1")
    assert verdict.status == REFUTED and "not equal" in verdict.why


def test_two_right_choices_are_refuted():
    verdict = PACK.check_card(r"$\frac{1}{2}$", ["$0.5$"], "Rational(1, 2)")
    assert verdict.status == REFUTED and "two choices" in verdict.why


def test_the_checker_knows_which_choices_are_maths():
    assert PACK.reads_as_maths("$2x + 1$") and PACK.reads_as_maths("the value $5$")
    assert PACK.reads_as_maths("sin 3x") and PACK.reads_as_maths(r"Outer $f(u) = \sin u$, inner $u = 3x$")
    assert not PACK.reads_as_maths("Because the derivative of sin is cos")
    assert not PACK.reads_as_maths("A function of a function")
    assert not PACK.reads_as_maths("The output of $g$ becomes the input of $f$")  # names, not a result (live run)


# ---------------------------------------------------------------- through the tutor

def _ask(tmp_path, *cards_tried):
    model = ScriptedModel([reply(c) for c in cards_tried])
    tutor = GeckoTutor(model, data_dir=tmp_path)
    return tutor.open(LEARN).send(None), model


def test_a_maths_card_without_verify_is_sent_back(tmp_path):
    msg, model = _ask(tmp_path, card("$2x + 1$", ["$2x^2 + 1$"]), card("$2x + 1$", ["$2x^2 + 1$"], "2*x + 1"))
    assert msg.card.choices == ["$2x + 1$", "$2x^2 + 1$"]
    first = model.tool_results()[0]
    assert first.startswith("ERROR") and "verify" in first


def test_a_wrong_answer_key_never_reaches_the_student(tmp_path):
    msg, model = _ask(tmp_path, card("$2x^2 + 1$", ["$2x + 1$"], "2*x + 1"), card("$2x + 1$", ["$2x^2 + 1$"], "2*x + 1"))
    assert msg.card.choices == ["$2x + 1$", "$2x^2 + 1$"]
    assert "does not confirm" in model.tool_results()[0]


def test_a_verify_the_checker_cannot_run_is_sent_back(tmp_path):
    msg, model = _ask(tmp_path, card("$2x + 1$", ["$2x^2 + 1$"], "two x plus one"),
                      card("$2x + 1$", ["$2x^2 + 1$"], "2*x + 1"))
    assert msg.card is not None
    first = model.tool_results()[0]
    assert first.startswith("ERROR") and "could not" in first


def test_a_card_in_words_needs_no_verify(tmp_path):
    msg, model = _ask(tmp_path, card("A function of a function", ["Two functions added"]))
    assert msg.card.choices == ["A function of a function", "Two functions added"]
    assert not any(r.startswith("ERROR") for r in model.tool_results())


# ---------------------------------------------------------------- the spam-filter card (live, app-85d58b31)

SPAM_PROMPT = ('New case: an email filter. Let $S$ = "the message is spam" and $W$ = "the message contains the word '
               'FREEPRIZE". Write $P(S|W)$ as a fraction of the other three probabilities.')
BAYES_SW = r"$P(S|W) = \frac{P(W|S)\cdot P(S)}{P(W)}$"


def spam(right, wrong, verify="P(W|S)*P(S)/P(W)"):
    return ("ask", {"kind": "probe", "prompt": SPAM_PROMPT, "choices": [right, *wrong], "answer": right,
                    "concept": "bayes", "verify": verify})


def test_the_checker_reads_probabilities():
    wrong = [r"$P(S|W) = \frac{P(W|S)}{P(W)}$", r"$P(S|W) = \frac{P(S|W)\cdot P(W)}{P(S)}$"]
    assert PACK.check_card(BAYES_SW, wrong, "P(W|S)*P(S)/P(W)").status == VERIFIED
    assert PACK.check_card(r"$P(S|W) = \frac{P(W|S)}{P(W)}$", [BAYES_SW], "P(W|S)*P(S)/P(W)").status == REFUTED
    assert PACK.reads_as_maths(BAYES_SW)


def test_choices_written_in_other_letters_than_the_question_are_sent_back(tmp_path):
    live = ("ask", {"kind": "check", "prompt": SPAM_PROMPT, "concept": "bayes", "verify": "P(W|S)*P(S)/P(W)",
                    "answer": r"$P(A|B) = \frac{P(B|A)\cdot P(A)}{P(B)}$",
                    "choices": [r"$P(A|B) = \frac{P(B|A)\cdot P(A)}{P(B)}$", r"$P(A|B) = \frac{P(A)\cdot P(B|A)}{P(A)}$",
                                r"$P(A|B) = \frac{P(B)\cdot P(A|B)}{P(B|A)}$", r"$P(A) = \frac{P(A|B)\cdot P(B)}{P(B|A)}$"]})
    live = ("ask", {**live[1], "kind": "probe"})
    fixed = spam(BAYES_SW, [r"$P(S|W) = \frac{P(W|S)}{P(W)}$", r"$P(S|W) = \frac{P(W)\cdot P(S)}{P(W|S)}$"])
    msg, model = _ask(tmp_path, live, fixed)
    assert msg.card.choices[0] == BAYES_SW
    first = model.tool_results()[0]
    assert first.startswith("ERROR") and "A, B" in first and "notation" in first


def test_a_choice_with_a_different_left_side_is_sent_back(tmp_path):
    odd = spam(BAYES_SW, [r"$P(S|W) = \frac{P(W)\cdot P(S)}{P(W|S)}$", r"$P(S|W) = \frac{P(W|S)}{P(S)}$",
                          r"$P(S) = \frac{P(S|W)\cdot P(W)}{P(W|S)}$"])
    msg, model = _ask(tmp_path, odd, spam(BAYES_SW, [r"$P(S|W) = \frac{P(W|S)}{P(W)}$"]))
    assert msg.card is not None
    assert "left side" in model.tool_results()[0]


def test_a_choice_that_uses_its_own_left_side_is_sent_back(tmp_path):
    circular = spam(BAYES_SW, [r"$P(S|W) = \frac{P(W)\cdot P(S|W)}{P(W|S)}$"])
    msg, model = _ask(tmp_path, circular, spam(BAYES_SW, [r"$P(S|W) = \frac{P(W|S)}{P(W)}$"]))
    assert msg.card is not None
    assert "own left side" in model.tool_results()[0]


# ---------------------------------------------------------------- probability formulas (live, app-52bc6405)

def test_a_formula_in_probabilities_is_verified_by_the_same_formula():
    choices = ["P(A and B)/P(B)", "P(A)/P(B)", "P(B)/P(A and B)"]
    assert PACK.check_card(choices[0], choices[1:], "P(A and B)/P(B)").status == VERIFIED
    assert PACK.check_card(r"$\frac{P(A \cap B)}{P(B)}$", ["$P(A)/P(B)$"], "P(A and B)/P(B)").status == VERIFIED
    assert PACK.check_card(r"$\frac{P(A \text{ and } B)}{P(B)}$", ["$P(A)/P(B)$"], "P(A and B)/P(B)").status == VERIFIED


def test_a_number_standing_in_for_a_probability_formula_says_how_to_write_verify():
    verdict = PACK.check_card("P(A and B)/P(B)", ["P(A)/P(B)", "P(B)/P(A and B)"], "1")
    assert verdict.status == REFUTED and "same formula" in verdict.why


def test_two_statements_joined_by_and_are_not_one_maths_result():
    both = r"$P(A|B) = \frac{P(A \text{ and } B)}{P(B)}$ and $P(B|A) = \frac{P(A \text{ and } B)}{P(A)}$"
    assert not PACK.reads_as_maths(both)
    assert not PACK.reads_as_maths("P(A|B) = P(A and B)/P(B), and P(B|A) = P(A and B)/P(A)")


def test_variance_and_expectation_read_as_one_quantity_each():
    r"""Live (app-afc365a2): $\mathrm{Var}(X)$ read as the letters V*a*r*X, and a verify using c failed with
    "name 'c' is not defined", so the Prober spent a whole turn on a right card it could never show."""
    choices = [r"$c^2\,\mathrm{Var}(X)$", r"$c\,\mathrm{Var}(X)$", r"$\dfrac{\mathrm{Var}(X)}{c^2}$"]
    assert PACK.check_card(choices[0], choices[1:], "c**2*Var(X)").status == VERIFIED
    assert PACK.check_card(choices[1], [choices[0], choices[2]], "c**2*Var(X)").status == REFUTED
    mean = [r"$\mathrm{Var}(\bar X_n) = \sigma^2/n$", r"$\mathrm{Var}(\bar X_n) = n\sigma^2$"]
    assert PACK.check_card(mean[0], mean[1:], "sigma**2/n").status == VERIFIED
    assert PACK.check_card("$E[2X] = 2E[X]$", ["$E[2X] = E[X]$"], "2*E[X]").status == VERIFIED
