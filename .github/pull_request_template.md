## What changed

<!-- One or two sentences. -->

## Why

## What it could affect

<!-- Modules, modes or subjects that depend on the changed code. -->

## How it was verified

- [ ] `python -m pytest -q` passes
- [ ] `python -m ruff check gecko tests` passes
- [ ] New behaviour has tests; a bug fix has a regression test
- [ ] Live test run (`pytest -m live`), if the model integration changed
- [ ] Evals compared with a baseline, if prompts or tutor behaviour changed

## Documentation

- [ ] `CHANGELOG.md` updated under `[Unreleased]`
- [ ] Affected docs updated (SPEC, GLOSSARY, docs/, ADR)

## How to undo

<!-- Usually: revert this PR's merge commit. Note anything that a revert would not undo (saved data, baselines). -->
