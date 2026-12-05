# Gecko

Gecko is an AI tutor for students of any subject. It guides, teaches and checks a student's own work without ever
giving the final answer. This glossary fixes the words used in the spec, the code and the tests.

## People and conversations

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

**Hint**:
A student-facing nudge at one rung of the hint ladder.

**Rung**:
A level of the hint ladder, from H0 (point attention) to H4 (outline the move). There is no rung that gives the answer.
_Avoid_: Level, tier

**Card**:
A question Gecko puts to the student with a fixed shape: predict, check, probe, recall, explain or choice, with an optional thinking box and confidence. A predict, check or probe card has one right choice that the student never sees, and code marks the answer against it.
_Avoid_: Quiz, question (on its own)

**Recap**:
A short note Gecko writes for an idea once it is taught: the idea, its steps in order, one worked example and the misconception the student had. It covers only what the student showed in checks. It is not the student's own notes.
_Avoid_: Notes, summary (on their own)

**Transfer check**:
A check card that uses an idea in a situation the teaching did not show. An idea becomes taught only when its last passed check is a transfer check.

**Probe**:
A card that tests whether the student already holds a concept, used to find where their understanding ends.

**Concept**:
One idea a goal depends on, such as "chain rule" or "voltage divider".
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
The lasting, local store of ideas and reasoning chains the student has learnt, carried across sessions.
_Avoid_: Knowledge graph, notes, memory

**Idea**:
One claim the student has been taught and has shown they hold, for example "the derivative of sin(kx) is k cos(kx)". Each idea links back to the session it came from. It records what is known, never a rating of the student.
_Avoid_: Fact, node, proposition, card

**Taught**:
The state of an idea whose reasoning steps have all passed their checks in a session, ending with a transfer check. It shows the idea was understood, not that it will be remembered.
_Avoid_: Known, learnt, mastered

**Solid**:
The state of a taught idea that the student has recalled at a later session, at least a day after it was taught, with no hints. A later miss turns it back to taught.
_Avoid_: Mastered, memorised, known

**Review**:
A cue card that brings a taught idea back on its due date, in a fresh situation.
_Avoid_: Revision, flashcard

**Due date**:
When an idea's next review is scheduled. Code sets it from the outcome of each review: longer after a clean recall, short again after a miss. It is learner evidence and is never stored in the knowledge graph.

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

## Evaluation

**Case**:
One item in the test set: a problem, goal or record together with hidden labels and a simulated student.
_Avoid_: Test, example

**Simulated student**:
A scripted or AI-played stand-in for a student, with a known level and known gaps.
_Avoid_: Bot, fake user

## Screens

**App**:
Gecko's own window, where every mode works on its own: the student types, pastes or uploads work, takes lessons and practice, sees the plan map, the knowledge record and their sessions.
_Avoid_: Home window, dashboard, main window

**Overlay**:
Gecko's transparent layer over the student's work in another program (a PDF, a notes app, a photo), where it draws marks, hints and cards beside the working. It opens the same sessions as the app.
_Avoid_: Popup, HUD
