# Gecko / GUIDEAi — Plan to Finish

> Built only from [context.md](context.md), which summarises the two source files:
> **`GUIDEAi first screens.pdf`** (what to build) and **`GETGrant_Business-Proposal-template (1).pdf`**
> (what to submit). Feature codes F1–F17 and screen numbers refer to context.md Part B.
>
> Today: 2026-12-03. Starting point: prototype v0.2 (F6 + F12 for differentiation, F17 overlay).

---

## The short version

There are **two finish lines**, and they come in this order:

1. **Submit the Business Proposal.** It needs 8 sections, 1500–2000 words and a budget of at most S$5,000.
   This comes first, because the grant pays for the year of building. Section 7 of the proposal *is*
   the build plan below.
2. **Build the product in the screens over one year**, in 6 phases, with two pilots with real students.

**Scope decision you must make (recommended):** in year 1, build GUIDEAi for **circuits** (the
subject used in screens 1–9, 17, 19–27, 35–43) plus the **calculus** we already have. The other
subjects in screens 10–16 (coding, biology, English, chemistry, geography, history) become
"year 2". The reason: in maths and circuits, code can *prove* a student's line is right or wrong.
In essays and history it can't, so the AI would have to judge, and that breaks the core rule.

---

## Phase 0 — The Business Proposal (now → ~2 weeks)

| Step | What to do | Proposal section |
|---|---|---|
| 0.1 | Talk to **10–20 students** (EE2001 or any circuits/calculus course): where do they get stuck, and what do they use now? Write down quotes and counts. This is your real evidence. The numbers in the designs are sample data and can't be used. | 1 |
| 0.2 | List the competition: AI chatbots, answer/solution apps, tutoring, YouTube, office hours/TAs, and the status quo (study alone, ask friends). For each, note: does it give the answer? Does it see *your* page? Does it tell the lecturer anything? | 3 |
| 0.3 | Write the solution description from context.md Part B (F1–F17). Lead with the 3 things no one else does: **marks your own page, never gives the answer, shows lecturers where notes lose students.** | 2 |
| 0.4 | Take screenshots of v0.2 (notes view screens 8–9 behaviour, hint card, overlay) for the **Annex**, and describe what works today. | 4 |
| 0.5 | Write the **100-word public description**: exactly about 100 words, nothing confidential. | 5 |
| 0.6 | Team roles: who owns product/design, the engine, the pilot/user research, and the proposal/finance. | 6 |
| 0.7 | Paste the **milestone table** below into section 7. | 7 |
| 0.8 | Get real quotes and fill the **budget**. The total must be ≤ S$5,000. Likely categories: AI API usage (screen reading, voice), hosting for the pilot, pilot participant incentives, a developer laptop/tablet or Apple developer account only if needed, user-testing costs. | 8 |
| 0.9 | Check: 8 sections in order with exact headings, 1500–2000 words total, budget ≤ S$5,000, annex attached. | all |

**Done when:** the proposal is submitted.

---

## Phase 1 — Circuits engine (Month 1–2)

Goal: screens **8, 9, 22, 23** work for real, with circuits instead of differentiation.

- Describe each tutorial circuit as a small netlist (parts and connections). Use the two from the
  screens first: Tutorial 7 Q2 (Figure 7.3) and Tutorial 8 Q5 (bridge, R5).
- A solver (SymPy, the same tool we already use) computes every correct value: currents, VA, VB, VTh, RTh, Voc.
- The checker reads each student line, computes it, and marks ✓ / **!** / "follows from line N",
  exactly as in screens 8–9 and 23.
- Name the known circuit slips, starting with the two in the screens: **R2 put in the loop when no
  current flows** (screen 8) and **leaving the source in when finding RTh** (screen 23). Add more
  from Phase 0 interviews.
- Hint ladder for circuits: Question · Principle · Show the slip · Visual hint · Similar example (screens 22–23).
- "??? not sure where to even start" → "Before any maths: what exactly is the question asking you to find?" (screen 22).
- Tests: every real wrong working collected from students becomes a test case.

**Milestone M1:** a student can solve Tutorial 7 Q2 and Tutorial 8 Q5 in the notes view and get
the exact behaviour of screens 8, 9, 22, 23.

## Phase 2 — Reading lectures with the student (Month 3–4)

Goal: screens **1–3, 19, 20, 25, 35–38**.

- **F1 lecture-reading mode:** for 1–2 pilot lectures (start with Lecture 7, Thévenin), break each
  page into its small steps ("step 4a of 9") with a step-back question and choices for each.
  AI drafts these, **a human (you or a TA) checks every one** before students see them.
- **Voice:** "Hold ⌥ and ask" / "or just say it" — speech-to-text, then match what they said to a step.
- **Ring part of a line/figure** in the overlay (e.g. R2 in Figure 7.3) — needs positions for
  parts of the page, not just whole lines.
- **F9 welcome back** with the 10-second warm-up (screen 19).
- **F10 depth slider** Simple / Textbook / Exam-ready (screen 20).
- **F14 save-as-confusing** ⌘ . and grouping into underlying gaps (screen 25).

**Milestone M2:** a student can study Lecture 7 page 4 on the desktop overlay exactly as in
screens 1–3 and 37/38.

## Phase 3 — Pilot 1 + lecturer view (Month 5–6)

- **Pilot 1:** 20–40 students for 2–3 weeks, ideally with one course's lecturer/TA on board.
- **F3 class gap map** (screen 5) and **F4 lecturer report** (screen 6), built from the evidence log.
  The privacy rules in screen 6 are part of the spec: **anonymous, aggregated, pages with fewer
  than 10 students hidden, no student's answers shown.** Get the pilot's consent and NTU's data
  rules checked before collecting anything.
- Accounts and simple cloud hosting, so more than one computer can take part (needed for a class-wide map).

**Milestone M3:** pilot 1 finished, first real numbers (problems solved, hint levels, "solved a new problem unaided").

## Phase 4 — Learning features (Month 7–8)

- **F2 fading buddy** (screen 4): Week 1 asks at every step → Week 3 checkpoints only → Week 6 faint dot + spaced re-check.
- **F11 analogies** from interests, always with "Where this analogy breaks" (screen 21).
- **F15 question decoder**: Given / Asked / Hidden meaning, nothing solved (screen 26).
- **F5 redraw / simulate** the figure with predict-first (screen 7).

**Milestone M4:** all of lecture mode for Lecture 7 matches screens 1–7, 19–21, 25–26.

## Phase 5 — Exam features and themes (Month 9–10)

- **F8 explainer mode** (screens 17–18).
- **F13 triage mode** (screen 24), from past papers + the student's own sessions.
- **F16 themes:** pick 1–2 of screens 27–34 (decided with pilot students), applied to the overlay as in screens 35–43.

**Milestone M5:** full circuits experience, every screen in 1–9 and 17–43 built.

## Phase 6 — Pilot 2 and results (Month 11–12)

- **Pilot 2:** a larger group, a full lecture block, with the lecturer using the report.
- Write the results: same measures as the evidence log, compared with Pilot 1.
- Decide year 2: other subjects (screens 10–16, F7) and the next funding.

**Milestone M6:** results report + year-2 plan.

---

## Milestone table (for proposal section 7)

| Month | Milestone | Screens |
|---|---|---|
| 0 | v0.2 prototype done (differentiation checker, hint ladder, desktop overlay) | 8–9, 22–23, 37–43 |
| 2 | **M1** Circuits checker and hint ladder | 8, 9, 22, 23 |
| 4 | **M2** Lecture-reading mode with voice on the desktop overlay | 1–3, 19, 20, 25, 35–38 |
| 6 | **M3** Pilot 1 done; class gap map and lecturer report | 5, 6 |
| 8 | **M4** Fading buddy, analogies, question decoder, simulate | 4, 7, 21, 26 |
| 10 | **M5** Explainer mode, triage mode, chosen theme | 17, 18, 24, 27–34 |
| 12 | **M6** Pilot 2 results and year-2 plan | — |

---

## Rules that hold in every phase

1. Copy the screens exactly: wording, buttons, order.
2. **Never show the final answer**: every hint passes the answer guard.
3. **The AI never decides if the student is right.** It reads, transcribes and phrases. Code checks.
   Lecture-step content written by AI is checked by a human before use.
4. Every real student mistake becomes a test.
5. Sample numbers in the designs are never presented as results.

## Risks

| Risk | What we do |
|---|---|
| Too much for one year | Phases 1–3 are the core. Phases 4–5 can shrink without breaking the product. |
| AI reads the screen wrong | The student sees what was read and can correct it; checking stays in code. |
| No lecturer partner | Pilot with students only; the lecturer report uses pilot data. |
| Student data / privacy | Follow screen 6's rules; ask NTU about consent before Pilot 1. |
| Team has little coding/AI experience | See "How you build this" in the chat answer / below. |

## How you build this without AI experience

- **You are the product owner; Claude Code is the engineer.** Your job: decide what comes next, give
  it the screen to copy, try the result yourself, and show it to students.
- **One feature per session.** Example request: *"Build F6 for circuits, following screens 8 and 9 in
  context.md and Phase 1 in PLAN.md. Write the tests first."* Then run it, compare with the screen,
  say what is different, and commit when it matches.
- **The "harness" is already designed for you.** It is everything around the AI that keeps it safe:
  the AI only reads; code checks; a guard checks every message before the student sees it; tests
  catch regressions. v0.2 already works this way, and every new feature reuses that pattern.
- **Skills worth learning (a few hours each):** running the app (`start-web.bat`), git basics
  (commit, branch, push), reading test output, and writing clear requests.
- **People to recruit:** an EE2001 TA or lecturer (checks circuit content and helps with the pilot),
  and a CS classmate to review code once a month.
