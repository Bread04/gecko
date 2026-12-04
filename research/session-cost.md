# What does a session cost on each candidate model stack?

Research for issue #6. Prices checked on 4 Dec 2026 from each provider's own pricing page (sources at the end).
Exchange rate: **US$1 = S$1.2943** (open.er-api.com, 4 Dec 2026).

## Answer in one paragraph

Every candidate stack is cheap per session. Text-only, with prompt caching, a month of use by one active
student costs **S$0.28 (Claude Haiku 5.5) to S$0.48 (DeepSeek Flash)** on the cheap stacks, **S$1.2–1.9**
on the mid stacks (DeepSeek V4 Pro, OpenAI gpt-6.1-terra, Gemini 3.8 Flash), **S$3.0 on Claude Sonnet 5.5**
and **S$5.8 on Claude Opus 5.5**. Turning voice on adds **S$1.3–3.1 per month**, which is more than the
whole text bill on the cheap stacks. Without prompt caching, costs roughly double (2–3x for Learn). The
choice between stacks should be made on eval scores; on cost, everything except Opus fits a pilot inside
the S$5,000 grant with a large margin.

## What the repo measured

| Source | Measured |
|---|---|
| R2 (`docs/design/r2-core.md`), check eval on DeepSeek | about **$0.0018 per Check session** |
| R3 (`docs/design/r3-check-and-guide.md`, results table) | Check **$0.002**; Guide **$0.007** with scripted students; **$0.03** Guide with the AI-played student (includes the AI student's own calls) |

These were priced by `gecko/core/model.py` at `deepseek-chat`'s old $0.27 in / $1.10 out per million.
That model name is legacy: DeepSeek now bills `deepseek-flash` (V4.1 Flash) at $0.30 / $1.20 peak and
$0.15 / $0.60 off-peak. **The default prices in `model.py` should be updated** (or set via
`GECKO_PRICE_IN` / `GECKO_PRICE_OUT`).

No eval result files with per-call token counts are committed, so token counts below are **back-solved
from the measured costs** and then extended to cover parts not yet built (the guard's second model call,
screen reading, Learn and Practise). Back-solving assumes output is about 8% of input, which is typical of
a tool-calling loop:

- Check reasoning: $0.0018 ≈ **5,000 input + 400 output tokens**.
- Guide reasoning (scripted student): $0.007 ≈ **19,500 input + 1,600 output tokens** (a short, scripted session).

**Next step to firm this up:** have `gecko.evals.run` write `input_tokens`, `output_tokens` and cached
tokens per call to a results file, so this table can be recomputed from real counts.

## Token assumptions per session

Counts are in DeepSeek/OpenAI-tokenizer tokens. Claude 4.7-and-later models (all Claude 5.x) use a
tokenizer that produces about **30% more tokens** for the same text, so Claude text counts are multiplied
by 1.3 ([Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing)).

| Part | Check | Guide | Learn | Practise | Basis |
|---|---|---|---|---|---|
| Tutor turns (model calls) | 2–3 | ~10 | ~25 | ~15 (≈5 problems) | SPEC §3, §5 |
| Reasoning input / output | 5k / 0.4k | 45k / 3k | 150k / 8k | 80k / 6k | Check measured; Guide scaled from 19.5k (scripted, ~5 turns) to ~10 real turns, history re-sent every turn (ADR 0003); Learn and Practise estimated |
| Share of reasoning input that is a cache hit | 50% | 80% | 85% | 80% | The agent is rebuilt each turn but the system prompt and history prefix are identical between calls, so the prefix caches |
| Guard second-model checks (SPEC §5; deferred to R9, not yet measured) | 2 | 10 | 25 | 15 | One per student-facing message; each ~2k in / 60 out, half of it a cached guard prompt |
| Screen reads (vision) | 1 | 2 | 1 | 5 | One screenshot of the working, re-read after changes; Practise reads each problem's working |
| Voice minutes (if on) | 0 | 4 | 12 | 6 | Half spoken by the student (STT), half spoken by Gecko (TTS, ~900 characters per minute) |

Screen read = one 1920×1080 screenshot + ~600 prompt tokens in, ~400 tokens out (the transcription).
Image token cost per screenshot:

| Provider | Tokens per 1080p screenshot | Source |
|---|---|---|
| Claude 5.x (high-resolution tier) | 2,691 | [Claude vision docs](https://platform.claude.com/docs/en/build-with-claude/vision) (`⌈w/28⌉×⌈h/28⌉`) |
| Gemini 3+ at `media_resolution: high` | 1,120 | [Gemini media resolution](https://aistudio.google.com/docs/media-resolution) |
| DeepSeek V4.1 Flash, OpenAI | ~1,500 (assumed; not published as a formula) | DeepSeek bills images as ordinary input tokens at the Flash rate ([DeepSeek vision guide](https://api-docs.deepseek.com/guides/vision)) |

## Prices used (USD per million tokens)

| Model | Input | Cache hit | Output | Notes |
|---|---|---|---|---|
| DeepSeek `deepseek-flash` (V4.1 Flash) | 0.30 | 0.006 | 1.20 | **Peak** price used. Off-peak is half: peak is 01–04 and 06–10 UTC weekdays = **09–12 and 14–18 SGT**, so daytime study is mostly peak. Takes images natively. |
| DeepSeek `deepseek-v4-pro` | 1.32 | 0.044 | 3.96 | Peak. Text only (no images). |
| Claude Haiku 5.5 | 0.10 | 0.01 | 0.50 | Prompts up to 100k tokens; above that 5x. Each Gecko call is well under 100k. Cache write 1.25x input. |
| Claude Sonnet 5.5 | 2.00 | 0.10 | 10.00 | Cache write 1.25x input |
| Claude Opus 5.5 | 4.00 | 0.20 | 20.00 | Cache write 1.25x input |
| OpenAI gpt-6.1-terra | 1.00 | 0.05 | 5.00 | |
| OpenAI gpt-5.4-nano | 0.20 | 0.02 | 1.25 | Used as the guard |
| Gemini 3.8 Flash | **1.50** | 0.15 | **7.50** | **2027 price** (doubles from $0.75 / $3.75 on 1 Jan 2027; the pilot runs in 2027) |
| Gemini 3.5 Flash-Lite | 0.30 | 0.03 | 2.50 | Used as guard and screen reader |

Voice:

| Service | Price | Per minute in this model |
|---|---|---|
| OpenAI gpt-4o-mini-transcribe (STT) | $0.003 / min | $0.003 |
| Deepgram Nova-3 streaming (STT) | $0.0048 / min | $0.0048 |
| ElevenLabs Scribe (batch STT) | $0.20 / hour | $0.0033 (batch only, not live) |
| OpenAI tts-1 (TTS) | $15 / 1M characters | $0.0135 |
| Deepgram Aura-2 (TTS) | $0.030 / 1k characters | $0.027 |
| ElevenLabs Flash/Turbo (TTS) | $0.04 / 1k characters | $0.036 |
| Gemini 3.8 Flash-Lite TTS | $6 / 1M audio tokens (2026), $12 from 2027 | not used in the table |

## Cost per session (USD), text only

With prompt caching as assumed above. Includes reasoning + guard + screen reading.

| Stack (reasoning / guard + vision) | Check | Guide | Learn | Practise |
|---|---|---|---|---|
| **A** DeepSeek Flash / DeepSeek Flash | $0.0031 | $0.013 | $0.028 | $0.024 |
| **B** DeepSeek V4 Pro / DeepSeek Flash | $0.0069 | $0.031 | $0.078 | $0.059 |
| **C** Claude Haiku 5.5 / Haiku 5.5 | $0.0017 | $0.0072 | $0.017 | $0.014 |
| **D** Claude Sonnet 5.5 / Haiku 5.5 | $0.015 | $0.076 | $0.20 | $0.14 |
| **E** Claude Opus 5.5 / Haiku 5.5 | $0.028 | $0.15 | $0.39 | $0.28 |
| **F** OpenAI gpt-6.1-terra / gpt-5.4-nano guard, terra vision | $0.0093 | $0.037 | $0.080 | $0.074 |
| **G** Gemini 3.8 Flash / 3.5 Flash-Lite (2027 prices) | $0.0096 | $0.049 | $0.13 | $0.093 |

Without caching (every input token at full price):

| Stack | Check | Guide | Learn | Practise |
|---|---|---|---|---|
| A DeepSeek Flash | $0.0044 | $0.026 | $0.073 | $0.047 |
| B DeepSeek V4 Pro | $0.011 | $0.080 | $0.25 | $0.15 |
| C Claude Haiku 5.5 | $0.0024 | $0.014 | $0.039 | $0.025 |
| D Claude Sonnet 5.5 | $0.023 | $0.19 | $0.60 | $0.35 |
| E Claude Opus 5.5 | $0.044 | $0.38 | $1.19 | $0.68 |
| F OpenAI gpt-6.1-terra | $0.012 | $0.073 | $0.21 | $0.14 |
| G Gemini 3.8 Flash | $0.014 | $0.10 | $0.31 | $0.18 |

Why stack A's Check ($0.0031) is above the measured $0.0018: it adds the guard's second model call and a
screen read, which the R2/R3 evals did not include. The reasoning part alone is $0.0018–0.0020.

Voice add-on per session (only when voice is on):

| Voice pair | Check | Guide | Learn | Practise |
|---|---|---|---|---|
| Budget: gpt-4o-mini-transcribe + tts-1 | $0 | $0.039 | $0.12 | $0.059 |
| Deepgram Nova-3 + Aura-2 | $0 | $0.073 | $0.22 | $0.11 |
| Deepgram Nova-3 + ElevenLabs Flash | $0 | $0.091 | $0.27 | $0.14 |

## Monthly cost per active student

**Assumed usage** for an active student in term: **20 Check, 8 Guide, 4 Learn, 4 Practise sessions per
month** (about one Check per weekday, two Guides and one each of Learn and Practise per week).

| Stack | Text, cached (USD) | Text, cached (SGD) | Text, no cache (SGD) | + budget voice (SGD) | + quality voice, ElevenLabs (SGD) |
|---|---|---|---|---|---|
| A DeepSeek Flash | $0.37 | **S$0.48** | S$1.00 | S$1.79 | S$3.54 |
| B DeepSeek V4 Pro | $0.93 | **S$1.21** | S$3.14 | S$2.52 | S$4.28 |
| C Claude Haiku 5.5 | $0.21 | **S$0.28** | S$0.54 | S$1.59 | S$3.35 |
| D Claude Sonnet 5.5 | $2.28 | **S$2.95** | S$7.47 | S$4.26 | S$6.02 |
| E Claude Opus 5.5 | $4.47 | **S$5.78** | S$14.75 | S$7.09 | S$8.85 |
| F OpenAI gpt-6.1-terra | $1.10 | **S$1.42** | S$2.85 | S$2.74 | S$4.49 |
| G Gemini 3.8 Flash | $1.47 | **S$1.90** | S$3.92 | S$3.21 | S$4.97 |

Voice per month on its own: budget pair S$1.31, Deepgram pair S$2.46, ElevenLabs pair S$3.07 (assumes voice
on for every Guide, Learn and Practise session, so it is an upper bound).

### What this means for the S$5,000 budget

A pilot of **100 active students for 6 months** costs, in model fees:

| Stack | Text only | With budget voice |
|---|---|---|
| A DeepSeek Flash / C Haiku 5.5 | S$170–290 | S$950–1,070 |
| F OpenAI / G Gemini | S$850–1,140 | S$1,640–1,930 |
| D Sonnet 5.5 | S$1,770 | S$2,560 |
| E Opus 5.5 | S$3,470 | S$4,250 (most of the grant) |

Evals cost extra: the R3 Guide run with an AI-played student was $0.03 a session, so a full 100-case
run is a few dollars on DeepSeek and tens of dollars on Sonnet.

## Caveats

- Learn and Practise token counts are estimates; neither mode is built yet. They carry the most uncertainty
  (±50%). Guide is scaled from a scripted 5-turn run.
- The guard's second model call (SPEC §5) is not built (deferred to R9); its size is assumed.
- Caching savings depend on keeping the prompt prefix stable across turns (ADR 0003 already anticipates this).
  DeepSeek caches automatically; Claude needs `cache_control`; caches expire after minutes of idle time.
- Haiku 5.5's price rises 5x for any single prompt over 100,000 tokens. Gecko's calls stay well under this,
  but a very long Learn session without compaction could cross it.
- DeepSeek off-peak (weekdays 12–14 and 18–09 SGT, plus weekends) is half price; evening study would cut stack A and B costs by up to half.
- Gemini 3.8 Flash prices double on 1 Jan 2027; the table uses the 2027 price.
- Image tokens for DeepSeek and OpenAI are assumed (~1,500 per screenshot); vision is a small share of the
  total on every stack, so the error is small.
- Prices exclude GST and any volume, education or startup credits (Deepgram gives $200 free credit to new accounts).

## Sources

- DeepSeek pricing: https://api-docs.deepseek.com/quick_start/pricing
- DeepSeek vision guide: https://api-docs.deepseek.com/guides/vision
- Anthropic pricing (models, caching, tokenizer note): https://platform.claude.com/docs/en/about-claude/pricing
- Anthropic vision (image token formula, resolution tiers): https://platform.claude.com/docs/en/build-with-claude/vision
- OpenAI API pricing (text, transcription, TTS): https://developers.openai.com/api/docs/pricing
- Gemini API pricing (models, TTS): https://aistudio.google.com/docs/pricing
- Gemini media resolution (image tokens): https://aistudio.google.com/docs/media-resolution
- Deepgram pricing (STT, TTS): https://deepgram.com/pricing
- ElevenLabs API pricing (TTS, Scribe): https://elevenlabs.io/pricing/api
- Exchange rate USD→SGD 1.294314 (4 Dec 2026): https://open.er-api.com/v6/latest/USD
- Repo: `docs/design/r2-core.md`, `docs/design/r3-check-and-guide.md` (results table), `gecko/core/model.py`, SPEC.md §5–§7
