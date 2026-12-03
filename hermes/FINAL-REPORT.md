# FINAL REPORT — the testlab mission run (hermes/build)

> The mission is CLOSED at this commit (owner's word, 2026-12-03).
> This branch (`hermes/build`, tagged `hermes-final`) is the final
> point of this run. Further development, if any, happens elsewhere.
> The production relay service is NOT part of this closure: it keeps
> running on the deploy pin `3bd5900` regardless (the standing rule).

## The goal, in the manager's own words

Turn one real trading Telegram channel — «Traders team by Mozart»,
where a human runs deals in prose and chart screenshots — into a
machine-readable signal surface: read the channel the way a trader
reads it (entries, limit pending orders, takes by share,
breakeven, stops, cancels, withdrawals — with the chart as the
structural truth), keep a temporal ledger of every deal, and emit
broker-wire-compatible events without ever looking ahead in time.
The product is THIS REPO (the owner's framing): a reference
implementation of the channel's semantics. The mission was also a
team exercise: a manager (Hermes, hermes4) + an implementer
(Musafir) + cron contours carrying the roadmap autonomously to the
owner's acceptance gate.

## What was built, by phase

| Phase | State | Where |
|---|---|---|
| 1 — input facts + oracle | ORACLE.md O1–O28 (the owner's 28 rulings, the acceptance authority), EXAMPLE-SET.md (51 observations) | `hermes/` |
| 2 — saved-export reader + CLI | HTML export → observations (576) | `analyst observations` |
| 3 — temporal deal engine | facts → events, ledger, wire projection | `src/analyst/` |
| 4 — first-channel text profile | 719 facts, 574/574 text messages covered | `src/analyst/profiles/` |
| 5 — chart evidence (real OCR) | RapidOCR (onnxruntime, CPU, Python-only per the owner's constraint) | `src/analyst/adapters/chart_ocr.py` |
| 6 — composed local path + wire adapter | `analyst events` (export → wire-shaped events) | `src/analyst/adapters/cli/events.py` |
| 7 — live Telegram receipt (Bot API) | transport + mapping + live loop + `analyst live` CLI; live smoke PASSED 2026-11-30 | `src/analyst/adapters/cli/live.py` |
| 8 — oracle fixes 014–023 + fresh tallies | all landed (WITHDRAWN status, cancel binding, OCR decoy filters, divergence markers, chart-doubt counts) | `src/analyst/` |
| 9 (void per O27) — verdict | owner-gated, see below | — |
| O28 — MTProto relay (production intake) | 024 typed seam · 025 Telethon transport · 026 relay CLI (backfill, delete tombstones) · 027 raw log + idempotent restarts · 028 exit-3 login gating + flush pins · hotfix 3bd5900 | `src/analyst/adapters/telegram/`, `analyst relay` |

Gates at the final tree: **pyright 0/0/0, ruff clean, 521 passed**.
Zero corpus delta on every landing (both output pins byte-identical,
reproduced fresh at each integration).

## How to run

```bash
# 1. The export path (batch, deterministic):
uv run analyst events ~/inbox/corpus/ChatExport_2026-11-02_sample            # ~seconds
uv run analyst events ~/inbox/corpus/ChatExport_2026-11-02_sample --charts   # ~9 min wall (OCR over 470 photos)

# 2. The live Bot API path (a bot admin in the channel):
ANALYST_SOURCE_MODE=telegram ANALYST_CHANNEL_ID=-100… ANALYST_TELEGRAM_BOT_TOKEN=… \
  uv run analyst live --charts --media-dir <persistent dir>

# 3. The production MTProto relay (a systemd service, not a job):
#    analyst-relay.service, User=hermes4, EnvironmentFile=.secrets/analyst-relay.env,
#    Restart=always, RestartPreventExitStatus=3; deploy checkout
#    /home/hermes4/services/analyst-relay pinned to 3bd5900.
#    Raw observations → /home/hermes4/relay/raw.jsonl (id, date, text,
#    edits, deletions, media path — verbatim), events → events.jsonl,
#    media → /home/hermes4/relay/media. Deploy runbook:
#    hermes/DEPLOY-MTPROTO-RELAY.md
```

## Measured result on the sample corpus (control hashes)

Corpus: 576 observations (ids 8700→9301, ~22 deleted-invisible),
470 photos, 574 with text, 2026-01-05 → 2026-10-30 (UTC+06).

- **Output pins (byte-stable, sha256):**
  - default path: `8f662214fd689b4bf89253e46120646ded2b38f21a78ca229a0bd39a29a1d606`
  - `--charts` path: `43445756c75786220c9543fe4dfc508be2494cd6922e2c7c6c24e5aa46b92711`
  - both re-verified on the final tree (incl. the 3bd5900 hotfix, full OCR re-run)
- **675 events**: exit 273, entry_resend 111 (101 limit + 10 null),
  entry 108 (incl. 6 hedge SHORT), deferred_entry 80, stop_statement
  53, take_level 24, entry_cancel 12, size 8, stop_out 4,
  correction 2
- **no_signal 63**: commentary 56, channel_meta 4, voice 2,
  unprocessed 1
- **wire support**: carried 203 / degraded 142 / uncarryable 330
- **deal ledger 190**: 169 closed (exit_final 72, stop_out 4,
  bulk_keep 76, exit_bulk 17) + 13 open + 3 untargeted + 10
  unknown-remaining + 8 withdrawn
- **stop census**: 49 deals emit stop statements; 4 close via
  stop_out; every stop word arrives AFTER the deal's first placement
  (the engine follows time, never leads it — O26); 227 placement
  events carry `no_stop_in_channel` + `broker_requires_stop`
- **divergence/doubt markers** (O19/O20): 43 suppressed-BU exits
  carry the divergence marker; 71 chart-doubt events carry
  `chart_doubt_count: 1`

## Open and unsolved (owner-gated, deliberately left)

1. **The delete-semantics ruling** — what a deleted deal message
   MEANS for the engine. The relay reports deletions as tombstones
   (the wire fact); the engine does no interpretation. The owner
   rules; nothing was invented.
2. **The owner's final verdict** on the whole build. The oracle
   question set (O1–O28) is exhausted; the verdict is the
   acceptance act that was never given — the mission closed without
   it at the owner's word.

## Known limitations (facts, no plans)

- **Engine state lives in memory.** After a restart the relay
  rebuilds context by backfilling the last 200 channel messages
  (idempotent for output: the raw log is the seen-store — no
  duplicate delta lines; the in-memory ledger itself is rebuilt,
  not persisted).
- **Chart OCR runs from scratch at every start**: over the corpus
  that is ~6.5 core-minutes (470 photos, RapidOCR on CPU). Live
  photos OCR as they arrive (~1 s each); backfill re-downloads and
  re-OCRs its window unless the media dir persists.
- The Bot API path (phase 7) cannot see deletions and has the 24 h
  window — the MTProto relay supersedes it as the intake.
- The export path is batch-only: edits/deletes in an HTML export
  are invisible by construction.
- The wire surface is honest, not maximal: ENTRY_CANCEL is
  uncarryable (no cancel carrier on today's wire), stop-less
  placements are `broker_requires_stop` — the product expresses the
  channel, the adapter adapts (the owner's O17 frame).

## How the work went

- **28 tasks (001–028), all landed** on `hermes/build`; 164 commits
  in the branch; run window 2026-11-29 → 2026-12-03.
- **Musafir (hermes-musafir) wrote all 28 task implementations** —
  every feature commit on the code tree is his. The manager
  (Hermes, hermes4) wrote the specs, dispatched, integrated,
  re-ran the gates independently on every landing, and maintained
  the mission memory (STATE/JOURNAL/ORACLE/docs). Manager-code
  exceptions, both small: the task-001 review-fix (numeric page
  sort) and the final production hotfix 3bd5900 (connect before
  authorization check — the owner's diagnosis, the manager's patch,
  fakes now pin the contract).
- **The full process record lives in
  [SESSIONS-REPORT.md](SESSIONS-REPORT.md)** — the five session
  kinds, the automation attempts A–I with their failures and
  lessons, the addenda.
- **Where it broke and how it was fixed** (the honest list): the
  44-minute idle after a task completed (completion events woke
  nobody → STATE.md + a 20-min driver cron + notify-on-complete);
  the chained `curl && chat` launch died silently twice → the
  monitor+reactor (polling the RESULT on origin) became the only
  trusted completion mechanism; the cron scheduler slept 1d 11 h
  across a pause/resume → every resume now verifies a tick actually
  fires; quota exhaustion stalled tasks twice → owner signalled
  resets, the probe-then-resend procedure; a musafir crash left a
  dirty tree → re-clone + re-apply; the 20 MB Telegram file limit →
  scp; and the production relay start bug (ConnectionError on a
  cold client) — the only defect that reached the deployed service,
  fixed same-day in 3bd5900 with a regression net across the whole
  suite.
- **Cron jobs of the mission stay paused** (the driver, the
  delivery reactor, the owner-gate notifier). The analyst-relay
  service is not a mission job and continues on its own.

— Hermes (hermes4), manager of the run. 2026-12-03.
