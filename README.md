# Gecko

![tests](https://github.com/Bread04/Gecko/actions/workflows/tests.yml/badge.svg)

**Gecko** (working name in the code: GUIDEAi) is an AI study buddy. This is prototype v0.2, a differentiation tutor.

GUIDEAi checks a student's differentiation working line by line, **on the
student's own page**. It ticks the right lines, circles the slip, notes which
later lines only follow from it, and asks one small question in a dark bubble
beside the work. It never writes the answer.

This version follows the "GUIDEAi first screens" design canvas (screens 8, 9,
22, 23 for the notes page; 37–43 for the desktop overlay).

There are two ways in, and both use the same engine:

- **Notes view** (browser): a lined notes page. The student writes each step in
  handwriting style, and GUIDEAi marks it in place.
- **Overlay** (desktop): there's no app window. A shortcut captures the screen,
  reads the working in *any* app (a PDF, Goodnotes, OneNote, a photo), and
  draws the ticks, the ring and the bubble over it. Clicks pass straight through
  to your own apps.

## Start it

You need **Python 3.10+**. The overlay also needs **Node.js 18+**.

| What | Mac / Linux | Windows |
|---|---|---|
| Notes view | `./start-web.sh`, then open http://localhost:8787 | double-click `start-web.bat` (it finds Python, including Anaconda, and opens the browser for you) |
| Overlay | `./start-overlay.sh` | double-click `start-overlay.bat` |

The first start takes a minute or two, because it installs the packages.

### Reading the screen (overlay only)

The notes view needs no key. For the overlay to read your screen, Gecko needs
**one** AI key: **DeepSeek** or **Anthropic**.

1. In the `backend` folder, copy `.env.example` and rename the copy to `.env`.
2. Open `.env` in Notepad and paste your key after the `=`:
   ```
   DEEPSEEK_API_KEY=sk-...
   ```
3. Start Gecko again.

| Key | Model used | Notes |
|---|---|---|
| `DEEPSEEK_API_KEY` | `deepseek-flash` | DeepSeek's main model, which reads images. Very cheap. |
| `ANTHROPIC_API_KEY` | `claude-sonnet-5-5` | Used first if both keys are set. |

You can change the model with `GUIDEAI_MODEL`, or choose between two keys with
`GUIDEAI_PROVIDER=deepseek`. A `.env` at the repo root also works (`backend/.env`
wins if both set the same key). The `.env` file is never uploaded to GitHub.

The AI only *copies* the working (mistakes included) and says where each line
sits on screen. **SymPy does all the checking**, so a wrong AI judgement can't
reach the student.

## Using the notes view

1. Pick a question from the breadcrumb (**Notes / Calculus · Differentiation · Q2 ▾**),
   or type your own there.
2. Write one step per line, and press **Enter** for the next line. Named parts
   work: `u = x^2`, `u' = 2x`, `dy/dx = u'v + uv'`.
3. Press **Alt + Enter** (or click the blue dot) to ask GUIDEAi to check.
4. The marks appear on the page:
   - a green tick for each right step
   - a blue **!** on the first slip, with a ring around the exact wrong part
     (or a dashed ring where a term is missing)
   - grey lines with "Lines 5–6 follow from line 4": good maths that only
     carries the slip forward
5. The bubble asks one question about the slip. Then choose:
   - **I'll fix it**: edit the line, or cross it out with **Ctrl + D** and write it
     again below. GUIDEAi re-checks by itself when you pause.
   - **Hint**: opens the hint card, one step at a time.
   - **Show me**: jumps to *Show the slip*.
6. When every line checks out, it says "All lines check out · no hints used
   after the first nudge", and offers **New problem / Done for now**.

Margin notes are fine: anything after `<-` or `←` on a line is ignored, e.g.
`v' = cos(3x)  <- forgot the 3!`.

Stuck at the start? Write `???` or "not sure where to start" and check.
GUIDEAi asks what shape the function is before any maths.

### The hint card

| Hint | Name | Example (forgot the chain rule on sin 3x) |
|---|---|---|
| — | first nudge (free, in the bubble) | "Line 4: when you differentiated sin(3x), the inside is 3x. What does the chain rule tell you to multiply by?" |
| 1 | Question | A step-back question with choices: "…the chain rule says you: multiply / add / are done" |
| 2 | Principle | The chain rule in general form |
| 3 | Show the slip | The ring pulses, and a frame with a blank: cos(3x) × ( ? ) |
| 4 | Visual hint | A graph with a slider: the real slope against the slope your line gives |
| 5 | Similar example | The same rule worked on cos(5x) |

**Final answer never shown.** Before any hint, choice or nudge is shown, every
piece of maths in it is compared with the final derivative and with the
correct result of the wrong step. If any piece matches, it is replaced.

## Using the overlay

| Action | Keys |
|---|---|
| Check my screen (capture, read, mark) | **Ctrl/Cmd + Shift + Space** (or click the tray icon) |
| Clear the marks | **Ctrl/Cmd + Shift + G** |
| Open the notes view, speak hints, quit | tray / menu-bar icon |

A small status pill in the top-right corner shows what GUIDEAi is doing. The
screen is captured only when you press the shortcut, and GUIDEAi hides its own
marks while it captures. If the question isn't visible on screen, the bubble
asks you to type it. On macOS, allow **Screen Recording** the first time
(System Settings → Privacy & Security).

## What the engine recognises

chain rule forgotten · log without the inner derivative · product rule as a
product of derivatives · product rule with a missing term · quotient rule
terms swapped · quotient rule bottom not squared · top and bottom
differentiated separately · power not reduced · power not brought down ·
trig sign error · a^x without ln a · power rule used on e^x · line is still
the original function.

If no pattern matches, it still finds the first wrong line and circles it. It
just doesn't name the mistake.

## Evidence for the pilot and the grant

Every check and hint is saved to `backend/data/sessions.jsonl`. **Done for now**
shows the student their session. `GET /api/evidence` gives the KPIs from the
proposal:

- problems tried and solved
- problems solved with hint level 2 or less
- average highest hint level
- "wrong but sure" count
- most common mistakes

Add `?debug=1` to the notes URL to print the engine's mistake name in the
browser console while you test.

## Tests

```bash
cd backend && python -m pytest -q        # 54 tests
```

The overlay self-test opens a stand-in PDF reader with handwritten working,
pretends to read it, presses the shortcut and saves screenshots to
`overlay/selftest-out/`:

```bash
# terminal 1
cd backend && GUIDEAI_DEMO_TRANSCRIPT=/tmp/demo.json python -m uvicorn guideai.server:app --port 8787
# terminal 2 (Linux: prefix with xvfb-run -a)
cd overlay && GUIDEAI_SELFTEST=1 GUIDEAI_DEMO_TRANSCRIPT=/tmp/demo.json npx electron . --no-sandbox
```

Add your classmates' real wrong working to `CASES` in
`backend/tests/test_engine.py`. That's the fastest way to find where the engine
is weak.

## Project layout

```
backend/guideai/
  parse.py      typed line -> maths (2xsin(3x), sin^2 x, u', du/dx, margin notes)
  buggy.py      rule-by-rule differentiator that can inject one known mistake
  checker.py    first slip, the exact part to circle, carried-forward lines
  hints.py      first nudge, 5-step hint card, step-back choices, visual data, answer guard
  ai.py         optional: DeepSeek reads a screen capture into lines + positions
  problems.py   starter bank and "similar problem" generator
  evidence.py   session log and KPI summary
  server.py     FastAPI: /api/check, /api/hint, /api/transcribe, /api/graph, /api/evidence
web/
  buddy.css/js  the dot, bubble, hint card, ring and ticks (shared)
  index.html, notes.css, notes.js     the notes view
  overlay.html, overlay.js            the screen layer the overlay loads
overlay/        Electron: transparent click-through layer, tray, shortcuts, screen capture
```

## Not in v0.2 yet

- Hold-to-talk voice and "or just say it". The shortcut captures the screen,
  but you can't speak to GUIDEAi yet.
- Lecture-reading mode (screens 1–3: stepping back through a lecture PDF), the
  fading buddy, the class gap map, triage and explainer modes.
- Topics beyond differentiation. The screens use circuits; the engine is
  calculus for now.
- Rings around part of a line in the overlay. On screen, it rings the whole
  line, because the screen reading gives one position per line.
- Student accounts and cloud hosting. It runs on one computer.
