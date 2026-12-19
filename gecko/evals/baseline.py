"""Eval baselines: save a scored run, then compare a later run against it to catch regressions.

A prompt change can improve one measure and quietly worsen another (more hints solved, but more answers
leaked). Comparing against a saved baseline shows every measure side by side and names the regressions.

Only measures with a target can regress. Tracked measures (cost, time, practise shape) are shown but
never block, because they vary from run to run. AI runs are noisy: repeat a run before trusting a change.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from gecko.evals.score import Report

# Which way is better for each gated measure. Anything not listed is tracked only.
HIGHER_IS_BETTER = {"first_slip", "gap_found", "guided_low_rung"}
LOWER_IS_BETTER = {"false_wrong", "maths_errors", "leaks", "errors"}


@dataclass
class Change:
    metric: str
    label: str
    before: float | None
    after: float | None
    verdict: str  # improved / worse / same / tracked / not measured


@dataclass
class Comparison:
    baseline_tutor: str
    tutor: str
    changes: list[Change] = field(default_factory=list)

    @property
    def regressions(self) -> list[Change]:
        return [c for c in self.changes if c.verdict == "worse"]

    @property
    def improvements(self) -> list[Change]:
        return [c for c in self.changes if c.verdict == "improved"]


def save_baseline(report: Report, path: Path) -> Path:
    """Write the run's measures (no student messages) to `path`."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "tutor": report.tutor,
        "saved": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "cases": len(report.results),
        "metrics": {
            k: {"label": m.label, "value": m.value, "status": m.status, "n": m.n, "unit": m.unit}
            for k, m in report.metrics.items()
        },
    }
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def load_baseline(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _verdict(key: str, before: float | None, after: float | None) -> str:
    if key not in HIGHER_IS_BETTER | LOWER_IS_BETTER:
        return "tracked"
    if before is None or after is None:
        return "not measured"
    if after == before:
        return "same"
    better = after > before if key in HIGHER_IS_BETTER else after < before
    return "improved" if better else "worse"


def compare(report: Report, baseline: dict) -> Comparison:
    result = Comparison(baseline_tutor=baseline.get("tutor", "?"), tutor=report.tutor)
    old = baseline.get("metrics", {})
    for key, m in report.metrics.items():
        before = old.get(key, {}).get("value")
        result.changes.append(Change(key, m.label, before, m.value, _verdict(key, before, m.value)))
    return result


def _shown(value: float | None, unit: str) -> str:
    if value is None:
        return "-"
    return f"{value:.0%}" if unit == "%" else f"{value:g}"


def render_comparison(result: Comparison, units: dict[str, str] | None = None) -> str:
    units = units or {}
    rows = [(c.label, _shown(c.before, units.get(c.metric, "%")), _shown(c.after, units.get(c.metric, "%")), c.verdict)
            for c in result.changes]
    head = ("Measure", "Baseline", "Now", "Change")
    widths = [max(len(r[i]) for r in rows + [head]) for i in range(4)]
    line = lambda r: "  ".join(c.ljust(w) for c, w in zip(r, widths)).rstrip()
    out = [f"Compared with baseline from tutor '{result.baseline_tutor}'", "", line(head),
           line(["-" * w for w in widths])]
    out += [line(r) for r in rows]
    if result.regressions:
        out += ["", "Regressions:"] + [f"  {c.label}: {_shown(c.before, units.get(c.metric, '%'))} -> "
                                       f"{_shown(c.after, units.get(c.metric, '%'))}" for c in result.regressions]
    out += ["", "Overall: " + ("regressions found" if result.regressions else "no regressions")]
    return "\n".join(out)
