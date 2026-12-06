# Untested premises are checked before anything is built on them

A probe brackets each strand the goal depends on: a floor the student reliably reasons from, and a
ceiling where their reasoning runs out. Between the two there is often ground no probe tested. When the
Prober handed over a single `edge`, the Teacher had to guess whether that ground was held (`known`) or
missing (`gap`). Both guesses fail: a false `known` builds the lesson on sand, and a false `gap` teaches
what the student already holds. An untested boundary is neither a gap nor proof of understanding (idea
taken from LearnHarness's probe design, ideas only).

`probe_done` therefore carries, per strand, a `floor`, a `ceiling` and what is `untested`. Code refuses a
strand without a floor or a ceiling. When something is untested, the first lesson map must mark the
untested premises the goal rests on as `check`.

A `check` idea is measured, not taught: the Teacher asks one check card on it with no page first. A pass
lets the map mark it `known`; a miss makes it a `gap` taught like any other. Until then no idea marked
`now` may rest on it, and the ideas that do wait as `gap`. Only an idea new to the map can be marked
`check`, so a gap already shown cannot be relabelled to skip teaching it. Code holds each rule.

We kept Gecko's statuses on the map rather than LearnHarness's structure-only map, where position comes
from tagged questions. Gecko's statuses are checked against the evidence (`taught` needs a transfer
check), so the map stays a record the student can trust.
