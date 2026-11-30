# OWNER GATE — testlab mission paused for your word

Raised 2026-11-30 15:23 by the delivery reactor: task 020 (the last
queued fix) is integrated and verified, the fix queue is exhausted,
and the driver heartbeat is paused. Only your word advances the
mission from here.

## Ready (all pushed on hermes/build @ e50a6c2)

- Product phases 1–7 landed and gated: pyright 0 errors, ruff clean,
  pytest **403 passed** (worktree "403 passed in 42.76s", integrated
  main "403 passed in 17.09s").
- ALL nine acceptance reading points ruled (O14–O21) and EVERY fix
  landed: 014 add-on accounting, 015 breakeven/auto-BU, 016 redundant
  closes, 017 LIMIT resends + ENTRY_CANCEL, 018 chart structure + size
  default, 019 divergence markers, 020 chart_doubt_count; O21 measured
  (no code change needed).
- Output pins on the sample corpus (576 lines): default
  `d58cb53d…` (byte-identical through 020), `--charts`
  `b1e8eac6…` (020 moved it by design: 72 doubt events on 61 messages
  gain `chart_doubt_count: 1`).
- The full acceptance brief with live data for every point:
  **hermes/ACCEPTANCE.md** (status, pins, tallies, all rows, the
  pending sub-rulings with live data + options + recommendations).

## Needed from you (each answer becomes an O-number in ORACLE.md, verbatim)

1. **Sub-rulings — ANSWERED (O22–O27, 2026-11-30 16:26–16:56).** All
   ruled: Q15 full-withdrawal terminal (O22), Q16 bulk withdrawal
   (O23), Q17 text-authority cancels (O24), Q18 channel truth (O25),
   Q19 time-honesty — question set exhausted (O26), the O20 count
   reading confirmed (O27). Reconciled in hermes/ACCEPTANCE.md; the
   rulings' fixes land as tasks 021–023.
2. **Live-smoke prerequisites** — `ANALYST_TELEGRAM_BOT_TOKEN` (env,
   never the repo) for a bot added as ADMIN to an owner-controlled
   TEST channel; procedure in hermes/plans/013-live-loop.md § Real
   smoke.
3. **The final acceptance verdict** — confirm or correct the composed
   behavior. Corrections land as fix tasks before Phase 9 (reviewed
   Analyst transfer prep, gated on your verdict).

Nothing self-grades: hermes/ORACLE.md is the acceptance authority.
When you answer, the manager resumes the mission driver
(cronjob resume) and the queue picks up from your rulings; the
delivery reactor stays armed meanwhile.

## Update (2026-11-30 ~17:15 — everything answered except smoke + verdict)

- The whole question set is ruled (O14–O27). O27 sets the mission
  endpoint: **no Analyst transfer — the finished engine in this repo
  is the product** (Phase 9 void).
- The queue picks the rulings up: fix tasks **021** (O22+O23
  WITHDRAWN semantics), **022** (O24a text-cancel level binding),
  **023** (O24b OCR decoy filters), then the tallies rebuild (incl.
  the O26 later-stop count) — then the two items that stay yours:
  **live-smoke prerequisites** and the **final verdict**. On the
  verdict: MISSION COMPLETE (driver self-removes, FINAL-REPORT.md).
- The driver heartbeat was resumed by the delivery reactor this
  cycle, after the reconciliation push; the delivery reactor stays
  armed.
