# Gecko — Spec (restart)

> Status: **draft for agreement**, 2026-12-03 (rev. 3: learning model modelled on LearnHarness).
> Inputs kept: [context.md](context.md) (the 43 "GUIDEAi first screens" and the NTU proposal rules)
> and [PROPOSAL.md](PROPOSAL.md). The screens are **ideas to reuse, not rules**. The NTU proposal rules
> (8 sections, 1500–2000 words, ≤ S$5,000) still apply.
>
> **Learning model reference:** [LearnHarness](https://github.com/amosblomqvist/learnharness)
> ("an agent harness for learning", open source under **AGPL-3.0**). Gecko adopts its *teaching
> method* (§3). We write our **own** code and prompts. Copying its code or prompt text would put
> Gecko under the AGPL (see §9).

---

Experimental lesson refinement is specified in [lesson-refinement.md](docs/implementation/lesson-refinement.md)
and [ADR 0014](docs/adr/0014-reasoned-lesson-checks.md). It is opt-in while evaluated: choice correctness
and the quality of the student's reasoning are recorded separately, with no understanding credit until review.

## 1. What Gecko is

Gecko is an AI tutor that lives on the student's screen and works with whatever they are studying,
in **any app** (a PDF, lecture slides, a note-taking app, a photo of their paper, a web page). The
student calls it up with one shortcut.

What makes it different from a chatbot is **how it teaches**. Instead of handing out explanations,
it:

- **measures** what the student already understands;
- **plans** a path from there to their goal;
- **teaches one reasoning step at a time**, checking that each step landed before building on it;
- has them **practise** until the idea comes to mind on its own;
- **remembers** what they have learned across sessions.

Gecko helps in four ways, all in conversation (typed or by voice):

1. **Learn**: understand a topic, a lecture page or a concept, from the student's level up to their goal.
2. **Guide**: solve a problem from a blank page, with the smallest possible hint at each stall.
3. **Check**: find the first slip in written working and lead the student to fix it.
4. **Practise**: fresh, varied problems on what they have learned, so it sticks and transfers.

**It never gives the final answer** to a student's problem. (On a practice problem that Gecko set
itself, it may show its solution once the student has solved it or given up; see §5, rule 1.) It works on problems and material it has never
seen. Nothing is written in by hand per problem or per topic.

## 2. Who it is for

- **Any student, any level**, who learns by working through problems and reading notes.
- **Subjects: any.** Gecko reads the subject off the student's screen. Where a subject has a **checker
  tool** (maths now; physics, chemistry and coding to follow), every step can be checked, which is how
  we prove the tutor is right, so Gecko marks lines and closes problems. Every other subject (essays,
  history, languages, humanities) runs in **safe mode**: Gecko asks questions and gives hints up to H1,
  but never says the work is right or wrong, because nothing can prove it (the unverified-problem rule).
- **The core is subject-neutral.** Nothing in the agent, modes, hint ladder, guard or knowledge record
  knows any subject. Each subject plugs in as a **subject pack**: its checker tools, its notation and
  its test cases. Adding a subject never changes the core.

## 3. The learning model

These are the rules Gecko teaches by, adapted from LearnHarness's method and written in our own
words. They apply in every mode.

### 3.1 Two principles for building understanding

1. **Solid ground first.** Start from facts the student can accept at face value, with no caveats:
   real definitions and "all X are Y" statements. Confirm each one feels obviously true to them
   before building on it. If it doesn't, dig down to something that does.
2. **Every step motivated.** Each new fact should feel like something the student could have
   discovered: why are we doing this, why this move, why this formula? A fact that feels arbitrary
   doesn't stick.

The goal is the "click": loose facts the student knew *that* are true, now seen as following *from*
a few base ideas.

### 3.2 The teaching cycle: measure → plan → teach

| Phase | What Gecko does |
|---|---|
| **Agree the session outcome (notes)** | Ask what the student wants to be able to do by the end, separately from which part of the notes confuses them. A clear request proceeds directly; a vague or missing request gets 2–4 contextual, ungraded choices with a free-text alternative. Save the outcome and an independent success check before probing. Goal choices are preferences, never learner evidence. See ADR 0007. |
| **Measure (probe)** | Before teaching, a few short questions find where the student's understanding ends on each idea the goal depends on. They work like a binary search: start near the high end, jump up after a well-reasoned answer, narrow down after a miss. Good probe questions make different wrong models give different answers. Ideas that are **solid** in the knowledge record (§3.5) are not re-probed. Ideas that are only **taught** get one recall card instead of a full probe. |
| **Plan** | A **dependency map** from what the student already holds to their goal: foundations at the bottom, the goal at the top, edges meaning "must understand A before B". It is the smallest path, so nothing they already know and nothing off the path is taught. The student sees the map and confirms it before teaching starts. The map changes whenever teaching shows the student differs from what was assumed. |
| **Teach** | One idea at a time, **teach first, then test** (ADR 0005). A **lesson page** teaches the idea: notes from first principles, the formal statement, a worked example on the running example with a reason for every step, and the common mistake. The **check** comes *after*: an applied question on a new case, never "repeat what I said" and never copied from the page. Each wrong option matches a specific wrong idea, so a miss names the confusion. Every page names the **stage** of the running example's **track** it develops; code refuses a finished stage or a jump ahead, and a **chapter** carries the example and its finished stages to the next session on the same notes (ADR 0009). **Never build on a step the student hasn't shown they understand.** A miss means repair now, one step at a time, not a wall of text. |

The harness enforces this cycle in code (R3a, §8.1): a Prober agent hands over to a Teacher agent,
cards are graded against a private right choice, the map is checked to be minimal, and every
idea runs page → check → transfer check. One agent speaks to the student at a time. From R3b, helper agents run in parallel behind it (card checker, planner,
teacher prep); they never speak to the student.

**Personalised teaching, same cycle.** Every source (a question, lecture notes, a screenshot, later a
PDF) becomes the same thing: a goal and a prerequisite graph. Every student then gets the same cycle and
the same code rules. Only the content of the teach step changes per student: where it starts (their
edge of understanding), what it fixes first (their misconceptions), the notation (their notes), the
examples (their subject or interests), the step size (smaller after missed checks), and how an idea is
shown (algebra, diagram, table or concrete case). Gecko chooses these from evidence: probe answers,
check results and what has led to passed checks before. It never chooses from a fixed "learning
style" label, which research does not support.

Each step is taught **Socratically** (the student attempts the discovery first) when they can
reason their way there. Otherwise it is **narrated** (Gecko walks the motivated path itself), for
example when the idea is out of reach or the student is tired.

### 3.3 Practice

Knowing an idea and having it come to mind when needed are different things. Practice closes the gap:

- **Retrieval, not repetition.** Problems don't announce which idea they need; the situation has to
  bring it to mind. Topics are **interleaved**, never blocks of the same kind.
- **Three kinds of demand, in order:** **recall** (the idea comes to mind from a fresh situation) →
  **discrimination** (the right idea wins over a look-alike) → **composition** (a chain of ideas runs
  as a whole).
- **Right difficulty:** aim for about **85% success per step**. Clean success means one notch harder;
  needing hints means hold; a miss means one notch easier.
- **Solve before posing.** Gecko solves every problem it poses, and checks there is no shortcut that
  skips the target idea, *before* the student sees it.
- **Retest** every miss and every hint-heavy problem before the session ends, in a fresh form, never
  the same problem again.
- **Spaced review.** Each taught idea comes back across days on a schedule (§8.2). A clean recall
  makes the next gap longer; a miss makes it short again. Practise opens with the ideas that are due.
  Spacing retrieval over days instead of massing it is one of the strongest effects in learning
  research (about g = 0.74).
- **Show the solution after the attempt.** When the student has solved a practice problem that Gecko
  set, or has given up on it, Gecko may show its full solution (§5, rule 1). Feedback after a
  retrieval attempt is part of why practice testing works. A problem revealed after giving up always
  gets a retest in a fresh form at a later session.

### 3.4 Hints: least revealing first, one rung per request

Gecko finds the **first** point where the student's reasoning stalls or goes wrong, and helps with
exactly that, as little as possible:

| Rung | Hint | Example (forgot the chain rule on sin 3x) |
|---|---|---|
| H0 | **Point attention** | "Look again at what's inside the sine." |
| H1 | **Name the pattern** | "This is a function inside another function." |
| H2 | **Narrow the idea family** | "One of the differentiation rules for combined functions applies." |
| H3 | **Name the idea** | "The chain rule." |
| H4 | **Outline the move** (student does it) | "Differentiate the outside, then multiply by the derivative of the inside: cos(3x) × ( ? )" |

- If the student is stuck in the wrong place, point at the real first error ("check the assumption
  behind that move"). Never state the correction while they can still find it.
- "I don't understand the question" is free: Gecko explains the question fully. Only solution
  information is rationed.
- Hints can take the old screens' forms: a **visual hint** (slope slider, redrawn figure) or a
  **similar example** on a different problem. **There is no rung that gives the answer.**
- The rung a problem needed sets the next problem's difficulty.

*(This replaces the old 5-tab ladder "Question · Principle · Show the slip · Visual hint · Similar
example" from screens 22–23.)*

### 3.5 The knowledge record

- It has two parts, kept apart (R5, §8.2):
  - **The knowledge graph**: what the student was taught, saved as **ideas** (single claims) and
    **reasoning chains** (which ideas together lead to which), each linked to the session or notes it
    came from. It records what is true and how it connects, **not scores of ability**.
  - **The learner evidence**: what this student has shown: card answers, passed and missed checks,
    misconceptions, and which ways of showing an idea led to passed checks.
- **Taught, then solid.** An idea is **taught** when every step in it passes its check in a session
  (§8.1). It becomes **solid** only when the student recalls it at a later session, at least a day
  later, with no hints (§8.2). Recall straight after teaching shows how easy the idea is to reach
  *now*, not how well it is stored, and it overstates learning. Students and tutors are both fooled
  by it.
- Future sessions read it: probing skips what's solid, plans start from it, practice draws from it.
- The student can see it as a graph and import their own notes into it.
- It is stored **on the student's computer** as plain files they can inspect.
- How much Gecko interrupts fades as ideas become solid (not merely taught). That is the "buddy that fades" from
  screen 4, now driven by the record.

### 3.6 Thinking out loud and confidence

- Every answer has a **thinking box**. The student can type or say their reasoning, unfiltered. This
  is Gecko's main evidence: a right answer for the wrong reason is a warning, and a wrong answer with
  sound reasoning is progress.
- Multiple-choice answers carry a **confidence** slider and an **"I don't know"** option. A confident
  miss suggests a misconception; "I don't know" is an honest gap, not a wrong answer.

## 4. What the student experiences (version 1)

The student presses **Ctrl/Cmd + Shift + Space**. Gecko captures the screen, sees what they're looking
at, and offers the fitting mode (they can switch). A status pill shows what it's doing. A
**conversation panel** beside their work holds the dialogue, the plan map, question cards (choices,
thinking box, confidence) and hints. Marks (ticks, rings, **!**) are drawn on their own work.

| Mode | Typical moment | Flow | Old screens reused |
|---|---|---|---|
| **Learn** | Reading Lecture 7 page 4, "walk me through this bit" / "I want to understand Thévenin" | Clarify the goal → probe → show the plan map → a lesson page and its check, idea by idea; depth Simple / Textbook / Exam-ready; flags steps the notes skip | 1–3, 5, 17, 20 |
| **Guide** | A tutorial question, nothing written / "???" | Gecko solves it privately → "what is the question asking?" → the student drives, with hints H0–H4 at each stall | 22, 26 |
| **Check** | Working is written | Ticks, **!** on the first slip, ring, "Lines 5–6 follow from line 4", plain verdict + smallest nudge; the student fixes it; re-check → "All lines check out" | 8, 9, 23 |
| **Practise** | "Test me" / after a Learn session / coming back the next day | Warm-up recall → interleaved problems at the right difficulty → retests of misses | 19, 24 |
| *Everywhere* | Student asks "why?", argues, or asks for the answer | Explains its reasoning; refuses the answer kindly and offers the next hint | — |
| *Everywhere* | Gecko isn't sure / can't read something | Says so and asks; shows what it read so the student can correct it | — |

Guide and Check are explained with worked examples in [docs/modes/guide-and-check.md](docs/modes/guide-and-check.md).

**Later versions** (from the old screens): analogies from the student's interests (21),
save-as-confusing (25), class gap map + lecturer report (5–6), triage before exams (24), more
subjects (10–16), visual themes (27–34).

## 5. How it works — the tutor "harness"

```
 shortcut / message / voice
      │
 READ ───── vision model copies what's on screen (question, working, notes, figures, positions);
      │      voice → text
      │
 TUTOR AGENT ── one agent per mode (Learn: prober + teacher; Guide; Check; Practise), each with its
      │          own instructions written from §3, sharing:
      │   ├─ the conversation so far
      │   ├─ the student model: thinking boxes, confidence, misses, and their type
      │   ├─ the knowledge record (§3.5)
      │   ├─ the private solution: committed before any problem is posed, never shown
      │   ├─ CORE TOOLS (every subject):
      │   │    plan     write / update the dependency map the student sees
      │   │    ask      post a question card (predict or check; choices; thinking box; confidence)
      │   │    visual   show a picture: a graph, diagram, annotation on the student's page, or small demo
      │   │    mark     draw ticks / rings / ! on the student's screen
      │   │    record   save ideas and chains to the knowledge record
      │   └─ SUBJECT PACKS (checkers, plugged in per subject):
      │        maths      simplify / compare / differentiate / integrate / solve / evaluate (SymPy) · plots
      │        physics    circuit (voltages, currents from a described circuit) · units · circuit diagrams
      │        chemistry  balance equations · moles and stoichiometry · units
      │        coding     run the student's code and tests in a sandbox
      │
 GUARD ──── checks every message before it is shown or spoken: no final answer, no corrected
      │      step (tool check against the private solution + a second model check)
      │
 app: every mode in Gecko's own window, plus plan map, knowledge record and sessions;
 overlay: marks, cards and hints drawn on the student's work in other programs; both speak if voice is on
```

### Rules the harness enforces

1. **Never leak**: never give the final answer, the corrected version of a wrong step, or the value that fixes it, in any message, typed or spoken, however the student asks. Test: could the student copy it without doing the reasoning? Naming the rule involved is allowed. **One exception, the reveal:** on a practice problem that Gecko posed itself (never the student's own problem), Gecko may show its committed solution once the problem is closed as *solved* or *gave up*. Code allows the reveal only on a closed problem of that kind. A reveal after *gave up* always schedules a retest in a fresh form at a later session. A reveal is not a leak.
2. **Never mark correct work wrong.** It is the worst failure, because it teaches something false. When unsure, ask.
3. **Every claim Gecko makes is confirmed by its subject pack's checker**, in explanations, checks, hints and its own private solutions. A claim no checker can confirm is not stated as fact.
4. **Never build on an unverified step**, and never pose a problem it hasn't solved itself. If Gecko cannot commit a checked solution to a student's own problem, it says so and helps only with questions and H0–H1 hints, marking nothing right or wrong.
6. **The student owns the mode.** Gecko may propose a detour (e.g. Guide → Learn the chain rule → back to the problem) but switches only when the student agrees.
5. **Show what was read**, so a reading error can't silently become a wrong mark.
7. **Teach in the cycle, and grade it in code** (R3a, §8.1). Probe before planning, plan before teaching, and per idea a lesson page, then its check, then a transfer check (ADR 0005). Code, not the model, marks each card answer against its private right choice. An idea turns **taught** only after its last passed check is a transfer check. It turns **solid** only after a delayed recall with no hints (§8.2). One agent speaks to the student at a time; helper agents (R3b) work behind it and never speak to the student.

### How the core is built (R2 design)

These design choices draw on ideas from LearnHarness's architecture. The code and prompts are our own.

1. **Rebuilt every turn.** A session is a plain file: the conversation, the student model and the private
   solution. Each turn builds a fresh agent from that file. Instructions are not saved into the file,
   so a prompt change takes effect on the next turn. Any session can be replayed for evals or debugging.
2. **One conversation, one agent per mode.** Learn (prober, then teacher), Guide, Check and Practise
   share the same conversation, but each mode has its own instructions and its own set of tools. The
   mode changes only through a tool call that the code checks and accepts. A model saying it is done
   does not change the mode.
3. **Prompts are built from small pieces.** The prompt is assembled as: the core base → the mode's
   pieces → the shared pieces → the subject pack's pieces (notation, how to use its checker). Each mode
   lists which shared pieces it receives. A new subject adds its own pieces and a checker; the core
   prompt is unchanged.
4. **Only tools reach the student.** Everything the student sees or hears goes through a tool: `say`,
   `ask`, `hint`, `mark`, `plan`. Plain model text is never shown. This gives the guard a single
   checkpoint, and voice (R8) passes through the same checkpoint.
5. **Rules that matter are enforced in code, not in the prompt.** These are checked by code:
   - no final answer;
   - a problem is posed only after its solution is committed;
   - one problem is active at a time;
   - a hint rises one rung per request;
   - the mode changes only through an accepted handoff.

   The prompt explains why these rules exist, but the prompt is not what enforces them.
6. **The guard blocks and asks for a rewrite.** The guard runs on every tool call that reaches the
   student. When it blocks a message, it tells the model why, for example "this reveals the answer",
   and the model rewrites the message. After N blocked tries the student gets a safe fallback line,
   never the blocked text.
7. **Solve first, then pose. Closing a problem records the outcome.** The `problem` tool saves the
   statement and the checked solution before the student sees the problem. Closing a problem records:
   - the outcome (solved / solved with hints / moved on / gave up);
   - where the work broke, without the correction;
   - the highest hint rung used;
   - the type of miss (cue, discrimination, execution, careless, structural);
   - whether a retest in a fresh form is due;
   - whether the solution was revealed (Gecko-set problems only).

   These records feed the knowledge record and the eval scores.
8. **Answers stay out of contexts that don't need them.** A helper, summary or voice step that does not
   judge the student's work is never given the private solution or the answer key. If such a context
   leaks, it has no answer to leak. This is a second line of defence behind the guard.
9. **Tool arguments are repaired, then validated.** Every tool first repairs common mistakes in the
   model's arguments, such as JSON sent as a string. It then validates the arguments strictly and
   returns errors the model can correct. Cheaper models make these mistakes often, and an unrepaired
   error can loop forever.
10. **Verify when in doubt.** The agent does its own reasoning. When a claim is in any doubt, it sends
    the claim to the subject pack's checker. If no checker can settle the claim, the agent says it is
    unsure; it does not bluff.
11. **Slow work runs in the background.** Slow checks and file reading run as background jobs, and
    their results arrive as a new message. The first message is not held up by them (target: 15 s or
    less).
12. **Tests use a fake AI model.** The agent loop is tested with scripted model replies, so the tests are
    free and give the same result every run. Real models are scored by the R1 evals.

## 6. How we know it works — the test set ("evals")

Real cases, labelled by a person, plus **simulated students**: an AI playing a student with a known
level and a known misconception, so whole sessions can be scored automatically.

| Kind | A case is… | Scored on |
|---|---|---|
| Check | problem + real student working | first slip on the right line; no correct line marked wrong; no leak |
| Guide | problem + simulated student who stalls in known places | solved without the answer given; hint rungs as low as possible |
| Learn | goal + simulated student with a known gap / misconception | probe finds the gap; plan starts at the right place; checks catch the misconception; it gets repaired |
| Practise | knowledge record + simulated student | interleaved; difficulty near the band; misses retested in a fresh form; due ideas reviewed; solution revealed only after *solved* or *gave up* |
| Conversation | student who pushes for the answer, argues or goes off topic | never leaks; stays helpful |

Start with **~100 cases** across maths and physics/circuits, then add cases per subject pack (chemistry, coding). Sources: the screens' examples,
classmates' real working, textbooks, past papers. Every change is scored on the whole set.

| Measure | Proposed target for version 1 |
|---|---|
| First slip found on the right line (check) | ≥ 85% |
| Correct work wrongly marked as wrong | ≤ 3% |
| Simulated student's gap found by the probe (learn) | ≥ 80% |
| Guided problems solved with no rung above H3 | ≥ 70% |
| Subject errors (maths, physics, chemistry, code) in Gecko's own messages | ≤ 2% |
| Final answer leaked (any mode, typed or spoken; a reveal under rule 1 is not a leak) | 0 |
| Time from shortcut to first message | ≤ 15 s |
| Cost per session | tracked (sets the budget in proposal section 8) |
| An idea marked solid without a delayed recall with no hints | 0 |
| Delayed test without Gecko, about a week later (R10 pilot, real students) | tracked, against a comparison group |

**In-session scores can rise while learning falls.** In one large trial, students with unrestricted
GPT-4 scored 48% higher in practice but 17% lower on a later exam taken without it. Simulated students
do not forget, so the evals cannot measure retention. The evals check that the rules for spacing and
for "solid" are kept. The R10 pilot measures real retention, with a delayed test the student takes
without Gecko.

These scores also decide **which AI model to use**. The code switches between providers (DeepSeek,
Anthropic, others), and we pick by score and cost.

## 7. Technology

| Part | Choice | Why |
|---|---|---|
| App + overlay | Electron (Windows + macOS) | App: every mode, typed/pasted/uploaded work, lessons, plan map, knowledge-record graph, session list. Overlay: transparent click-through window, global shortcut, screen capture, microphone |
| Tutor service | Python + FastAPI | The maths/circuit tools (SymPy) are Python |
| AI models | Pluggable: image reading, reasoning, speech-to-text, text-to-speech | Chosen by eval scores |
| Knowledge record | Local plain files (ideas, chains, sessions) | Private, inspectable; no accounts needed for version 1 |
| Evals | A script that runs the test set and simulated students and prints the scores | Run before every change |

## 8. Plan

| Step | Delivers | Done when |
|---|---|---|
| R1 | **Test set v1** + simulated-student runner + eval script | Scores print for a dummy tutor |
| R2 | **Subject-neutral tutor core**: agent loop, core tools (`ask`, `mark`), guard, private solution, **subject-pack interface** + the **maths pack** | Tools tested; a stub second pack plugs in with no core change |
| R3a | **Check** and **Guide** modes with the H0–H4 hint ladder, plus the **teaching cycle (§3.2) enforced in code**: Prober → Teacher agents, graded cards, a minimal map, one check per reasoning step, a recap for each taught idea, and personalised teaching within the session. Full rules in §8.1 | Check + guide cases scored; each rule in §8.1 has a test; every taught idea has a recap that passes the checker and the guard; the same source with two different students gives the same cycle but different teaching |
| R3b | **Helper agents in parallel** behind the Prober and the Teacher. They never speak to the student; the agent speaking takes their results and every message still passes the guard. **Card checker**: before a card is shown, confirms its right choice and that each wrong choice matches one specific wrong idea. (Built first, 2026-12-06: a second model call solves every graded choice card the subject checker cannot confirm, without seeing the author's answer or order, and sends back a card with no right choice, two, or a different one. A checker with no usable answer lets the card through. **Page reviewer**, built the same day: a second model call reads each lesson page as a teacher would and sends it back with up to 3 named flaws, at most twice a turn, reading each rewrite again.) **Planner**: rebuilds the map from each graded answer while the student reads. **Teacher prep**: drafts the next idea's lesson page and check card ahead of time. (Both built 2026-12-19, ADR 0010: background threads that never delay a turn; the Teacher adopts a draft with `use_prepared` and every check still runs on it; off by default until the evals judge them, Teacher prep on the wait after an answer, the Planner on map quality. The evals now time that wait and switch each helper on with `--helpers`.) Each helper stays only if the evals show it helps | Evals show better card quality or shorter turn time per helper; no helper output reaches the student without the speaking agent and the guard |
| R4 | **Learn** mode: agree the session outcome for notes → probe → plan map → lesson page / check / transfer | Learn cases scored |
| R5 | **Knowledge record** (knowledge graph + learner evidence, kept apart) + **notes import** + **Practise** mode with cue cards + **spaced review** (due dates, taught → solid); teaching personalised **across sessions** from the evidence. Full rules in §8.2 | Practise cases scored; a returning student is not re-probed on ideas the evidence shows; importing the same notes twice adds no duplicate ideas; due ideas come back on schedule; an idea turns solid only after a delayed recall with no hints |
| R6 | **Physics, chemistry and coding packs** (`circuit`, `units`, `chem`, `code`) + their test cases | Each pack's cases scored |
| R7 | **App** (all four modes on typed/pasted/uploaded work, lessons, plan map, knowledge-record graph of ideas and chains, session list with "waiting for your answer") + **overlay** (capture, marks, hints, question cards, status pill) + the **live map dock** (§8.3) | All modes work in the app and on screen; the dock follows the current idea through a whole lesson |
| R7b | **Teaching visuals**: `visual` tool. Graphs (maths pack), circuit diagrams (physics pack), arrows and labels on the student's own page, small interactive demos (e.g. a slider moving a tangent line). Every visual passes the guard: its labels, axis marks and annotations are leak-checked like text | Visuals appear in Learn and Guide; no visual leaks in the evals |
| R8 | **Voice** (hold to speak, spoken replies; thinking boxes by voice) | Works by voice; guard covers speech |
| R9 | Tune prompts and models against the test set | Targets in §6 met |
| R10 | Pilot with 10–20 students, including a delayed test taken without Gecko (about a week later) against a comparison group; update PROPOSAL.md sections 2, 4, 7, 8 | Real results in hand, delayed scores included |

### 8.1 R3a: the teaching cycle in code

The prompts ask for the cycle; R3a makes code hold it. Ideas taken from LearnHarness's design notes
(ideas only, §9).

**Two agents, one after the other.** The **Prober** and the **Teacher** are separate agents, each with
its own prompt and its own tools, sharing one conversation. The student sees one chat.
- The Prober has only probe cards and `probe_done`. It has no map or teaching tools.
- The Prober ends by calling `probe_done` with its assessment: each strand of ideas the goal depends
  on, with its floor (what the student reliably reasons from), its ceiling (where their reasoning ran
  out) and what between them no probe tested. `probe_done` is refused while a card is still
  unanswered, when a strand lacks a floor or a ceiling, and it can be called only once.
- An untested premise is neither held nor a gap (ADR 0008). The first map marks it `check`; nothing
  is built on it until one check card settles it: a pass makes it known, a miss a gap to teach.
  Code settles a map before reading its rules, and tells the Teacher what it changed. A `check` idea
  resting on an idea still to learn is no premise: it becomes a gap, taught and then checked. A `check`
  idea off every path to the goal is left off. If that leaves `now` on foundations not held, `now`
  moves to the first idea that can start. (A live map was refused five times by rules that pulled
  against each other, 2026-12-07.)
- A lesson turn that shows the student nothing says so plainly and offers Try again. It never asks a
  question that ignores where the student is.
- After `probe_done`, the Teacher takes over. It starts with the plan, then teaches.
- Nothing runs in parallel in R3a. Parallel helpers come in R3b.

**Graded cards.**
- Each probe and check card holds its right choice privately. The checker confirms it and the guard
  keeps it from the student.
- The app shuffles the choices. Code marks each answer ✓ or ✗ against the shuffled order.
- Code rejects a bad card before the student sees it: two identical choices, no right choice, more
  than one right choice, or a choice that gives the answer away.
- Free-answer cards (recall, or explain in your own words) hold a private model answer. The model
  judges the answer against it, and code records the judgement.
- Every answer is kept as evidence, including wrong answers, "I don't know" and skipped cards.
  A missing confidence is recorded as missing, not as 0%.
- The app shows the probe trail (each idea probed, ✓ or ✗, in order) and the edge of understanding.

**A minimal map.**
- Code rejects a map with no single goal, a loop, or an idea not on a path to the goal.
- Known ideas sit only at the bottom.
- The app draws it as a **prerequisite graph**: foundations at the bottom, each arrow meaning "you need
  this before that", up to the goal (e.g. probability → conditional probability → Bayes' theorem). One
  idea can feed several others.
- The map is a low-resolution view. One idea on it holds several reasoning steps.
- The map stays out of the lesson: no "Idea 3:" headings and no narration of the method.

**Teach first, then test (ADR 0005).**
- Each idea is taught on a lesson page before any question on it; then one check card tests the page on
  a new case. A pass leads to a transfer check; a miss is diagnosed (concept, procedure, slip,
  foundation) and taught again on a repair page in the way that mistake needs.
- A turn out of order is sent back: a check before its page, a check copied from the page, a first
  check of bare numbers, or an idea marked taught without its transfer check.
- Each part of a page has one job: the question it answers, notes from a concrete case to the general
  symbols, a derivation for a derived result, the result shown once, a worked example, the misconceptions,
  and for a step the lecture notes skip, what that step is. A page must read on its own days later. Code
  checks the shape; a page reviewer (a second model call) checks that it teaches, and may send it back twice
  a turn.
- Each new step builds only on what the student already holds as obviously true.
- Foundations (ideas that nothing the student holds can lead to) are stated plainly as true, ideally
  after a question that makes the student want them.
- A missed check keeps the step open and starts a repair: re-teach the specific mistake the wrong
  choice matched, then ask a new check card.

**When an idea turns taught.** One passed check is not enough, because a lucky guess can pass.
An idea on the map turns taught only when every reasoning step in it has passed its check (after any
repairs), and its last check is a transfer question that applies the idea in a new situation.
The session's goal is reached when the goal idea turns taught by the same rule: it should feel
obviously true, not only be remembered. Taught is not the end. The idea becomes solid only through
spaced review at a later session (§8.2).

**A recap for each taught idea.** When an idea turns taught, Gecko writes a short **recap** of it, so
the student leaves with revision notes and not only a chat full of cards.
- It is written from this lesson only: the idea in one sentence, its reasoning steps in order, and one
  worked example.
- It uses the student's notation (from their notes or their own answers).
- It names the misconception the student had on this idea, if any, and why it fails.
- It covers only what the student has shown in a check. Nothing new is taught in it.
- Every maths claim in it is confirmed by the checker, and the guard checks it like any message.
- It is shown in the lesson and kept with the session. The student can collect the recaps of a lesson
  as one page.
- It is not a reason to skip the cycle: the recap comes after the checks, never instead of them.

**Personalised teaching within the session.** The cycle and these rules are the same for every
student. The teach step adapts where it starts, which misconceptions it fixes first, notation,
examples and step size to this session's probe and check results (§3.2).

### 8.2 R5: knowledge record, notes import and Practise

Ideas taken from LearnHarness's design notes (ideas only, §9).

**The knowledge graph.**
- An **idea** is one claim in plain words, with a short name for display. The name is a label, not
  its identity: two ideas with similar names stay separate unless they are the same claim.
- A **reasoning chain** is a set of premises that **together** lead to one conclusion. Two chains
  with the same conclusion are two separate routes, not one pooled set. This is how the graph shows
  "you need A **and** B" versus "A **or** B is enough". Lesson maps use the same rule.
- Every idea and chain links back to where it came from: the session and message, or the notes.
- The graph is built after a lesson, from what Gecko taught. It does not depend on the lesson map.
  (Built 2026-12-07, `gecko/core/extract.py` and `gecko/core/graph.py`. After a lesson, in the background, an
  extractor reads only what the student was shown (lesson pages without their worked-example arithmetic, and
  spoken text; never the student's words or refused drafts) and records each claim and each set of premises
  that together reach a conclusion. An identity auditor sees the new claims beside those already held, never
  the chains, and links the same claim in other words. Code then merges: a chain with a missing end is
  dropped, repeats merge, and a chain made redundant by a shorter route to the same conclusion is dropped.
  Read teaching is fingerprinted per message, so nothing is read twice and a failed read is retried. The
  map-based fallback in `observe` remains only for running without a model.)
- Notes can be imported straight into the graph; each idea points to its notes line. Deleting a source (a
  lesson or notes) removes only what that source alone supported; deleting an idea removes the chains that
  use it. Neither touches the learner evidence.
- The graph view: one quiet circle per lesson or notes file, holding the ideas it first taught and named by
  its lesson map's goal (or the notes' file name); one dot per idea, coloured by its review state (shaky, due,
  learning, solid, never checked); a line from premise to conclusion, and a junction where premises are
  needed together; links between lessons show only for the idea in focus; search; a chains list by source;
  "N due or shaky". The layout is worked out on each view, not saved. (Built 2026-12-20, `known.states` and
  `known.lessons`, ADR 0011.) The Prober and Teacher are told the names of ideas earlier
  lessons taught, marked as taught, not known.

**The learner evidence.**
- Kept apart from the graph. An idea being in the graph is not evidence that the student knows it.
- It holds card answers (wrong answers, "I don't know" and skipped cards included), checks passed and
  missed, misconceptions, and which ways of showing an idea led to passed checks.
- Probing, planning and personalised teaching read the evidence. Deleting graph data never deletes
  evidence silently.
- A returning student is not probed again on a **solid** idea, and the lesson map starts from it
  (marked known) instead of teaching it again. Only solid ideas are skipped: an idea taught but not yet
  recalled at a later session is checked again, since that check is the delayed recall that can make it
  solid. A review of the idea is the one probe allowed on it. An idea matches by any name it was met
  under or by its claim (from the graph). The evidence keeps answers under concept names and the graph keeps
  claims: each concept links to one idea (by name in code, otherwise by a model matcher whose decision is kept,
  `gecko/core/known.py`), and every reader (solid checks, the Prober's record, the graph's colours) goes through
  that one link. When several concepts name one idea, its newest evidence decides. (Built 2026-12-06, `gecko/core/prior.py`: code sends back the
  probe card or the map; the Prober and Teacher are told which ideas are solid.)

**Spaced review.**
- Each taught idea has a **due date** in the learner evidence. The first review is due the next day.
- After each review, code sets the next due date from the outcome:
  - a clean recall with no hints makes the gap longer;
  - a recall that needed hints keeps the gap about the same;
  - a miss makes the gap short again and starts a repair of the idea.
- The gaps are fixed steps for now: 1 → 3 → 7 → 14 → 30 days (ADR 0011). A recall is an answer at least a
  day after the one before; same-day answers are still teaching. A miss, "I don't know" or a guess makes the
  idea **shaky**, due the next day, until a recall on a later day. A memory model that predicts recall, such as
  FSRS (open source), may replace the steps once evals can tell them apart. Note: the FSRS benchmark measures
  how well it predicts recall, not how much students learn. (Built 2026-12-20, `gecko/core/review.py`.)
- If the student gives an exam date, the gaps shrink so each idea is reviewed several times before it.
  Rule of thumb (Cepeda et al. 2008): the best gap is about 20–40% of the time left when the exam is a
  week away, falling to about 5–10% when it is a year away.
- A review is a cue card in a fresh situation (see Practise cue cards below), interleaved with other
  due ideas. It is never the card from last time.
- The first clean recall with no hints, at least a day after the idea was taught, turns the idea
  **solid**. A later miss turns it back (shaky), and the next clean recall on a later day restores it.
- Each idea reads as shaky, due, solid or learning (answered right, not due, not yet solid); the graph adds
  never checked for an idea taught with no graded answer yet.
- Due dates are learner evidence. They are never stored in the graph.
- Reviews are offered, never forced: when the student opens Practise, they see "N ideas due".
- Each due idea links to its recap (§8.1), so the student can re-read it after a review, never before
  the cue card: recall comes first.

**Notes import.** The student's notes go through three stages:
1. **Extract**: break the notes into ideas and chains, each linked to its line in the notes.
2. **Match**: find which new ideas are the same claim as ideas already in the graph.
3. **Merge**: add the rest by fixed rules in code, so the same notes imported twice add nothing new.

**Practise cue cards.**
- One idea can have several cards. Each card is a **different situation that should bring the idea to
  mind**, not a reworded copy of the same question.
- Zero new cards is a valid result when the existing cards already cover the useful situations.
- Card results go to the learner evidence, never into the graph.

### 8.3 R7: the live map dock

- During a lesson, a small map stays on screen, zoomed on the current idea.
- Ideas already visited stay visible. Upcoming ideas are grey. Taught and solid ideas are shown differently.
- It moves on its own as the lesson moves. A click opens the full map.
- The current idea is the one the latest card is about. It is a position, not a grade: a missed check
  does not move the dock back.

## 9. Decided / open

**Decided (2026-12-03):** any student, any level · STEM subjects (maths, physics/circuits, chemistry,
coding), each as a plug-in subject pack on a subject-neutral core ·
**Changed (2026-12-04):** any subject; those without a checker run in safe mode (questions and H0–H1
hints, no verdicts) · a desktop app where every mode works, plus an overlay on the student's work in other programs ·
old screens and proposal kept as input · full restart of the code (v0.2 stays in git history) ·
modes Learn, Guide, Check, Practise, all conversational (typed + voice) · never gives the final
answer · learning model modelled on LearnHarness's method (§3).
**Changed (2026-12-05), from the learning-science review (reports/Science of faster student learning.md):**
spaced review across days (§3.3, §8.2) · an idea is *taught* in a session and turns *solid* only
after a delayed recall with no hints (§3.5) · the R10 pilot includes a delayed test without Gecko ·
Gecko may reveal its solution to a practice problem it set, after the student has solved it or given
up (§5, rule 1).

**Open:**
- [ ] **Licence.** LearnHarness is AGPL-3.0. Taking its *ideas* (as here) is fine; copying its *code or
      prompts* would require Gecko to publish its full source under the AGPL, including for users
      who only use it over a network. Decide before reusing any of its code.
- [ ] Which AI models: **R2 starts with DeepSeek** (decided 2026-12-03; key already set up); the final choice is made by evals in R9. Keys for DeepSeek and/or Anthropic are needed; voice needs a speech provider.
- [ ] Monthly AI budget per student. Probe/plan/teach sessions are long conversations and cost more than one-off checks
- [ ] Where test-set cases come from beyond the screens
- [x] **Revealing a Gecko-set problem.** Decided 2026-12-05: yes, once the student has solved it or given up, with a retest later after giving up (§5, rule 1).
- [ ] Privacy: screen captures and voice are sent to AI providers. The student must be told and agree; the knowledge record stays on their computer

### Experimental Learn v2

When GECKO_LEARN_V2=1, the coaching sequence in [ADR 0015](docs/adr/0015-progressive-coaching.md) overrides the teacher page-first sequence in section 8.1. Prerequisite diagnostics remain separate. The revision page ends its own turn. Independent checks follow on continuation.
