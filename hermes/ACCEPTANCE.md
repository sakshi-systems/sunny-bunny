# ACCEPTANCE — product Phase 8 brief for the owner

> One page of facts for the acceptance decision. The oracle is yours
> (ORACLE.md O1–O25); agent tests are regression only, never the
> acceptance authority. Rulings you give here extend the oracle as new
> O-numbers, verbatim.

## Status of the build (code tree e50a6c2; oracle fixes 014–020 landed + O21 measured; oracle burst O22–O25 ruled 2026-11-30 16:26–16:43, fix tasks 021–023 queued)

| Roadmap phase | State | Where |
|---|---|---|
| 1 — input facts, oracle | Landed: EXAMPLE-SET.md (51 observations), ORACLE.md O1–O21 | hermes/ |
| 2 — saved-export reader + CLI | Landed (task 002) | `analyst observations` |
| 3 — temporal deal engine | Landed (tasks 005–007): ledger + projection + result form | src/analyst/ |
| 4 — first-channel text profile | Landed (tasks 002–006): 719 facts, 574/574 text covered | src/analyst/ |
| 5 — chart evidence (real OCR) | Landed (tasks 009–011): RapidOCR, in-service, Python-only | src/analyst/ |
| 6 — composed local path + wire adapter | Landed (task 008) | `analyst events` |
| 7 — live Telegram receipt | Landed (tasks 012+013): transport + mapping + live loop + `analyst live` CLI | src/analyst/ |

Gates at HEAD: pyright 0/0/0, ruff clean, pytest **403 passed** (15:23
delivery-reactor cycle, task 020 integrated, e50a6c2; +2 O20 tests;
fresh worktree: "403 passed in 42.76s"; integrated main checkout: "403
passed in 17.09s").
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
measured, no code change needed** (see row 9). All nine reading points
are ruled and all their fixes are landed.

## How to verify locally (re-verified this tick on the integrated HEAD)

```bash
cd ~/projects/testlab && export PATH="$HOME/.local/bin:$PATH"
uv run analyst events ~/inbox/corpus/ChatExport_2026-11-02_sample            # ~seconds
uv run analyst events ~/inbox/corpus/ChatExport_2026-11-02_sample --charts   # ~9 min (OCR over the photos)
```

Both print 576 JSON lines — one record per observation, each either
`events` or a `no_signal` reason. Output contracts (byte-stable pins):

- default path sha256 `d58cb53d65dca62123fa63e7a0ab3fd95f712828d09d49c1c57f39388c47fb15` (re-pinned 14:24 on e92e863, task 019 integrated; reproduced byte-identical on e50a6c2 — task 020 leaves the default path untouched: the doubt surface is charts-only)
- `--charts` sha256 `b1e8eac63886c4613b6ae6d7553196d64063a482c95ffe25f917c4f6b186fc3d` (re-pinned 15:23 on e50a6c2; the pre-020 tree reproduced `3574d3c2…` byte-identical first — moves by design: exactly the 61 note-only ids whose 72 doubt events gain `chart_doubt_count: 1`)

Measured content on the sample corpus:

- 682 events: exit 280, entry_resend 111 (101 exec "limit" + 10 null),
  entry_cancel 12, entry 108 (incl. 6 hedge SHORT),
  deferred_entry 80, stop_statement 53, take_level 24, size 8, stop_out 4,
  correction 2
- no-signal 58: commentary 56, channel_meta 4, voice 2, unprocessed 1
  (O16: the five retrospective/modal/phantom exit sites are commentary now)
- exit percent: 173 × "1.0", 95 fractional, 12 null (unknown remainder —
  never invented); O14: 8936 resolves to 0.8 of the 6 СП accumulated
  position (was 2.4 on the closed deal's stale take history); O15:
  9274 becomes stop_out@БУ (percent null — an outcome, not a share);
  O16: 8962's exit carries `ledger_redundant_close` (informational —
  the consumer treats "nothing to close" as confirmation)
- wire support: carried 210 / degraded 142 / uncarryable 330 (O19:
  stop-less placements → uncarryable `broker_requires_stop` — 227 events
  on 225 messages of the 141 never-stop deals; O17: отложка resends →
  degraded `6.2` execution_type limit; ENTRY_CANCEL → uncarryable
  `6.4`, no cancel carrier on today's wire)
- chart-doubt visibility (--charts only, O20): 72 doubt events on 61
  messages carry `chart_doubt_count: 1` — flags no_chart_candidate 50 /
  ambiguous 18 / alignment 4; kinds stop_statement 45 / take_level 20 /
  deferred_entry 3 / entry 3 / entry_resend 1; the count note rides
  local.notes, never wire_notes; the default path carries none
- deal ledger: 190 deals — 176 closed (exit_final 72, stop_out 4,
  bulk_keep 83, exit_bulk 17), 14 open, 5 untargeted, 10
  unknown-remaining (O14: btc_l_22 / eth_l_19 / icp_l_4 each close once at
  their true closer, no reopen; add-ons accumulate position_size_sp,
  engine state only, never serialized; O16: dusk_l_7 closes via its
  single stop_out, reopened=False)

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

## Pending sub-rulings (Q15–Q19 + the O20 count reading; surfaced while writing the fix specs)

All nine numbered points above are ruled and their fixes landed. These
sub-questions were drafted during fix-spec writing (Q15/Q16 in spec 017,
Q17/Q18 in spec 018, Q19 in spec 019, the count reading in spec 020) and
ride with the verdict request — each becomes an O-number, your wording
verbatim. Live data below is from the current build (default path, pin
`d58cb53d…`, --charts pin `b1e8eac6…`, 2026-11-30 15:23); all fix tasks
are landed — every item below carries landed data (019 landed 14:24,
Q19 re-pinned; 020 landed 15:23, the O20 count line now shows the notes
as they exist in the output).

- **Q15 — never-activated cancel: ledger status (spec 017 § Q15).**
  8790 announces trx_l_9 («Здесь поставил новую отложку» →
  deferred_entry, limit); 8803 («А вот эти 2 лимитки снял … #trx_l_9»)
  emits ENTRY_CANCEL (uncarryable `6.4`). The ledger keeps trx_l_9
  `status=announced, entry_levels empty, remaining 1.0` — it counts
  among the 14 open deals because the channel gave no closure event.
  Options: keep ANNOUNCED (nothing invented; the ledger never claimed
  an entry) vs a new CANCELLED terminal status excluded from open (new
  summary semantics). Manager: keep ANNOUNCED.
- **Q16 — bulk pending cancels stay unbound (spec 017 § Q16).** 9001
  («⚠️ ВСЕ оставшиеся отложки пока что снял») and 9046 («Снял все
  оставшимся отложки…») emit ENTRY_CANCEL with no strategy_source_id
  and the `no_source_binding` note — the ledger tracks no pending
  fills, so resolving «which pendings» would invent targets. Options:
  keep unbound vs proximity binding. Manager: keep unbound.
- **Q17 — O18's count-arbitration scope (spec 018; task 018 LANDED,
  05e2515).** The chart arbitrates zone counts ONLY for the
  «по … линиям» cyan-zone family (8742/8779/8804, 3 sites).
  Measured boundary evidence: 8776's take note is «tp level cancelled,
  taken at market» with 3 green candidates (cancelled lines stay
  drawn); 8763/8792/9111's green candidate lists contain leaked timer
  texts. The chart is not a reliable count source for those roles;
  take/stop/non-family counts keep the never-pick. Landed data
  (12:34, `--charts` pin `3cf6c49c…`): the charts-path diff is
  exactly the 183 family+default ids — 8776/8763/8792/9111 are
  byte-identical, the never-pick held. Options: family-only vs
  extend by a further ruling. Manager: keep family-only.
- **Q18 — multi-zone pending renders ONE signal_price (spec 018;
  task 018 LANDED, 05e2515).** Live: 8742's deferred_entry renders
  signal_price `"71560.0"` (first level ascending) in the wire's
  single price slot; both pendings live in local.levels
  (`entry@71560.0, entry@84090.0 «по голубым линиям»`) and the
  split in local.notes (`chart_zone_split: 1.5+1.5`); the take
  stays unsettled (`no_chart_candidate` — the take's). Options:
  keep (the wire cannot carry two prices; the levels carry both)
  vs drop the second level entirely. Manager: keep.
- **Q19 — later-stop deals carry stop_price None at placement (spec
  019; task 019 LANDED e92e863).** Live (default path, current build): 49 deals
  emit stop statements (the 019 census counts 47 later-stop; the
  2-deal edge is the non-later family); every one of them with a
  placement event in the export (48 — btc_l_22's tag-reuse series has
  no placement event) renders `stop_price: null` at placement, e.g.
  aave_l_17 @8884 `entry` (market). The stop arrives later — 8702
  btc_l_22 «Стоп в БУ», itself uncarryable per §6.5 (the chart fills
  it on `--charts`). O19-B is deal-scoped («without ANY stop»), so 019
  leaves them unmarked. Options: keep out of 019 (the ruling's
  wording is deal-scoped; the temporal surface exists if you want
  entry-time scoping later — blast radius 47 deals' placement events)
  vs scope entries too. Manager: keep out of 019.
- **O20 count reading (spec 020; task 020 LANDED e50a6c2).** `chart_doubt_count: N`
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
  count. If you read N differently at acceptance, it is a one-line
  change with the same blast radius. Manager: keep as pinned.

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
`source_page`). Real smoke = your item 2 above.

## After acceptance

Phase 9 — prepare the reviewed Analyst transfer patch (source + contract
provenance, Analyst ownership preserved). Separate from acceptance; not
started.
