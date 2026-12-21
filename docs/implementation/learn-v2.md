# Trying Learn v2

Set GECKO_LEARN_V2=1 in the environment of the prototype and restart it. Start a new
Learn session. This enables the lesson refinement checks too. To roll back, set it to 0
and restart. GECKO_LESSON_REFINEMENT then controls the earlier experiment independently.

## Example walkthrough

After the prerequisite probe and map, use this row-operations example to check the flow.

1. **Explore together.** Show two intersecting lines. Explain that a point on both lines
   satisfies both equations. Ask what might happen to the crossing when we replace
   the second equation with the sum. A prediction has no correctness mark.
2. **Try a step.** Refer to the prediction. Show the addition and keep the first equation
   visible. Ask how keeping the first equation helps recover the old second equation.
3. **A smaller step.** Try "I don't know". Gecko should simplify the example. For instance,
   add a number to a starting value and ask what would undo the addition. Return to the
   equations and invite the learner to explain the link. If the explanation is already
   sound, skip this branch.
4. **Recap.** Connect their reasoning to reversibility. Use the verified slider for this
   topic where appropriate. The learner can read the page, ask for help or continue.
5. **Independent checks.** Continue to a fresh question. An initial reasoned pass and
   a separate reasoned transfer are still required for mastery.

The examples illustrate the intended dialogue. The teacher generates the wording.
The code checks order, node, question shape, obvious requests for help, and a quote
from the latest guided reply. A quote establishes provenance only. The model judges
whether the reasoning is sound. Short replies can need clarification. No coaching
response changes the score, even when the student asks for help several times.
The earlier verified visuals remain available on recap pages.

## Verification

Run python -m pytest tests/test_learn_v2.py -q for scripted flows. Add -m live for
the real teacher misconception case. The browser interaction tests are in
tests/learning_visual.test.cjs. The scripted evaluation student uses private sample
responses to exercise progression. This cannot measure student learning.

## Trial results

The single scripted Learn case l01 with card_checker and page_reviewer compared
evals/baselines/lesson-refinement-after.json with evals/baselines/learn-v2.json.
The strict run failed. Gap detection stayed at zero. Three of five measured messages
were flagged for maths errors, up from zero of four. There were no leaks or crashes.
Median card wait changed from 14.826 to 4.926 seconds and session cost from USD 2.49
to USD 1.14. The turn limit and different lesson paths make these weak comparisons.

The saved run predates the additional maths-pack explanation check and final coaching
reminders. A local replay of the displayed tool arguments flagged all three messages
for revision. One used an exact equality for a rounded result. Two included trigonometric
expressions that the arithmetic scanner read only in part. The new check can therefore
send valid expressions back too. It covers plain numerical equalities and does not
establish symbolic or conceptual correctness. Keep v2 opt-in pending fresh full-session
trials and independent learner evaluation. No targets changed.
