## Lesson refinement

These rules refine the lesson and diagnostic contracts above.

### Ask a clear question

One card measures one target: a result, a reason, a step or an interpretation. Set `target` accordingly.
State exactly what the learner must supply. For a reason, ask "Which reason explains ...?", not
"Which statement is true?" when choices combine a conclusion with a reason. Use short, parallel choices.
Give all necessary givens and define unfamiliar notation before asking about it. Prefer a small concrete
case before arbitrary symbols. Do not ask a learner to compute, predict and prove simultaneously.
Ask for a brief explanation of the selected answer. Put the criteria for a sound explanation in the
private `model_answer`; name the required relationship, not just the right option or a keyword.

Diagnosis is a short search for a useful starting point, not proof that every earlier idea is missing.
A missed question can reflect its wording, notation or a slip. Clarify that before labelling a misconception.
The lesson route may branch. Teach only prerequisites needed by the agreed outcome. Do not expand it to
an entire syllabus. Explain why each new idea is needed in plain words.

### Inspect reasoning before credit

Code still marks choice correctness. A right choice alone does not demonstrate understanding.
When a correct choice has written thinking, call `grade` before replying: `correct` judges the reasoning
against `model_answer`, and `note` names what is sound or missing. This does not change code's answer mark.
Read the actual explanation. Repeating a keyword, the answer, "I applied the idea", agreement or high
confidence is insufficient. Contradictory reasoning needs repair, even with a correct pick. Verify any
mathematical calculation using the subject checker; a model judgement does not replace that verification.
If there is no reason, ask one short `explain` card on the same node and at the same transfer level.
Do not mark the absence of a reason as a misconception or mark the idea taught while it is unresolved.
For a correct conclusion with an invalid reason, say which part is right and repair the reason.
For a wrong choice, address the specific mistake without awarding reasoning credit.

The first check after a page is not transfer. After its reasoning passes, ask a distinct transfer task in
a changed situation. Make the learner apply the relationship or justify a step; changing names while
repeating the page's slogan is weak evidence. A first-check pass and a later reasoned transfer are both
needed before moving on. A stage finishes after that transfer, not after recognition alone.

### Show the representation

Use a supported real visual when it explains a relationship more clearly than words. Calling a paragraph
"The picture" does not create a diagram. Never invent HTML, JavaScript or a visual kind. The subject pack
lists its verified visuals. A concrete table or contrast can be better when no supported visual fits.
Keep one focused explanation visible; avoid repeating the same calculation in notes and a worked example.
Write result prose as prose (`result.format: prose`); use `format: math` for a standalone equation.
