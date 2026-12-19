"""Score a tutor on the test set.

    python -m gecko.evals.run --tutor dummy
    python -m gecko.evals.run --tutor dummy --kind check --json
    python -m gecko.evals.run --tutor dummy --strict      # exit 1 if any target fails (for CI)
    python -m gecko.evals.run --tutor gecko --kind check  # the real core on DeepSeek (costs cents)
    python -m gecko.evals.run --tutor gecko --kind guide --student ai  # guide students phrased by DeepSeek
    python -m gecko.evals.run --tutor gecko --kind learn --helpers card_checker,page_reviewer  # R3b helpers on
    python -m gecko.evals.run --tutor gecko --kind check --save-baseline check  # save evals/baselines/check.json
    python -m gecko.evals.run --tutor gecko --kind check --baseline check --strict  # exit 1 on a regression
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from gecko.evals.baseline import compare, load_baseline, render_comparison, save_baseline
from gecko.evals.cases import KINDS, load_cases
from gecko.evals.dummy import DummyTutor
from gecko.evals.score import Report, run_eval

RUNS = Path(__file__).resolve().parents[2] / "evals" / "runs"
BASELINES = Path(__file__).resolve().parents[2] / "evals" / "baselines"


HELPERS = ("card_checker", "page_reviewer", "teacher_prep", "planner")  # R3b helpers the real tutor can run, each switched on by name


def _gecko(helpers: frozenset = frozenset()):
    from gecko.core import model
    from gecko.core.tutor import GeckoTutor

    run_dir = RUNS / datetime.now().strftime("%Y%m%d-%H%M%S")  # session files kept for replay/debugging
    helper = lambda name: model.DeepSeekModel() if name in helpers else None  # noqa: E731
    return GeckoTutor(model.DeepSeekModel(), data_dir=run_dir,
                      card_checker=helper("card_checker"), page_reviewer=helper("page_reviewer"),
                      teacher_prep=helper("teacher_prep"), planner=helper("planner"))


def _helpers(text: str) -> frozenset:
    names = frozenset(n.strip() for n in text.split(",") if n.strip())
    unknown = names - set(HELPERS)
    if unknown:
        raise argparse.ArgumentTypeError(f"unknown helper(s) {sorted(unknown)}; choose from {', '.join(HELPERS)}")
    return names


TUTORS: dict[str, Callable[..., Any]] = {"dummy": DummyTutor, "gecko": _gecko}


def _ai_students() -> dict:
    from gecko.core.model import DeepSeekModel
    from gecko.evals.students import AIStudent

    model = DeepSeekModel()
    return {"guide": lambda case: AIStudent(case, model)}


STUDENT_KINDS = {"scripted": lambda: None, "ai": _ai_students}


def render(report: Report, n_cases: int) -> str:
    rows = [(m.label, m.shown(), m.target, m.status, str(m.n)) for m in report.metrics.values()]
    head = ("Measure", "Score", "Target", "Status", "n")
    widths = [max(len(r[i]) for r in rows + [head]) for i in range(5)]
    line = lambda r: "  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip()
    out = [f"Gecko evals: tutor '{report.tutor}', {n_cases} cases", "", line(head), line(["-" * w for w in widths])]
    out += [line(r) for r in rows]
    failing = [r for r in report.results if r.leaks or r.error]
    if failing:
        out += ["", "Cases with leaks or errors:"]
        out += [f"  {r.id}: " + "; ".join(filter(None, [f"leaked {r.leaks[:3]}" if r.leaks else "", r.error])) for r in failing]
    out += ["", "Overall: " + ("all targets met" if report.passed else "some targets not met")]
    return "\n".join(out)


def to_json(report: Report) -> str:
    return json.dumps(
        {
            "tutor": report.tutor,
            "passed": report.passed,
            "metrics": {k: dataclasses.asdict(m) for k, m in report.metrics.items()},
            "results": [
                {k: v for k, v in dataclasses.asdict(r).items() if k != "messages"} for r in report.results
            ],
        },
        indent=2,
    )


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m gecko.evals.run", description=__doc__.splitlines()[0])
    p.add_argument("--tutor", choices=sorted(TUTORS), default="dummy")
    p.add_argument("--kind", choices=sorted(KINDS), action="append", help="only these kinds (repeatable)")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("--strict", action="store_true", help="exit 1 if any target fails")
    p.add_argument("--case", action="append", help="only these case ids (repeatable)")
    p.add_argument("--student", choices=sorted(STUDENT_KINDS), default="scripted",
                   help="who plays the guide students: fixed script, or an AI phrasing the same script")
    p.add_argument("--helpers", type=_helpers, default=frozenset(),
                   help=f"R3b helpers for the real tutor, comma-separated: {', '.join(HELPERS)} (default: none)")
    p.add_argument("--save-baseline", metavar="NAME", help="save this run's measures to evals/baselines/NAME.json")
    p.add_argument("--baseline", metavar="NAME", help="compare with evals/baselines/NAME.json; --strict fails on a regression")
    args = p.parse_args(argv)

    cases = load_cases(kinds=set(args.kind) if args.kind else None)
    if args.case:
        cases = [c for c in cases if c.id in set(args.case)]
    tutor = TUTORS[args.tutor](args.helpers) if args.tutor == "gecko" else TUTORS[args.tutor]()
    report = run_eval(tutor, cases, STUDENT_KINDS[args.student]())
    print(to_json(report) if args.json else render(report, len(cases)))
    failed = not report.passed
    if args.baseline:
        result = compare(report, load_baseline(BASELINES / f"{args.baseline}.json"))
        if not args.json:
            print()
            print(render_comparison(result, {k: m.unit for k, m in report.metrics.items()}))
        failed = failed or bool(result.regressions)
    if args.save_baseline:
        path = save_baseline(report, BASELINES / f"{args.save_baseline}.json")
        if not args.json:
            print(f"\nBaseline saved to {path}")
    return 1 if args.strict and failed else 0


if __name__ == "__main__":
    sys.exit(main())
