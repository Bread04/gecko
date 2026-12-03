"""Score a tutor on the test set.

    python -m gecko.evals.run --tutor dummy
    python -m gecko.evals.run --tutor dummy --kind check --json
    python -m gecko.evals.run --tutor dummy --strict      # exit 1 if any target fails (for CI)
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys

from gecko.evals.cases import KINDS, load_cases
from gecko.evals.dummy import DummyTutor
from gecko.evals.score import Report, run_eval

TUTORS = {"dummy": DummyTutor}  # real tutors register here from R2 on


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
    args = p.parse_args(argv)

    cases = load_cases(kinds=set(args.kind) if args.kind else None)
    report = run_eval(TUTORS[args.tutor](), cases)
    print(to_json(report) if args.json else render(report, len(cases)))
    return 1 if args.strict and not report.passed else 0


if __name__ == "__main__":
    sys.exit(main())
