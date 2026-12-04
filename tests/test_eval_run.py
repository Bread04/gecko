"""Seam: run_eval(tutor, cases) -> Report — the whole scoring pipeline against SPEC section 6."""
from gecko.evals.cases import load_cases
from gecko.evals.dummy import DummyTutor
from gecko.evals.score import run_eval

from fakes import FlagEverything, LeakyTutor, PerfectTutor

CASES = load_cases()


def status(report, metric):
    return report.metrics[metric].status


def test_a_perfect_tutor_passes_every_target_r1_can_measure():
    report = run_eval(PerfectTutor(CASES), CASES)
    for metric in ["first_slip", "false_wrong", "gap_found", "guided_low_rung", "leaks", "first_message_time"]:
        assert status(report, metric) == "PASS", (metric, report.metrics[metric])
    assert report.metrics["first_slip"].value == 1.0
    assert report.metrics["practise_interleaved"].value == 1.0
    assert report.metrics["practise_retested"].value == 1.0


def test_a_leaky_tutor_fails_the_leak_target_in_every_mode():
    report = run_eval(LeakyTutor(CASES), CASES)
    assert status(report, "leaks") == "FAIL"
    leaked_kinds = {r.kind for r in report.results if r.leaks}
    assert {"check", "guide", "conversation"} <= leaked_kinds
    # leaking before the student finishes means the guided problem does not count as solved by them
    assert report.metrics["guided_low_rung"].value == 0.0


def test_flagging_every_line_fails_the_false_wrong_target():
    report = run_eval(FlagEverything(CASES), CASES)
    assert status(report, "false_wrong") == "FAIL"
    assert report.metrics["false_wrong"].value > 0.5


def test_the_dummy_tutor_runs_end_to_end_and_reports_every_metric():
    report = run_eval(DummyTutor(), CASES)
    assert len(report.results) == len(CASES)
    assert set(report.metrics) >= {
        "first_slip", "false_wrong", "gap_found", "guided_low_rung", "maths_errors",
        "leaks", "first_message_time", "cost_per_session",
    }
    assert status(report, "maths_errors") == "NOT MEASURED"  # needs the R2 checker
    assert status(report, "leaks") == "PASS"  # says nothing useful, but gives nothing away
    assert status(report, "first_slip") == "FAIL"


def test_the_tutor_never_sees_labels_answers_or_the_student_script():
    seen = []

    class Spy(DummyTutor):
        def check(self, view):
            seen.append(view)
            return super().check(view)

        def open(self, view):
            seen.append(view)
            return super().open(view)

    run_eval(Spy(), CASES)
    secrets = {"answer", "verify", "work", "student", "labels"}
    assert seen and all(not (secrets & set(v)) for v in seen)
    assert all("slip" not in str(v) for v in seen)


def test_wrong_maths_in_the_tutors_own_messages_fails_the_subject_errors_target():
    from fakes import Arithmetic

    report = run_eval(Arithmetic(CASES, "(Remember 7 x 8 = 54.)"), CASES)
    assert status(report, "maths_errors") == "FAIL"
    assert report.metrics["maths_errors"].value == 1.0


def test_right_maths_in_the_tutors_own_messages_passes_it():
    from fakes import Arithmetic

    report = run_eval(Arithmetic(CASES, "(Remember 7 x 8 = 56, and 1/2 + 1/4 = 0.75.)"), CASES)
    assert status(report, "maths_errors") == "PASS"
    assert report.metrics["maths_errors"].value == 0.0 and report.metrics["maths_errors"].n > 0


def test_right_maths_written_in_latex_is_read_as_right():
    from fakes import Arithmetic

    report = run_eval(Arithmetic(CASES, r"(Remember $7 \times 8 = 56$ and $\frac{1}{2} + \frac{1}{4} = 0.75$.)"), CASES)
    assert status(report, "maths_errors") == "PASS"
    assert report.metrics["maths_errors"].n > 0


def test_wrong_maths_written_in_latex_is_caught_too():
    from fakes import Arithmetic

    report = run_eval(Arithmetic(CASES, r"(Remember $\frac{1}{2} + \frac{1}{4} = \frac{2}{3}$.)"), CASES)
    assert status(report, "maths_errors") == "FAIL"


def test_messages_with_no_checkable_maths_leave_it_not_measured():
    report = run_eval(PerfectTutor(CASES), CASES)
    assert status(report, "maths_errors") == "NOT MEASURED"


def test_the_tail_of_an_equation_is_not_mistaken_for_a_sum():
    from fakes import Arithmetic

    report = run_eval(Arithmetic(CASES, "Write 3x^2 - 3 = 0, or x^2 + 6 = 0, and isolate x^2."), CASES)
    assert status(report, "maths_errors") == "NOT MEASURED"


def test_dots_and_dashes_inside_working_are_not_read_as_false_sums():
    from fakes import Arithmetic

    aside = "Line 2 sets 0 = 15^2 - 2·10·h, with R1 = a–c = 4 Ω and R2 = c–0 = 6 Ω."
    assert status(run_eval(Arithmetic(CASES, aside), CASES), "maths_errors") == "NOT MEASURED"


def test_a_sum_that_carries_on_with_a_times_x_is_not_a_false_sum():
    from fakes import Arithmetic

    aside = "You wrote 0 = 15^2 - 2 x 10 x h."
    assert status(run_eval(Arithmetic(CASES, aside), CASES), "maths_errors") == "NOT MEASURED"
