# Clear questions, visible relationships and reasoned checks

Enable the experimental behaviour with `GECKO_LESSON_REFINEMENT=1` and restart the prototype. The core
constructor also accepts `lesson_refinement=True` for isolated tests and evaluations. It defaults to the
stable version, as required by AGENTS.md while the live evaluations are not proven.

- Refined graded choices name one `target`: reason, result, step or interpretation, and include private
  `model_answer` criteria. A reason question must explicitly ask for the reason. The independent card
  checker can reject ambiguous wording. The page reviewer sees the actual verified visual model.
- A correct choice with thinking waits for `grade`; its boolean judges the reason and its required note
  states what was sound or missing. A missing reason gets an explain card. Neither pending nor invalid
  reasoning receives mastery credit. The screen distinguishes choice correctness from reasoning status.
- The first post-page check cannot be labelled transfer. The subsequent check applies the idea in a
  changed case, and only that completed transfer finishes the running-example stage.
- For reversible row operations, the maths pack supports `visual: {kind: row_operations}`. No other
  arguments are accepted. It shows the system x + y = 3, x - y = 1, a variable multiple added to the second
  equation, a fixed shared intersection, and the undo operation. It includes keyboard-accessible slider
  and undo controls, text explanations and line styles in addition to colour. This is a worked example,
  not proof that the student has understood or the answer to their independent application problem.
- `result.format` may be `prose` or `math`. Mixed prose can contain explicit math delimiters. Older
  English rules render as prose; standalone equations remain display mathematics.

The default teaching prompt remains intact. The opt-in `lesson-refinement.md` prompt adds small concrete
questions, introduced notation, specific feedback, reasoning review and meaningful transfer. Maths-specific
visual and prerequisite guidance stays in the maths pack. No arbitrary HTML, JavaScript, new model adapter
or library dependency is introduced.

## Validation

Run `python -m pytest -q`, `python -m ruff check gecko tests`, and
`node --test tests/learning_visual.test.cjs tests/row_operations.test.cjs`.
`tests/test_lesson_refinement.py` includes regression coverage and a `live` test using deliberately
contradictory reasoning with a correct choice. Run the live tests separately with `python -m pytest -m live`.

Compare live Learn runs against the saved `lesson-refinement-before` baseline using the documented
evaluation CLI and the same case/helper configuration. Scripted Learn teaching answers can supply private
reasoning criteria for orchestration tests; those rubrics never reach the browser. A scripted pass does not
establish educational effectiveness, and a single calculus case does not validate every inverse-matrix lesson.

The saved comparison used Learn case `l01` with `card_checker,page_reviewer` in both runs. No gated measure
regressed; detected maths errors changed from 100% of one measured message to 0% of four. Both runs failed
gap identification (0%). The strict command therefore still exits 1. These tiny, variable samples are not
proof of educational improvement. Median answer wait rose from 2.22 s to 14.83 s, and cost from about
$0.51 to $2.49; leave the flag off by default. The separate live contradictory-reasoning regression passed.

The full deterministic suite has a pre-existing CLI test failure on the available Python 3.13.2: argparse
prints valid choices without the quotation marks expected by the test. Ruff passes. Mypy reports the same
42 pre-existing errors in 12 files; this change adds none. The ordinary Python alias and virtual-environment
launcher are unavailable in this environment, so checks use the installed interpreter with the existing
virtual-environment site-packages on `PYTHONPATH`. No dependency was installed.

Final checks: **618 deterministic tests passed, 1 failed, 1 skipped, 2 live tests deselected**; **53 JavaScript
checks passed**; the separate live run had **2 passed**. Full-suite coverage was 88%, and the new fixed visual
model had 96% coverage. Browser inspection verified the two diagrams, keyboard slider (including the vertical
line case), and undo control. These checks do not remove the remaining evaluation and latency limitations.

## Revert

Unset the flag and restart to stop issuing refined cards. Saved sessions and historical evidence remain
readable. The implementation is isolated on `codex/lesson-clarity-reasoning`; discard its uncommitted diff
to remove it. The prose-rendering correction applies to existing pages regardless of the flag.
