# Teach first, then test: a lesson page before every check

Learn mode taught each reasoning step as predict card → short teaching → check card, with a card in every
turn. A live Bayes' theorem lesson (2026-12-06) showed what that does: 23 cards and only 1,413 words of
teaching across 4 ideas, no worked example, a running example that lived only in the map's story, and checks
whose answers were written in the teaching just above them or that only tested arithmetic. Students were
taught through questions, when a question should test what they already learned.

Now the Teacher teaches each idea on a **lesson page** (`teach`): notes built from first principles, the
formal statement, a worked example on the running example with a reason for every step, and the common
mistake. Only then does one check card test it, on a new case. A pass leads to a transfer check; a miss is
diagnosed (concept, procedure, slip or foundation) and the diagnosis decides how the **repair page**
teaches it again. The running example is set on the first map and stays pinned on screen. Code refuses a
check before its page, a check whose right choice is copied from the page, a first check of bare numbers,
and a predict card from the Teacher.

We chose this over keeping predict-first ("generation effect") because the cost was the lesson itself:
students saw questions on ideas they had never been shown, and the pages that would have taught them never
existed. The Prober still tests first, so Gecko still teaches only what is missing; prediction can come back
as a single question inside a page later if live runs show it helps.

**Amended 2026-12-06: parts with one job each, and a second reader.** A design review of a live page found
every heading in place and too little teaching behind them: the purpose only announced the next step of a
formula, the rule came before any reason for it, the "intuition" was the formula in a table, the same
equation appeared five times, the page pointed back at the conversation ("we already built the two rows"),
the note that the lecture notes skip a step did not say what the step was, and no misconception was named.
A page now has parts with one job each: the **question** it answers, **notes** that go from a concrete case
with numbers to the general symbols, an optional **tree** to explore, a **derivation** for a derived result,
the **result** shown once with its conditions, a worked example, 1 to 3 **misconceptions**, and a **gap**
note that names the skipped step. Code checks the shape of each part. A **page reviewer** (a second model
call, like the card checker) then reads the page as a teacher would and sends it back with its flaws, at
most twice a turn (each rewrite is read again), so the lesson never stalls; a reviewer with no usable answer lets the page through. We
chose a reviewer over more code rules because whether a page teaches cannot be read from its shape.
