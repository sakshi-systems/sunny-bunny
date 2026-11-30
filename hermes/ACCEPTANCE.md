# ACCEPTANCE — product Phase 8 brief for the owner

> One page of facts for the acceptance decision. The oracle is yours
> (ORACLE.md O1–O18); agent tests are regression only, never the
> acceptance authority. Rulings you give here extend the oracle as new
> O-numbers, verbatim.

## Status of the build (hermes/build @ 42bc16f + this docs commit, 2026-11-30 06:24)

| Roadmap phase | State | Where |
|---|---|---|
| 1 — input facts, oracle | Landed: EXAMPLE-SET.md (51 observations), ORACLE.md O1–O19 | hermes/ |
| 2 — saved-export reader + CLI | Landed (task 002) | `analyst observations` |
| 3 — temporal deal engine | Landed (tasks 005–007): ledger + projection + result form | src/analyst/ |
| 4 — first-channel text profile | Landed (tasks 002–006): 719 facts, 574/574 text covered | src/analyst/ |
| 5 — chart evidence (real OCR) | Landed (tasks 009–011): RapidOCR, in-service, Python-only | src/analyst/ |
| 6 — composed local path + wire adapter | Landed (task 008) | `analyst events` |
| 7 — live Telegram receipt | Landed (tasks 012+013): transport + mapping + live loop + `analyst live` CLI | src/analyst/ |

Gates at HEAD: pyright 0/0/0, ruff clean, pytest **325 passed** (07:29
tick, task 015 integrated, 3d5a223; +20 O15 tests).
Oracle fixes since 00:45: **O14** (task 014 — landed, 9fd517e);
**O15** (task 015 — **landed, 3d5a223**: breakeven stop-out + auto-BU
default as ledger state; 9274 stop_out@БУ, ada_l_18 closes stop_out,
B2 population 6 deals); task 016 (O16 redundant closes) spec FINAL and
dispatched 07:29 (branch hermes/task-016-redundant-closes);
tasks 017/018/019/020 queued (dedicated, one at a time).

## How to verify locally (re-verified this tick on the integrated HEAD)

```bash
cd ~/projects/testlab && export PATH="$HOME/.local/bin:$PATH"
uv run analyst events ~/inbox/corpus/ChatExport_2026-11-02_sample            # ~seconds
uv run analyst events ~/inbox/corpus/ChatExport_2026-11-02_sample --charts   # ~9 min (OCR over the photos)
```

Both print 576 JSON lines — one record per observation, each either
`events` or a `no_signal` reason. Output contracts (byte-stable pins):

- default path sha256 `bc37b6f8925ab9e55a046e5f4b54259028d5e56d3aeb0d1fbfc38b300c53635c` (re-pinned 07:29 on 3d5a223; the pre-015 tree reproduced `586c6c1d…` byte-identical first)
- `--charts` sha256 `9acde17f9f874802de3523f4ef9d8a2a5b0ec901fc3b5e3e67134b50770d3051` (re-pinned 07:29 on 3d5a223; O15 moved both pins by design — its 4 messages change identically on both paths, chart deltas stay confined to price/notes slots)

Measured content on the sample corpus:

- 688 events: exit 286, entry_resend 123, entry 108 (incl. 6 hedge SHORT),
  deferred_entry 80, stop_statement 53, take_level 24, size 8, stop_out 4,
  correction 2
- no-signal 58: commentary 51, channel_meta 4, voice 2, unprocessed 1
- exit percent: 179 × "1.0", 95 fractional, 12 null (unknown remainder —
  never invented); O14: 8936 resolves to 0.8 of the 6 СП accumulated
  position (was 2.4 on the closed deal's stale take history); O15:
  9274 becomes stop_out@БУ (percent null — an outcome, not a share)
- wire support: carried 410 / degraded 187 / uncarryable 91
- deal ledger: 190 deals — 176 closed, 14 open, 10 untargeted, 10
  unknown-remaining (O14: btc_l_22 / eth_l_19 / icp_l_4 each close once at
  their true closer, no reopen; add-ons accumulate position_size_sp,
  engine state only, never serialized)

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
| 1 | 8936, exit percent 2.4 | **CLOSED by O14 — landed (task 014, 9fd517e)**: percent resolves to 0.8 of the 6 СП accumulated position via the continuation's clean take history; verified at integration. |
| 2 | 9274 «вышла в ноль» | **CLOSED by O15 — landed (task 015, 3d5a223)**: stop_out with stop_kind=БУ (breakeven stop hit; the engine records the outcome); verified at integration 07:29 — 34/34 checks, diff set exactly {8723, 8871, 9090, 9274}, ada_l_18 closes stop_out@9274. |
| 3 | 8794 | **CLOSED by O14 — landed (task 014)**: a late message under a closed tag continues the economic position — eth_l_19 stays closed at 8794, the отложка change is the next deal's business. |
| 4 | 9090 | **CLOSED by O16**: retrospective framing → COMMENTARY (the false exit 1.0 vanishes); the single stop_out is the closer; `ledger_redundant_close` local note when remaining=0 at emission. Fix = dedicated task 016 (spec on the landed 014 HEAD next). |
| 5 | entry_resend execution_type | **CLOSED by O17**: «поменял отложку» = cancel + place, execution_type LIMIT (a pending order is a limit by definition — derivation, not invention; the `6.4`/`execution_type_none` gap notes fall away for отложка resends, non-отложка resends keep null); «снял отложку» = cancel-only, a distinct event shape. Direction: the signal side builds the full LIMIT/cancel surface even where today's wire cannot carry it. Fix = task 017. |
| 6 | 8779 blue zone (with --charts) | **CLOSED by O18**: the chart is the structural truth when a screenshot is present — two cyan lines = two pendings (две отложки), the entry splits equally; the message supplies size, default 1 СП. 8779: two add-on pendings 706.70 / 510.80, 2 СП split 1+1. Fix = task 018. |
| 7 | 9227 stop fill 715.1 | **CLOSED by O19 (mirror-and-law)**: the engine mirrors the channel honestly and marked — the suppression note carries the stop reference it concerns (`stop_ref: 715.1`) plus the divergence marker «channel: no BU after this take; broker law: auto-BU — BU WILL be applied»; deals without any stop emit as-is (`no_stop_in_channel` + wire-side `broker_requires_stop`, uncarryable) — no stop is ever invented, fills come only from settings with an explicit source. Broker stays the law; divergences are countable markers with behavior predictions; no-stop and suppressed-BU counts join the acceptance tallies. Fix = dedicated task 019. |
| 8 | chart-doubt flag dedup | **CLOSED by O20**: event-level dedup STAYS (one summary note per event, clean wire); the event's local notes gain `chart_doubt_count: N` — the fold is honest: one note, visible count of doubtful facts behind it. Fix = dedicated task 020. |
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
