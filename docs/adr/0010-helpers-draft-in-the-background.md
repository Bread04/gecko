# Helpers draft in the background; the speaking agent adopts by reference

R3b adds helper agents behind the Teacher: the **Planner**, which revises the lesson map from each graded
answer, and **Teacher prep**, which drafts the next idea's lesson page and check card ahead of time. Their point
is to do slow work while the student is reading or answering, so the student waits less after each answer and
the map keeps up with what they showed. SPEC requires that no helper output reaches the student without the
speaking agent and the guard, and that each helper stays only if the evals show it helps.

**Where they run.** Each turn is one request. A helper starts in a background thread at the end of a turn and
its result is taken at the start of the next. No turn ever waits for a helper: if it has not finished, the turn
runs without it, as if the helper were off. The eval harness calls `wait_for_helpers()` before each simulated
answer, so a run never depends on thread timing. Drafts live in memory on the tutor, per session and per
helper, never in the session file, which only the turn writes; a restart loses them, which is harmless.

**What each one bets on.** Teacher prep starts when a turn leaves a transfer check waiting, and bets that the
student passes: it drafts the page and check card for the idea that turns `now` once the current one is
taught. The Planner starts after every graded answer in a lesson and proposes a revised map only when something
would change. Its proposal reaches the Teacher one turn late, because the Teacher answers in the same turn the
answer arrives; a map change after one answer rarely changes the very next page.

**How the Teacher uses them.** The Teacher is told in one line that a draft is ready and gets a `use_prepared`
tool (what `map`, `page` or `card`) only on turns when one is. Calling it replays the draft as an ordinary
`plan`, `teach` or `ask` call, so every existing check runs on it: map rules, page shape, the page reviewer, the
card checker and the guard. A draft that is sent back is dropped, and the Teacher writes its own. The tool keeps
`teach` and `plan` unchanged, rather than loosening their required fields with a `use_prepared` flag.

**How long a draft lasts.** A page draft stays offered from the turn the bet comes true until its card is used.
In a live lesson (2026-12-19) the Teacher marked the idea taught in the pass turn and showed the next page a turn
later, the slowest turn of the lesson; a draft offered for one turn only was gone by then. A proposed map lasts
one turn: by the next, the map has usually moved on.

**When a draft is stale.** Each draft records what it was made from: Teacher prep the idea it bet on and the
map's ideas and arrows, the Planner the whole map it revises. At the start of a turn a draft whose bet failed (a
miss), whose map has changed, that is followed by an off-script reply ("I don't understand"), or whose idea
the Teacher has already given its own page is dropped without a word. A draft is checked again when it is adopted: a page must be for the idea learning now on the
map the Teacher has just shown.

**Cost.** Helpers use the same model as the Teacher, at most one draft per helper per turn, with no retries.
Their cost counts toward the session whether or not the draft is used.

**Judging them.** Each helper is off by default (`--helpers` in the evals; `GECKO_TEACHER_PREP` and
`GECKO_PLANNER` in the prototype). Teacher prep is judged on the wait after answering a card; the Planner on map
quality (fewer maps refused or repaired). A helper that does not improve its measure against a baseline is
removed.

Three other designs were rejected. Showing a draft without the Teacher breaks SPEC's rule that the speaking agent
takes helper results. Giving the draft to the Teacher only as context saves little time, because writing the page
is the slow part. A separate worker process or job queue is more machinery than one local student needs.
Drafting repair pages for each wrong choice, and starting the Planner at the start of a turn so it is not a turn
late, are left until the evals show they are needed.
