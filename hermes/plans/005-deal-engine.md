# Plan 005 — temporal deal engine backbone (product Phase 3)

Fifth task. Product roadmap Phase 3: the source-independent engine over
the interpreted facts. Base: tasks 002–004 (profile, 716 facts on the
corpus). Executor: musafir in `~/projects/testlab-musafir`, branch
`hermes/task-005-deal-engine` cut from `origin/hermes/build`.

## Scope split (read first)

- This task: Part A (fact-contract share scope, O2) + Part B (the deal
  ledger). It produces per-deal state and accounting, not wire events.
- NOT this task: broker-shaped event emission and no-signal output
  (task 006, per CONTRACTS.md), OCR (Phase 5), profile defect fixes
  (listed at the end — follow-up task).

## Part A — share scope in the fact contract (O2)

`InterpretedFact.share_scope: str | None` — `None` when `share` is
`None`; otherwise:

- `"original"` (default): plain fraction of the original allocation
  («треть», «2/3», «75%», «половину»).
- `"of_remainder"`: fraction OF what remains — O2 «половину остатка».
  Consumed = remaining × share.
- `"all_remainder"`: the fraction names the remaining amount itself —
  «оставшуюся 1/3», «последнюю треть», «вторую половину». Consumed = all
  remaining.

Profile matcher (share extraction zone, same line as the share token):

- `of_remainder`: fraction token followed by «остат…»/«оставш…»
  («половину остатка», «половину оставшегося»).
- `all_remainder`: «оставшуюся|оставшийся|последнюю|последний|вторую|второй»
  immediately before the fraction token («оставшуюся 1/3», «последнюю
  треть», «вторую половину»).

Rationale: O2's remainder semantics live in the line, not in the
structured verbatim («половину»); the engine must not read evidence —
channel grammar stays in the profile.

Corpus expectation: `of_remainder` on exactly 5 facts (8947, 8948, 9017,
9233, 9262); `all_remainder` on exactly 4 (8741, 9093, 9226, 9232); total
facts stay 716; every other field of every fact unchanged vs 004.

## Part B — the deal ledger

New package `src/analyst/domain/engine/` (module names free; public API
fixed). Stdlib only, dataclasses, pyright strict.

### Public API

- `DealLedger.build(facts: Iterable[InterpretedFact]) -> DealLedger` —
  single pass over facts IN SOURCE ORDER (the profile's yield order; do
  not re-sort — O6 interpolation is already ordered; a `time=None`
  fact keeps its position).
- `ledger.deals: Mapping[str, DealState]` — keyed by `deal_id`.
- `ledger.applications: tuple[FactApplication, ...]` — one per input
  fact: (message_id, kind, deal_id, action, note) where action ∈
  `create | revise | close | reopen | no-op | untargeted`. In-memory,
  derived, never persisted — the ledger is recomputed from observations
  per run (no second history).
- `ledger.untargeted: tuple[FactApplication, ...]` — engine-actionable
  facts with no deal and no resolution.
- `ledger.summary()` — the counts listed under «Integrator corpus check».

### DealState

- `deal_id`, `ticker` (lower-cased for matching), `side`, `timeframe`
  (latest non-None), `mode` (announcement mode).
- `status`: `ANNOUNCED → ACTIVE → CLOSED` (+ `CLOSED → ACTIVE` reopen
  path). `ACTIVE` means "has applied post-announcement facts" — the
  fill-vs-move distinction is NOT in the fact contract (recorded gap).
- `announced: tuple[int, datetime | None]` — first announcement
  (message_id, time); `never_announced: bool` for stub states.
- `size_directive: int | None` (latest SIZE_OVERRIDE with size_sp),
  `size_report: int | None` (latest SIZE_REPORT).
- `stop`: level (Level or None), `deferred: bool`, `breakeven: bool`.
- `tp_ladder: tuple[TpLevel, ...]`, `TpLevel = (Level, share, share_verbatim)`;
  `tp_deferred: bool`.
- `takes: tuple[TakeRecord, ...]` — (message_id, time, share,
  share_verbatim, share_scope, consumed) where `consumed` is the
  fraction of the ORIGINAL allocation eaten by the take (float or None).
- `remaining_share: float | None` — 1.0 at creation; see the accounting
  rules. `None` = unknown.
- `closed: tuple[str, int, datetime | None] | None` — (closer, message_id,
  time) of the LAST closure; `reopened: bool`.
- `corrected: bool`, `re_announced: bool` flags.

### Fact application rules

1. **deal_announced** → create `DealState` (fields above; announcement
   take levels form the initial `tp_ladder` with each level's share;
   deferred take level → `tp_deferred`). A re-announce of an existing
   deal_id: record, set `re_announced` (corpus: ton_l_9, algo_l_8,
   comp_l_3, sei_l_12). Any action fact whose `deal_id` was never
   announced → create a stub (`announced=None`, `never_announced=True`)
   and apply (corpus: btc_l_22, eth_l_19 — deals opened before the
   export window).
2. **entry_change** (non-negated, with deal) → `ANNOUNCED → ACTIVE`;
   the fact's entry levels become the current pending levels
   (superseding prior — the which-level gap is recorded, not guessed).
   Without deal → untargeted.
3. **tp_change** — all tp_change facts of ONE message form ONE ladder
   revision: replace `tp_ladder` with their levels (shares per fact).
   Level notes: `tp deferred` → ladder empty + `tp_deferred=True`;
   `tp level cancelled` → remove the FIRST ladder level (O9). Set a
   revision note in the application when superseding a non-empty ladder.
4. **breakeven_move** → `stop.breakeven=True`; `stop.level :=` the
   fact's level if it carries one (8703: 86230), else
   `Level(price=None, on_chart=True, role="stop", note="бу")` — never
   invent a price.
5. **stop_set** — negated («Без БУ» / «Стоп в БУ пока что НЕ», O3): the
   stop STAYS unchanged — record the stay, no move. Non-negated:
   `stop.level :=` fact level; `stop deferred` note → `stop.deferred=True`.
6. **stop_out** → close (closer `stop_out`); `remaining_share := 0`.
7. **exit_partial** → a take; accounting (in application order):
   - `share is None` → `consumed=None`; `remaining_share := None`
     (unknown, flagged).
   - `share_scope == "of_remainder"` → `consumed = remaining × share`.
   - `share_scope == "all_remainder"` → `consumed = remaining` (all of it).
   - else → `consumed = share`.
   - `remaining_share` is `None` → any take leaves it `None` (no math on
     unknown). Clamp at 0: if the arithmetic would go below 0, set 0 and
     flag `over_closed` in the application.
   - negated → no take (keep-list member).
8. **exit_final** → close (closer `exit_final`); `remaining_share := 0.0`.
9. **exit_bulk**:
   - non-negated with `deal_id` → close that deal (closer `exit_bulk`).
   - non-negated, `deal_id is None` (bare ticker) → O7 resolution: among
     deals with that ticker (case-insensitive), status ≠ CLOSED, pick
     the LATEST announcement time (tie → greater message_id); close it.
     No open deal → untargeted (recorded, never silently dropped).
   - negated (keep-list message): at that message, close ALL open deals
     except keep-members. Keep-members: negated facts with `deal_id`
     (that deal) and negated facts with a bare ticker (ALL deals of that
     ticker, case-insensitive). Side filter: the keep-set facts' side
     when uniform (8712: long); absent (9277: bare tickers, `side=None`)
     → close all open deals regardless of side, flag
     `bulk_side_unclear`. Corpus keep-lists: 8712 (7 tags), 9277
     (8 tickers: BTC, ETH, BNB, XMR, SOL, ADA, TRX, AVAX).
10. **size_override / size_report** (non-negated, with deal) → set
    `size_directive` / `size_report` (latest wins; `size_sp=None` →
    record only, no value change). Without deal → untargeted.
11. **correction** → record on the deal (`corrected=True`, application
    note); NO retroactive rewrite of applied facts (corpus corrections
    re-attribute deal identity — reading point for acceptance).
12. **commentary / channel_meta / unprocessed** → no state change;
    applications record `no-op`. UNPROCESSED message ids surface in
    `summary()` (O4 first-class).

**Post-close facts:** a non-negated engine action on a CLOSED deal
reopens it (`status=ACTIVE`, `reopened=True`, `remaining_share := None`
— the new position's base is unknown), then applies. Corpus case:
btc_l_22 (closed 8741, 8804 size add-on reopens, final closure 8941).

## Tests (`tests/test_deal_engine.py`, new; ~16)

Constructed `InterpretedFact` fixtures only (corpus files are not
fixtures — house rule). Cover: share math original vs `of_remainder` vs
`all_remainder` vs unknown; over-close clamp+flag; «Без БУ» stop-stays
(O3); breakeven with and without price; O9 cancel removes first ladder
level; deferred TP/stop flags, no invented prices; bulk tag-close,
keep-list all-but (side filter + `bulk_side_unclear`), bare-ticker O7
latest-open (incl. tie → greater message_id), no-target → untargeted;
exit_final remaining exactly 0.0; stop_out; reopen on post-close action,
last closure stands; orphan stub + `never_announced`; re-announce flag;
correction recorded without rewrite; UNPROCESSED surfaced; single-pass
source order (a `time=None` fact applied in position).

## Integrator corpus check (driver expectations, computed from the
716-fact stream at 004 HEAD)

- deal ids: 186 (184 announced + 2 never-announced stubs: btc_l_22,
  eth_l_19); re-announced: 4.
- closed at end: 172 (170 announced: bulk-keep 84 [8712 + 9277],
  exit_bulk 16, exit_final 67, stop_out 3; + 2 stubs via exit_final).
- open at end (14): avax_l_19, btc_l_23, btc_s_6, eth_l_20, inj_l_10,
  lkoh_l_1, near_l_9, nvtk_l_1, op_l_7, ozon_l_1, sol_l_24, sol_l_25,
  trx_l_10, trx_l_9.
- btc_l_22 multi-episode: first close 8741, reopen 8804, final 8941.
- untargeted facts: 13 (exit_final 8710/8855/8955/9167/9301, exit_bulk
  9293 ×2, entry_change 8973/9001/9046, exit_partial 9283,
  size_override 9015/9118).
- deals with unknown remaining (a share=None take): 10 (cc_l_1, comp_l_2,
  dusk_l_4, hype_l_8, link_l_11, sol_l_24, strk_l_2, uni_l_9, vvv_l_1,
  zec_l_11).
- UNPROCESSED: message 9165 (1).
- Part A: of_remainder 5 (8947, 8948, 9017, 9233, 9262), all_remainder
  4 (8741, 9093, 9226, 9232), facts total 716, all else unchanged.

## Known input defects (recorded; profile follow-up 006, NOT this task)

- 9293: market prose emitted exit_bulk INJ/BTC (no exit verb) — false
  positive; engine records the facts untargeted.
- 9176: status statement «оба поставленных ранее ТП актуальны» parsed
  as tp_change — under replace semantics it destroys a 2-level ladder.
- 9015/9118: «Сократился в позах» → size_override without deal/size —
  should be commentary.
- Which-TP-changed not carried («Последний ТП поднял повыше»).
- Fill-vs-move entry distinction absent from the fact contract.
- 8756 «разделил тейк пополам»: one level, no share — the 2×½ outcome
  not structured (cf. 8793's two share=0.5 facts).
- 9277 keep-list side («лонгов») lives in evidence only.

## Constraints

Same as 002–004: stdlib only, pyright strict, ruff, no new deps, no
invented prices/times/shares/levels. Gates green before the push.
Deliverable: branch pushed from musafir's own clone (explicit-URL push
recipe), report with files, decisions, tests, pytest last line
verbatim, commit hash.
