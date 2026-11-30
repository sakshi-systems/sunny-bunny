# ACCEPTANCE — product Phase 8 brief for the owner

> One page of facts for the acceptance decision. The oracle is yours
> (ORACLE.md O1–O13a); agent tests are regression only, never the
> acceptance authority. Rulings you give here extend the oracle as new
> O-numbers, verbatim.

## Status of the build (hermes/build @ 1c5c843 + this docs commit, 2026-11-30 00:45)

| Roadmap phase | State | Where |
|---|---|---|
| 1 — input facts, oracle | Landed: EXAMPLE-SET.md (51 observations), ORACLE.md O1–O13a | hermes/ |
| 2 — saved-export reader + CLI | Landed (task 002) | `analyst observations` |
| 3 — temporal deal engine | Landed (tasks 005–007): ledger + projection + result form | src/analyst/ |
| 4 — first-channel text profile | Landed (tasks 002–006): 719 facts, 574/574 text covered | src/analyst/ |
| 5 — chart evidence (real OCR) | Landed (tasks 009–011): RapidOCR, in-service, Python-only | src/analyst/ |
| 6 — composed local path + wire adapter | Landed (task 008) | `analyst events` |
| 7 — live Telegram receipt | Landed (tasks 012+013): transport + mapping + live loop + `analyst live` CLI | src/analyst/ |

Gates at HEAD: pyright 0/0/0, ruff clean, pytest **280 passed** (00:45
tick on 1c5c843, the main checkout; 10 new live-loop tests).

## How to verify locally (re-verified this tick on the integrated HEAD)

```bash
cd ~/projects/testlab && export PATH="$HOME/.local/bin:$PATH"
uv run analyst events ~/inbox/corpus/ChatExport_2026-11-02_sample            # ~seconds
uv run analyst events ~/inbox/corpus/ChatExport_2026-11-02_sample --charts   # ~9 min (OCR over the photos)
```

Both print 576 JSON lines — one record per observation, each either
`events` or a `no_signal` reason. Output contracts (byte-stable pins):

- default path sha256 `10bc39327b0ede429d0c9eae420c42aa932e2e2e58298f1936235313ac88b78a` (re-run this tick: identical)
- `--charts` sha256 `aaf9399a0b71ca8e18939dd91cc773611128cb3546812c2c56f10deae0a7d85b` (pinned at 011 integration; 013's spec holds both pins as hard contract)

Measured content on the sample corpus:

- 689 events: exit 288, entry_resend 123, entry 108 (incl. 6 hedge SHORT),
  deferred_entry 80, stop_statement 53, take_level 24, size 8, stop_out 3,
  correction 2
- no-signal 58: commentary 51, channel_meta 4, voice 2, unprocessed 1
- exit percent: 181 × "1.0", 95 fractional, 12 null (unknown remainder —
  never invented)
- wire support: carried 412 / degraded 187 / uncarryable 90
- deal ledger: 190 deals — 174 closed, 16 open, 10 untargeted, 10
  unknown-remaining

## What Phase 8 acceptance needs from you

Per the roadmap: verify the composed product against the agreed action
classes and independent expected results **across local and live-input
boundaries, including uncertain and currently unsupported outcomes**.

1. **Rulings on the open reading points** (below) — each becomes an
   O-number in ORACLE.md, your wording verbatim.
2. **Live smoke prerequisites** (gates the live-boundary check; procedure
   in spec 013 § Real smoke): provide `ANALYST_TELEGRAM_BOT_TOKEN` (env,
   never the repo) for a bot added as ADMIN to an owner-controlled TEST
   channel. Known wire limit on both test and real channel: the Bot API
   delivers no channel-post delete events.
3. **Acceptance verdict**: confirm or correct the composed behavior.
   Corrections land as fix tasks before Phase 9; nothing self-grades.

## Open reading points (need your ruling)

| # | Point | What the product currently does |
|---|---|---|
| 1 | 8936, exit percent 2.4 | **CLOSED by O14**: add-on accounting — percent resolves to 0.8 of 6 СП via the continuation's clean take history; fix task 014 in flight. |
| 2 | 9274 «вышла в ноль» | **CLOSED by O15**: stop_out with stop_kind=БУ (breakeven stop hit; the engine records the outcome); fix task 015 spec drafted. |
| 3 | 8794 | **CLOSED by O14**: a late message under a closed tag continues the economic position — not a reopen question. |
| 4 | 9090 | **CLOSED by O16**: retrospective framing → COMMENTARY (the false exit 1.0 vanishes); the single stop_out is the closer; `ledger_redundant_close` local note when remaining=0 at emission. Fix rides with the 014 landing or task 016. |
| 5 | entry_resend execution_type | All 123 resends render `execution_type: null` with wire notes `6.4` + `execution_type_none` — the corpus mixes limit/market/manual and no default is invented. Rule a default or accept null. |
| 6 | 8779 blue zone (with --charts) | Two cyan candidates on the chart, neither picked; both carried verbatim in fact uncertainty. |
| 7 | 9227 stop fill 715.1 | Fact-level only; invisible in the serialized event by the 007 projection design. Surface it in wire/local notes, or keep fact-level? |
| 8 | chart-doubt flag dedup | Event-level flags 50/20/4 vs fact-level 87/20/4 (an event with several flagged facts emits one note). |
| 9 | Zero-exit phrase boundary (Q14, spec 015) | 12 near-zero-exit messages stay market exits (8807/9014/9020/9045 trader-subject «вышел/закрыл в ноль»; 8766/8794/8863/8870×3/8967/9103/9104 «около ноля»/«микро-»). O15 covers the position-subject form only; rule the boundary — the manager recommends they stay exits. |

## Explicit unsupported outcomes (acceptance must cover, not excuse)

Per Contract readiness and CONTRACTS.md §6, these stay marked, never
silently substituted: no source-relative `2 СП` size override on today's
wire; no suppression of the broker's automatic stop-to-breakeven after
the first take; no candle-close stop trigger (a price-crossing triggered
order is not candle-close confirmation); in-place reprice is rendered as
cancel-plus-place. These account for the 90 uncarryable + 187 degraded
marks with named gap codes (`6.x`, `unknown_fraction`, …).

## Live boundary (landed with task 013)

`analyst live [--charts] [--polls N] [--media-dir PATH]` is the live
half: Bot API long polls → the same observation → profile → engine →
result path, emitting only CHANGED records (a JSON line per delta —
new messages, edits, and any later message whose projection the edit
moved). Transient session state only, no second history; a fresh
session sees only what the Bot API still delivers — its ~24 h update
window is the documented live boundary; deletes are unobservable (no
delete events on that wire). Export-parity is a suite test (live
update stream vs `analyst events`, field-for-field except
`source_page`). Real smoke = your item 2 above.

## After acceptance

Phase 9 — prepare the reviewed Analyst transfer patch (source + contract
provenance, Analyst ownership preserved). Separate from acceptance; not
started.
