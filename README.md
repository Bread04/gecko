# GUIDEAi prototype v0.1: differentiation tutor

GUIDEAi checks a student's differentiation working line by line. It finds the
**first** wrong step, names the mistake, and gives the **smallest hint** that
helps. It never gives the final answer.

The same engine runs in two forms:

- **Web app**: in any browser. Use it for student tests and demos.
- **Overlay**: a small floating buddy that stays on top of your notes. A
  shortcut captures the screen, reads the working and circles the wrong line.

## Start it

You need **Python 3.10+**. The overlay also needs **Node.js 18+**.

| What | Mac / Linux | Windows |
|---|---|---|
| Web app | `./start-web.sh`, then open http://localhost:8787 | double-click `start-web.bat`, then open http://localhost:8787 |
| Overlay | `./start-overlay.sh` | double-click `start-overlay.bat` |

The first start takes a minute or two, because it installs the packages.

### Reading photos and screens (optional)

Typed working needs no API key. To read a photo or a screen capture, set an
Anthropic API key before you start:

```bash
export ANTHROPIC_API_KEY=sk-ant-...          # Mac / Linux
set ANTHROPIC_API_KEY=sk-ant-...             # Windows (cmd)
```

Claude only *copies* the working (mistakes included) and says where each line
is on screen. **SymPy does all the checking**, so a wrong AI judgement can't
reach the student. You can change the model with `GUIDEAI_MODEL`
(default: `claude-sonnet-5-5`).

## Overlay controls

| Action | Keys |
|---|---|
| Check my screen (capture, read, check, circle the wrong line) | **Ctrl/Cmd + Shift + Space** |
| Show or hide the buddy | **Ctrl/Cmd + Shift + G** |
| Speak hints aloud, quit | tray / menu-bar icon |

On macOS, allow **Screen Recording** for the app the first time
(System Settings → Privacy & Security). The screen is captured only when you
press the shortcut.

## How a session works

1. Pick a problem (15 starters in 9 families) or type your own, e.g. `y = x^3 cos(2x)`.
2. Write one step per line. Named parts work: `u = x^2`, `u' = 2x`, `dy/dx = u'v + uv'`.
3. Say how sure you are, then press **Check my working**.
4. Each line gets a mark: ✓ right, ✗ first error, ↪ only follows from an
   earlier mistake (fix that one first), ? couldn't read.
5. **Get a hint** gives one level at a time:

| Level | Hint | Example (forgot the chain rule on sin 3x) |
|---|---|---|
| 1 | Where to look | "Look at line 4. The slip is in how you handled sin(3x)." |
| 2 | Which idea | The chain rule, in general form |
| 3 | A question | "The inside is 3x. What must you multiply by?" |
| 4 | A similar example | The same rule worked on cos(5x) |
| 5 | Fill the gaps | cos(3x) × ( ? ) |

6. When it's solved, **Try a similar one** gives a new problem with the same
   rule but different numbers (a retest).

## What the engine recognises

The engine differentiates rule by rule, as a student would, and it can inject
one typical mistake at any point. If the student's wrong line equals one of
these results, GUIDEAi knows which mistake it was and where it happened:

chain rule forgotten · log without the inner derivative · product rule as a
product of derivatives · product rule with a missing term · quotient rule
terms swapped · quotient rule bottom not squared · top and bottom
differentiated separately · power not reduced · power not brought down ·
trig sign error · a^x without ln a · power rule used on e^x · line is still
the original function.

If no pattern matches, it still finds the first wrong line. It just doesn't
name the mistake.

**Answer guard:** before a hint is shown, every piece of maths in it is read
and compared with the final derivative and with the correct result of the
wrong step. If any piece matches, the hint is replaced.

## Evidence for the pilot and the grant

Every check and hint is saved to `backend/data/sessions.jsonl`. The
**Progress** button and `GET /api/evidence` show the KPIs from the proposal:

- problems tried and solved
- problems solved with hint level 2 or less (independent completion)
- average highest hint level (hint dependency)
- "wrong but sure" count (the strongest sign of a misconception)
- most common mistakes

Tick **Engine details** in the top bar to see what the engine found. This is
for you while testing; keep it off for students, because it names the mistake
before they've asked for hints.

## Tests

```bash
cd backend && python -m pytest -q          # 47 tests
cd overlay && npm run selftest             # drives the real windows and saves screenshots (Linux: use xvfb-run)
```

Add your classmates' real wrong working to `CASES` in
`backend/tests/test_engine.py`. That's the fastest way to see where the
engine is weak.

## Project layout

```
backend/guideai/
  parse.py      typed line -> maths (handles 2xsin(3x), sin^2 x, u', du/dx ...)
  buggy.py      rule-by-rule differentiator that can inject one known mistake
  checker.py    first wrong line, carried-forward errors, mistake name
  hints.py      5-level hint ladder + answer guard
  ai.py         optional: Claude reads a photo/screen into lines + positions
  problems.py   starter bank and "similar problem" generator
  evidence.py   session log and KPI summary
  server.py     FastAPI: /api/check, /api/hint, /api/transcribe, /api/evidence
web/            the app (also the overlay's compact layout: /?mode=overlay)
overlay/        Electron: floating buddy, tray, shortcuts, screen capture, pointer ring
```

## Not in v0.1 yet

- Hold-to-talk voice questions. The shortcut captures the screen, but you
  can't speak to it yet.
- Topics beyond differentiation (integration, DC circuits).
- The learning record and spaced review (FSRS) from the spec.
- Hint wording written by AI. Hints come from tested templates for now, which
  keeps them safe.
- Student accounts. The engine runs on one computer, with no cloud.
