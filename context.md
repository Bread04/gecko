# Gecko / GUIDEAi — Project Context

> **Read this before working on the project.** It is the single source of truth for what we are
> building and why. It is built from exactly two source documents plus the current code:
>
> 1. **`GUIDEAi first screens.pdf`** — 43 design screens. This is the **product spec**: what GUIDEAi
>    looks like, says and does. Follow it exactly (wording, flow, behaviour).
> 2. **`GETGrant_Business-Proposal-template (1).pdf`** — the **NTU Entrepreneurship Academy Business
>    Proposal** template. This is the **deliverable**: the written proposal we must submit.
>
> Product name: **Gecko**. Name used in the designs and code: **GUIDEAi**.
> Last updated: 2026-12-03.

---

## Part A — The deliverable: NTU Entrepreneurship Academy Business Proposal

Source: `GETGrant_Business-Proposal-template (1).pdf` (Nanyang Technological University, NTU
Entrepreneurship Academy, Reg. No. 200604393R).

### Hard rules from the template

| Rule | Requirement |
|---|---|
| Length | **1500 to 2000 words** |
| Grant amount | **Up to S$5,000** |
| Structure | **Exactly 8 numbered sections**, in this order, with these exact headings |
| Extras | An **Annex** is allowed after section 8 (the template has 2 annex pages) |

### The 8 sections (exact headings — do not rename or reorder)

| # | Exact heading | What we will put in it (from our sources) |
|---|---|---|
| 1 | **A clear description of your problem statement** | Students get stuck on one missing step in lecture notes or one slip in their working, and current tools either give the answer or leave them stuck. Lecturers can't see where their notes lose students. *(Evidence and numbers: TBD — see Part D.)* |
| 2 | **A detailed description of your team's proposed solution** | GUIDEAi as designed in Part B: an on-screen study buddy that reads the student's own page, steps back one idea, marks the slip, never writes the answer, fades as the student learns, and shows lecturers a class gap map. |
| 3 | **Identify your competition (companies, products, technologies or status quo)** | *TBD — not in either source. Must cover companies, products, technologies **and** the status quo.* |
| 4 | **If possible, present your POC or MVP** | The working prototype v0.2 in this repo (Part C): notes view + desktop overlay + checking engine, 50 passing tests. Screenshots go in the Annex. |
| 5 | **A 100-word description of your project that can be shared publicly** | Exactly ~100 words, public-safe. *TBD — draft from Part B.* |
| 6 | **A description of team members' roles and responsibilities** | *TBD — not in either source.* |
| 7 | **One-year project timeline with clearly indicated milestones** | *TBD.* Must be one year and show milestones clearly. Candidate milestones come from the roadmap in Part C. |
| 8 | **Provide a detailed breakdown for the grant usage (up to S$5,000)** | *TBD.* Itemised; total must be ≤ S$5,000. |
| — | **Annex** | Screenshots of the designs (Part B) and of the working prototype (Part C). |

---

## Part B — The product spec: `GUIDEAi first screens.pdf` (43 screens)

All screens are 1080×675 except screen 6 (612×792, a portrait report page). The running example
across the deck is **EE2001 Circuits, Lecture 7, §7.2 Thévenin's Theorem, page 4 of 12**
(`Lecture7_Thevenin.pdf`), Figure 7.3: a 12 V source, R1 = 4 Ω, R3 = 6 Ω, R2 = 2 Ω, terminals
A and B left open.

### B1. Core behaviour (shown across every screen)

- GUIDEAi **lives on top of the student's own material** (a PDF reader, their notes, their code
  editor, their essay). It is a small **blue dot** plus a **dark bubble** — not a separate chat app.
- It **steps back one idea** instead of explaining forward: it asks one small question with
  **multiple-choice answers**, plus **"or just say it"** (voice) and **"Show me"**.
- It **rings the exact thing** it is asking about (e.g. a circle around R2 in the circuit).
- It shows **progress through the steps** (e.g. "Step 4a of 9", a segmented bar).
- On working, **"GUIDEAi marks your lines. It never writes the answer for you."** (screen 8)
- Hints are opt-in and graded; **"Final answer never shown"** (screens 22–23).

### B2. Screen-by-screen

#### Lecture-reading mode (screens 1–3) — dark PDF reader, `Lecture7_Thevenin.pdf`, 4 / 12

| Screen | What happens | Exact copy |
|---|---|---|
| 1 | Idle. Blue dot by the line the student is reading. | Pill: **"Hold ⌥ and ask"** |
| 2 | Student holds the key and speaks; the two lines they mean are highlighted. | Voice pill: **"walk me through this bit, slowly"** |
| 3 | GUIDEAi rings R2 and steps back one idea. | Header **"stepping back one idea"**; question **"Nothing's connected at A. So what's the current through R2?"**; choices **Same as R1 / Zero / Depends on R3**; **"or just say it"**; **"Show me"** |

#### The fading buddy (screen 4)

Title **"The buddy fades as you learn"** — "Same topic, same notes, a few weeks apart. As the student
masters each idea, GUIDEAi gets smaller and quieter, until it only appears when asked."

| Stage | Label | Behaviour | Example on screen |
|---|---|---|---|
| WEEK 1 · NEW TOPIC | **Close by, asks at every step** | Checks each small idea before moving on. | Bubble: "Before we go on: what does 'open-circuit' mean here?" · Step 4 of 9 |
| WEEK 3 · GETTING IT | **Smaller, asks only at checkpoints** | Skips what you've proven you know. | Pill: "1 quick check before Thévenin" |
| WEEK 6 · MASTERED | **A faint dot, silent unless you ask** | Only returns for a spaced re-check. | Faint dot only |

#### Class gap map — student side (screen 5)

- Toggle at top: **"Class gap map · 214 classmates · sample data"**.
- Left-margin bars show **"Where classmates got stuck: Few / Some / Most"** —
  **"Anonymous · lecturers see the same map"**.
- Callout: **"62% of your class got stuck here"**.
- Inserted box: **"MISSING STEP · NOT IN YOUR NOTES"** — "Nothing is connected at A, so no current
  flows through R2. No current means no voltage drop across R2, so A is at the same voltage as X."
- Bubble: "Most of your class needed a step these notes skip. I've added it above." → **Check me on it / Hide**.

#### Lecturer report (screen 6) — "GUIDEAi for lecturers · Circuits · Week 7"

- Title **"Where Lecture 7 loses students"**; "Based on 214 students studying these notes with
  GUIDEAi this week. Sample data for illustration." Button **Export PDF**.
- KPI tiles: **Biggest sticking point — Page 4** (Open-circuit voltage · 62% needed help);
  **Missing steps GUIDEAi added — 3**; **Solved a new problem unaided — 71%** (after finishing the
  lecture's steps).
- Bar chart **"Students who needed help, by page"**, p1–p12: 8%, 12%, 15%, **62%**, 41%, 18%, 28%,
  14%, 10%, 9%, 6%, 5%.
- Table **"Top gaps to fix"** (Page · Where students got stuck · Needed help · Missing step GUIDEAi
  suggests · Action **Copy step**):
  - p4 · Why Voc equals the voltage across R3 · 62% · "Say that nothing flows into an open terminal, so there's no drop across R2."
  - p5 · Deactivating sources to find RTh · 41% · "Show a voltage source replaced by a wire in a small before-and-after figure."
  - p7 · Using the equivalent to find load current · 28% · "Add one worked example with numbers before the general formula."
- Privacy footer (must keep): **"Anonymous and aggregated. Pages with fewer than 10 students are
  hidden. No student's answers are shown."**

#### Redraw / simulate (screen 7)

Panel **"Figure 7.3, redrawn"** with current shown (**I = 0** in R2), tabs **Current / Voltage**,
toggle **Add a load**. Text: "Current only flows round a closed loop. R2 ends at A with nothing
attached, so nothing flows through it." Bubble: **"Predict first: if you add a load, does current
flow through R2?"** → Yes / No / Not sure.

#### Checking the student's working — notes page (screens 8–9) · "Notes / Tutorial 7 · Q2"

Question 2: "For the circuit in Figure 7.3, find the open-circuit voltage Voc across terminals A and B."
Handwritten lines on a lined page.

- **Screen 8 (slip found):** line 1 ✓ `Voc = voltage across R3`; line 2 **!** `I = 12 / (4 + 6 + 2)`
  with **"+ 2" ringed**; lines 3–4 `I = 1 A`, `Voc = 1 × 6 = 6 V` greyed with margin note
  **"Lines 3–4 follow from line 2"**. Bubble header **"Checked 4 lines · 1 to look at"**:
  "Line 2: you've put R2 in the same loop as R1 and R3. Does any current actually flow through R2?"
  + "Lines 3 and 4 are good maths. They just carry this slip forward." → **I'll fix it / Hint / Show me**.
  Footer: **"GUIDEAi marks your lines. It never writes the answer for you."**
- **Screen 9 (fixed):** the wrong line is crossed out with the margin note **"← no current in R2!"**;
  new lines `I = 12 / (4 + 6)`, `I = 1.2 A`, `Voc = 1.2 × 6 = 7.2 V`, all ✓.
  Bubble: **"All lines check out · no hints used after the first nudge"** — "You found the slip
  yourself. Ready to try a new circuit with no hints?" → **New problem / Done for now**.

#### Same behaviour across subjects (screens 10–16)

| Screen | Subject / context | Visual GUIDEAi adds | GUIDEAi's question | Buttons |
|---|---|---|---|---|
| 10 | Coding — `search.py` binary search stuck in a loop (`lo = mid` on line 8; terminal "still running… 14 s") | **"Tracing search(nums, 30) step by step"** — array with lo/mid/hi per step; steps 4 and 5 flagged "same as step 4"; "…and step 6, 7, 8 look exactly the same." | "Steps 4 and 5 are identical, so the search window never shrinks. Which line decides where lo moves next?" | Let me look / Hint |
| 11 | Calculus · Week 5 — Q4 "Find where f(x) = x³ − 3x is increasing." Student wrote "f is increasing on (−1, 1)" (ringed) | Plot **"y = x³ − 3x · your function, plotted"** with a draggable tangent: "Move the point x = 1.60", "Tangent here is going up ↗" | "Your x = ±1 is right. Now slide the point between −1 and 1. Which way does the tangent go?" | Up / Down |
| 12 | Biology `Biology_Ch4_Transport.pdf` 9/22, §4.3 Osmosis. Sticky note "hypertonic → water moves INTO the cell??" | **"A red blood cell in three solutions"** — tabs Hypotonic / Isotonic / Hypertonic, "dots = solutes" | "Look at the hypotonic beaker first. Then predict: where are there more solutes in the hypertonic one, inside or outside?" | Inside / Outside |
| 13 | English — "Essay draft · Macbeth": "How does Shakespeare present Macbeth's ambition in the play?" | **"Your paragraph's shape"** (Point / Evidence (striped = plot retelling) / Explain / Link — "Link: not written yet") vs "A strong paragraph"; "Strong paragraphs spend most of their words explaining. A guide, not a rule." Plus **"Where Macbeth's ambition shows in the play · one common reading"** across Acts I–V | "Your point is clear, but sentence 2 retells the plot. Look at Act I on the map: does Macbeth seem evil 'from the very start' there? Find a line in his own words." | Open Act I, Scene 7 / I'll find one |
| 14 | Chemistry · Balancing equations — Q3 "CH4 + O2 → CO2 + H2O"; student wrote `CH4 + O2 → CO2 + 2H2O` (O2 ringed) | **"Atoms on each side of your equation · counted from your line"** — C ✓, H ✓, O **!** | "Carbon and hydrogen balance. Oxygen doesn't: 2 on the left, 4 on the right. What could you put in front of O₂?" | Let me try / Hint |
| 15 | Geography `Geography_Weather_and_Climate.pdf` 14/30, §2.4 Climate of Singapore. Sticky note "wettest month = June (SW monsoon brings the rain)" | **"Singapore's monsoon year · seasons, not exact dates"** — NE monsoon / Inter-monsoon / SW monsoon / Inter-monsoon / NE, Jan–Dec | "June falls in the southwest monsoon. Is that one of Singapore's wetter or drier periods? Your textbook's rainfall graph on page 15 will tell you." | Wetter / Drier / Open page 15 |
| 16 | History — "Essay plan · The fall of Singapore": "Why did Singapore fall to Japan in February 1942?" Reason ringed: "Japan had a lot more soldiers than the British" | **"Test your reason against the evidence · Dec 1941 – Feb 1942"** — troops at surrender (British & Commonwealth ~85,000 vs Japanese ~30,000) + timeline 8 Dec 1941 → 15 Feb 1942 | "Check the bars: who actually had more soldiers? If it wasn't numbers, which events on the timeline might explain the fall?" | Rethink my reason / Hint |

Pattern to follow for any subject: **the student's own line is ringed → GUIDEAi builds a small visual
from their material → one question that makes them check their own claim → two short buttons.**

#### Explainer mode (screens 17–18)

Full-screen, step-by-step visual explanations opened from the student's material, with **Back /
Step 1 of 5 / Next**.
- 17: "Explainer mode · opened from Lecture 7, page 4" — **"Thévenin's theorem, seen"** — "Here is
  the circuit from your notes. We only care about what happens at terminals A and B."
- 18: "Explainer mode · opened from Probability, Tutorial 4" — **"You tested positive. Should you
  worry?"** — "Picture 1,000 people. About 10 of them have a rare condition." (dot grid).

#### Coming back, depth, analogies (screens 19–21)

- **19 — Welcome back:** "You stopped here yesterday" in the margin. Bubble "Welcome back · last
  session yesterday, 9:40 pm" — "You were on step 4a: current in an open branch." —
  **"FIRST, A 10-SECOND WARM-UP FROM YESTERDAY"**: "Nothing is connected at A. What's the current
  through R2?" (Same as R1 / Zero / Depends on R3) → **Skip warm-up, continue / Something else**.
- **20 — Explanation depth:** "open-circuit voltage" ringed in the PDF; card **"Open-circuit voltage"**
  with slider **Simple / Textbook / Exam-ready**. Simple text: "Think of A and B as two loose wire
  ends with nothing attached. Nothing can flow out of them, but the circuit is still pushing. The
  open-circuit voltage is the size of that push, measured across the loose ends." → **Got it, check
  me / Show it in the diagram**.
- **21 — Analogies from your interests:** `Lecture5_Parallel_Circuits.pdf` 3/10, §5.2. **"Explain it
  through… · from your interests"** — Football / Gaming / Water pipes / + Something else.
  THE ANALOGY (football): fans leaving a stadium through two exits (Fans per minute = current;
  An exit = branch; How narrow it is = resistance). **"WHERE THIS ANALOGY BREAKS"**: "Fans choose an
  exit and can change their minds. Charge does not choose…" → **Now check me on the real thing**.
  Every analogy must state where it breaks.

#### Hint ladder on a challenge question (screens 22–23) · "Tutorial 8 · Q5 (challenge)"

Question: "In the bridge circuit below, find the current through the 2 Ω resistor R5."
Hint card header **"Hint 1 of 5 · a question"** + **"Final answer never shown"**; the 5 tabs, in
order: **Question · Principle · Show the slip · Visual hint · Similar example**.
- 22 (stuck at start): student writes **"??? not sure where to even start"**; R5 ringed "find this
  current". Bubble: "That's okay. Before any maths: what exactly is the question asking you to
  find?" → **The current through R5 / The total current**.
- 23 (slip mid-way): VA = 7.2 V ✓, VB = 4 V ✓, VTh = 3.2 V ✓, **RTh = (4+6) ∥ (8+4) = 5.45 Ω
  ringed**, last line greyed "follows from the line above". Bubble: "Your Thévenin voltage is spot
  on. One line to look at: R_Th. When you work out R_Th, what do you do with the 12 V source?" →
  **Leave it in / Not sure**.
- Both show a prototype control "Prototype · Step 1 of 4 · Back / Next" (demo navigation, not product UI).

#### Triage mode (screen 24) · "Triage mode · Circuits final exam"

**"What to do with the time you have"** — "Ranked by how likely each topic is to be tested, how
shaky you are on it, and how fast it can be fixed." Inputs **Days left (4)**, **Hours a day (4)**.

| Topic | Likely in exam | Your grasp | Time to fix | Plan |
|---|---|---|---|---|
| Maximum power transfer | ●●○ | 20% | 1.5 h | Quick win · Day 1 |
| Nodal analysis | ●●● | 85% | 30 min | Light review |
| Superposition | ●●○ | 30% | 2.5 h | Day 1 |
| First-order RC circuits | ●●● | 25% | 5 h | Day 2 |
| Thévenin and Norton | ●●● | 55% | 3 h | Day 3 |
| Mesh analysis | ●●○ | 40% | 3 h | Skip for now |
| Op-amp circuits | ●○○ | 10% | 6 h | Skip for now |

Footer: "12.5 h of your 12.8 h of focused time planned · 2 topics set aside" · "Sample data: from
past papers and your sessions" · **Start day 1**.

#### Save-as-confusing (screen 25) · `Lecture8_Dependent_Sources.pdf` 6/14, §8.3

- Student taps **⌘ .** on any line to mark it **"?"** — toast **"Saved as confusing ⌘ ."**
- Later: **"4 things confused you today · saved without breaking your flow"** — "They come from 2
  underlying gaps. I've put them in the order that makes the rest click."
  1. What makes a source "dependent" (~4 min) — ?1 Why not switch everything off? · ?4 What is vx here?
  2. Why a test source reveals RTh (~6 min) — ?2 Why add a test source? · ?3 Why 1 A?
  → **Clear them up · 10 min / Later tonight**.
- Tip: "tap ⌘ . on any line you don't get, even mid-lecture. I'll stay quiet until you're ready."

#### Question decoder (screen 26) · `Circuits_Past_Paper_2025.pdf` 5/9, Question 4 · 15 marks

Highlights split the question into **Given / Asked / Hidden meaning**. Card **"The question,
decoded · Nothing solved"**: IN PLAIN WORDS · YOU'RE GIVEN (Vs = 15 V, R = 2 kΩ, C = 10 µF, switch
moves at t = 0) · YOU NEED TO FIND · **PHRASES THAT HIDE INFORMATION** ("for a long time" → capacitor
fully charged before t = 0; "for t ≥ 0" → only after the switch; "hence" → use your part-1 formula,
starting fresh may lose method marks). Bubble: "That's the whole question, nothing solved. First
step: what is vC just before the switch moves?" → **I'll take it from here / Guide me**.

#### Visual style explorations (screens 27–34) — same screen 3 content in 8 styles

| Screen | Style (our description) | Distinguishing copy |
|---|---|---|
| 27 | Classical / parchment, serif, Roman numerals, gold ring | "STEP IV·A OF IX", "ONE STEP BACK", "I · Same as R1 / II · Zero / III · Depends on R3", "or simply say it aloud" |
| 28 | Soft pastel, light, italic serif | "a gentle step back", "or simply say it" |
| 29 | Dark glass, teal glow | "step 4a of 9" |
| 30 | Purple/pink aurora glassmorphism | "Step 4a of 9" |
| 31 | Pixel / retro game, monospace | "WORLD 7 · CIRCUITS", "GUIDE", "STEP 4A/9", "▶ SAME AS R1", "HOLD [ALT] TO SPEAK" |
| 32 | Y2K pastel chrome, pill buttons | "STEP 4A / 9" |
| 33 | Neo-brutalist yellow/black | "GUIDEAI: ON", "Q 4A / 9", "STEP BACK: 1 LEVEL", "A / B / C", "[HOLD ALT] = SPEAK", "04A" watermark |
| 34 | Cyberpunk terminal, neon cyan/magenta | "SYS://GUIDEAI", "LINK STABLE", "TARGET:R2", "> QUERY_04A", "[1] [2] [3]", "[■■■■▣□□□□] 4A/9" |

**Default style = the clean one used in screens 1–26** (white page, dark bubble, single blue accent).
The style chosen for the product is **not stated in the PDF** — see Part D.

#### Desktop overlay on Windows (screens 35–43)

Same content, drawn over a real Windows desktop: `Lecture7_Thevenin.pdf - PDF Reader`, page 4 of 12,
110%, "EE2001 Circuits, Lecture 7", taskbar clock **9:41 PM 3/11/2026**. A **status pill top-right**
says what GUIDEAi is doing; R2 is ringed in the reader; the bubble sits beside it.

| Screen | Style | Status pill |
|---|---|---|
| 35 | Classical | "GUIDEAi reading page iv" |
| 36 | Soft pastel | "with you on page 4" |
| 37 | **Default dark bubble** | "Reading page 4" |
| 38 | **Default light bubble** | "Reading page 4" |
| 39 | **No overlay** — the bare desktop (baseline) | — |
| 40 | Pixel / retro | "GUIDE ON · PG 4" |
| 41 | Y2K | "reading page 4" |
| 42 | Neo-brutalist | "GUIDEAI ON · PAGE 4" |
| 43 | Cyberpunk | "SYS://GUIDEAI READING PG_04" |

### B3. Feature list implied by the designs

| # | Feature | Screens |
|---|---|---|
| F1 | Lecture-reading mode: hold-to-ask voice, step back one idea, ring the part | 1–3 |
| F2 | Fading buddy (Week 1 → Week 3 → Week 6, spaced re-check) | 4 |
| F3 | Class gap map + "missing step" inserted into notes | 5 |
| F4 | Lecturer report ("Where Lecture N loses students", Export PDF, Copy step) | 6 |
| F5 | Redraw / simulate the figure, predict-first | 7 |
| F6 | **Check the student's working line by line** (tick, !, ring, carried-forward lines, I'll fix it / Hint / Show me) | 8–9 |
| F7 | Subject-specific visuals: code trace, function plot, diagram tabs, paragraph shape, atom count, timeline, evidence bars | 10–16 |
| F8 | Explainer mode (5-step full-screen) | 17–18 |
| F9 | Welcome back + 10-second warm-up | 19 |
| F10 | Explanation depth slider (Simple / Textbook / Exam-ready) | 20 |
| F11 | Analogies from the student's interests, with "where this analogy breaks" | 21 |
| F12 | **5-level hint ladder, final answer never shown** | 22–23 |
| F13 | Triage mode (exam time planner) | 24 |
| F14 | Save-as-confusing (⌘ .) grouped into underlying gaps | 25 |
| F15 | Question decoder (Given / Asked / Hidden meaning, nothing solved) | 26 |
| F16 | Visual themes | 27–34 |
| F17 | **Desktop overlay over any app, with status pill** | 35–43 |

---

## Part C — What is already built (prototype v0.2, this repo)

**Built and working:** F6 (checking working) and F12 (hint ladder) for **calculus — differentiation
only**, plus F17 (desktop overlay) in the default style. Screens followed: **8, 9, 22, 23** (notes
view) and **37–43** (overlay).

- **Notes view** (`web/`): lined page, handwriting font, one step per line, `Alt+Enter` to check,
  `Ctrl+D` to cross out, `<-`/`←` margin notes, `???` for "not sure where to start". Ticks, blue
  **!**, ring around the exact wrong part, "Lines X–Y follow from line N", bubble with
  **I'll fix it / Hint / Show me**, success message "All lines check out · no hints used after the
  first nudge" → **New problem / Done for now**.
- **Hint card:** Question · Principle · Show the slip · Visual hint (slope slider) · Similar example.
  An answer guard checks every hint against the final answer and the corrected step and replaces any match.
- **Overlay** (`overlay/`, Electron): transparent click-through layer, tray icon, status pill,
  `Ctrl/Cmd+Shift+Space` to capture and check, `Ctrl/Cmd+Shift+G` to clear.
- **Engine** (`backend/guideai/`, Python, FastAPI, SymPy): parses typed lines, finds the first
  slip, names 13 known differentiation mistakes, and identifies the lines carried forward.
  **The AI only transcribes the screen** (DeepSeek, key in `.env`); **SymPy does all checking.**
- **Evidence log** (`backend/data/sessions.jsonl`, `GET /api/evidence`): problems tried and solved,
  solved with hint level ≤ 2, average highest hint level, "wrong but sure" count, most common mistakes.
- **Tests:** 50 pytest tests, run in GitHub Actions.

**Gap between v0.2 and the designs:**

| Design | Status |
|---|---|
| Circuits content (the designs' subject) | Not built — the engine does differentiation only |
| F1 lecture-reading mode, voice ("Hold ⌥ and ask", "or just say it") | Not built |
| F2 fading buddy | Not built |
| F3 class gap map, F4 lecturer report | Not built (evidence log exists as a base) |
| F5, F7, F8, F9, F10, F11, F13, F14, F15 | Not built |
| F16 themes | Not built — default style only |
| Ring around part of a line in the overlay | Rings the whole line (one position per line from screen reading) |
| Accounts, cloud hosting | Not built — runs on one computer |

---

## Part D — Not in either source (must come from the team; do not invent)

These are needed for the proposal but appear in **neither** PDF. Leave them marked TBD until the team
supplies them:

- [ ] Problem evidence: surveys, interviews, numbers (all numbers in the designs are **sample data**,
      e.g. 214 classmates, 62%, 71% — they must not be presented as real results)
- [ ] Competition (section 3): companies, products, technologies, status quo
- [ ] Team members, roles and responsibilities (section 6)
- [ ] One-year timeline and milestones (section 7)
- [ ] Itemised budget ≤ S$5,000 (section 8)
- [ ] The 100-word public description (section 5)
- [ ] Which subject the pilot targets (designs use circuits; v0.2 does differentiation)
- [ ] Which visual style (screens 27–34) is the chosen one, if any
- [ ] Submission deadline and how the proposal is submitted

## Working rules for anyone editing this project

1. Follow the screens exactly: same wording, same button labels, same order of steps.
2. Never show the final answer. Never let the AI judge correctness — it only reads and transcribes.
3. Sample numbers from the designs are illustrations, never claims.
4. The proposal must have exactly the 8 template sections, 1500–2000 words, and a budget of S$5,000 or less.
