# 0016. Teaching scenes are specs the subject pack computes

Status: experimental, behind GECKO_SCENES. Design: `docs/design/r7b-visuals.md`.

Students lose attention on long text and multiple choice. Short interactive scenes, in the style of
3Blue1Brown, show why an idea holds before its symbols appear. R7b needs scenes for almost any
subject, and they must stay correct and must not leak answers.

The Teacher never writes drawing code, coordinates or computed values. It picks a template and fills
in a small spec on the `teach` tool's `visual` part. One example is `{kind: 'surface_slice', z, hold,
at, beats}`. The subject pack checks the spec and computes every value the scene shows. That includes
the prediction's answer and the sentence that reveals it. A spec the pack cannot verify goes back to
the Teacher with a reason, and the page is taught in text. The browser only draws the scene the pack
built. Its own arithmetic is limited to projecting points and scaling the pack's vectors. Every scene
is a four-beat lesson: show, connect, play, predict. The Result waits until the student has
predicted.

The scenes reuse the existing port: a pack's `lesson_visual()`, the guard's reading of every string
on a page, and the detour block on fixed visuals. No new tool path to the student is added, so ADR
0002 holds. The page reviewer reads a scene as its beats, reveal and formula, not as its tables.

This rejects model-written animation code, such as generated Manim or JavaScript. That code renders
slowly, breaks often, can draw a wrong picture with full confidence, and cannot be checked for leaks
before the student sees it. The cost is that each template is front-end work and a scene can only
show what a template allows. The library starts with `vector_sum` and `surface_slice` in the maths
pack and grows from the ideas students meet.

Code, not only the model, decides when a scene is offered. An optional scene was never used in a live
session: the Teacher wrote ten pages on partial derivatives and none had one. So the pack names the
scene that fits an idea from the idea's own words on the lesson map (`scene_for`). The first page on
that idea without a scene goes back once, asking for it. A second page without one is accepted, so
the Teacher can still judge that words teach this student better. There is no nudge in a detour,
where scenes are blocked.

A prediction made in a scene is not yet recorded as evidence. Only the written check after the page
changes an idea's state. How a checked prediction should count is left open.
