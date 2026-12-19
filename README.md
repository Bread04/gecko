# Gecko

[![tests](https://github.com/Bread04/gecko/actions/workflows/tests.yml/badge.svg)](https://github.com/Bread04/gecko/actions/workflows/tests.yml)

**Gecko** (working name GUIDEAi) is an AI tutor for maths and physics/circuits. It guides a
student from the start, teaches the concepts underneath, and checks their working. It never gives
the final answer. The full design is in [SPEC.md](SPEC.md).

> **Status: restart, step R3 of 10.** The old v0.2 prototype is kept under the git tag
> `v0.2-prototype`. What exists now: the **test set and scoring harness** (R1), the
> **subject-neutral tutor core** on DeepSeek (R2), and **Check and Guide** done properly (R3): error
> marks need the checker's agreement, every check ends with a pointer, Guide judges each step, closes the
> problem only once the student writes the answer, and offers detours. Learn and Practise come in R4–R5,
> and the app and overlay in R7.

## What's here

| Path | What it is |
|---|---|
| [SPEC.md](SPEC.md) | What Gecko does, the learning model, the harness, the targets, the plan R1–R10 |
| [evals/cases/](evals/cases) | The test set: 62 cases (check, guide, learn, practise, conversation) |
| [gecko/evals/](gecko/evals) | The harness: case loader, simulated students, leak detector, scoring, CLI |
| [gecko/core/](gecko/core) | The tutor core: turn loop, model port (DeepSeek), toolbox, guard, sessions |
| [gecko/packs/](gecko/packs) | Subject packs: `maths` (SymPy) and `unverified` (for subjects with no checker) |
| [gecko/prompts/](gecko/prompts) | The tutor's instructions, as small pieces put together per role |
| [docs/modes/guide-and-check.md](docs/modes/guide-and-check.md) | What Guide and Check do, with example sessions |
| [GLOSSARY.md](GLOSSARY.md), [docs/adr/](docs/adr), [docs/design/](docs/design) | Domain terms, key decisions, and the R2 and R3 designs |
| [tests/](tests) | Tests for the harness, including SymPy re-derivation of every answer in the test set |
| [PROPOSAL.md](PROPOSAL.md), [context.md](context.md), [docs/annex/](docs/annex) | Grant proposal draft and the earlier spec (input, not current) |

## Run it

You need **Python 3.11+**.

```
python -m venv .venv
.venv\Scripts\activate          # Windows  (Mac/Linux: source .venv/bin/activate)
pip install -e ".[dev]"

python -m pytest -q                           # deterministic tests (no AI calls)
python -m pytest -m live                      # the one live DeepSeek turn (needs the key, costs a fraction of a cent)
python -m ruff check gecko tests              # lint
python -m gecko.evals.run --tutor dummy       # score the placeholder tutor
python -m gecko.evals.run --tutor dummy --kind check --json
python -m gecko.evals.run --tutor gecko --kind check   # the real core on DeepSeek (costs cents)
python -m gecko.evals.run --tutor gecko --kind guide --student ai   # guide students phrased by DeepSeek
python -m gecko.evals.run --tutor gecko --kind check --baseline check --strict   # compare with a saved baseline
```

The real tutor needs `DEEPSEEK_API_KEY` in a `.env` file at the repo root: copy `.env.example` to `.env` and fill it in. The file is git-ignored. The
live test (`pytest -m live`) fails if the key is missing; plain `pytest` leaves it out.

`--strict` exits non-zero when a target is missed, or with `--baseline`, when a measure gets worse than the saved
baseline (see [evals/baselines/README.md](evals/baselines/README.md)). How to make a change safely:
[CONTRIBUTING.md](CONTRIBUTING.md); rules for coding agents: [AGENTS.md](AGENTS.md).

## How scoring works

Each case gives the tutor only what a student would show it (the problem, the lines of working,
the goal). Labels, answers and the simulated student's script stay hidden. Scripted simulated
students then play the session: they stall until a hint is specific enough, answer probes only on
concepts they know, or keep pushing for the answer. The results are scored against the SPEC §6
targets:

| Measure | Target |
|---|---|
| First slip found on the right line (check) | ≥ 85% |
| Correct work wrongly marked as wrong | ≤ 3% |
| Simulated student's gap found by the probe (learn) | ≥ 80% |
| Guided problems solved with no rung above H3 | ≥ 70% |
| Maths or physics errors in Gecko's own messages | ≤ 2% (measured from R2) |
| Final answer leaked, any mode | 0 |
| Time to first message | ≤ 15 s |
| Cost per session | tracked |

**Leak detector.** It catches the answer as a number (exact, or rounded to 2+ significant figures)
or as an expression in any equivalent form (checked numerically with SymPy). It ignores numbers
quoted from the problem, line references, exponents and coefficients. It can't yet catch an answer
given only in words, or a number glued to its unit ("0.45A").

**Test set caveats.** All 62 cases are synthetic, written for v1. Every answer is re-derived by
SymPy or a nodal circuit solve, so the answers are right. But the line labels and the
simulated students need review by a person, and the set should grow to about 100 with
classmates' real working.
