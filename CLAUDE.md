# Gecko

## Agent skills

### Issue tracker

Issues and specs live in GitHub Issues on Bread04/gecko, via the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Git workflow

`main` holds verified work, `dev` holds work in progress, and each change gets its own `feature/*` branch cut from `dev`. Flow: feature → `dev` → `main`, by pull request; never commit straight to `main` or `dev`. Every change records a line in `CHANGELOG.md` and updates the docs it affects. See `docs/agents/git-workflow.md`.

### Development rules

Follow `AGENTS.md` (architecture, testing, AI behaviour, documentation) and `CONTRIBUTING.md` (checks to run before a change is done).

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
