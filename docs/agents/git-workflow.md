# Git workflow

Gecko uses two long-lived branches and one short-lived branch per feature.

| Branch | What it holds | Who writes to it |
|---|---|---|
| `main` | Verified work only. Always runs and passes the tests. | Merges from `dev` only. |
| `dev` | The work in progress: features that are merged but not yet released to `main`. | Merges from feature branches. |
| `feature/<short-name>` | One feature, fix or change. | Commits while it is being built. |

Other prefixes follow the same rules as `feature/`:

| Prefix | For |
|---|---|
| `feature/` | New functionality |
| `fix/` | Bug fixes |
| `refactor/` | Restructuring existing code without changing behaviour |
| `test/` | Adding or improving tests or eval cases |
| `docs/` | Documentation-only changes |
| `chore/` | Maintenance: dependencies, config, tooling, repo hygiene |
| `research/` | Research notes |

## Flow

```
feature/x ──► dev ──► main
```

1. **Start a feature from `dev`.**
   ```
   git switch dev
   git pull
   git switch -c feature/<short-name>
   ```
2. **Build it and document it** on the feature branch (see *Documentation* below).
3. **Verify it** before it leaves the branch:
   - `python -m pytest -q` passes, and `python -m ruff check gecko tests` is clean.
   - New behaviour has tests; a bug fix has a regression test.
   - If prompts or tutor behaviour changed, evals are compared with a saved baseline (`evals/baselines/README.md`).
   - If the model integration changed, `python -m pytest -m live` passes.
   - The change works when run by hand, if it is user-visible.
4. **Merge into `dev`** with a pull request: `gh pr create --base dev`. Delete the feature branch after merge.
5. **Release `dev` into `main`** when the features on `dev` are verified together: `gh pr create --base main --head dev`. Never commit straight to `main`.

## Rules

- Never commit directly to `main` or `dev`; changes reach them through a merge.
- One feature per branch. If a branch grows a second feature, split it.
- Branch names are lowercase and hyphenated: `feature/lesson-map-export`.
- Keep a feature branch current with `git merge dev` (or `git rebase dev` if it has not been pushed).
- Agents ask before they commit, push or open a pull request.

## Naming

| What | Convention | Example |
|---|---|---|
| Python files and modules | snake_case | `page_review.py` |
| Python classes | PascalCase | `GeckoTutor` |
| Python functions and variables | snake_case | `read_env()` |
| Constants | UPPER_SNAKE_CASE | `MAX_HINTS` |
| Python tests | `test_` prefix | `test_guard.py` |
| UI components (from R7) | PascalCase | `UploadBox.tsx` |
| TypeScript/JavaScript functions | camelCase | `getSession()` |
| Documentation files | kebab-case | `git-workflow.md` |
| ADRs | number, then kebab-case | `0010-modes-module.md` |

Name a file for what it holds. Never use vague or versioned names such as `misc.py`, `utils2.py`, `new.py` or `final_v2.py`; git keeps the history.

## Secrets and local data

- Keys live in `.env` at the repo root, which is git-ignored. `.env.example` lists every variable with no real values; update it when you add one.
- Student sessions, uploads, local databases and eval runs never go to GitHub. The prototype writes its data under `evals/runs/`, which is ignored.

## Documentation

Every change carries its documentation in the same branch, so it lands in `dev` and `main` together with the code:

1. **`CHANGELOG.md`**: add a line under `## [Unreleased]`, in the right section (Added, Changed, Fixed, Removed). Say what changed for someone using or building Gecko, not how.
2. **Affected docs**: update `SPEC.md`, `GLOSSARY.md`, `docs/modes/`, `docs/design/` or the README where the change makes them wrong.
3. **Decisions**: a decision that is hard to reverse or surprising gets an ADR in `docs/adr/`.
4. **Pull request description**: what changed, why, and how it was verified.

When `dev` is released to `main`, the `[Unreleased]` entries move under a dated heading, for example `## [2026-12-19]`.
