# ADR 0014: Distinguish a correct choice from demonstrated reasoning

Status: experimental, behind `GECKO_LESSON_REFINEMENT=1`.

## Context

The inverse-matrix lesson review found that a student could select a correct option while explicitly
justifying it with a misconception, and still pass. English rules were also typeset as mathematical
letters, and the row-operation explanation described a picture without showing one.

## Decision

Keep code's choice mark in `correct`. Refined choice evidence additionally carries `reasoning_required`
and `reasoning_correct` (null until assessed). The existing grade tool reviews the explanation against
private `model_answer` criteria before any student-facing response or progress update. A review note is
required. It does not overwrite the code-verified choice mark. Numerical mathematics remains the subject
checker's responsibility; semantic review is still model judgement.

When no explanation is supplied, request an explain card on the same idea and transfer level; do not
infer a misconception. A failed reasoning review repairs the idea. Understanding credit requires the
initial check followed by a reasoned transfer. Refined running-example stages finish only after transfer.
Pending reasoning is not promoted to independent evidence in the knowledge record. The record retains
the selected-answer mark separately when reasoning fails. Existing historical evidence is not relabelled.

The core accepts a subject pack's supported visual names and preparation hook. The maths pack owns
the fixed row-operation model, verifies forward and undo operations in SymPy, and supplies every frame
and its text before the guard runs. The renderer draws only that data, using no model-authored HTML or
code. Every possible displayed numerical result is represented in guarded text. Fixed visuals remain
unavailable in detours from an open problem. Other subject packs need not implement the optional hook.

The result renderer accepts an explicit prose/math format, with a fallback for old prose statements.
Existing equation-only results keep display mathematics.

## Consequences and rollback

No required constructor arguments or historical fields change. New evidence and card fields have
defaults; evaluation-only reasoning rubrics are removed from app responses. Stable behaviour remains
the default while live evaluations are compared. Turn off the flag to stop generating refined cards;
already issued cards keep their review metadata. Do not replace the saved pre-change baseline or relax
targets to make an evaluation pass.
