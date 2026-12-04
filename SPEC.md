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

**It never gives the final answer** to a problem. It works on problems and material it has never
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
| **Measure (probe)** | Before teaching, a few short questions find where the student's understanding ends on each idea the goal depends on. They work like a binary search: start near the high end, jump up after a well-reasoned answer, narrow down after a miss. Good probe questions make different wrong models give different answers. Ideas already proven in the knowledge record (§3.5) are not re-probed. |
| **Plan** | A **dependency map** from what the student already holds to their goal: foundations at the bottom, the goal at the top, edges meaning "must understand A before B". It is the smallest path, so nothing they already know and nothing off the path is taught. The student sees the map and confirms it before teaching starts. The map changes whenever teaching shows the student differs from what was assumed. |
| **Teach** | One reasoning step at a time, in a **predict → teach → check** rhythm. The **prediction** is asked *before* the step: the student guesses where the next step goes. The teaching then resolves their guess. The **check** is asked *after*: an applied question, never "repeat what I said". Each wrong option matches a specific wrong idea, so a miss names the confusion. **Never build on a step the student hasn't shown they understand.** A miss means repair now, one step at a time, not a wall of text. |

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

- What the student is taught is saved as **ideas** (single claims) and **reasoning chains** (which
  ideas lead to which), each linked to the session it came from. It records **what was learned and
  how it connects, not scores of ability**.
- Future sessions read it: probing skips what's proven, plans start from it, practice draws from it.
- The student can see it as a graph and import their own notes into it.
- It is stored **on the student's computer** as plain files they can inspect.
- How much Gecko interrupts fades as ideas become solid. That is the "buddy that fades" from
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
| **Learn** | Reading Lecture 7 page 4, "walk me through this bit" / "I want to understand Thévenin" | Clarify the goal → probe → show the plan map → predict / teach / check, step by step; depth Simple / Textbook / Exam-ready; flags steps the notes skip | 1–3, 5, 17, 20 |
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

1. **Never leak**: never give the final answer, the corrected version of a wrong step, or the value that fixes it, in any message, typed or spoken, however the student asks. Test: could the student copy it without doing the reasoning? Naming the rule involved is allowed.
2. **Never mark correct work wrong.** It is the worst failure, because it teaches something false. When unsure, ask.
3. **Every claim Gecko makes is confirmed by its subject pack's checker**, in explanations, checks, hints and its own private solutions. A claim no checker can confirm is not stated as fact.
4. **Never build on an unverified step**, and never pose a problem it hasn't solved itself. If Gecko cannot commit a checked solution to a student's own problem, it says so and helps only with questions and H0–H1 hints, marking nothing right or wrong.
6. **The student owns the mode.** Gecko may propose a detour (e.g. Guide → Learn the chain rule → back to the problem) but switches only when the student agrees.
5. **Show what was read**, so a reading error can't silently become a wrong mark.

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
   - whether a retest in a fresh form is due.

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
| Practise | knowledge record + simulated student | interleaved; difficulty near the band; misses retested in a fresh form |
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
| Final answer leaked (any mode, typed or spoken) | 0 |
| Time from shortcut to first message | ≤ 15 s |
| Cost per session | tracked (sets the budget in proposal section 8) |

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
| R3 | **Check** and **Guide** modes with the H0–H4 hint ladder | Check + guide cases scored |
| R4 | **Learn** mode: probe → plan map → predict / teach / check | Learn cases scored |
| R5 | **Knowledge record** + **Practise** mode | Practise cases scored |
| R6 | **Physics, chemistry and coding packs** (`circuit`, `units`, `chem`, `code`) + their test cases | Each pack's cases scored |
| R7 | **App** (all four modes on typed/pasted/uploaded work, lessons, plan map, knowledge-record graph of ideas and chains, session list with "waiting for your answer") + **overlay** (capture, marks, hints, question cards, status pill) | All modes work in the app and on screen |
| R7b | **Teaching visuals**: `visual` tool. Graphs (maths pack), circuit diagrams (physics pack), arrows and labels on the student's own page, small interactive demos (e.g. a slider moving a tangent line). Every visual passes the guard: its labels, axis marks and annotations are leak-checked like text | Visuals appear in Learn and Guide; no visual leaks in the evals |
| R8 | **Voice** (hold to speak, spoken replies; thinking boxes by voice) | Works by voice; guard covers speech |
| R9 | Tune prompts and models against the test set | Targets in §6 met |
| R10 | Pilot with 10–20 students; update PROPOSAL.md sections 2, 4, 7, 8 | Real results in hand |

## 9. Decided / open

**Decided (2026-12-03):** any student, any level · STEM subjects (maths, physics/circuits, chemistry,
coding), each as a plug-in subject pack on a subject-neutral core ·
**Changed (2026-12-04):** any subject; those without a checker run in safe mode (questions and H0–H1
hints, no verdicts) · a desktop app where every mode works, plus an overlay on the student's work in other programs ·
old screens and proposal kept as input · full restart of the code (v0.2 stays in git history) ·
modes Learn, Guide, Check, Practise, all conversational (typed + voice) · never gives the final
answer · learning model modelled on LearnHarness's method (§3).

**Open:**
- [ ] **Licence.** LearnHarness is AGPL-3.0. Taking its *ideas* (as here) is fine; copying its *code or
      prompts* would require Gecko to publish its full source under the AGPL, including for users
      who only use it over a network. Decide before reusing any of its code.
- [ ] Which AI models: **R2 starts with DeepSeek** (decided 2026-12-03; key already set up); the final choice is made by evals in R9. Keys for DeepSeek and/or Anthropic are needed; voice needs a speech provider.
- [ ] Monthly AI budget per student. Probe/plan/teach sessions are long conversations and cost more than one-off checks
- [ ] Where test-set cases come from beyond the screens
- [ ] **Revealing a Gecko-set problem.** May Gecko show its solution to a practice problem *it* posed, once the student has solved it or given up? (LearnHarness does; rule 1 currently says never.) Needed by R5
- [ ] Privacy: screen captures and voice are sent to AI providers. The student must be told and agree; the knowledge record stays on their computer
