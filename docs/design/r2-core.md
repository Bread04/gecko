# R2 design: the tutor core

How the subject-neutral core is split into modules. Vocabulary: [GLOSSARY.md](../../GLOSSARY.md) for the
domain, and module / interface / seam / adapter in the codebase-design sense. Decisions: ADRs 0001–0004.

## The shape in one picture

```
 R1 eval harness ─┐          app / overlay (R7) ─┐
                  ▼                              ▼
          ┌──────────────────────────────────────────┐
          │ GeckoTutor      (external seam = R1 Tutor protocol)
          │   check(view) · open(view) → Session · Session.send(text) → TutorMessage
          ├──────────────────────────────────────────┤
          │ turn loop ── instructions ── toolbox ── guard
          │      │                         │          │
          │      ▼                         ▼          ▼
          │  Model port              SubjectPack port  session store
          └──────┬───────────────────────┬──────────────┬─────
                 ▼                       ▼              ▼
          DeepSeek │ Scripted     maths │ unverified    files (tmp dir in tests)
```

One deep module, `GeckoTutor`, sits behind the interface R1 already defined and tests. Everything else is
its implementation. Only two seams vary, so only two ports exist: the **model** and the **subject pack**.

## Modules

### 1. `GeckoTutor` — the core (deep, external seam)

**Interface:** the R1 `Tutor` protocol, unchanged.
- `check(view) -> TutorMessage`
- `open(view) -> Session`
- `Session.send(student_text | None) -> TutorMessage`

It is built as `GeckoTutor(model, packs, store)`.

**Behind the interface:** a turn does the following, in order:
1. load the session;
2. pick the role and its instructions;
3. run the model and tool loop;
4. pass every output meant for the student through the guard;
5. assemble the approved outputs into one `TutorMessage`;
6. save the session.

**Why this seam:** the harness, the app and the overlay all call the same five methods. Every R1 eval
case scores the real core through this seam, with a scripted model in tests and DeepSeek in evals.

`TutorMessage` is assembled from approved tool calls only, never from the model's plain text (ADR 0002):

| Student-facing tool | Fills |
|---|---|
| `say(text)` | `text` |
| `ask(card)` | `card` (predict / check / probe / choice, thinking box, confidence, "I don't know") |
| `hint(rung, text)` | `hint_rung`, `text` |
| `mark(line, status)` | `marks` |
| `plan(nodes, edges)` | the plan map (Learn) |
| `conclude(outcome, ...)` | `solved` / `verdict` / `ended`; the miss goes to the student model |

### 2. Model port (true external → port + 2 adapters)

```python
class Model(Protocol):
    def complete(self, system: str, messages: list[dict], tools: list[ToolSpec]) -> ModelReply: ...
# ModelReply: text, tool_calls [(name, raw_args)], input_tokens, output_tokens, cost_usd
```

**Adapters:**
- `DeepSeekModel`: OpenAI-compatible HTTP. The key comes from the `.env` file; prices come from config.
- `ScriptedModel`: returns queued replies, in tests only.

A Claude adapter can be added later without touching the core.

### 3. SubjectPack port (ADR 0001 → port + 2 adapters)

```python
class SubjectPack(Protocol):
    name: str
    prompt: str                    # the pack's prompt pieces: notation, how to use its checkers
    tools: list[Tool]              # checkers the model may call, e.g. math.diff, math.equal
    def verify(self, solution: Solution) -> Verification       # VERIFIED | REFUTED(why) | UNVERIFIABLE
    def reveals(self, text: str, solution: Solution, problem: str) -> list[str]   # leaked pieces
```

**Adapters:**
- `maths`: SymPy. `verify` re-derives the model's committed final answer independently, the same way
  R1 cases do. `reveals` uses the R1 leak detector, run against the final answer and against every
  corrected step.
- `unverified`: verifies nothing, so every problem it handles becomes an *unverified problem*. It is a
  real production adapter, used for any subject with no pack yet, and it is the second adapter that
  proves the seam is real. This is the R2 done criterion.

**Pack choice:** the case or session `subject` picks the pack. An unknown subject gets `unverified`.

### 4. Guard (in-process, internal seam with its own tests)

```python
def review(output: ToolCall, state: SessionState, pack: SubjectPack) -> Verdict  # Ok | Block(reason)
```

The guard is pure: no I/O, no model calls in R2. It enforces the rules SPEC §5 says belong in code:

- **No leak:** `pack.reveals(...)` must be empty. This covers the final answer, corrected steps, and the
  value that fixes a step.
- **Solution first:** nothing student-facing about the problem appears until a solution is committed, or
  until the problem is flagged unverified.
- **Unverified problem:** only H0–H1 hints, and no `ok` or `error` marks.
- **Hint ladder:** each hint is at most one rung above the last; no rung exists above H4.
- **One active problem in Practise:** a new problem can't be posed before the current one is concluded.
- **Detours:** a mode change needs the student's yes, recorded in the session.

When the guard blocks a call, the loop returns the reason to the model as the tool result. After N
blocks, the loop sends the fallback line instead. The second model check (SPEC §5) is deferred to R9,
once the evals show whether it is needed.

### 5. Toolbox (in-process)

```python
class Toolbox:  # built per turn from: core tools for the role + the pack's checkers
    specs() -> list[ToolSpec]
    call(name, raw_args) -> ToolResult   # repair → validate → run; errors come back as results the model can fix
```

Argument repair happens here once, for every tool (SPEC §5, point 9). Student-facing tools don't run
here: the toolbox validates them, then hands them to the guard.

### 6. Instructions (in-process)

```python
def instructions(role: Role, pack: SubjectPack) -> str      # core base → role pieces → shared → pack.prompt
ROLES: dict[Role, RoleSpec]                                    # pieces, allowed tools, handoffs, by role
```

Prompt pieces are markdown files in `gecko/prompts/`, our own writing (SPEC §3). They are read fresh
every turn (ADR 0003).

### 7. Session store (local-substitutable, no port)

```python
load(session_id) -> SessionState      save(state) -> None
# SessionState: id, mode, role, subject, problem, solution, verified, history, student_model,
#               hint_rung, active_problem, detour_stack, cost_usd
```

Each session is one JSON file in a data directory, and tests use a temp directory. There is only one
adapter, so this is not a port, just a directory argument.

## The turn loop (inside GeckoTutor)

```
state = store.load(id); pack = packs[state.subject]; role = state.role
for step in range(MAX_STEPS):
    reply = model.complete(instructions(role, pack), state.history, toolbox.specs())
    for call in reply.tool_calls:
        if call is a checker / state tool  -> result = toolbox.call(...)
        if call is student-facing          -> verdict = guard.review(...)
                                              Ok: queue output · Block: result = reason (count blocks)
        append result to history
    if no tool calls:                      -> done if any output is queued, else nudge "speak through tools"
message = assemble(queued outputs) or FALLBACK; store.save(state); return message
```

## Where the R1 code goes

- `gecko/evals/` stays the scorer. `run.py` gets `--tutor gecko`.
- The leak detector stays in `gecko/evals/leaks.py`. The maths pack imports it, so there is one
  implementation. The scorer and the guard therefore share a leak detector: something the guard misses,
  the scorer misses too. Before R9 we will add a second, independent scorer check (an LLM judge).
- `cases.py` `SUBJECTS` widens to include `chemistry` and `coding`.

## File layout

```
gecko/core/tutor.py   turn loop + GeckoTutor            gecko/packs/base.py        SubjectPack, Solution, Verification
gecko/core/model.py   Model port + DeepSeekModel        gecko/packs/maths.py       maths adapter
gecko/core/tools.py   Toolbox, core tool specs, repair  gecko/packs/unverified.py  fallback adapter
gecko/core/guard.py   review()                          gecko/prompts/*.md         prompt pieces
gecko/core/session.py SessionState + store              tests/scripted_model.py    ScriptedModel
gecko/core/instructions.py  ROLES + instructions()
```

## Tests (agreed 2026-12-03)

- **One test seam: the whole tutor.** `GeckoTutor` is tested through the R1 `Tutor` interface, driven by
  a `ScriptedModel` whose replies each test scripts. Every guard rule, every pack behaviour and argument
  repair is tested this way, as an observable outcome through the interface. Guard, toolbox and packs
  have no separate tests; their behaviour is pinned down by what the tutor does.
- **Live DeepSeek test:** one end-to-end turn against the real API. It runs on every test run, including
  CI, so it reads `DEEPSEEK_API_KEY` from the environment (`.env` locally, a GitHub secret in CI). Without
  the key, the test fails rather than skips, so a missing secret can't go unnoticed.
