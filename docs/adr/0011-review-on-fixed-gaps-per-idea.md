# Review runs on fixed gaps per idea, and My progress stays a graph

R5 needs each taught idea to come back across days (SPEC §8.2). Until now the learner evidence had one crude
rule: an idea was "due" if its last answer was a miss, or three days after its last unaided answer. Nothing
grew the gap, and the Prober's "solid" (status `revisited`) needed a retention check in a later session, which
only a review of that very idea could give.

**The rules** (`gecko/core/review.py`, one function over one concept's graded answers and a clock):
- The first review is due a day after the idea is first answered.
- A **recall** is an answer at least a day after the one before it. Answers on the same day are still
  teaching: recall straight after teaching overstates learning.
- A clean recall (right, not guessed, no hints) moves the gap along fixed steps, 1 → 3 → 7 → 14 → 30 days,
  and makes the idea **solid**. A recall that needed hints keeps the gap it had.
- A miss, "I don't know" on a choice card, or a guess makes the idea **shaky**: back on the one-day gap and
  no longer solid. It stays shaky until a recall on a later day.
- Each concept reads as one of: shaky, due (its day has come), solid, learning, in that order.

**Fixed gaps, not FSRS, for now.** FSRS needs many reviews per student to fit, and there is one student with a
few dozen answers. Fixed gaps are easy to reason about and to test with exact dates. The rules sit behind one
function, so a memory model can replace them once the evals can tell the two apart. Exam dates wait too.

**Where it lives.** Due dates are learner evidence, computed from the answers whenever the record is read, not
stored: there is nothing to migrate, and an older record gets due dates at once. The record keeps the old
`status` field and now reports `review` (state, due date, gap, solid); `review_due` is true when an idea is due
or shaky. The Prober's solid check reads `review.solid`, so there is one definition of solid. Hint rungs are
kept from when each answer was first recorded, so a hint later in a session no longer marks earlier answers.

**My progress stays a graph.** A study-queue page grouped by model-named topics was designed first
(2026-12-19), then dropped: lists and calendars do not scale to hundreds of ideas. The page stays one graph of
every idea, redrawn quietly, coloured by these states (mock: `gecko/playground_prototype/web/mocks/knowledge-graph.html`).
Topics are deferred. The graph adds one display state the rules cannot see: **never checked**, for an idea
taught in a lesson with no graded answer yet.

**The layout (2026-12-20).** Of four layouts tried on the real graph (a force web, layered shelves, one circle
per lesson, and a focus view of one idea's neighbours), the student chose **one circle per lesson**: the ideas
each lesson or notes file first taught, named by the lesson map's goal. Card boards in three looks were also
tried and set aside. The server works out each idea's state and each lesson's name and counts
(`known.states`, `known.lessons`), so the page only draws; dragged positions are no longer saved, because the
layout is recomputed from the lessons.
