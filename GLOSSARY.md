# Gecko

Gecko is an AI tutor for students of any subject. It guides, teaches and checks a student's own work without ever
giving the final answer. This glossary fixes the words used in the spec, the code and the tests.

## People and conversations

**Reasoning review** (experimental lesson refinement):
Assessment of the student's explanation against private criteria, distinct from code's mark of a selected
answer. A correct pick with unresolved or invalid reasoning does not establish understanding. Missing
reasoning prompts an explanation request; invalid reasoning prompts repair.

**Student**:
The person being tutored, at any level.
_Avoid_: User, learner

**Session**:
One continuous piece of tutoring on one problem or goal, saved as a single file and resumable.
_Avoid_: Chat, conversation, thread

**Turn**:
One student input and everything Gecko does in response, up to the point where it waits for the student again.
_Avoid_: Step (reserved for working), round

## Modes and roles

**Mode**:
What the student has asked Gecko to do: Learn, Guide, Check or Practise.
_Avoid_: Feature, tab

**Role**:
The tutor persona that acts within a mode, with its own instructions and tools. Learn has two roles, the prober and then the teacher; each other mode has one role.
_Avoid_: Agent (too generic), bot

**Handoff**:
A change of role or mode, accepted by code and not merely announced by the model. A change of mode is proposed by Gecko and happens only when the student agrees.

**Detour**:
A handoff into another mode, typically Learn, that leaves the original problem open and returns to it afterwards. Gecko offers it; it starts only after the student says yes.

## Problems and answers

**Problem**:
A question to be solved, either brought by the student or posed by Gecko in Practise.
_Avoid_: Question (reserved for cards), exercise, task

**Working**:
The student's written lines towards solving a problem.
_Avoid_: Solution (reserved for Gecko's), attempt

**Step**:
One line of working.

**Final answer**:
The end result of a problem: a value, an expression, or a set of them.
_Avoid_: Result, solution

**Solution**:
Gecko's own worked route to the final answer. It is checked by a subject pack and committed before Gecko poses or guides the problem, and is never shown to the student, except in a reveal.
_Avoid_: Private answer, answer key, model answer

**Leak**:
Any student-facing output the student could copy without doing the reasoning: the final answer, the corrected form of a wrong step, or the value that fixes it ("you're missing a factor of 3"). Naming the rule involved ("the chain rule gives an extra factor") is not a leak. A reveal is not a leak.

**Reveal**:
Showing Gecko's solution to a practice problem that Gecko posed itself, once the problem is closed as solved or gave up. It is never allowed on the student's own problem. A reveal after giving up always schedules a retest on a fresh surface at a later session.
_Avoid_: Show answer, give away

**Unverified problem**:
A problem for which Gecko could not commit a checked solution. Gecko says so, gives only H0–H1 hints and questions, and marks nothing as right or wrong.
Every problem in a subject with no checker (an essay, a history answer) is one; this is called **safe mode**.
_Avoid_: "essay mode".

## Judging work

**Mark**:
Gecko's verdict on one step of working: given, ok, error, carried or unsure. An error mark stands only if the checker confirms the step is wrong.
_Avoid_: Grade, label (labels belong to test cases)

**Slip**:
A wrong step in working: the first step marked error, together with what went wrong in it.
_Avoid_: Mistake, bug

**Carried**:
A step that follows correctly from an earlier slip. It is not itself a slip.

## Teaching

**Session outcome**:
What the student wants to be able to do by the end of a Learn session, paired with an independent task
that would demonstrate it. It is agreed before diagnosing notes and is distinct from the topic or
the line that confuses them. Choosing an outcome is an ungraded preference, not evidence of understanding.

**Hint**:
A student-facing nudge at one rung of the hint ladder.

**Rung**:
A level of the hint ladder, from H0 (point attention) to H4 (outline the move). There is no rung that gives the answer.
_Avoid_: Level, tier

**Card**:
A question Gecko puts to the student with a fixed shape: predict, check, probe, recall, explain or choice, with an optional thinking box and confidence. A predict, check or probe card has one right choice that the student never sees, and code marks the answer against it. While teaching, a card only tests an idea the student has read on its lesson page; it never teaches.
_Avoid_: Quiz, question (on its own)

**Lesson page**:
The page that teaches one idea before any question on it. It opens with the question the idea answers and a focused explanation or visual. It may add a derivation, result, symbol definitions, worked example or relevant misconceptions when they develop understanding. Supplementary parts expand on demand. A repair page teaches the same idea again after a missed check, in the way the diagnosed mistake needs. See ADR 0006.
_Avoid_: Chunk, slide, explanation (on its own)

**Worked example**:
A problem solved step by step on a lesson page, each step with what is done and why, ending with what the result means.
_Avoid_: Sample, demo

**Running example**:
One concrete problem chosen at the start of a lesson that every lesson page comes back to. It stays in view for the whole lesson, so a question can refer to it.
_Avoid_: Scenario, case study

**Recap**:
A short note Gecko writes for an idea once it is taught: the idea, its steps in order, one worked example and the misconception the student had. It covers only what the student showed in checks. It is not the student's own notes.
_Avoid_: Notes, summary (on their own)

**Transfer check**:
A check card that uses an idea in a situation the teaching did not show. An idea becomes taught only when its last passed check is a transfer check.

**Probe**:
A card that tests whether the student already holds a concept, used to find where their understanding ends.

**Concept**:
The name a check or plan uses for one idea a goal depends on, such as "chain rule" or "voltage divider". The learner evidence keeps answers under concepts; each concept names at most one idea in the knowledge graph, and several concepts can name the same idea. The newest evidence under any of them says what is known about that idea.
_Avoid_: Topic, skill

**Gap**:
A concept the student needs but does not yet hold.

**Misconception**:
A wrong model the student holds confidently, which produces predictable wrong answers.
_Avoid_: Confusion (too vague)

**Visual**:
A picture Gecko shows to teach: a graph, a diagram, an annotation on the student's own page, or a small interactive demo. It is checked by the guard like any other student-facing output.
_Avoid_: Image, figure, chart (too narrow)

**Plan**:
The dependency map from the student's gap to their goal, shown to and confirmed by the student.

## Memory

**Student model**:
What Gecko currently believes about the student in this session: concepts held, gaps, misconceptions, confidence, and the misses so far.
_Avoid_: Profile, user model

**Knowledge record**:
The lasting, local store carried across sessions, in two parts kept apart: the knowledge graph and the learner evidence.
_Avoid_: Notes, memory

**Knowledge graph**:
The part of the knowledge record that holds what the student was taught: ideas and the reasoning chains between them, each linked to where it came from. It says what is true and how it connects, never how well the student knows it.
_Avoid_: Mind map, skill tree

**Learner evidence**:
The part of the knowledge record that holds what this student has shown: card answers, checks passed and missed, misconceptions, due dates. Deleting graph data never deletes it.
_Avoid_: Score, grade, mastery

**Reasoning chain**:
A set of ideas that together lead to one idea. Two chains to the same idea are two routes ("A and B", or "D alone"), never one pooled set.
_Avoid_: Dependency, prerequisite list

**Idea**:
One claim, for example "the derivative of sin(kx) is k cos(kx)". Its short name ("Derivative of sin(kx)") is a label, not its identity: one claim under two names is one idea, and two claims with similar names are two. An idea in the knowledge graph is not evidence that the student holds it. On a lesson map an idea shows by its name; the claim itself heads its page.
_Avoid_: Fact, node, proposition, card

**Chapter**:
Every Learn session on the same notes in the same subject (without notes, on the same goal). It keeps the running example, the story, the track and the finished stages, so a returning student carries on where they stopped (ADR 0009). It keeps no evidence about the student; that stays in the knowledge record.
_Avoid_: Course, unit, series

**Track** (of the running example):
The questions the running example answers in turn on the way to the goal, set on the first lesson map. Each is a **stage**. Every page develops the current stage or the next. A stage finishes when the check on its page passes and is never worked out again (ADR 0009).
_Avoid_: Steps, milestones, plan

**Untested premise**:
An idea the goal rests on that the probe neither showed the student holds nor showed they lack: it lies between a strand's floor and its ceiling. On the lesson map it is marked check until one check card settles it: a pass makes it known, a miss a gap to teach. Nothing is built on it before then.
_Avoid_: Gap, assumed, probably known

**Taught**:
The state of an idea that was taught on its lesson page and whose last passed check in a session was a transfer check. It shows the idea was understood, not that it will be remembered.
_Avoid_: Known, learnt, mastered

**Solid**:
The state of an idea the student has recalled cleanly (right, not guessed, no hints) at least a day after the answer before. A later miss turns it shaky; the next clean recall restores it. See ADR 0011.
_Avoid_: Mastered, memorised, known

**Review**:
A cue card that brings a taught idea back on its due date, in a fresh situation.
_Avoid_: Revision, flashcard

**Due date**:
When an idea's next review is scheduled. Code sets it from the outcome of each review: the gap steps 1 → 3 → 7 → 14 → 30 days after each clean recall, stays after a recall that needed hints, and goes back to one day after a miss. It is learner evidence, worked out from the answers, and is never stored in the knowledge graph.

**Due**:
The state of an idea whose due date has come. A solid idea comes due too.
_Avoid_: Overdue, expired

**Shaky**:
The state of an idea whose last answer was a miss, "I don't know" on a choice card, or a guess, until a recall on a later day. It is due the next day.
_Avoid_: Weak, failed, forgotten

**Learning**:
The state of an idea answered right that is not yet solid and not yet due.
_Avoid_: In progress, practised

**Chain**:
A sequence of ideas in which each one follows from the ones before it, ending in a conclusion the student reasoned their way to.
_Avoid_: Path, proof, link

**Surface**:
The concrete form a problem takes. A retest practises the same concept on a fresh surface.

**Miss**:
A wrong outcome on a posed problem or card, classified by type: cue, discrimination, execution, careless or structural.

## Safety and checking

**Guard**:
The check every student-facing output must pass before it is shown or spoken.

**Fallback**:
The safe line sent instead of an output the guard has blocked too many times.

**Subject pack**:
Everything one subject adds to the subject-neutral core: its checkers, its prompt pieces and its test cases.
_Avoid_: Plugin, module

**Checker**:
A tool from a subject pack that settles a claim by computation (for example SymPy for maths), not by the model's judgement.
_Avoid_: Validator, solver

**Helper**:
A second model call behind the speaking agent that never speaks to the student: the card checker, the page reviewer, Teacher prep and the Planner. What a helper produces reaches the student only through the speaking agent and the guard. Each stays only if the evals show it helps. See ADR 0010.
_Avoid_: Sub-agent, assistant

**Draft**:
What a background helper prepared ahead of time for the Teacher: Teacher prep's page and check card for the next idea, or the Planner's proposed map. The Teacher may adopt it with `use_prepared`, which runs it through every check like its own; a draft whose bet failed or whose map changed is dropped unseen.
_Avoid_: Suggestion, cache

**Proposed map**:
The Planner's revised lesson map, made from the student's last graded answer and offered to the Teacher a turn later. It becomes the plan only when the Teacher adopts it and it passes the map checks.
_Avoid_: New plan, replan

## Evaluation

**Case**:
One item in the test set: a problem, goal or record together with hidden labels and a simulated student.
_Avoid_: Test, example

**Simulated student**:
A scripted or AI-played stand-in for a student, with a known level and known gaps. The scripted Learn
student answers teaching cards from the card's **answer key** (the right choice or model answer, which the
tutor attaches for evals only and the student never sees): it misses the first `slips` of them, then
answers right.
_Avoid_: Bot, fake user

## Screens

**App**:
Gecko's own window, where every mode works on its own: the student types, pastes or uploads work, takes lessons and practice, sees the plan map, the knowledge record and their sessions.
_Avoid_: Home window, dashboard, main window

**Overlay**:
Gecko's transparent layer over the student's work in another program (a PDF, a notes app, a photo), where it draws marks, hints and cards beside the working. It opens the same sessions as the app.
_Avoid_: Popup, HUD

**Coaching turn** — An ungraded Learn v2 explanation and question. Explore invites an observation, guide invites a reason, and support makes the next step smaller. A coaching reply never establishes mastery.
