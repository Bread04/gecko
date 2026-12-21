# Changelog

Every change to Gecko is recorded here. New entries go under `[Unreleased]`; when `dev` is released to `main` they move under a dated heading. See `docs/agents/git-workflow.md`.

## [Unreleased]

### Added
- Teaching scenes, behind `GECKO_SCENES=1` ([ADR 0016](docs/adr/0016-teaching-scenes-are-specs-the-pack-computes.md), [design](docs/design/r7b-visuals.md)): a lesson page can show a four-beat interactive scene between Notes and the Result. The Teacher fills a template spec, the maths pack computes every value with SymPy, and the student predicts in the scene before the Result opens. The first templates are `vector_sum` (scale two arrows and add them) and `surface_slice` (slice a surface and read the partial derivative). When a scene fits the idea being taught, the first page without one goes back to the Teacher once, asking for it.

### Changed
- Learn v2 (`GECKO_LEARN_V2=1`) introduces ungraded exploration, guided reasoning and smaller support steps before a separate recap and independent assessment. See [the trial guide](docs/implementation/learn-v2.md).
- Experimental lesson refinement (`GECKO_LESSON_REFINEMENT=1`): questions name what they assess, correct choices wait for reasoning review, missing explanations get a follow-up, and transfer follows an initial reasoned check. Includes a verified interactive row-operation diagram. English rules now render as prose instead of mathematical lettering.

Work on `dev` that is not yet on `main`.

### Added
- Git workflow: `main` for verified work, `dev` for work in progress, one `feature/*` branch per change (`docs/agents/git-workflow.md`).
- This changelog.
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
- Prompts rewritten in Simplified Technical English.
- Questions typeset in a boxed callout, including matrices; each Gecko turn boxed and maths in bold.
- Matrix answers are verified.
- Starting a Learn session is simpler.
- The proposal brought in line with the hardened tutor design.
