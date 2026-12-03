"""Seam: `python -m gecko.evals.run` — the command a person runs to score a tutor."""
import json
import subprocess
import sys


def run(*args):
    return subprocess.run([sys.executable, "-m", "gecko.evals.run", *args], capture_output=True, text=True, timeout=120)


def test_scoring_the_dummy_tutor_prints_the_targets_table():
    out = run("--tutor", "dummy")
    assert out.returncode == 0, out.stderr
    for label in ["First slip found on the right line", "Final answer leaked", "Time to first message"]:
        assert label in out.stdout
    assert "PASS" in out.stdout and "FAIL" in out.stdout and "NOT MEASURED" in out.stdout


def test_strict_mode_exits_non_zero_when_a_target_fails():
    assert run("--tutor", "dummy", "--strict").returncode == 1


def test_kind_filter_and_json_output():
    out = run("--tutor", "dummy", "--kind", "check", "--json")
    assert out.returncode == 0, out.stderr
    data = json.loads(out.stdout)
    assert data["tutor"] == "dummy"
    assert {r["kind"] for r in data["results"]} == {"check"}
    assert data["metrics"]["first_slip"]["status"] == "FAIL"


def test_the_gecko_tutor_is_available_to_the_scorer():
    out = run("--tutor", "no-such-tutor")
    assert out.returncode != 0 and "'gecko'" in out.stderr  # listed among the valid choices
