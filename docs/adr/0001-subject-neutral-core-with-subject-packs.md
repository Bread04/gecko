# Subject-neutral core with subject packs

Gecko's core (roles, modes, hint ladder, guard, student model, knowledge record) contains no subject
knowledge. Each subject plugs in as a subject pack: its checkers, prompt pieces and test cases. We chose
this over building maths first and generalising later, because v0.2 showed that subject logic baked
into the engine is what made it unable to tackle new problems. Version 1 ships STEM packs only (maths,
physics, chemistry, coding), because every claim in those subjects can be settled by a checker.

## Consequences

Adding a subject must never require a change to the core. R2 proves this with a stub second pack.
Subjects without a checker (essays, humanities) need a weaker verification path and are deferred.

**Update (2026-12-04):** no longer deferred. Any subject without a pack runs on the fallback pack as an
unverified problem (safe mode): questions and H0–H1 hints, no right/wrong marks, never closed as solved.
The weaker path is "no verdict at all", not a weaker verdict.
