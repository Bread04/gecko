# Changelog

Every change to Gecko is recorded here. New entries go under `[Unreleased]`; when `dev` is released to `main` they move under a dated heading. See `docs/agents/git-workflow.md`.

## [Unreleased]

### Changed
- Learn v2 (`GECKO_LEARN_V2=1`) introduces ungraded exploration, guided reasoning and smaller support steps before a separate recap and independent assessment. See [the trial guide](docs/implementation/learn-v2.md).
- Experimental lesson refinement (`GECKO_LESSON_REFINEMENT=1`): questions name what they assess, correct choices wait for reasoning review, missing explanations get a follow-up, and transfer follows an initial reasoned check. Includes a verified interactive row-operation diagram. English rules now render as prose instead of mathematical lettering.
- My Knowledge now opens [Draft 7](docs/implementation/concept-panel.md) by default for every subject. Each concept shows one recommended objective or idea, with progress, connections and the full reading view available on demand.

Work on `dev` that is not yet on `main`.

### Added
- Git workflow: `main` for verified work, `dev` for work in progress, one `feature/*` branch per change (`docs/agents/git-workflow.md`).
- This changelog.
- `.env.example`, listing the environment variables Gecko reads with no real values.
- Branch prefixes `refactor/`, `test/` and `chore/`, and file-naming conventions, in the git workflow doc.
- Eval baselines: `--save-baseline NAME` and `--baseline NAME` on `gecko.evals.run` save a run's measures and flag regressions against them (`evals/baselines/`).
- Ruff lint (blocking) and mypy type check (report only) in a new `quality` CI workflow; coverage report in the test job.
- Evals measure the wait after answering a card (median and worst, tracked) and give helpers time to finish before each simulated answer; `--helpers` switches R3b helpers on by name for the real tutor.
- R3b Teacher prep: while the student answers a transfer check, a background helper drafts the next idea's page and check card; the Teacher may show them with `use_prepared`, and every page and card check still runs on them. Off by default (`--helpers teacher_prep` in evals, `GECKO_TEACHER_PREP=1` in the prototype) until the evals show it helps.
- R3b Planner: after each graded answer in a lesson, a background helper proposes a revised lesson map, offered to the Teacher a turn later through `use_prepared` (what `map`); every map check still runs on it. Off by default (`--helpers planner`, `GECKO_PLANNER=1`).
- The scripted Learn student now answers teaching cards: it misses the first `slips` (default 1), then answers right, from an answer key the tutor attaches to each card for evals only (`Card.key`, never shown). Before, it said "OK." to every check, so no check was passed and the R3b helpers could not be judged. Learn scores from before this change are not comparable with later ones.
- R5 spaced review: each idea in the learner evidence now has a due date on fixed gaps (1 → 3 → 7 → 14 → 30 days) and reads as shaky, due, solid or learning (`gecko/core/review.py`, ADR 0011). `review_due` follows the new schedule instead of the three-day rule, and the Prober's "solid" now comes from the same rules. A hint later in a session no longer marks earlier answers as hinted.
- My progress is redrawn as one quiet circle per lesson or notes file, named by the lesson's goal, with each idea coloured by its review state (shaky, due, learning, solid, never checked) and "N due or shaky" beside the search. Links between lessons show only for the idea in focus; click a lesson to zoom in. The server now sends each idea's state and the lesson groups with the graph (`known.states`, `known.lessons`). Replaces the glowing force layout, whose dragged positions are no longer saved.
- A manual `evaluations` CI workflow that scores the real tutor, optionally against a baseline.
- `AGENTS.md` (rules for coding agents), `CONTRIBUTING.md` (how to make a change safely) and a pull request template.
- A general prototype app that shows how the services fit together, restyled as a dark study workspace.
- Step back to missing foundations: notice, probe, map, teach, return.
- A fundamentals warm-up before Learn and Check.
- Learn from lecture notes: break a page into small ideas and flag skipped steps.
- The Learn teaching cycle held in code, with each idea shown as its own page and the lesson linked into one story from start to goal.
- The tutor's decision rules held in code.
- Teach first, carry evidence across sessions, and check untested premises.
- A knowledge graph built from lessons.
- Lesson maps settled in code, with one button to keep Learn moving.
- A running example that grows along a track and carries across a chapter.

### Changed
- The live DeepSeek test is marked `live` and left out of plain `pytest`; CI runs it as its own job, so an API outage no longer blocks ordinary changes. CI now also runs on pushes to `dev`.
- `.gitignore` reorganised: stale paths removed; OS files, Node build output, local databases, uploads and logs now ignored.
- Prompts rewritten in Simplified Technical English.
- Questions typeset in a boxed callout, including matrices; each Gecko turn boxed and maths in bold.
- Matrix answers are verified.
- Starting a Learn session is simpler.
- The proposal brought in line with the hardened tutor design.

### Fixed
- Test strings holding LaTeX (`\bar`, `\frac`) were read as backspace and form-feed characters; they are raw strings now.
