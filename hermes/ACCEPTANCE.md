# ACCEPTANCE — product Phase 8 brief for the owner

> One page of facts for the acceptance decision. The oracle is yours
> (ORACLE.md O1–O28); agent tests are regression only, never the
> acceptance authority. Rulings you give here extend the oracle as new
> O-numbers, verbatim.

## FINAL STATUS (2026-12-03)

The run is CLOSED at `hermes/build` (tagged `hermes-final`) — see
**[FINAL-REPORT.md](FINAL-REPORT.md)** for the definitive outcome
(goal, phases, run instructions, measured corpus result with the
control hashes, open items, limitations, process record). Summary:

- The engine, the OCR, the Bot API live path and the O28 MTProto
  relay are all landed; final gates: pyright 0/0/0, ruff clean,
  **521 passed**; zero corpus delta on every landing (default pin
  `8f662214…`, --charts pin `43445756…`, byte-identical).
- The production relay (`analyst-relay.service`) is DEPLOYED and
  running on the pin 3bd5900 — the deploy's owner-gated items are
  DONE (credentials placed, QR-authorized session, channel
  -1001444303154). No credentials are awaited anymore.
- Still owner-gated, never blocking the service: the delete-
  semantics ruling (O28's own note) and the owner's final verdict —
  the mission closed at the owner's word without them.
- The facts below are the Phase-8 acceptance measurements as last
  rebuilt (2026-12-02); the tallies and pins are unchanged by
  027/028 and the 3bd5900 hotfix (both pins re-verified on the
  final tree, full OCR re-run).

| Roadmap phase | State | Where |
|---|---|---|
| 1 — input facts, oracle | Landed: EXAMPLE-SET.md (51 observations), ORACLE.md O1–O28 | hermes/ |
| 2 — saved-export reader + CLI | Landed (task 002) | `analyst observations` |
| 3 — temporal deal engine | Landed (tasks 005–007): ledger + projection + result form | src/analyst/ |
| 4 — first-channel text profile | Landed (tasks 002–006): 719 facts, 574/574 text covered | src/analyst/ |
| 5 — chart evidence (real OCR) | Landed (tasks 009–011): RapidOCR, in-service, Python-only | src/analyst/ |
| 6 — composed local path + wire adapter | Landed (task 008) | `analyst events` |
| 7 — live Telegram receipt | Landed (tasks 012+013): transport + mapping + live loop + `analyst live` CLI | src/analyst/ |
| 8 — oracle fixes O14–O24 + tallies | Landed (tasks 014–023, fresh tallies 2026-12-02) | `src/analyst/` + this page |
| O28 — MTProto relay (production intake) | Landed (tasks 024–028 + hotfix 3bd5900); deployed as `analyst-relay.service` | `src/analyst/adapters/telegram/` + `hermes/DEPLOY-MTPROTO-RELAY.md` |

Gates at HEAD: pyright 0/0/0, ruff clean, pytest **521 passed** (final
tree, tagged hermes-final — 503 at the 026 landing + 14 task 027 +
3 task 028 + 1 hotfix regression test; zero corpus delta: default pin 8f662214… and --charts pin
43445756… byte-identical, 576 lines each).
Oracle fixes since 00:45: **O14** (task 014 — landed, 9fd517e);
**O15** (task 015 — landed, 3d5a223: breakeven stop-out + auto-BU
default as ledger state; 9274 stop_out@БУ, ada_l_18 closes stop_out,
B2 population 6 deals); **O16** (task 016 — landed, ffef14e:
redundant closes emit+annotate — `ledger_redundant_close` on 8962, the
only carrier; non-action exit framing — the 6 retrospective/modal/
phantom sites drop their false exits, 9090 closes via its single
stop_out); **O17** (task 017 — landed, 9561750/83a7a99: LIMIT by
definition for отложка resends — 101 re-places exec "limit", 10
non-отложка resends keep null; «снял отложку» = cancel-only
ENTRY_CANCEL, 12 events; diff exactly 112 ids, wire 291/288/103,
verified 11:25); **O18** (task 018 — **landed, 05e2515**: the chart
arbitrates the cyan-zone count — 8742/8779/8804 expand to the chart's
two lines with the stated size's equal split riding
`chart_zone_split`; size default 1 СП becomes visible — 178
announcements `size_source: default`, 9015/9118 join; diff exactly
180 ids default / 183 charts, tallies and ledger byte-identical,
verified 12:34); **O19** (task 019 — **landed, e92e863**:
divergence markers, mirror-and-law — 43 suppressed-BU exit events gain
`divergence_channel_no_bu_broker_auto_bu` + `stop_ref` (1 chart-readable
9227/715.1, 42 on-chart, 0 unknown); 227 stop-less placements →
uncarryable `broker_requires_stop`; wire 291/288/103 → 210/142/330,
verified 14:24); **O20** (task 020 — **landed, e50a6c2**: the 72
chart-doubt events on 61 messages gain `chart_doubt_count: 1`
(--charts path only, note-only, N=1 uniformly, sum 72; the default
path stays byte-identical — pin `d58cb53d…` unmoved; new --charts
pin `b1e8eac6…`, verified 15:23); **O21 ruled 09:31 — point 9 CLOSED,
measured, no code change needed** (see row 9); the O22–O27 burst's fixes — tasks 021–023 — all landed
2026-12-02 (WITHDRAWN status 3f69ab3, cancel binding 77d63a1, OCR
decoy filters 6bcf739; O25/O26 ruled as-is, no code change). All nine
reading points are ruled and all their fixes are landed.

## How to verify locally (re-verified this tick on the integrated HEAD)

```bash
cd ~/projects/testlab && export PATH="$HOME/.local/bin:$PATH"
uv run analyst events ~/inbox/corpus/ChatExport_2026-11-02_sample            # ~seconds
uv run analyst events ~/inbox/corpus/ChatExport_2026-11-02_sample --charts   # ~9 min (OCR over the photos)
```

Both print 576 JSON lines — one record per observation, each either
`events` or a `no_signal` reason. Output contracts (byte-stable pins):

- default path sha256 `8f662214fd689b4bf89253e46120646ded2b38f21a78ca229a0bd39a29a1d606` (re-pinned 2026-12-02 on 3f69ab3, task 021 integrated; the pre-021 tree reproduced `d58cb53d…` byte-identical first — moves by design: exactly {9277}, the 81→74 bulk-closure set of the withdrawn blueprints; task 023 — a charts-only fix — reproduced byte-identical again on 6bcf739)
- `--charts` sha256 `43445756c75786220c9543fe4dfc508be2494cd6922e2c7c6c24e5aa46b92711` (re-pinned 2026-12-02 on 6bcf739, task 023 integrated; the pre-fix tree reproduced `ab347df4…` byte-identical first — moves by design: exactly {8763, 8792, 9111}, the timer-decoy resolution sites; 011 invariant intact — deltas confined to local.levels[].price and local.notes)

Measured content on the sample corpus:

- 675 events: exit 273, entry_resend 111 (101 exec "limit" + 10 null),
  entry_cancel 12, entry 108 (incl. 6 hedge SHORT),
  deferred_entry 80, stop_statement 53, take_level 24, size 8, stop_out 4,
  correction 2 (O22/O23, task 021: 7 bulk-closure exits of withdrawn
  blueprints drop at 9277 — 81→74)
- no-signal 63: commentary 56, channel_meta 4, voice 2, unprocessed 1
  (O16: the five retrospective/modal/phantom exit sites are commentary now)
- exit percent: 166 × "1.0", 95 fractional, 12 null (unknown remainder —
  never invented); O14: 8936 resolves to 0.8 of the 6 СП accumulated
  position (was 2.4 on the closed deal's stale take history); O15:
  9274 becomes stop_out@БУ (percent null — an outcome, not a share);
  O16: 8962's exit carries `ledger_redundant_close` (informational —
  the consumer treats "nothing to close" as confirmation)
- wire support: carried 203 / degraded 142 / uncarryable 330 (O17:
  отложка resends → degraded `6.2` execution_type limit; ENTRY_CANCEL →
  uncarryable `6.4`, no cancel carrier on today's wire; O19-B:
  stop-less placements → uncarryable `broker_requires_stop` — 227
  events, see the stop census)
- stop census (rebuilt fresh 2026-12-02 on this tree, default path,
  pin reproduced byte-identical; the O26 count folded in): 49 deals
  emit stop statements (53 events); 4 close via stop_out (xmr_l_2@8723,
  dash_l_6@8871, dusk_l_7@9090, ada_l_18@9274 — the O15 breakeven
  family); every stop word arrives AFTER the deal's first placement
  (49/49 deals with placements; btc_l_22's tag-reuse series has none)
  and the 73 placements on stop-word deals all render `stop_price:
  null` — the engine follows time, never leads it (O26); 141 deals
  carry no stop LEVEL in the ledger, 137 of them place, and their 227
  placement events (entry 74 / deferred 66 / resend 87, 225 messages)
  gain `no_stop_in_channel` + `broker_requires_stop`; the criterion is
  the LEVEL (path-independent, projection.py: the existence of the
  level is the profile's, a chart read only fills an existing level's
  price) — deals whose only stop is level-less (a post-close «в БУ»
  statement, icp_l_4@9166; the breakeven stop_out, ada_l_18) are named
  stop-less on the wire, honestly
- suppressed-BU divergence (O19-A): 43 exit events carry
  `divergence_channel_no_bu_broker_auto_bu` + `stop_ref_on_chart`
  (default path; `--charts` prices exactly one of them — 9227 →
  `stop_ref_715.1`, the other 42 stay on-chart references)
- chart-doubt visibility (--charts only, O20): 71 doubt events on 61
  messages carry `chart_doubt_count: 1` — flags no_chart_candidate 50 /
  ambiguous 15 / alignment 6; kinds stop_statement 45 / take_level 19 /
  deferred_entry 3 / entry 3 / entry_resend 1; the count note rides
  local.notes, never wire_notes; the default path carries none; O24(b)
  (task 023): the timer decoy filter resolved 9111's take event and
  turned 8763's two ambiguities into price-ordered alignments — 72 → 71
- deal ledger: 190 deals — 169 closed (exit_final 72, stop_out 4,
  bulk_keep 76, exit_bulk 17), 13 open, 3 untargeted, 10
  unknown-remaining, 8 withdrawn (O22/O23, task 021: terminal WITHDRAWN
  for cancelled never-activated blueprints — bound full cancel
  trx_l_9@8803, bulk 9001/9046/9200; withdrawn-then-reopened
  eth_l_20/ordi_l_5 keep their records; O14: btc_l_22 / eth_l_19 /
  icp_l_4 each close once at
  their true closer, no reopen; add-ons accumulate position_size_sp,
  engine state only, never serialized; O16: dusk_l_7 closes via its
  single stop_out, reopened=False)

## What Phase 8 acceptance needs from you

Per the roadmap: verify the composed product against the agreed action
classes and independent expected results **across local and live-input
boundaries, including uncertain and currently unsupported outcomes**.

1. **Rulings — COMPLETE**: all nine reading points AND all pending
   sub-rulings are ruled (O1–O28; the 2026-11-30 16:26–16:56 burst
   closed Q15–Q19 + the O20 count reading; O28 rules the production
   intake path). Every ruling that demanded code has its landed,
   verified fix — tasks 014–023, ALL LANDED 2026-12-02 (023: 6bcf739).
2. **Live smoke — PASSED 2026-11-30 17:40** (your test channel «Mozart
   Analyst Test» -1005690537237, bot @mozart_analyst_bot):
   `analyst live --charts` emitted 7 deltas on your live replay and
   every oracle semantic fired live — LIMIT resends, equal takes 1/2 →
   1/3 on edit, «без бу» divergence markers, entry_cancel (ledger
   WITHDRAWN per O22), chart_price from live OCR; the edit
   re-projected, the delete stayed invisible (the Bot API boundary,
   confirmed in vivo). Evidence:
   hermes/live-smoke/2026-11-30-output.jsonl. The live boundary is
   verified.
3. **Acceptance verdict — the one remaining step**: confirm or correct
   the composed behavior (this page + the pinned outputs are the
   surface). Corrections land as fix tasks before anything else;
   nothing self-grades. On the verdict: MISSION COMPLETE per O27 —
   the engine stays finished in this repo, no Analyst transfer.
4. **Optional, your call — the production intake (O28)**: the MTProto
   userbot relay (pure Python, a THIRD input adapter behind the same
   observation port: deletes become observable, no 24 h update
   window). If you want it in this mission: relay credentials
   (API_ID/API_HASH + a dedicated account session) at task start —
   never in the repo; a delete-semantics ruling is owed at its
   landing. Otherwise the engine stands as the deliverable per O27.

## Open reading points (all ruled)

| # | Point | What the product currently does |
|---|---|---|
| 1 | 8936, exit percent 2.4 | **CLOSED by O14 — landed (task 014, 9fd517e)**: percent resolves to 0.8 of the 6 СП accumulated position via the continuation's clean take history; verified at integration. |
| 2 | 9274 «вышла в ноль» | **CLOSED by O15 — landed (task 015, 3d5a223)**: stop_out with stop_kind=БУ (breakeven stop hit; the engine records the outcome); verified at integration 07:29 — 34/34 checks, diff set exactly {8723, 8871, 9090, 9274}, ada_l_18 closes stop_out@9274. |
| 3 | 8794 | **CLOSED by O14 — landed (task 014)**: a late message under a closed tag continues the economic position — eth_l_19 stays closed at 8794, the отложка change is the next deal's business. |
| 4 | 9090 | **CLOSED by O16 — landed (task 016, ffef14e)**: retrospective framing → COMMENTARY (the false exit 1.0 vanishes); the single stop_out is the closer; `ledger_redundant_close` local note when remaining=0 at emission. Verified at integration 08:38 — 42/42 checks, serialized diff exactly {8710, 8855, 8955, 8962, 9090, 9167, 9301}, 8962 the single note carrier, dusk_l_7 closes stop_out@9090 (reopened False). |
| 5 | entry_resend execution_type | **CLOSED by O17 — landed (task 017, 9561750/83a7a99)**: «поменял отложку» = cancel + place, execution_type LIMIT (a pending order is a limit by definition — derivation, not invention; the `6.4`/`execution_type_none` gap notes fall away for отложка resends, non-отложка resends keep null); «снял отложку» = cancel-only, a distinct event shape. Direction: the signal side builds the full LIMIT/cancel surface even where today's wire cannot carry it. Verified at integration 11:25 — diff exactly 112 ids on both CLI paths, events 682 (resend 111 = 101 limit + 10 null; entry_cancel 12), wire 291/288/103, ledger summary unchanged. |
| 6 | 8779 blue zone (with --charts) | **CLOSED by O18 — landed (task 018, 05e2515)**: the chart is the structural truth when a screenshot is present — two cyan lines = two pendings (две отложки), the entry splits equally; the message supplies size, default 1 СП. 8779: two add-on pendings 706.70 / 510.80, 2 СП split 1+1. Verified at integration 12:34 — 8779's size event carries `[extra_buy 510.80, extra_buy 706.70]` + `chart_zone_split: 1+1` (ambiguous marker gone); 8742/8804 split 1.5+1.5; diff exactly 180 ids default / 183 charts; ledger byte-identical. |
| 7 | 9227 stop fill 715.1 | **CLOSED by O19 (mirror-and-law)**: the engine mirrors the channel honestly and marked — the suppression note carries the stop reference it concerns (`stop_ref: 715.1`) plus the divergence marker «channel: no BU after this take; broker law: auto-BU — BU WILL be applied»; deals without any stop emit as-is (`no_stop_in_channel` + wire-side `broker_requires_stop`, uncarryable) — no stop is ever invented, fills come only from settings with an explicit source. Broker stays the law; divergences are countable markers with behavior predictions; no-stop and suppressed-BU counts join the acceptance tallies. **LANDED (task 019, e92e863) — verified at integration 14:24**: serialized diff exactly 268 ids on BOTH CLI paths (43 note-only carriers, all stay degraded; 225 placement-flip messages), wire 291/288/103 → 210/142/330, facts + ledger state semantically byte-identical, 9202 guard held; tallies: never-stop 141 deals, no-stop placements 227 (entry 74 / deferred 66 / resend 87), suppressed-BU 43 (stop_ref: 1 chart-readable — 9227/715.1 — 42 on-chart, 0 unknown); the 71 later-stop/priced-family placement events measured unmarked, as ruled. |
| 8 | chart-doubt flag dedup | **CLOSED by O20** — event-level dedup STAYS (one summary note per event, clean wire); the event's local notes gain `chart_doubt_count: N` — the fold is honest: one note, visible count of doubtful facts behind it. **LANDED (task 020, e50a6c2) — verified at integration 15:23**: --charts diff exactly the 61 spec ids, note-only (72 doubt events gain `chart_doubt_count: 1`, sum N=72, count note last of the doubt block, never in wire_notes); default path byte-identical (pin `d58cb53d…` unmoved); 682 events / wire 210/142/330 / ledger unchanged; facts 718 + ledger state semantically byte-identical (set-order dump artifact adjudicated); 011 invariant intact (351 chart-vs-default delta ids, per-id diff paths identical to the baseline pair). |
| 9 | Zero-exit phrase boundary (Q14, spec 015) | **CLOSED by O21 — measured, no code change needed (09:47 tick)**: trader-subject zero phrases = manual market exit at current price; position-subject = stop_out at breakeven (O15). Measured on the post-016 tree (o16-new-default.jsonl, code ffef14e): all 11 actionable ids already render `exit` events (8807/9014/9020/9045/8794/8863/8870×3/8967/9103/9104 — percent 1.0 on full closes; 8766 «около ноля» keeps percent null + `unknown_fraction`, honest); 9173 stays commentary — future-conditional speculation («возможно, все-таки выйдут хотя бы в ноль»), no asserted outcome. The subject-grammar discriminator O21 demands is exactly O15's implemented boundary. Owner validation note: automatic/manual distinction to be validated on live trades or backtest — recorded as a Phase-8 live-verification item. |

## Pending sub-rulings — ALL ANSWERED (O22–O27, 2026-11-30 16:26–16:56)

All nine numbered points above are ruled and their fixes landed. These
sub-questions were drafted during fix-spec writing (Q15/Q16 in spec 017,
Q17/Q18 in spec 018, Q19 in spec 019, the count reading in spec 020).
**The owner ruled every one of them in one burst on 2026-11-30
(16:26–16:56)** — each entry below keeps the live data the ruling
answered and carries the ruling; the full text is in ORACLE.md
O22–O27. Live data from the current build (default path, pin
`d58cb53d…`, --charts pin `b1e8eac6…`, 2026-11-30 15:23); all fix
tasks are landed — every item below carries landed data (019 landed
14:24, Q19 re-pinned; 020 landed 15:23, the O20 count line now shows
the notes as they exist in the output).

- **Q15 — never-activated cancel: ledger status — CLOSED by O22.**
  8790 announces trx_l_9 («Здесь поставил новую отложку» →
  deferred_entry, limit); 8803 («А вот эти 2 лимитки снял … #trx_l_9»)
  emits ENTRY_CANCEL (uncarryable `6.4`). The ledger keeps trx_l_9
  `status=announced, entry_levels empty, remaining 1.0` — it counts
  among the 14 open deals. **Ruling**: a pending is the deal's
  blueprint (limit order); cancelling ALL announced entry levels with
  no activation observed = terminal **WITHDRAWN**, excluded from the
  open count — trx_l_9 is withdrawn, not open. Partial cancel keeps
  the deal open; cancels after activation are level changes (O14
  family). → fix task 021. **LANDED (task 021, 3f69ab3) — verified
  2026-12-02 05:44**: trx_l_9 withdrawn@8803 (bound full cancel),
  excluded from the open count (13 open); serialized diff exactly
  {9277}, 42/42 default-path checks + 8/8 charts checks.
- **Q16 — bulk pending cancels — CLOSED by O23.** 9001 («⚠️ ВСЕ
  оставшиеся отложки пока что снял») and 9046 («Снял все
  оставшимся отложки…») emit ENTRY_CANCEL with no strategy_source_id
  and the `no_source_binding` note. **Ruling**: «ВСЕ оставшиеся
  отложки (пока что) снял» = withdrawal of every deal still in the
  blueprint state — the ledger resolves the target set from its OWN
  observed state (all announced deals with live entry levels and no
  activation → WITHDRAWN at that message's time); activated positions
  untouched; the serialized event may stay unbound (it targets a
  set); «пока что» needs no special state — a later re-place on the
  same tag is a new blueprint (O14 continuation). → fix task 021.
  **LANDED (task 021, 3f69ab3) — verified 2026-12-02 05:44**: 9001
  withdrew 5 blueprints (arb_l_8, chr_l_6, dusk_l_6, eth_l_20,
  uko_l_1), 9046 three (dash_l_8, ordi_l_5, zec_l_13), 9200 one
  (zec_l_16); the events stay unbound; 9277's keep-list closure drops
  the 7 withdrawn members (81→74 events); eth_l_20/ordi_l_5 reopened
  via their later exits with the withdrawal records kept.
- **Q17 — O18's count-arbitration scope — CLOSED by O24.** The chart
  arbitrates zone counts ONLY for the «по … линиям» cyan-zone family
  (8742/8779/8804, 3 sites); 8776/8763/8792/9111 stayed byte-identical
  (never-pick held). **Ruling**: two truths separated — (1) text
  cancels are TEXT-AUTHORITATIVE and BINDING: the engine resolves
  WHICH levels from the deal's own level set by the text's reference
  («первый тейк» → the next Take per O9; «эти 2 лимитки» → the two
  pendings per O22/O23) and cancels them in the blueprint/ledger; the
  chart NEVER arbitrates cancels (8776: the cancel binds to the
  deal's next-Take level; the 3 drawn green lines carry no
  authority); count/structure arbitration stays the «по … линиям»
  family (018 as landed). (2) Chart parse quality is a separate
  axis: OCR noise (leaked timer/axis texts, 8763/8792/9111) must be
  CAUGHT by extended decoy filters; what slips through is flagged
  (chart_doubt) and never silently overrides text. → fix task 022
  (level binding) **LANDED** (77d63a1, 2026-12-02: zero-delta
  verified — both pins and the ledger byte-identical, 432 passed);
  task 023 (decoy filters) **LANDED** (6bcf739, 2026-12-02 09:12:
  the timer colon family; --charts delta exactly {8763, 8792, 9111} —
  8763 fills 0.02287/0.02449, 9111 fills 0.5644, 8792's candidates
  cleaned (timer gone) but honestly still ambiguous; doubt 72 → 71;
  default path byte-identical; 443 passed).
- **Q18 — multi-zone pending renders ONE signal_price — CLOSED by
  O25.** Live: 8742's deferred_entry renders signal_price `"71560.0"`
  (first level ascending); both pendings live in local.levels and
  the split in local.notes (`chart_zone_split: 1.5+1.5`). **Ruling**:
  we build what the CHANNEL gives — multi-zone pendings render fully:
  `signal_price` carries the best single representative, BOTH levels
  and the split live in local, the second zone is NEVER dropped; the
  wire is a reference (ориентир), not a constraint — an adapter under
  any future divergence is a separate owner's task; the local block
  is the engine's true output surface, the serialized event a
  marked, never-narrowing projection. **No code change — the landed
  behavior is confirmed.**
- **Q19 — later-stop deals carry stop_price None at placement —
  CLOSED by O26.** Live: 49 deals emit stop statements; every one
  with a placement event in the export (48 — btc_l_22's tag-reuse
  series has none) renders `stop_price: null` at placement (e.g.
  aave_l_17 @8884 `entry`, market). **Ruling**: time-honesty is
  absolute — the engine emits what the channel says, in the order
  time delivers it, with no attempt to satisfy broker requirements
  (that surface is the ADAPTER's, never the channel engine's); the
  engine never looks into the future — in the export path the full
  corpus sits on disk and hindsight is technically possible and
  FORBIDDEN: the export stream must stay field-for-field with the
  live stream (the parity invariant, suite-tested since task 013).
  Later-stop placements stay unmarked; the count lives in the
  census/tallies; the temporal divergence (broker wants
  stop-at-entry, channel sends stop-later) is adapter territory per
  O25. **No code change.**
- **O20 count reading — CLOSED by O27** ("020 landed"). `chart_doubt_count: N`
  = the count of chart-doubt flag occurrences on the fact that
  produced the event. Landed data (new --charts pin `b1e8eac6…`,
  2026-11-30 15:23): the 72 doubt events now carry the note —
  `chart_doubt_count: 1` on each, sum N=72, inserted last of the doubt
  block, never in wire_notes; one event ← one fact, the profile
  dedups per fact, so N=1 on all 72 (61 messages) in this corpus —
  task 018's zone arbitration resolved the two size-kind ambiguities
  (8779/8804), which is why this is 72/61 now, not the 74/62 measured
  pre-018; the 87-vs-50 gap you saw pre-ruling is the negation
  filter (37 negated «без бу» stop_set facts never emit — exactly
  O19's surface), not a fold. The count is general-case honesty: a
  fact CAN carry several distinct flags, and then N is the true fold
  count. **No code change — pinned as landed.**

## Explicit unsupported outcomes (acceptance must cover, not excuse)

Per Contract readiness and CONTRACTS.md §6, these stay marked, never
silently substituted: no source-relative `2 СП` size override on today's
wire; no suppression of the broker's automatic stop-to-breakeven after
the first take; no candle-close stop trigger (a price-crossing triggered
order is not candle-close confirmation); in-place reprice is rendered as
cancel-plus-place. These plus O19's stop-less placements account for the
330 uncarryable + 142 degraded marks with named gap codes (`6.x`,
`unknown_fraction`, `broker_requires_stop`, …).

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
`source_page`). Real smoke: **PASSED 2026-11-30** (item 2 above;
evidence hermes/live-smoke/2026-11-30-output.jsonl). The deletes and
the 24 h window are Bot API limits, not Telegram's — O28's MTProto
userbot relay (the production intake, owner-gated) makes both
observable.

## After acceptance

**Phase 9 is VOID per O27 (2026-11-30): no Analyst transfer — the
finished engine in this repository is the deliverable.** On the owner's
verdict: MISSION COMPLETE (the driver self-removes and writes
FINAL-REPORT.md, per STATE).
