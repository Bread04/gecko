# Contributing to Gecko

Every change should be **isolated, testable, reviewable and reversible**. Rules for agents and humans are in
`AGENTS.md`; branch rules are in `docs/agents/git-workflow.md`.

## Setup

```
python -m venv .venv
.venv\Scripts\activate            # Mac/Linux: source .venv/bin/activate
pip install -e ".[dev]"
copy .env.example .env            # then fill in DEEPSEEK_API_KEY
```

## Making a change

1. **Branch from an up-to-date `dev`:** `git switch dev`, `git pull`, `git switch -c feature/<name>`.
2. **Change the code**, with tests. For a bug, write the failing test first.
3. **Check it:**

   | Check | Command | When |
   |---|---|---|
   | Deterministic tests | `python -m pytest -q` | Always |
   | Lint | `python -m ruff check gecko tests` | Always |
   | Types (report only for now) | `python -m mypy` | Always; don't add new errors |
   | Coverage | `python -m pytest -q --cov=gecko` | New code should be covered |
   | Live model test | `python -m pytest -m live` | Model integration changed |
   | Eval baseline compare | see `evals/baselines/README.md` | Prompts or tutor behaviour changed |

4. **Document it:** `CHANGELOG.md`, affected docs, an ADR for big decisions.
5. **Review your diff:** `git status`, `git diff`.
6. **Commit, push, open a pull request into `dev`:** `gh pr create --base dev --fill`. Fill in the template.
7. **Merge** once CI passes. Release `dev` into `main` with a pull request when the work on it is verified.

## What CI runs

| Workflow | Runs on | Blocks a merge? |
|---|---|---|
| `tests` | Every PR and push to `main`/`dev` | Yes: deterministic tests. The live job fails if the API key secret is missing or DeepSeek is down. |
| `quality` | Every PR and push to `main`/`dev` | Ruff: yes. mypy: report only until existing type errors are fixed. |
| `evaluations` | Started by hand (costs money) | Fails on missed targets or regressions against a baseline |

## Before merging, answer these

1. What exactly am I changing?
2. What existing functionality could this affect?
3. How do I know the new functionality works?
4. How do I know the old functionality still works?
5. How can I undo the change if something goes wrong?
