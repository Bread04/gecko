# Business Proposal — GUIDEAi (Gecko)

> Draft for the **NTU Entrepreneurship Academy Business Proposal** template.
> Paste each section into the matching box of the template, in this order and with these headings.
> Rules from the template: **1500 to 2000 words** in total; **grant up to S$5,000**; Annex allowed.
>
> **Before submitting, replace every `[TBD …]`.** These are facts that only the team has (interview
> results, names, prices). Don't submit sample numbers from the design screens as real results.
> This note and the word-count line at the end are not part of the proposal.
>
> The design rules here follow our design document "AI tutor design — hardened version" (Annex C).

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

1. **Ask an AI chatbot or a solver app.** These give the full answer. In a trial in Turkish schools,
   students with plain GPT-4 scored 48% higher on practice but 17% lower on the exam taken without
   it: most simply asked for answers.
2. **Wait for a tutor, TA or office hours.** Help comes days later, after the student has moved on.
3. **Re-read the notes.** If the notes skip the step, this doesn't help, and re-reading makes
   students more confident without making them better a few days later.

A tutor that refuses to give answers is not enough either: in the Khanmigo trial, students asked for
help in only 17% of practice sessions where they made a mistake. Students don't come back unless the
tool brings them back, and what they learn once is forgotten by the exam.

Lecturers don't know **which page of their notes loses students**, because stuck students usually
say nothing. They find out at the exam.

[TBD — evidence from our interviews: e.g. "We spoke to __ students in __ (course). __ of __ said
they use AI chatbots for tutorial questions; __ said they copy the answer without fully understanding
it; the most common place they got stuck was __." Use real counts and one or two real quotes.]

The problem we solve: **students need help at the exact step where they are stuck, with the
foundation behind it when that is missing, on their own page and without being handed the answer;
they need to remember it on exam day; and lecturers need to see where their notes lose students.**

## 2. A detailed description of your team's proposed solution

**GUIDEAi** is an AI study buddy that sits on top of whatever the student is already using: a
lecture PDF, their handwritten working on a tablet, or our notes page. It is a small blue dot and
a dark speech bubble, not a separate chat app. It works in five ways.

**1. It checks the student's working, line by line, on their own page.** It ticks each correct
step, puts a **"!"** on the first slip and rings the exact part that is wrong. Lines that only carry
the slip forward are greyed out ("Lines 3–4 follow from line 2"). Then it asks one small question:
"Line 2: you've put R2 in the same loop as R1 and R3. Does any current flow through R2?"

**2. Full answers are earned, not handed over.** Hints open one step at a time: a **Question**, the
**Principle**, **Show the slip**, a **Visual hint** and a **Similar example**, each checked by code
so it can't give the answer away. After two guiding questions that don't help, GUIDEAi teaches the
step directly. A student who wants the full solution must first attempt one step; afterwards they get
a fresh problem of the same kind with no help. On graded homework or exam questions, it gives hints
only.

**3. It tests first, and teaches only what is missing.** A new topic starts with 2–3 short questions;
a student who gets them all right skips to mixed practice. When one is missed, GUIDEAi shows a small
**lesson map** from what the student knows to the idea they need, at most two levels back. It teaches
each idea on one page first (notes from first principles, then a worked example on one running example
that stays pinned on screen), and only then asks one question that tests the page on a new case. A miss
is diagnosed and taught again a different way. Then it returns them to the original problem.

**4. It brings the student back, so the learning lasts.** GUIDEAi plans and starts study sessions
from the exam date. Each concept returns for review after a gap, tested from memory, in sets that mix
problem types students confuse. A failed review shortens the next gap; two missed sessions bring a
five-question session at the student's usual hour. A concept is **mastered** only when the student
solves two new problems with no help, one of them three or more days after teaching. Students
predict their score before each check and then see the real one. Progress shows as a range ("40–70%,
from 3 answers") or "not enough evidence".

**5. It steps back one idea while the student reads a lecture.** The student holds a key and asks
out loud ("walk me through this bit"). GUIDEAi rings the part of the figure that matters and asks one
easier question. As skill grows, the buddy **fades**: after three problems solved unaided, it gives
less help and harder, mixed problems.

**For lecturers, a class gap map** shows, page by page, where students needed help and which errors
they made, and suggests the missing step. It is **anonymous**: pages with fewer than 10 students are
hidden.

**Why it can be trusted.** A **rule engine** in ordinary code makes every teaching decision; the AI
only reads the working and writes the words. Code checks every result with SymPy, a standard
mathematics library, before the student sees it, and marks answers by equivalence, so 2(x + 1) and
2x + 2 both count. If a result can't be verified, GUIDEAi says so. Students can export and delete
their data.

**Who it is for.** NTU students in maths-heavy courses, starting with circuits (EE2001) and
calculus, where code can prove each line right or wrong; and their lecturers.

## 3. Identify your competition (companies, products, technologies or status quo)

| Alternative | What it does well | Where it falls short for this problem |
|---|---|---|
| **Status quo**: re-reading notes, asking friends, waiting for tutorials or office hours | Free; a human can explain | Slow; doesn't help if the notes skip the step; students who are stuck often don't ask |
| **General AI chatbots** (e.g. ChatGPT, Gemini) | Available any time; explain anything | Give the full answer by default, which cut unaided exam scores by 17% in the Turkey trial; can be wrong in maths; separate window; nothing for the lecturer |
| **Step-by-step solver apps** (e.g. Photomath, Symbolab) | Fast, accurate worked solutions | Built to show the solution, not to find the student's own slip; mostly maths, not circuits |
| **AI tutors that avoid giving answers** (e.g. Khanmigo) | Socratic questions | Wait for the student to ask (help in only 17% of sessions with a mistake); work inside their own content, not the student's own notes or handwriting [TBD — team to verify current features] |
| **Open-source AI learning harnesses** (e.g. LearnHarness) | A strong teaching method: questions first to find what the learner knows, then one reasoning step at a time; a lasting knowledge graph of what was taught; free and runs on the learner's own computer | A separate chat app where the learner picks what to learn, not help on their own course notes or working; does not mark a student's written working line by line; no view for lecturers [TBD — team to verify current features] |
| **Human tutoring** | Personal, high quality | Costly; not available at 11 pm before a deadline |

**Our difference.** GUIDEAi is the only option we know of that, together: **marks the exact slip on
the student's own page**; **makes the student answer before it teaches**; **checks every result with
code**; **plans spaced review from the exam date**; and **tells the lecturer where notes lose
students**.

GUIDEAi's way of teaching a new idea (ask first, then teach one step at a time, then test it on a new
case) builds on the published design of LearnHarness, an open-source project; the code is our own. That
method is not our difference: LearnHarness is a general tool for any learner and any topic, while GUIDEAi
works inside one university course. It starts from the lecturer's notes and the student's own working;
code checks each step; it schedules reviews around the exam; and it shows the lecturer, anonymously,
which page of the notes loses the class.

[TBD — check this claim with a short search before submitting.]

## 4. If possible, present your POC or MVP

We have a working prototype (**v0.2**), built for **calculus (differentiation)**. Screenshots are in
the Annex.

- **Notes view (browser):** the student writes one step per line and presses Alt + Enter. GUIDEAi
  marks ticks, a "!", a ring around the wrong part and "follows from line N" notes.
- **Desktop overlay:** a shortcut reads the working in any app (a PDF, a note app, a photo) and draws
  the marks over it.
- **Five-step hint ladder**, with an answer guard that blocks any hint that would reveal the answer.
- **Mistake recognition:** it names 13 common differentiation mistakes, such as forgetting the chain
  rule. When a mistake matches none of them, it still finds and rings the first wrong line.
- **Evidence log:** every check and hint is recorded: problems solved, hint levels used, "wrong but
  sure" answers and the most common mistakes.
- **Quality:** 50 automated tests run on every change.

Next, the engine moves from calculus to circuits, and the rule engine gains the pretest, spaced review
and delayed mastery check.

## 5. A 100-word description of your project that can be shared publicly

GUIDEAi is an AI study buddy that helps students at the exact step where they are stuck, without
handing over the answer. It sits on their own lecture notes or handwritten working. It tests first,
teaches only missing foundations, each on a page with a worked example and then a question, and rings the first
slip in their working. It plans spaced review from the exam date, and code checks every result. For
lecturers, an anonymous class map shows which pages of their notes lose students. We start with
circuits and calculus at NTU.

## 6. A description of team members' roles and responsibilities

[TBD — fill in names, course/year, and one line on why each person fits the role.]

| Member | Role | Responsibilities |
|---|---|---|
| [Name] | Product lead | Owns the product design (the 43 screens); decides priorities; runs user interviews |
| [Name] | Engineering lead | Builds and tests the rule engine, checking engine, notes view and desktop overlay (using AI coding tools) |
| [Name] | Pilot and research lead | Recruits pilot students; works with the course lecturer/TA; handles consent and data rules; pre-registers and reports results |
| [Name] | Business and finance lead | Manages the grant budget; studies competitors; plans what happens after year 1 |
| [Advisor, if any] | Subject advisor (e.g. EE2001 lecturer or TA) | Checks the circuits concept map and questions; writes or sources the independent exam; helps run the pilot |

## 7. One-year project timeline with clearly indicated milestones

Spaced review and delayed checks have the strongest evidence, so they come first; visuals come last.

| Month | Milestone | What is delivered |
|---|---|---|
| 0 (done) | **Prototype v0.2** | Calculus checker, hint ladder, notes view, desktop overlay |
| 1–2 | **M1: Circuits core loop** | Circuits checker; rule engine (pretest, earned answers, short chunks); spaced, mixed review; delayed mastery check; 30–60 concept map checked by the lecturer/TA |
| 3–4 | **M2: Stepping back + lectures** | Lesson map for missing foundations; step-back questions on lecture PDFs; hold-to-ask voice |
| 5–6 | **M3: Pilot 1 + lecturer view** | Pilot with [TBD: 20–40] students; anonymous class gap map |
| 7–8 | **M4: Learning features** | Buddy that fades; welcome-back warm-up; past-paper question decoder. Each stays only if an A/B test shows it helps |
| 9–10 | **M5: Visuals + exam features** | Redraw-and-predict figures; exam triage planner |
| 11–12 | **M6: Pilot 2 + results** | Larger pilot over a full lecture block; results report; year-2 plan |

**How we measure.** The main outcome is an **unaided exam at least 4 weeks after teaching**,
written by someone outside the team, against a strong baseline (the same material with flashcards and
worked solutions), with the analysis pre-registered. We also track minutes of active recall per week
and the share of planned sessions done. Pilot 1 only tests use and reliability: detecting a 0.3 SD
gain needs about 175 students per group. A realistic target is +0.1 to +0.3 SD.

## 8. Provide a detailed breakdown for the grant usage (up to S$5,000)

[TBD — replace every amount with a real quote. The total must not exceed S$5,000.]

| Item | Purpose | Amount (S$) |
|---|---|---|
| AI services (screen reading, voice-to-text) | Reading students' working and spoken questions during development and both pilots | [TBD] |
| Cloud hosting and database | Running GUIDEAi for pilot students and storing anonymous evidence securely | [TBD] |
| Pilot participant incentives | Thanking students for pilot sessions, the delayed exam and interviews (e.g. vouchers) | [TBD] |
| User testing and interviews | Recruitment and session costs for Phase 0 and both pilots | [TBD] |
| Independent exam | Writing and marking the delayed exam by someone outside the team | [TBD] |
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
- Annex C: "AI tutor design — hardened version": the pre-mortem, decision rules, student model, guardrails and evaluation plan behind this proposal, with the evidence for each.
