# OWNER GATE — the testlab mission is verdict-ready

Raised 2026-12-02 09:32 by the mission driver: every queued fix is
landed and independently verified (tasks 014–023, rulings O14–O24),
the Phase-8 tallies are rebuilt fresh on the current tree, and the
live smoke passed. Only your word advances the mission from here.

## Ready (code tree 6bcf739 on hermes/build; this gate and the
tallies-rebuild records ride the tip)

- The engine, product phases 1–7 + every oracle fix: pyright 0 errors,
  ruff clean, pytest **443 passed** (fresh worktree "443 passed in
  84.71s", integrated main "443 passed in 22.19s", 2026-12-02 09:12).
- The question set is exhausted: ORACLE.md **O1–O28**; every ruling
  that demanded code has its landed, verified fix (014 add-on
  accounting … 023 OCR decoy filters).
- Output pins on the sample corpus (576 lines, byte-stable): default
  `8f662214…` (reproduced byte-identical this cycle), `--charts`
  `43445756…`.
- Phase-8 tallies rebuilt fresh this cycle (ACCEPTANCE.md, measured
  content): 675 events / no-signal 63 / wire 203–142–330 / ledger
  190 = 169 closed + 13 open + 8 withdrawn + 3 untargeted; the O26
  stop census folded in — 49 stop-statement deals, 4 breakeven
  stop_outs, every stop word after the first placement (all 73
  stop-word-deal placements render `stop_price: null`), 227 stop-less
  placements on the 137 no-stop-level deals that place, 43
  suppressed-BU divergence markers.
- Live smoke **PASSED 2026-11-30** (your channel «Mozart Analyst
  Test», 7 deltas on your replay, every oracle semantic fired live,
  edit re-projected, delete invisible as the Bot API boundary
  predicts; evidence hermes/live-smoke/2026-11-30-output.jsonl).

## Needed from you

1. **The final acceptance verdict** — hermes/ACCEPTANCE.md is the
   one-page brief (status, pins, tallies, every ruled point with its
   landed data, the smoke evidence). Confirm or correct the composed
   behavior; corrections land as fix tasks before anything else. On
   the verdict: MISSION COMPLETE per O27 — the engine stays finished
   in this repo, no Analyst transfer, the driver self-removes and
   writes FINAL-REPORT.md.
2. **Optional, your call — the production intake (O28)**: the MTProto
   userbot relay (pure Python, a third input adapter behind the same
   observation port; makes deletes observable and removes the 24 h
   window). If you want it in this mission, say the word and provide
   the relay credentials (API_ID/API_HASH + a dedicated account
   session) at task start — never in the repo; a delete-semantics
   ruling will be owed at its landing. Otherwise the engine stands as
   the deliverable per O27.

Nothing self-grades: hermes/ORACLE.md is the acceptance authority.
When you answer, the manager resumes the mission driver (cronjob
resume) and the queue picks up from your word; the delivery reactor
stays armed meanwhile.
