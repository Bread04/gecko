# Focused lesson pages and evidence across sessions

The design review in the shared chat showed that a compulsory sequence of notes, derivation,
example and misconceptions repeats the same calculation. This amends ADR 0005's page shape,
while preserving teach-before-check, transfer checks and the diagnosis/repair cycle.

A page requires a motivating question and focused notes. Worked examples and misconceptions are
optional; when supplied they must still be valid. Derived results retain their derivation, displayed
in an expandable section. Symbols, examples and supplementary source explanations are also
expandable. A repair's relevant misconception is expanded. The reviewer receives numbered source
notes, four earlier pages and six recent answers to assess grounding, progression and repetition.

The student workspace keeps service traces in the developer view. The lesson map and original
notes are optional, with a responsive panel. Subject labels do not imply mathematical verification.
Only individual step marks carry that verdict.

The fair-die visual computes exact discrete probabilities by convolution. Its four sample sizes
share axes; histogram height is probability density and area is probability. It starts with an
ungraded prediction, permits exploration, and collects an explanation for the tutor's diagnostic
session. It is available as a built-in activity and as a lesson visual. It cannot be used in an
open-problem detour because its fixed numerical results would bypass the answer guard.

The local prototype has one student record, stored alongside sessions in `knowledge.json`.
Assessed evidence is keyed by session and answer index, so repeated saves are idempotent. The
record keeps student reasoning, guesses, confidence, correctness and the session's highest hint
rung, without private answer keys. Concept identity is subject plus normalised name; this is a
limited prototype convention, not a general concept ontology or an account system.

Reading or agreement never advances progress. A correct non-transfer check records practice;
a passed transfer check records independent demonstration. A successful fresh diagnostic with
reasoning on the exact revisited concept, before teaching, at least a day after an independent
success in another session records a successful revisit. Relearning then passing a transfer
does not establish retention. These are provisional evidence labels, not mastery percentages.
A miss or guess prompts a revisit; otherwise a topic becomes due three days after its latest
independent success. This is an in-app suggestion, with no background reminder or notification.
