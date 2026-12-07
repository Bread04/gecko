# The running example grows along a track, across a chapter

The first lesson map gives one running example that every page comes back to. Nothing in code said what
each return had to add. A model left to itself works the same calculation out again on each page, so the
student sees the example repeated instead of developed. Only the page reviewer (rule 10) pushed back, and it
cannot see earlier sessions. A student who came back to the same notes the next day got a new example and a
new story, as if the first session had not happened.

The first map therefore gives the example a `track`: the questions it answers in turn, from what the student
holds to the goal, 2 to 8 stages, each `{id, asks}`. Every page names the `stage` it develops. Code refuses a
page with no stage, a stage that is not on the track, a finished stage, or a stage past the next one, so each
page takes the example one step further. A stage finishes when the check on the page that developed it
passes, and so does every stage before it on the track: the example has moved past them (a stage settled by a
premise check, with no page of its own, is one). The same evidence moves the idea on, so a stage is never marked finished without the student having
shown it. A later map may leave the track out (it carries on) or add stages, but the finished stages stay at
the start of the track exactly as they were.

A **chapter** is every Learn session on the same notes in the same subject. Without notes, the agreed or
typed goal names it. A revisit of one idea stands alone. The app keeps, per chapter, the example, the story,
the track and the finished stages (`chapters.json`). A returning student's session opens with them: its first
map keeps the chapter's example (code refuses another), and the first page starts at the next stage. The
chapter holds what the example has shown so far, not evidence about the student. That stays in the knowledge
record, so the two cannot drift into one another.

Two other designs were rejected. The first, keeping the reviewer as the only guard, still leaves repetition
to a model's judgement and does nothing across sessions. The second, one example per idea, loses the thread
the story gives. A detour in Guide is one idea with no example to grow, so it has no track.
