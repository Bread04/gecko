# Competitors to Gecko, late 2026

Research for issue #4 (proposal §3). Searched 2026-12-04. Sources are first-party help pages and
announcements where possible. Prices marked "3rd-party" come from review or aggregator sites and
should be checked on the vendor's page before the proposal is submitted.

## The four tests

The proposal's claim is that Gecko is the only option that does all four:

1. **Own page**: works on the student's own material, in any app on screen.
2. **Marks the exact slip**: checks working line by line, not just the final answer.
3. **Never gives the answer**: a hard rule, not a default the student can switch off.
4. **Tells the lecturer**: reports where students get stuck.

## Comparison

| Alternative | 1. Own page / any app | 2. Line-by-line slip | 3. Never gives answer | 4. Tells lecturer | Price |
|---|---|---|---|---|---|
| **ChatGPT + study mode** (OpenAI) | Partly. Uploads/photos work. Desktop "Computer Use" can see allowed apps, but it is an opt-in plugin for Work/Codex, not study mode | Only if asked; no structured check | No. Help page: study mode "may sometimes provide a direct answer"; students can turn it off (admins can force it on in some Edu/K-12 workspaces) | No. ChatGPT for Teachers is teacher-only; "student features may come later" | Free; Go US$8/mo; Plus US$20/mo |
| **Gemini Guided Learning** (Google) | Partly. Uploads; Gemini Live in Chrome can share browser tabs (not other apps) | Step-by-step, but not a check of the student's own written working | Mostly. A mode, prompt-based; in Classroom assignments the student is locked in it | **Yes, since Nov 2026**: Classroom shows AI insight summaries per class and per student, plus chat transcripts | Free (consumer); free in Workspace for Education editions |
| **Claude learning mode** (Anthropic) | Uploads only, in Claude's window | Only if asked | No. A style the student can switch off | No | Free; Pro ~US$20/mo; Claude for Education via institutions |
| **Khanmigo** (Khan Academy) | No. Built around Khan Academy content | Partly, on Khan exercises | Yes, Socratic by design | Yes. Teachers get student work summaries; districts get school data | Learners/families US$4/mo or US$44/yr; teachers free; districts by quote |
| **Photomath** (Google) | Photo of a problem, in its own app | No. Shows the model solution, not the student's slip | No. Gives the answer and steps | No | Free basic (incl. steps); Plus US$9.99/mo or US$69.99/yr (3rd-party) |
| **Symbolab** | Typed/photo problem, in its own app | Partly ("solution verification", practice feedback) | No | No | Pro ~US$6.99/mo or US$29.99/yr (3rd-party; figures vary) |
| **Snorkl** | No. Student works on Snorkl's whiteboard, on teacher-set tasks | **Yes**: AI feedback on the student's written/recorded reasoning | Yes, feedback not solutions | **Yes**: class insights, common mistakes | Free and paid school tiers |
| **EdLight / MathGPT.ai graders** | No. Teacher uploads assigned work | Yes, misconception per student | N/A (grading, after the fact) | Yes, class dashboards | School/institution pricing |
| **Screen-aware assistants**: Copilot Vision (Windows), Clicky, Encephlo, DeskProf | **Yes**, see the screen or chosen apps | No structured check | No (general assistants; no hard rule) | No | Copilot free on Windows (not for Entra/school accounts); others small/indie |
| **Status quo**: notes, friends, office hours, human tutors | Yes | Yes (human) | Varies | Only if the student speaks up | Free to costly |

## Verdict

**The claim still holds, but narrowly, and one part is no longer unique.** No product found does
all four. But:

- **"Tells the lecturer" is no longer ours alone.** Google's Guided Learning in Classroom (Nov 2026)
  gives teachers class- and student-level insight summaries and transcripts, free in Workspace for
  Education. Khanmigo, Snorkl and EdLight also report to teachers. Gemini + Classroom is now the
  closest competitor (tests 3 and 4, and partly 1). Its gaps are that it does not live on the
  student's whole screen and does not check the student's own working line by line.
- **"Never gives the answer" is mostly a soft mode elsewhere.** ChatGPT study mode, Claude learning
  mode and Gemini Guided Learning are prompt-based modes the student can leave (except where an
  admin locks them). Gecko's real edge is that **code checks every hint before it is shown**; say
  that, not just "never gives the answer".
- **"Own page, any app" is no longer rare** (Copilot Vision, ChatGPT Computer Use, Gemini in Chrome,
  indie overlays), but none of these pair screen access with a no-answer rule or teacher reporting.
- **"Marks the exact slip"** exists in teacher-assigned tools (Snorkl, EdLight, research systems
  such as MathMistake Checker), not in a tool on the student's own screen. Research also shows
  models are worse at checking *wrong* working than right working, so this is a claim to back with
  Gecko's eval results.

Suggested rewording for §3: *"No product we found combines all four. The nearest, Google's Guided
Learning in Classroom, reports to teachers and avoids answers, but only inside Gemini and without
checking the student's own working line by line."* Also update the table: add Gemini Guided
Learning in Classroom and Snorkl, and replace the Khanmigo "[TBD]".

## Sources

- ChatGPT study mode help: https://help.openai.com/en/articles/11780217
- ChatGPT study mode launch: https://openai.com/index/chatgpt-study-mode/
- ChatGPT Computer Use (desktop): https://learn.chatgpt.com/docs/computer-use
- ChatGPT for Teachers FAQ: https://help.openai.com/en/articles/12844995-chatgpt-for-teachers-faq
- ChatGPT pricing: https://chatgpt.com/pricing ; Go launch: https://openai.com/index/introducing-chatgpt-go
- Gemini Guided Learning launch: https://blog.google/outreach-initiatives/education/guided-learning/
- Guided Learning in Classroom (Nov 2026): https://workspaceupdates.googleblog.com/2026/11/educators-can-now-add-guided-learning-to-assignments-in-Google-Classroom-to-help-students-get-extra-support.html
- Google ISTE 2026 educator updates: https://blog.google/products-and-platforms/products/education/iste-2026-educator-updates/
- Gemini Live in Chrome: https://support.google.com/chrome/answer/16363185
- Claude for Education / learning mode: https://www.anthropic.com/news/introducing-claude-for-education ; https://www.engadget.com/ai/anthropic-brings-claudes-learning-mode-to-regular-users-and-devs-170018471/
- Khanmigo pricing: https://khanmigo.ai/pricing
- Photomath Plus: https://support.google.com/photomath/answer/14330572 ; pricing (3rd-party): https://www.myengineeringbuddy.com/blog/photomath-reviews-alternatives-pricing-offerings/
- Symbolab pricing (3rd-party): https://www.myengineeringbuddy.com/blog/symbolab-math-solver-reviews-alternatives-pricing/
- Snorkl: https://help.snorkl.app/en/articles/12615061-what-is-snorkl ; https://avidopenaccess.org/resource/snorkl-for-automated-ai-generated-student-feedback
- EdLight (Bellwether, Jan 2026): https://bellwether.org/wp-content/uploads/2025/12/BuiltForLearning_4_Bellwether_January2026.pdf
- MathMistake Checker: https://arxiv.org/pdf/2503.04291.pdf ; error-checking weaker on wrong work: https://arxiv.org/abs/2605.19043
- Copilot Vision: https://support.microsoft.com/en-us/topic/3c67686f-fa97-40f6-8a3e-0e45265d425f
- Screen-aware indie tools: https://github.com/Bitshank-2338/clicky-windows ; https://chromewebstore.google.com/detail/ciccngpjhngeilhlphmcmbpanohbefdn ; https://www.producthunt.com/products/deskprof
