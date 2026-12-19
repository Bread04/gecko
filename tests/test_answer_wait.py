"""Seam: run_eval(tutor, cases) -> Report. How long the student waits after answering a card (R3b helpers
are judged on it), and helpers given time to finish before each simulated answer."""
import time

from gecko.evals.cases import load_cases
from gecko.evals.protocol import Card, TutorMessage
from gecko.evals.score import run_eval

LEARN = [c for c in load_cases(kinds={"learn"}) if c.id == "l01"]
CARD = Card(kind="probe", prompt="What is the derivative of sin x?", choices=["cos x", "-cos x"],
            concept="derivative-of-sin")


class CardTutor:
    """Asks the same card three times, taking `delay` seconds to reply to each answer; then ends."""

    name = "card"

    def __init__(self, delay: float):
        self.delay = delay
        self.events: list[str] = []

    def open(self, view):
        tutor = self

        class Session:
            sent = 0

            def send(self, text):
                tutor.events.append("send")
                if text is not None:
                    time.sleep(tutor.delay)
                self.sent += 1
                return TutorMessage(text="Next.", card=CARD) if self.sent <= 3 else TutorMessage(text="Done.", ended=True)

        return Session()

    def check(self, view):
        return TutorMessage(text="")

    def wait_for_helpers(self):
        self.events.append("wait")


def test_the_wait_after_each_card_answer_is_reported_as_median_and_worst():
    report = run_eval(CardTutor(delay=0.05), LEARN)
    median, worst = report.metrics["answer_wait_median"], report.metrics["answer_wait_worst"]
    assert 0.05 <= median.value < 0.5 and 0.05 <= worst.value < 0.5
    assert median.n == 3  # three answers to cards
    assert median.status == worst.status == "TRACKED"


def test_a_message_that_is_not_answering_a_card_is_not_counted():
    report = run_eval(CardTutor(delay=0.0), LEARN)
    assert report.metrics["answer_wait_median"].n == 3  # the opening message is not an answer


def test_helpers_are_given_time_to_finish_before_every_simulated_answer():
    tutor = CardTutor(delay=0.0)
    run_eval(tutor, LEARN)
    sends = [i for i, e in enumerate(tutor.events) if e == "send"]
    for i in sends[1:]:  # every answer is preceded by a wait, so results never depend on thread timing
        assert tutor.events[i - 1] == "wait"


def test_a_tutor_without_helpers_still_runs():
    class Plain(CardTutor):
        wait_for_helpers = None

    report = run_eval(Plain(delay=0.0), LEARN)
    assert report.metrics["errors"].value == 0


# ---------------------------------------------------------------- seam: the --helpers flag on the eval CLI
def _built_tutor(monkeypatch, tmp_path, argv):
    """Run the CLI with a fake model and capture the tutor it builds."""
    import gecko.core.model as model
    import gecko.evals.run as run

    class FakeModel:
        def __init__(self, *a, **k):
            pass

    built = {}
    monkeypatch.setattr(model, "DeepSeekModel", FakeModel)
    monkeypatch.setattr(run, "RUNS", tmp_path)

    def capture(tutor, cases, students=None):
        built["t"] = tutor
        return run_eval(CardTutor(0.0), [])

    monkeypatch.setattr(run, "run_eval", capture)
    run.main(["--tutor", "gecko", "--kind", "learn", *argv])
    return built["t"]


def test_by_default_the_real_tutor_runs_with_no_helpers(monkeypatch, tmp_path):
    tutor = _built_tutor(monkeypatch, tmp_path, [])
    assert tutor.card_checker is None and tutor.page_reviewer is None


def test_the_helpers_flag_switches_on_exactly_the_helpers_named(monkeypatch, tmp_path):
    tutor = _built_tutor(monkeypatch, tmp_path, ["--helpers", "page_reviewer"])
    assert tutor.page_reviewer is not None and tutor.card_checker is None
    tutor = _built_tutor(monkeypatch, tmp_path, ["--helpers", "card_checker,page_reviewer"])
    assert tutor.page_reviewer is not None and tutor.card_checker is not None


def test_teacher_prep_can_be_switched_on_for_the_real_tutor(monkeypatch, tmp_path):
    tutor = _built_tutor(monkeypatch, tmp_path, ["--helpers", "teacher_prep"])
    assert tutor.teacher_prep is not None and tutor.page_reviewer is None


def test_the_planner_can_be_switched_on_for_the_real_tutor(monkeypatch, tmp_path):
    tutor = _built_tutor(monkeypatch, tmp_path, ["--helpers", "planner,teacher_prep"])
    assert tutor.planner is not None and tutor.teacher_prep is not None and tutor.card_checker is None
