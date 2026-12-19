# Gecko development rules

Rules for any coding agent (Claude Code, Codex, Cursor and others) working on Gecko. Humans follow them too.
See `CONTRIBUTING.md` for the step-by-step flow and `docs/agents/git-workflow.md` for branches.

## Architecture

- Preserve the subject-neutral tutor core (`gecko/core/`, ADR 0001).
- Keep subject-specific logic inside subject packs (`gecko/packs/`).
- Keep AI providers behind the model interface (`gecko/core/model.py`).
- Every student-facing message goes through the guard (ADR 0002).
- Avoid unnecessary dependencies between modules.
- Preserve existing public interfaces unless the change is meant to alter them.

## Development

- Inspect the relevant existing code before editing.
- Make the smallest coherent change, on its own branch cut from `dev`.
- Avoid unrelated refactoring.
- Preserve existing working functionality.
- Do not remove or weaken tests to make a build pass.
- Ask before committing, pushing or opening a pull request.

## Testing

- Add tests for new functionality.
- Add a regression test for every bug fix: reproduce the bug in a test first, then fix it, and keep the test.
- Run the full deterministic suite before finishing: `python -m pytest -q`.
- Run `python -m ruff check gecko tests`; it must pass.
- Live AI tests are marked `live` and left out by default. Run them with `python -m pytest -m live` when the
  model integration changes.
- Report any tests that could not be run.

## AI behaviour

- Preserve the no-final-answer rule.
- Preserve mathematical verification by code, not by the model.
- Evaluate every change to prompts or tutor behaviour against a saved baseline (`evals/baselines/README.md`).
- Never weaken evaluation targets to make a change pass.

## Documentation

- Add a line to `CHANGELOG.md` under `[Unreleased]`.
- Update the docs the change makes wrong (`SPEC.md`, `GLOSSARY.md`, `docs/`).
- Record significant or hard-to-reverse decisions as an ADR in `docs/adr/`.
- Explain any breaking change in the pull request.

## Before implementing a significant change

1. Inspect the existing architecture and relevant files.
2. Identify which modules depend on the code being changed.
3. Identify potential regressions and breaking changes.
4. Establish the current test baseline (and eval baseline, for tutor behaviour).
5. Explain the proposed implementation and affected files.
6. Preserve existing interfaces and functionality where possible.
7. Implement the smallest coherent change.
8. Add unit, integration and regression tests as appropriate.
9. Run existing and new tests.
10. Compare AI evaluation results where relevant.
11. Review the final diff for unintended changes.
12. Report what changed, what was tested, remaining risks and how to revert.

Do not delete existing functionality, weaken tests or rewrite unrelated modules to fit a new feature.

## Experimental changes: feature flags

When a new version of a behaviour must be tried beside the stable one, put it behind a flag read from the
environment (and listed in `.env.example`), defaulting to the stable version. Once the new version is proven
by evals, delete the old version and the flag in the same branch. Do not add flags speculatively.
