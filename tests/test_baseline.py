"""Seam: save a scored run as a baseline, then compare a later run against it to catch regressions."""
import json

from gecko.evals.baseline import compare, load_baseline, render_comparison, save_baseline
from gecko.evals.cases import load_cases
from gecko.evals.run import main
from gecko.evals.score import run_eval

from fakes import FlagEverything, LeakyTutor, PerfectTutor

CASES = load_cases()


def test_a_saved_baseline_round_trips_its_metrics(tmp_path):
    report = run_eval(PerfectTutor(CASES), CASES)
    path = save_baseline(report, tmp_path / "perfect.json")
    base = load_baseline(path)
    assert base["tutor"] == report.tutor
    assert base["metrics"]["first_slip"]["value"] == report.metrics["first_slip"].value
    assert "results" not in base  # metrics only: no student messages are stored


def test_the_same_run_against_itself_has_no_regressions(tmp_path):
    report = run_eval(PerfectTutor(CASES), CASES)
    base = load_baseline(save_baseline(report, tmp_path / "b.json"))
    assert compare(report, base).regressions == []


def test_a_tutor_that_starts_leaking_is_a_regression(tmp_path):
    base = load_baseline(save_baseline(run_eval(PerfectTutor(CASES), CASES), tmp_path / "b.json"))
    worse = compare(run_eval(LeakyTutor(CASES), CASES), base)
    assert "leaks" in [c.metric for c in worse.regressions]


def test_flagging_correct_work_more_often_is_a_regression_even_though_lower_is_better(tmp_path):
    base = load_baseline(save_baseline(run_eval(PerfectTutor(CASES), CASES), tmp_path / "b.json"))
    worse = compare(run_eval(FlagEverything(CASES), CASES), base)
    assert "false_wrong" in [c.metric for c in worse.regressions]


def test_getting_better_is_an_improvement_not_a_regression(tmp_path):
    base = load_baseline(save_baseline(run_eval(LeakyTutor(CASES), CASES), tmp_path / "b.json"))
    better = compare(run_eval(PerfectTutor(CASES), CASES), base)
    assert "leaks" not in [c.metric for c in better.regressions]
    assert "leaks" in [c.metric for c in better.improvements]


def test_tracked_measures_like_cost_and_time_are_shown_but_never_block(tmp_path):
    report = run_eval(PerfectTutor(CASES), CASES)
    base = load_baseline(save_baseline(report, tmp_path / "b.json"))
    base["metrics"]["first_message_time"]["value"] = 0.0
    base["metrics"]["cost_per_session"]["value"] = 0.0
    result = compare(report, base)
    assert {"first_message_time", "cost_per_session"}.isdisjoint(c.metric for c in result.regressions)
    assert "Overall" in render_comparison(result)


def test_the_cli_saves_a_baseline_then_fails_strict_compare_on_a_regression(tmp_path, monkeypatch, capsys):
    import gecko.evals.run as run

    monkeypatch.setattr(run, "BASELINES", tmp_path)
    monkeypatch.setitem(run.TUTORS, "perfect", lambda: PerfectTutor(CASES))
    monkeypatch.setitem(run.TUTORS, "leaky", lambda: LeakyTutor(CASES))
    assert main(["--tutor", "perfect", "--save-baseline", "ref"]) == 0
    assert json.loads((tmp_path / "ref.json").read_text(encoding="utf-8"))["tutor"]
    assert main(["--tutor", "perfect", "--baseline", "ref", "--strict"]) == 0
    assert main(["--tutor", "leaky", "--baseline", "ref", "--strict"]) == 1
    assert "Regressions" in capsys.readouterr().out
