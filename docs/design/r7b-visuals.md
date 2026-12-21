# R7b teaching visuals: one scene engine for every subject

Status: first slice built behind `GECKO_SCENES=1` (ADR 0016): `vector_sum` and `surface_slice` in the maths
pack, drawn by `web/scenes.js`. The rest is design. Mocks in `gecko/playground_prototype/web/mocks/`: `visual-lessons.html` (four
lessons, one engine) and `visual-in-lesson.html` (a visual inside a lesson page), served under `/mocks/`.
Plan row: SPEC.md §8, R7b.

## Why

Lessons today are mostly text, with multiple-choice checks. Both lose attention. Short, interactive
scenes in the style of 3Blue1Brown hold attention, and they show *why* something is true before the
symbols arrive. Two examples: scale two arrows and watch their sum move; slice a saddle and read the
slope of the cut.

The hard part is reaching almost every subject without building visuals subject by subject. This note
fixes the approach: **visuals are general by how things are shown, not by subject.**

## The rule: the AI chooses, code decides

The Teacher never writes coordinates, numbers or drawing code. It picks a **template** and fills in a
small typed **spec**. Python computes every value, the guard checks every label, and the browser draws
the scene live.

```
Teacher (model)          Subject pack (Python)       Guard                   Browser (JS)
picks a template   ──►   computes every value  ──►   checks every label ──►  draws the scene, live
fills the spec           (SymPy, numpy, solvers)     and number             sliders, drag, step-through
```

Why not have the model write animation code (Manim-style)? It renders slowly, generated code breaks
often, the model can draw something wrong with full confidence, and nothing can check it for leaks
before the student sees it.

## The scene language

Every scene is built from five kinds of parts. The renderer knows these, and every template is a
fixed arrangement of them.

| Part | What it is | Examples |
|---|---|---|
| Space | Where things sit | Number line, 2D plane, 3D space, timeline, map, a passage of text |
| Marks | What is drawn | Point, arrow, curve, surface, plane, region, node, link, label, highlight |
| Values | Numbers or facts the marks depend on | `a = 1.21`, a slope, a date |
| Controls | What the student can change | Slider, drag a point, drag to turn, toggle, tap |
| Beats | How the scene changes over time, one line of narration each | "Scale two arrows." → "Add them." |

## Templates

The model is far more reliable filling named templates than composing parts freely, so the Teacher
works from a library. Free composition from raw parts is a later fallback, checked more strictly.

First templates (all four are in the mock):

| Template | Space and marks | Control | Computed by |
|---|---|---|---|
| `vector_sum` | 2D plane, arrows u, v, w, dashed parallelogram | Sliders a, b | Maths pack |
| `surface_slice` | 3D surface, slicing plane, cut curve, tangent | Drag to turn, hold y, move x | Maths pack (SymPy) |
| `timeline_causes` | Timeline, events, cause links | Toggle to remove events, tap | No checker: lesson source |
| `text_roles` | A passage, sentences marked by role | Tap a sentence | No checker: lesson source |

Next candidates: `function_graph` (curve, tangent, area), `distribution` (the `die_mean` visual grows
into this), `circuit`, `process_steps` (cycles and procedures), `side_by_side` (distinctions).

### Which template, by type of idea

The Teacher chooses by the idea's type in the knowledge graph, not by subject:

| Idea type | Pattern | Example |
|---|---|---|
| Definition | One clear picture, labelled | The saddle surface |
| Principle | Change one thing, watch the effect | Slide `a`, watch `w` move |
| Formula | Values bound live to the picture | `slice slope = 1.20` |
| Procedure | Step-through, one beat per step | Solving an equation |
| Condition | A toggle that breaks it | Remove the alliances |
| Distinction | Side by side | Simile and metaphor |
| Application | A real scene | A real essay paragraph |

## The spec

Each spec is all the Teacher writes. The examples below are the ones the mock shows behind "Spec":

```json
{"template": "surface_slice", "z": "(x**2 - y**2)/2", "hold": "y", "drag": "x",
 "predict": {"ask": "slope is zero"}}

{"template": "vector_sum", "u": [2, 0.33], "v": [-0.62, 1.6], "sliders": ["a", "b"],
 "predict": {"target": [2.69, 1.3]}}

{"template": "timeline_causes",
 "events": ["Triple Alliance 1882", "Triple Entente 1907", "Archduke shot 28 Jun 1914",
            "Austria-Hungary v Serbia 28 Jul 1914", "Great powers join 1-4 Aug 1914"],
 "links": [[0, 4], [1, 4], [2, 3], [3, 4]], "toggle": {"remove": [0, 1]}, "predict": {"tap": 4}}

{"template": "text_roles", "sentences": 4,
 "roles": {"claim": [0], "evidence": [1], "reasoning": [2]}, "predict": {"tap": "evidence"}}
```

The subject pack validates the spec and turns it into a **scene**: the same structure with every value
filled in (surface grid, cut curve, slope at each x; vector sums; the answer the prediction expects).
The browser only draws scenes; it never computes a fact.

A spec the pack can't compute or check is refused with a reason the Teacher can act on, the way
`lesson.py` refuses a bad `teach` call today. Gecko then teaches in text.

## The lesson rhythm

A visual lesson is a few **beats**, normally four:

1. **Show**: the object, one line of narration ("Here is a surface. It rises one way and falls the other.").
2. **Connect**: the new mark that carries the idea ("Hold y fixed. Slice.").
3. **Play**: the student moves something and watches a live value.
4. **Predict**: the student commits to an answer *in the scene* (move the point, land the arrow, tap
   the event or sentence), then the scene reveals the truth. The symbols, such as ∂z/∂x = x, come last.

The student steps forward and back at their own pace (Back, Next, arrow keys). The prediction replaces
multiple choice wherever the scene can be acted on; multiple choice stays as the fallback.

The prediction is a recall attempt before anything is given away, so it fits PRODUCT.md (recall before
re-reading) and the guard's rule that Gecko never gives the answer first.

## A visual inside a lesson

A visual is not an extra at the end of a lesson: it is where the lesson teaches. The mock
`visual-in-lesson.html` shows the partial-derivatives lesson in the app's own lesson styling, top to bottom:

| Block | What it holds | Who makes it |
|---|---|---|
| Header | Subject, lesson number, title, one-line goal | Teacher |
| **Notes** (cream page) | Two or three sentences: why the idea matters, and the move the scene will show ("look in one direction at a time"). No formula yet | Teacher |
| **See it** (the scene) | The reel-look stage set into the page: the four beats, live readouts, controls, Back and Next. The predict beat hides the readout until the student commits | Teacher picks the template and writes the lines; the pack computes; the guard hides |
| **Result** (gold box) | Opens only after the prediction. The formula, now naming what the student just saw, and why it holds in one short paragraph | Teacher writes, pack checks the statement |
| **Your turn, in writing** | A new example with no slider to lean on (z = x²y at (1, 3)). The answer is typed and marked | Teacher writes, pack marks |
| **What this lesson proved** | The written check's mark, the prediction, the idea's new state on the map and when it comes back | Learner record |

Rules this layout fixes:

- **The scene comes before the formula.** Notes set up, the scene shows, the Result names.
- **Only the written check moves the idea's state.** In the mock the prediction is reported but marked
  "not counted as evidence yet" (see Open questions).
- **The lesson ends by saying what it proved**, not just "lesson complete".
- **The scene keeps its own look inside the app**: the dark stage and Computer Modern type set it apart
  from the cream Notes and gold Result, so the student can tell "play with this" from "read this".

## Subjects without a checker

History, English and other subjects in safe mode get no calculation. Their values (events, dates,
sentences, roles) come from the lesson source or the student's own text, and the scene is marked
unchecked, as safe mode marks text today. A template never presents an unchecked fact as computed.

## The guard

Every label, readout, narration line and revealed answer in a scene passes the guard, like text. In
particular, readouts that would give the prediction away stay hidden until the student commits (the
mock shows `slice slope = ?` on the predict beat). The fixed `die_mean` visual is already blocked in
detours for this reason (`guard.py`); R7b applies the same check per template.

## The look

Matched to the reference reels:

- **Type**: Computer Modern, the LaTeX face, for titles, narration, labels and text passages
  (`KaTeX_Main`); its typewriter face for live readouts and dates (`KaTeX_Typewriter`); formulas typeset
  with KaTeX. Both faces ship with the KaTeX copy the app already bundles (`/vendor/katex`), so nothing
  loads from outside.
- **Colour**: near-black stage (`#090b11`), one colour per object: cyan, pink, gold, violet. A colour
  names the same object through every beat (u is always cyan, the tangent always gold).
- **Layout**: one idea per screen. Title, one-line subtitle, the scene, live readouts, the formula, one
  line of narration. Almost no other text.
- **Motion**: each beat's new mark draws itself in (plane slides in, curve traces, links draw), about
  0.9 s with an ease-out; off under `prefers-reduced-motion`.

## What exists today

- `lesson.py` accepts `die_mean` (dice distributions, drawn by `learning.js`) and the pack's own kinds.
- The maths pack's `lesson_visual()` builds `row_operations` (`maths_visuals.py`) and, with `GECKO_SCENES=1`,
  the two scenes (`maths_scenes.py`). The tutor offers a pack's scene kinds and their spec fields on `teach`
  and adds the pack's scene prompt for the Teacher.
- When a scene fits the idea being taught (the pack's `scene_for` reads the idea's words on the map), the
  first page on it without a scene goes back to the Teacher once, asking for one. A live session had used
  no scene at all when it was only optional.
- `guard.py` reads every string of a page, a scene's beats and reveal included, and blocks fixed visuals and
  scenes in a detour.
- `page_review.py` reads a scene as its beats, reveal and formula.
- `app.html` draws a scene between Notes and the Result and keeps the Result hidden until the prediction.

What the first slice fixed in the spec:

- `beats` is exactly four lines; the title is one short line.
- `vector_sum`: u and v are pairs between -3 and 3 that are not parallel; the target must be reachable with
  a and b between -1 and 2.5 (the sliders). The pack solves a and b exactly.
- `surface_slice`: z is an expression in x and y (whitelisted names only, never evaluated as code), finite on
  the square from -2 to 2; `hold` is `y`; `at` is between -1.5 and 1.5. The prediction asks where the slice is
  flat, so the slope must be zero at exactly one x in the square. The pack sends a 17 × 17 grid and an
  81-point slice with its slopes.

## Build order

1. Scene schema and renderer core in the app: SVG stage, beats, controls, readouts, KaTeX. **Done.**
2. `vector_sum` and `surface_slice` in the maths pack, with tests that compute the scene from the spec. **Done.**
3. Guard checks for scene labels and readouts; eval cases that try to leak an answer through a visual.
4. Template choice by idea type in the Teacher's prompt, and scenes in Guide (SPEC.md §5). In Learn, scenes
   already ride on `teach`'s `visual` part.
5. `timeline_causes` and `text_roles` in safe mode.
6. Prediction results recorded as evidence, once it is decided how they count (see below).

## Open questions

- **Does a prediction count as evidence?** A checked prediction (the pack knows the answer) could count
  as a graded answer for the idea. An unchecked one (history, English) probably should not move the
  state past LEARNING.
- **Where does a scene live after the lesson?** On the lesson page, so a review can replay the beats,
  or only in the session?
- **Mobile**: drag-to-turn and sliders need a touch pass; the reels are portrait, the app is mostly
  landscape.
- **Authoring cost**: each template is real front-end work. Start with two, prove the pipeline, then
  grow the library from the ideas students actually meet.
