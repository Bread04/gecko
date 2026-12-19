# Changelog

Every change to Gecko is recorded here. New entries go under `[Unreleased]`; when `dev` is released to `main` they move under a dated heading. See `docs/agents/git-workflow.md`.

## [Unreleased]

Work on `dev` that is not yet on `main`.

### Added
- Git workflow: `main` for verified work, `dev` for work in progress, one `feature/*` branch per change (`docs/agents/git-workflow.md`).
- This changelog.
- `.env.example`, listing the environment variables Gecko reads with no real values.
- Branch prefixes `refactor/`, `test/` and `chore/`, and file-naming conventions, in the git workflow doc.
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
- `.gitignore` reorganised: stale paths removed; OS files, Node build output, local databases, uploads and logs now ignored.
- Prompts rewritten in Simplified Technical English.
- Questions typeset in a boxed callout, including matrices; each Gecko turn boxed and maths in bold.
- Matrix answers are verified.
- Starting a Learn session is simpler.
- The proposal brought in line with the hardened tutor design.
