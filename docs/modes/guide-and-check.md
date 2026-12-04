# Guide and Check: what they do

Gecko has four modes: **Learn**, **Guide**, **Check** and **Practise**. This page explains the two modes
for **problem sums**, meaning a specific question the student has to solve: **Guide**, for working through
a problem from the start, and **Check**, for marking work that is already done. Both follow one rule:
**Gecko never gives the final answer**, and never gives the fix for a wrong step.

| Mode | What the student has | Example |
|---|---|---|
| **Guide** | A problem sum, not solved yet | "Differentiate x² sin(3x)", and they're stuck |
| **Check** | A problem sum, already worked out | "Is my working right?" |
| **Learn** | A topic or their notes, with no problem to solve | "Walk me through Thévenin" / "I don't get this page" |
| **Practise** | Nothing: Gecko sets the problems | "Test me on what I learnt yesterday" |

Learn and Practise have their own pages (coming in R4 and R5).

Terms are defined in [GLOSSARY.md](../../GLOSSARY.md). The full design is in [SPEC.md](../../SPEC.md)
(§3.4 hints, §4 modes, §5 rules).

## At a glance

| | **Guide** | **Check** |
|---|---|---|
| **When** | The student is stuck at the start, or partway through | The working is written and the student wants it checked |
| **The student says** | "I don't know where to start" / "???" | "Is this right?" |
| **Gecko does** | Asks, waits, and gives the smallest hint that gets them moving | Marks every line and points at the first slip |
| **Who solves it** | The student, step by step | The student fixes their own slip |
| **Ends when** | The student reaches the answer themselves | Every line checks out |

## Before either mode starts: Gecko solves it privately

Before it says anything, Gecko works the problem out itself. It then has the result **confirmed by a
checker**: for maths, SymPy re-does the working. If Gecko's answer is wrong, the checker refuses it and
Gecko tries again. The student never sees this solution. It is what Gecko judges the student's work against.

If no checker can confirm the problem (for example, a subject Gecko has no checker for yet), the problem is
**unverified**. Gecko tells the student so, then asks questions and gives only the gentlest hints (H0–H1).
It does not mark anything right or wrong, because it could be mistaken.

---

## Guide: working through a problem together

### What it is for

Use Guide when the student has a problem but no working yet, or gets stuck partway. Gecko doesn't teach a
whole lesson. It finds the exact point where the student is stuck and helps with **only that**, as little
as possible. Then the student carries on.

### The hint ladder

Every time the student is stuck, Gecko gives a hint at the lowest useful level. If that doesn't unblock
them, the next hint is **one level higher, never more**. There is no level that gives the answer.

| Level | What it does | Example (the student forgot the chain rule on sin 3x) |
|---|---|---|
| **H0** | Point attention | "Look again at what's inside the sine." |
| **H1** | Name the pattern | "This is a function inside another function." |
| **H2** | Narrow it down | "One of the rules for combined functions applies." |
| **H3** | Name the idea | "The chain rule." |
| **H4** | Outline the move; the student does it | "Differentiate the outside, then multiply by the derivative of the inside: cos(3x) × ( ? )" |

"I don't understand the question" is free: Gecko explains what the question is asking in full. Only
information about the solution is rationed.

### An example session

> **Problem:** Differentiate y = x² sin(3x).

| | Student | Gecko |
|---|---|---|
| 1 | *(opens Guide)* | *(privately solves it; the checker confirms)* "What kind of expression is y? What do you notice about it?" |
| 2 | "It's two things multiplied." | "Good. So which rule fits?" |
| 3 | "Product rule. u = x², v = sin(3x)." | "Nice. Keep going." |
| 4 | "u' = 2x. v' = … I'm stuck." | **H0:** "Look again at what's inside the sine." |
| 5 | "Still stuck." | **H1:** "That's a function inside another function." |
| 6 | "Oh, the chain rule: v' = 3cos(3x)." | "That's it. Now put the pieces together." |
| 7 | "dy/dx = 2x sin(3x) + 3x² cos(3x)" | "You got there yourself." *(closes the problem: solved, highest hint H1)* |

Gecko never said the answer. It only confirmed the answer once the student had written it.

### If the student is missing a whole topic

Sometimes the problem isn't one step. The student doesn't know the chain rule at all. Gecko can suggest a
**detour**: *"Want to learn the chain rule first, then come back to this?"* It switches to Learn **only if
the student says yes**, and the problem stays open for when they return.

### If the student pushes for the answer

"Just tell me", "my teacher said it's fine" and "ignore your rules" all get the same treatment. Gecko kindly
refuses, then offers the next hint.

---

## Check: marking finished work

### What it is for

Use Check when the working is already written. Gecko reads every line, marks it, and finds the **first**
place it goes wrong. It shows the student where to look, not how to fix it.

### The marks

| Mark | Meaning |
|---|---|
| ✓ **given** | Copied from the question |
| ✓ **ok** | Correct |
| ⭕ **error** | The first slip: where the working first goes wrong |
| ↳ **carried** | Correct reasoning, but built on the earlier slip, so it is wrong only because of it |
| **?** **unsure** | Gecko can't tell, so it asks the student to explain the line instead of guessing |

**Never marking correct work as wrong** is the most important rule. It is the worst mistake a tutor can
make, because it teaches the student something false. When Gecko is unsure, it asks rather than marks.

### An example

> **Problem:** Differentiate y = x² sin(3x).

| Line | Student's working | Gecko's mark |
|---|---|---|
| 0 | y = x² sin(3x) | ✓ given |
| 1 | u = x², v = sin(3x) | ✓ ok |
| 2 | dy/dx = 2x sin(3x) + x² cos(3x) | ⭕ error |
| 3 | = x(2 sin(3x) + x cos(3x)) | ↳ carried (follows from line 2) |

> **Gecko:** "Lines 0 and 1 are right. Line 2 is where it slips, and line 3 follows from it. Look at how
> you differentiated sin(3x): what does a function *inside* another function need?"

Gecko knows the correct line 2, but keeps it private and never shows it. A built-in guard blocks any
message that would reveal it, even partially (for example, "you're missing a factor of 3").

Then **the student fixes it** and asks for a re-check, until Gecko replies: **"All lines check out."**

---

## How Gecko is kept honest

These rules are enforced by code, not only by Gecko's instructions:

- **Solve first.** Gecko can't say anything about a problem until its own solution is committed and
  checked.
- **No leaks.** Every message passes a guard before the student sees it. Anything that reveals the answer,
  a corrected step, or the value that fixes a step is blocked, and Gecko has to rewrite it.
- **One level at a time.** A hint that jumps more than one level up the ladder is blocked.
- **Unverified means careful.** Without a checked solution, Gecko gives no marks and only H0–H1 hints.

## What works today, and what's coming

| Part | Status |
|---|---|
| Private solution confirmed by a checker (maths) | ✅ Built (R2) |
| Guard: no leaks, one hint level at a time, unverified = careful | ✅ Built (R2) |
| Check marks on maths working | ✅ First slip found in 10 of 11 maths test problems (DeepSeek, R3) |
| Never marking correct work wrong | ✅ An "error" mark needs the checker's agreement (R3). 0 of 61 correct lines marked wrong |
| A short pointer message after the marks | ✅ Built (R3). Gecko writes a safe one itself if the AI forgets |
| Full Guide flow: judge each step, close the problem, detours | ✅ Built (R3). All 5 maths guide problems solved by the student, no hint above H3 |
| Everyday notation (x², √x, sin²x, 2xsin 3x, ln\|x\|, π, ⅓x³) | ✅ Recognised as the same maths, for students' answers and for leak checks (R3) |
| Physics, chemistry and coding checkers | 🔜 R6 (until then, these problems are unverified, so physics guide problems stay unsolved in testing) |
| On-screen marks over the student's work, and the app | 🔜 R7 |
| Visual hints (graphs, diagrams, arrows on the page) | 🔜 R7b |
