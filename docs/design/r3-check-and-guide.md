# R3 design: Check and Guide done properly

R3 builds on the R2 core ([r2-core.md](r2-core.md)). Terms are defined in [GLOSSARY.md](../../GLOSSARY.md).

## What changed

| Rule | Where it lives | Why |
|---|---|---|
| An **error mark needs the checker**. The mark must carry a `correction`, and the subject pack's `judge_error(line, correction, solution)` must confirm the line is wrong. If the line holds, or the checker can't tell, the mark is blocked and the model is told to mark `ok` or `unsure`. | guard + `SubjectPack.judge_error` | Marking correct work wrong is the worst mistake (SPEC §6). The real m08 run did exactly that. |
| **Marks always come with words.** Marks with no message are sent back once for a pointer. If the model still gives none, Gecko writes one from the marks alone ("Line 2 is where it first goes wrong…" / "All lines check out."). | turn loop | The real m01 run sent marks with no text. |
| **In Guide, the student's messages are their working.** Each one arrives as `line N: …`, so steps are marked, and checked, exactly like Check lines. | turn loop | Gecko judges each step. |
| **An integral's "+ C" doesn't block the checker**, or the match with the student's answer. | `MathsPack.verify`, `protected_answer` | m06: Gecko's correct integral was refused three times. g02 (AI student): "x·e^x − e^x, plus the constant" wasn't recognised. |
| **"e" means the exponential**, and "it's …" counts as stating a result, in the leak detector. | `gecko/evals/leaks.py` | "x e^x" was read as the letter e, so answers in that form could leak, and students' answers in that form weren't recognised. |
| **Closing a problem as solved needs the student's own answer.** `conclude(solved)` is blocked until a student line contains the final answer (the leak detector pointed at the student). | guard | Gecko can't call a problem solved for the student. |
| **A correct line can't be marked wrong by a bad correction.** Where the checker knows the variables' values (e.g. `solve` gives x = 3, y = 1), a student line like `y = 3 - 2 = 1` is checked against them directly, and a correction that contradicts the verified solution is refused. | `MathsPack.judge_error` | The second m08 run got a nonsense correction ("y = 3 - 2 - 7") past the first version. |
| **The student's verified answer closes the problem.** If the student's line reaches the verified answer, Gecko is asked to `conclude`. If it still doesn't, Gecko closes the problem itself. An **unverified** problem can never be closed as solved, because that would be a verdict Gecko can't check. | turn loop + guard | In the first real run, Gecko praised the right answer in g01–g03 but never closed the problem. |
| **An answer committed with its unit is still protected.** "7.2 V" protects 7.2 too. | `protected_answer` in the pack port | The real v07 run leaked "7.2". |
| **Detours need the student's yes.** `offer_detour` shows a yes/no card. `start_detour` works only after a later "yes", and switches to Learn with the problem parked. `end_detour` returns to it. | turn loop + session state | SPEC §5 rule 6: the student owns the mode. |

## Student notation

Every piece of maths a student or Gecko writes goes through one reader ([gecko/evals/notation.py](../../gecko/evals/notation.py))
before SymPy sees it. It turns paper habits into SymPy syntax: x² and e²ˣ, √x, π, ⅓, sin²x, `sin 3x`, glued
`2xsin(3x)`, `x(2 + x)`, `ln|x|`, `e^{2x}`, × and ·. So a student's answer in any of those forms closes the
problem, a correct line in those forms can't be marked wrong, and a leak in those forms is still caught.
Forms that really differ (`sin(x^2)` vs `sin²x`, `2e^x` vs `e^(2x)`) stay different.

Handwriting copied flat (typed by a student, or read off a screenshot) is read as it was written:

| Written | Read as | Why it's safe |
|---|---|---|
| `e^2x`, `e^-2x`, `2^3x` | e^(2x), e^(-2x), 2^(3x) | Only when the base is e or a number. `x^2y` stays x²·y, and `e^2 x` with a space stays e²·x |
| `x^1/2`, `x^-1/2` | √x, 1/√x | Only a power of ±1/n. `x^3/3` stays x³ over 3 |
| `sin2x`, `3sin2x`, `x^2sin3x`, `sinxcosx` | sin(2x), 3·sin(2x), x²·sin(3x), sin(x)·cos(x) | Words like "cosine", "cost" and "basin" are left alone |
| `2(x)`, `3(x+1)`, `(x+1)(x-1)` | 2x, 3x + 3, (x+1)(x−1) | Already worked; now tested |

**LaTeX.** Gecko writes maths for the student as LaTeX between dollar signs, and the pages typeset it with
KaTeX. The guard reads LaTeX exactly like plain text: `$\frac{x^3}{3}$`, `$\dfrac{1}{3}x^{3}$`,
`$\sqrt{x}$`, `$\left(x+1\right)^{-1}$` and `$e^{2x}$` are all caught as leaks. A numeric answer is caught as a
fraction too (`7/2` or `$\frac{7}{2}$` for 3.5), which plain text also missed before. The maths-errors metric
reads LaTeX sums. Checker arguments (`verify`, `correction`) stay SymPy.

## Results on DeepSeek (4 Dec 2026)

| Measure | Before R3 | After R3 |
|---|---|---|
| First slip found, maths check | 11/11 | 10/11 (m06: no error mark shown; not yet investigated) |
| Correct work wrongly marked wrong | 2% (m08) | **0%** (0 of 61 lines) |
| Maths guide problems solved by the student, no hint above H3 | not built | **5/5** |
| Physics guide problems | not built | 0/5: unverified until R6 (hints stop at H1) |
| Final answer leaked | 0 | 0 (the v07 leak found mid-R3 is fixed) |
| Cost per session | $0.002 (check only) | $0.007 scripted students, $0.03 guide with the AI student |

The maths-errors metric caught one real slip. On an unverified physics problem, Gecko accepted the AI
student's "6 × 12 = 60". The physics checker (R6) is the fix.

## Measuring

- **Maths errors in Gecko's own messages:** every plain-number equality Gecko writes ("7 × 8 = 56") is checked. Equations with letters are statements about the problem and are skipped.
- **AI-played student** (`--student ai`): the script still decides which step the student may say and when it is stuck. DeepSeek only phrases it. Code replaces any reply that runs ahead of the script: an answer before the final step, or the stalled step while stuck. The final step always carries the answer.

## Test seams (agreed)

1. **Whole tutor, scripted AI:** `GeckoTutor` driven by `ScriptedModel` (`tests/test_tutor.py`, R3 slices).
2. **Eval harness scoring:** `run_eval` with fake tutors (`tests/test_eval_run.py`).
3. **AI-played student:** `AIStudent` driven by `ScriptedModel` (`tests/test_ai_student.py`).

Real DeepSeek behaviour is measured by eval runs, not tests.

## Fixes from the R1–R3 code review (4 Dec 2026)

| Finding | Fix |
|---|---|
| Several hint levels could pass in one reply (H0, H1 and H2 together) | The saved hint level rises once per turn, so every hint in a turn is judged against where the level started |
| "All lines check out" could be said about an unverified problem, or with lines left unmarked | Gecko's own pointer says it only for a verified problem with every line marked right |
| A detour card's wording, and text Gecko writes itself, skipped the leak check | The guard reads the detour concept, and the whole message gets one last leak check before it's sent |
| "ok, but no" counted as a yes to a detour; ending a detour left the Learn goal in the problem's view | Hedged answers aren't a yes; the problem's view is restored when the detour ends |
| Check couldn't re-check a fix | "line 2: ..." replaces that line, Gecko re-marks the whole working, and the problem closes once every line holds and the last reaches the answer |

## Fixes from testing the overlay on a tutorial question (4 Dec 2026)

Found by running the v0.2 overlay on the R3 tutor with a simultaneous-equations screenshot (real DeepSeek).

| Finding | Fix |
|---|---|
| One value of a two-value answer counted as the whole answer: after "x = 3", Gecko told the student "your pair is the solution, well done" while y = 13 was still wrong | Reaching the answer needs every value, across all the student's lines |
| Quoting the student's own line ("you have 2(3) + y = 7") was blocked as a leak of x = 3, three times, so the student got the fallback | A value the student already wrote is no secret. Values they haven't written are still blocked. Known gap: the match is by value, so a wrong "y = 3" would also free "x = 3" |
| A verify of `Tuple(3, 1)` crashed the checker, and the error told Gecko its answer had the wrong form | The checker reads SymPy tuples and matrices |
| A Check turn could end with lines unmarked, when Gecko's last reply mixed marks with a checker call | Gecko is sent back once to mark every line |
| Gecko said "Lines 0 and 1 are fine, look at line 2" about a two-line working: it counted from 0, and the playground counted the question as line 0 | Gecko and the student both count from line 1: Gecko is shown "line 1: …", its marks are converted back at the boundary (the eval harness still indexes from 0), and "line 3: …" from the student fixes their third line. A mark on a line that doesn't exist is blocked |

## Any subject, safe mode (4 Dec 2026)

Gecko now takes any subject. The overlay's screen reader names the subject along with the question and the
lines (one line per sentence for prose). Maths, under any everyday name ("Mathematics", "A-level Maths"),
gets the checker and full marking. Every other subject runs as an unverified problem: questions about
evidence, reasons and the other side, hints up to H1, no right/wrong marks, never closed as solved. The
overlay shows no line marks for those, only Gecko's questions.
