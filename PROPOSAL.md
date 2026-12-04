# Business Proposal — GUIDEAi (Gecko)

> Draft for the **NTU Entrepreneurship Academy Business Proposal** template.
> Paste each section into the matching box of the template, in this order and with these headings.
> Rules from the template: **1500 to 2000 words** in total; **grant up to S$5,000**; Annex allowed.
>
> **Before submitting, replace every `[TBD …]`.** These are facts that only the team has (interview
> results, names, prices). Don't submit sample numbers from the design screens as real results.
> This note and the word-count line at the end are not part of the proposal.

---

## 1. A clear description of your problem statement

University students rarely get stuck on a whole topic. They get stuck on **one step**: a line in the
lecture notes that skips an idea, or one slip in their own working that carries through to a wrong
final answer. In a circuits course, for example, a student may put a resistor in the wrong loop
on line 2 and still do correct maths on every line after it. They get the wrong answer and can't
see why, because every later line looks right.

Sometimes the gap is deeper: the student is missing a **foundation** the step depends on. Then even a
good hint doesn't help, because it points at an idea they were never taught. We saw this when testing
our own prototype: a hint named integration by parts, which the student hadn't learned yet.

When this happens outside class, students today have three options, and each one fails them:

1. **Ask an AI chatbot or a solver app.** These give the full worked answer. The student copies
   it, feels they understand, and cannot repeat it in the exam. They also work in a separate
   window, so the student has to retype or photograph their working and never sees the mistake
   marked on their own page.
2. **Wait for a tutor, TA or office hours.** Help comes days later, after the student has given up
   on the problem or moved on.
3. **Keep re-reading the notes.** If the notes skip the step, re-reading doesn't help.

Lecturers have the opposite problem. They don't know **which page of their notes loses students**,
because students who are stuck usually say nothing. Lecturers find out at the exam, when it is too
late to fix.

[TBD — evidence from our interviews: e.g. "We spoke to __ students in __ (course). __ of __ said
they use AI chatbots for tutorial questions; __ said they copy the answer without fully understanding
it; the most common place they got stuck was __." Use real counts and one or two real quotes.]

The problem we solve: **students need help at the exact step where they are stuck, and with the
foundation behind it when that is missing, on their own page, without being handed the answer, and lecturers need to see where their notes lose students.**

## 2. A detailed description of your team's proposed solution

**GUIDEAi** is an AI study buddy that sits on top of whatever the student is already using: a
lecture PDF, their handwritten working on a tablet, or our notes page. It is a small blue dot and
a dark speech bubble, not a separate chat app. It works in four ways.

**1. It checks the student's working, line by line, on their own page.** When the student asks,
GUIDEAi reads every line. It ticks each correct step, puts a **"!"** on the first slip and rings the
exact part that is wrong. Lines that are good maths but only carry the slip forward are greyed out,
with the note "Lines 3–4 follow from line 2". Then it asks one small question, for example: "Line 2:
you've put R2 in the same loop as R1 and R3. Does any current actually flow through R2?" The student
chooses **I'll fix it**, **Hint** or **Show me**. When every line checks out, GUIDEAi says "All lines
check out · no hints used after the first nudge" and offers a new problem.

**2. It never writes the answer.** Help comes as a five-step hint ladder the student opens one step
at a time: a **Question**, the **Principle**, **Show the slip**, a **Visual hint** and a **Similar
example**. Before any hint is shown, it is checked against the final answer and the corrected step.
If it would give either away, it is replaced.

**3. It checks the foundations first, and steps back to any that are missing.** Before the student
starts, GUIDEAi solves the problem privately and picks out the 2–3 ideas the solution rests on. It asks
one short question on each; the student can skip them. When a question is missed, or hints stop helping
later, GUIDEAi offers to step back. It shows a small **lesson map** from what the student knows up to the
idea they need, and teaches one step at a time: the student predicts the next move, GUIDEAi explains it,
then checks it with a fresh question. It never builds on a step the student hasn't shown they
understand, and then returns them to the original problem, which stays open.

**4. It steps back one idea while the student reads a lecture.** The student holds a key and asks
out loud ("walk me through this bit, slowly"). GUIDEAi rings the part of the figure that matters and
asks one easier question with multiple-choice answers, for example "Nothing's connected at A. So
what's the current through R2?" Further features follow the same idea:
- **A buddy that fades** as the student learns: in week 1 it asks at every step, by week 3 only at
  checkpoints, and by week 6 it is a faint dot that stays silent unless asked.
- **Welcome back** with a 10-second warm-up from the last session.
- **Explanation depth** (Simple / Textbook / Exam-ready) and **analogies from the student's own
  interests**, each stating where the analogy breaks.
- **Save as confusing**: one key press marks a line, and GUIDEAi later groups the saved lines into
  their underlying gaps.
- **Question decoder** for past papers: what is given, what is asked and which phrases hide
  information, with nothing solved.

**For lecturers, a class gap map.** GUIDEAi shows, page by page, where students needed help, and
suggests the missing step to add to the notes. The report is **anonymous and aggregated**: pages
with fewer than 10 students are hidden and no student's answers are shown.

**Why the checking can be trusted.** The AI only **reads** the student's working from the screen and
**words** the questions. It never decides whether a line is right. That is done by ordinary code
that calculates the correct value of every step (for maths and circuits we use SymPy, a standard
mathematics library). So a wrong AI judgement can never reach the student.

**Who it is for.** Our first users are NTU students in maths-heavy courses, starting with circuits
(EE2001) and calculus, where code can prove each line right or wrong. Other subjects come after the
first year. Our second users are the lecturers of those courses.

## 3. Identify your competition (companies, products, technologies or status quo)

| Alternative | What it does well | Where it falls short for this problem |
|---|---|---|
| **Status quo**: re-reading notes, asking friends, waiting for tutorials or office hours | Free; a human can explain | Slow; doesn't help if the notes skip the step; students who are stuck often don't ask |
| **General AI chatbots** (e.g. ChatGPT, Gemini) | Available any time; explain anything | Give the full answer by default; can be confidently wrong in maths; separate window, so the student must retype their working; nothing for the lecturer |
| **Step-by-step solver apps** (e.g. Photomath, Symbolab) | Fast, accurate worked solutions | Built to show the solution, not to find the student's own slip; mostly maths, not circuits |
| **AI tutors that avoid giving answers** (e.g. Khanmigo) | Socratic questions | Work inside their own platform and content, not on the student's own lecture notes or handwriting [TBD — team to verify current features] |
| **Human tutoring** | Personal, high quality | Costly; not available at 11 pm before a deadline |

**Our difference.** GUIDEAi is the only option we know of that does all four of these together:
1. It **works on the student's own page** (any app on screen).
2. It **marks the exact slip**, not just the final answer.
3. It **never gives the answer**, and code checks every hint before it is shown.
4. It **tells the lecturer where the notes lose students**.

[TBD — check this claim with a short search before submitting.]

## 4. If possible, present your POC or MVP

We have a working prototype (**v0.2**), built for **calculus (differentiation)**. Screenshots are in
the Annex.

- **Notes view (browser):** a lined notes page in handwriting style. The student writes one step per
  line and presses Alt + Enter to check. GUIDEAi marks the page with ticks, a "!", a ring around the
  exact wrong part and "follows from line N" notes. It then asks one question, with I'll fix it /
  Hint / Show me.
- **Desktop overlay:** a keyboard shortcut captures the screen and reads the working in any app (a
  PDF, a note-taking app, a photo). It then draws the marks and the bubble over it. Clicks pass
  straight through to the student's own apps.
- **Five-step hint ladder**, with an answer guard that blocks any hint that would reveal the answer.
- **Mistake recognition:** it names 13 common differentiation mistakes, such as forgetting the chain
  rule or getting the quotient rule terms swapped. When a mistake matches none of them, it still
  finds and rings the first wrong line.
- **Evidence log:** every check and hint is recorded: problems solved, hint levels used, "wrong but
  sure" answers and the most common mistakes.
- **Quality:** 50 automated tests run on every change.

The prototype follows our 43-screen design for checking working and the overlay. Next, the engine
moves from calculus to circuits, the subject of the designs.

## 5. A 100-word description of your project that can be shared publicly

GUIDEAi is an AI study buddy that helps students at the exact step where they are stuck, without
giving the answer. It sits on the student's own lecture notes or handwritten working. It first
checks the foundations a problem needs and teaches any that are missing. It ticks correct lines,
rings the first slip and asks one question that leads the student to fix it. Hints come one step at
a time; the final answer is never shown. For lecturers, an anonymous class map shows which pages of
their notes lose students. We start with circuits and calculus at NTU.

## 6. A description of team members' roles and responsibilities

[TBD — fill in names, course/year, and one line on why each person fits the role.]

| Member | Role | Responsibilities |
|---|---|---|
| [Name] | Product lead | Owns the product design (the 43 screens); decides priorities; runs user interviews |
| [Name] | Engineering lead | Builds and tests the checking engine, notes view and desktop overlay (using AI coding tools) |
| [Name] | Pilot and research lead | Recruits pilot students; works with the course lecturer/TA; handles consent and data rules; reports results |
| [Name] | Business and finance lead | Manages the grant budget; studies competitors; plans what happens after year 1 |
| [Advisor, if any] | Subject advisor (e.g. EE2001 lecturer or TA) | Checks circuits content and questions; helps run the pilot |

## 7. One-year project timeline with clearly indicated milestones

| Month | Milestone | What is delivered |
|---|---|---|
| 0 (done) | **Prototype v0.2** | Calculus checker, hint ladder, notes view, desktop overlay |
| 1–2 | **M1: Circuits checker** | Checks circuits working line by line (e.g. Thévenin, bridge circuits); circuits hint ladder; tests built from real student mistakes |
| 3–4 | **M2: Stepping back + lecture-reading mode** | Foundation warm-up before each problem; teaching missing foundations (lesson map, predict, teach, check, back to the problem); step-back questions on 1–2 lecture PDFs; hold-to-ask voice; welcome back; explanation depth; save as confusing |
| 5–6 | **M3: Pilot 1 + lecturer view** | Pilot with [TBD: 20–40] students; anonymous class gap map and lecturer report; first real results |
| 7–8 | **M4: Learning features** | Buddy that fades; analogies from interests; question decoder; redraw-and-predict figures |
| 9–10 | **M5: Exam features** | Explainer mode; exam triage planner; final visual style chosen with pilot students |
| 11–12 | **M6: Pilot 2 + results** | Larger pilot over a full lecture block; results report compared with Pilot 1; plan for year 2 (more subjects) |

We will measure each pilot with the evidence log: problems solved, problems solved with hint level 2
or less, average hint level, and the share of students who solve a new problem unaided.

## 8. Provide a detailed breakdown for the grant usage (up to S$5,000)

[TBD — replace every amount with a real quote. The total must not exceed S$5,000.]

| Item | Purpose | Amount (S$) |
|---|---|---|
| AI services (screen reading, voice-to-text) | Reading students' working and spoken questions during development and both pilots | [TBD] |
| Cloud hosting and database | Running GUIDEAi for pilot students and storing anonymous evidence securely | [TBD] |
| Pilot participant incentives | Thanking students for pilot sessions and interviews (e.g. vouchers) | [TBD] |
| User testing and interviews | Recruitment and session costs for Phase 0 and both pilots | [TBD] |
| Software tools and developer accounts | AI coding tools and app-signing/developer accounts needed to install the overlay | [TBD] |
| Contingency | Unexpected costs | [TBD] |
| **Total** | | **[TBD] ≤ 5,000** |

---

## Annex

- **Annex A: Screenshots of the working prototype v0.2** (files in `docs/annex/`; real output of the prototype):
  - A1 `A1-notes-slip-found.png` — Notes view. The student forgot the chain rule on line 4. GUIDEAi ticks the right line, puts "!" on the slip, rings the exact wrong part and asks one question.
  - A2 `A2-notes-carried-forward.png` — The lines after the slip are greyed with "Lines 2–3 follow from line 1": good maths that only carries the slip forward.
  - A3 `A3-hint-1-question.png` — Hint 1 of 5: a step-back question with choices. "Final answer never shown."
  - A4 `A4-hint-4-visual.png` — Hint 4 of 5: a graph with a slider comparing the real slope with the slope the student's line gives.
  - A5 `A5-notes-all-correct.png` — After the student fixes it: "All lines check out · no hints used after the first nudge".
  - A6 `A6-overlay-slip-found.png` — Desktop overlay: the same marks and question drawn over another app's window, with the status pill top right.
  - A7 `A7-overlay-hint.png` — Desktop overlay with the hint card open.
  - Note for A6–A7: captured with the prototype's built-in self-test. The PDF reader window is a stand-in page, and the screen reading is a recorded sample instead of a live AI call. The marks, question and hint are the real engine's output.
- Annex B: Selected design screens from "GUIDEAi first screens" (checking working: 8–9; lecture reading: 1–3; buddy that fades: 4; class gap map and lecturer report: 5–6; overlay: 37). Mark them clearly as designs, with sample data.
