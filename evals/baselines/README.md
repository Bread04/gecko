# Eval baselines

Saved measures from a known-good run of the real tutor, one JSON file per name. They hold scores only, never
student messages.

Save one before changing prompts or tutor behaviour, then compare after:

```
python -m gecko.evals.run --tutor gecko --kind check --save-baseline check
# ...make the change...
python -m gecko.evals.run --tutor gecko --kind check --baseline check --strict
```

`--strict` exits 1 when a gated measure (answer leaks, false error marks, slip found, gap found, guided
solves, maths errors, crashes) gets worse. Cost and time are shown but never block. AI runs vary: repeat a
run and read the failing cases before trusting a single score. Re-save the baseline when a change is merged
and accepted as the new standard.
