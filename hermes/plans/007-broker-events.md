# Plan 007 — broker-shaped events + no-signal output (FINAL, on 1575f5d)

Seventh task. Builds the emission surface of the product roadmap: the
domain result form (broker-shaped events + explicit no-signal), the
projection from (observations, facts, ledger), the wire-support
classification per CONTRACTS.md §6, and the composed end-to-end CLI path
(roadmap Phase 3's output contract "broker-shaped result or no signal,
silent-result behavior checked" + Phase 6's local composition with one
minimal broker-facing serialization adapter). **SCOPE SPLIT (task-size
cap): task 007 delivers Parts A + B + C (domain result form, projection,
percent rules) with the projection-level integrator checks; Parts D + E
(wire adapter, classification matrix, CLI composition) are task 008 on
this same spec — do not build them in 007.** Executor: musafir, branch
`hermes/task-007-broker-events` cut from `origin/hermes/build` @ 1575f5d
(the 006-landed HEAD: 719 facts, ledger 190/174/16, 119 tests green).
Read `hermes/ORACLE.md` (O1–O13a), `hermes/CONTRACTS.md` (§3 §6 §8) and
`hermes/CHANNEL-RULES.md` first — they outrank this spec.

## Non-goals (hard)

- No gRPC transport, no grpcio/grpcio-tools, no proto stubs, no new deps
  (stdlib only, dataclasses like the rest of the domain). Wire records
  are JSON dicts that use the pinned proto's field NAMES — a local
  serialization, never a claim of transport or broker acceptance.
- No broker risk sizing, no stop execution, no suppression logic.
- No second emitted-signal history: the projection is a pure function
  computed on demand from (observations, facts, ledger); nothing is
  stored between calls (ARCHITECTURE anti-pattern).
- No OCR/chart reading (product Phase 5 later): chart levels stay
  `price=None` with their existing uncertainty flags carried forward.

## Part A — domain result form (`src/analyst/domain/signals/`)

`MessageResult` (frozen dataclass): `message_id`, `time` (the fact-side
message time, None allowed), `events: tuple[SignalEvent, ...]`,
`no_signal: str | None`. Invariant: exactly one of (events non-empty,
no_signal is not None) — NEVER both, NEVER neither (the silent-result
check of Phase 3). One MessageResult per OBSERVATION (576 for the
corpus), including observations that yield no facts.

`NoSignal` reasons (closed set): `voice` (O11 — no facts from voice),
`no_facts` (text observation, profile yielded nothing), `commentary`
(only COMMENTARY facts), `channel_meta` (only CHANNEL_META facts),
`unprocessed` (O4 — the standard dictionary could not parse it),
`negated_only` (only negated facts AND no ledger-resolved closure at
that message; the two all-negated keep-list messages 8712/9277 DO emit
events via their ledger closures, so this class is expected EMPTY in
this corpus — the enum member exists for other corpora).

`SignalEvent` (frozen dataclass) — starts from the wire shapes of
`signal_contract.proto` and extends where the channel needs more:

- `message_id: int` (provenance: the fact's message)
- `created_at: int | None` — Unix seconds from the fact time
  (CONTRACTS §4; export times are tz-aware, `.timestamp()` is exact);
  None when the fact time is None (pre-head continuation) — never
  invented.
- `kind: EventKind` (below)
- `strategy_source_id: str | None` — the deal_id join key (CONTRACTS §8:
  deal identity maps to strategy_source_id + direction); None for
  unbound action facts (untargeted), marked.
- `direction: Side | None`
- Entry-side fields (wire names): `signal_price`, `execution_type`
  ("market" | "limit" | "market_triggered_up" |
  "market_triggered_down" | None), `stop_price`, `stop_percent`.
- Exit-side: `percent: float | None` — the wire convention (share of
  what REMAINS, §3), computed per Part C; None when unknown.
- Local extensions (channel meaning the wire cannot narrow): `share`,
  `share_scope` (source verbatim semantics), `size_sp`, `stop_kind`
  (СЛ/СТ/МДС/ЛС/БУ stay DISTINCT per CHANNEL-RULES), `levels`,
  `notes: tuple[str, ...]`.

`EventKind` values:

| kind | source facts | wire carrier |
|---|---|---|
| `entry` | DEAL_ANNOUNCED mode=current (102) AND mode=hedge_short (6) | carried (execution_type "market"; hedge_short → direction SHORT + local note `hedge_short` — the wire carries the direction, the hedge MEANING is local) |
| `deferred_entry` | DEAL_ANNOUNCED mode=pending (отложка, 80) | degraded: limit semantics only (§6.2) |
| `entry_resend` | ENTRY_CHANGE (and re-stated corrections, 123) | carried: same (source_id, direction), new signal_price — stateless correlation (§3, §6.4) |
| `exit` | EXIT_PARTIAL / EXIT_FINAL fact-level (187) + bulk-resolved EXIT_BULK per closed deal (101) | carried only when percent resolves to 100; fractional/unknown → §6.1 mark |
| `stop_out` | STOP_OUT (3) | uncarryable: broker-side execution report, no producer carrier |
| `take_level` | TP_CHANGE (incl. O13a splits, 24) | uncarryable (§6.5: no per-level carrier at this pin) |
| `stop_statement` | STOP_SET / BREAKEVEN_MOVE non-negated (53) | uncarryable (§6.5/§6.7; BU conflicts with the broker's automatic post-take move — contract readiness) |
| `size` | SIZE_OVERRIDE / SIZE_REPORT (8) | uncarryable: source-relative size (contract readiness) |
| `correction` | CORRECTION (2) | uncarryable: local note; the corrected re-send comes from the re-stated fact |

## Part B — projection (`project(observations, facts, ledger)`)

Pure function in `domain/signals/` (name the module as fits):
- Materialize observation ids once; every observation id gets exactly
  one MessageResult (facts grouped by message_id in source order;
  observations with no facts → no_signal by class: voice → `voice`,
  else `no_facts`).
- Per fact kind → event per the Part A table. Stacked facts stack
  events. Negated facts (keep-list «кроме:», the stop-stays fact of
  «Без БУ» O3) NEVER emit events themselves.
- `entry`/`deferred_entry`: levels from the announcement; stop level →
  stop_price (chart level → None + level_on_chart note); stop_percent
  stays None (distance never stated — never invent); size_sp → local
  extension; entry `percent` stays None (source-relative size is not
  convertible — contract readiness), size directive noted.
- `deferred_entry`: execution_type "limit" + signal_price = the pending
  level price (None when on chart → wire note); note
  `triggered_semantics_degraded_to_limit` (§6.2).
- `entry_resend`: from the ENTRY_CHANGE fact's levels; same
  strategy_source_id + direction; §3 cancel-plus-place note.
- `exit` fact-level (EXIT_PARTIAL/EXIT_FINAL): one event per fact,
  `percent` per Part C. exit_final → note
  `full_close_is_cancel_then_exit_100` (§3). Stub deals
  (never_announced) → note `never_announced_deal`. Untargeted exit
  facts → source_id None + `no_source_binding` note.
- `exit` bulk-resolved (EXIT_BULK): **from the ledger's DEAL STATES,
  not the applications log** — the applications log records one app per
  FACT (9277's single app covers 82 deals), so per-deal resolution
  reads `deal.closed`: every deal whose `closed[1] == message_id` with
  closer in (`exit_bulk`, `bulk_keep`) emits ONE exit event
  (strategy_source_id = the deal, direction = the deal's side, percent
  1.0, full-close note). The keep-member deals emit NOTHING. This
  makes the two all-negated keep-list messages emit their closure
  events: 8712 → 2 exit events (1000pepe_l_25, wlfi_l_1), 9277 → 82
  (all longs minus the 8 keep-tickers). Order events by deal_id for a
  deterministic stream.
- Deal-level statements the ledger already consumed (SIZE_REPORT
  denominators) → `size` event with size_kind report (informational,
  still an event — the channel said something structured).
- «Без БУ» (O3): the exit fact emits its exit event; the negated
  stop-stays fact emits nothing but the EXIT event carries the note
  `auto_bu_suppression_requested_not_carryable` (the broker moves the
  stop to BU automatically after the first take — contract readiness).
- 9274 «вышла в ноль» (owner reading point, unresolved): its exit
  event carries the note `reading_point_exit_at_breakeven_vs_price_returned`.

## Part C — percent-of-what-remains (CONTRACTS §3, O2/O13)

§3: "for a level that closes: the position's free volume (whatever
isn't already claimed by pending levels)… a percent of what remains can
never oversell." The percent is the FRACTION of the free volume the
exit closes — knowable even when the absolute free volume is not:

- EXIT_FINAL (any share/scope, incl. share None) → percent = 1.0 — a
  stated full close closes everything that remains. The share stays a
  local extension (e.g. 9226's 0.5 = the remainder's size, still 100%
  OF the remainder).
- Bulk-resolved exits (Part B) → percent = 1.0.
- EXIT_PARTIAL `all_remainder` → percent = 1.0 (none in this corpus).
- EXIT_PARTIAL `of_remainder` → percent = share («закрыл половину
  остатка» → 0.5 — half of whatever remains, knowable regardless of
  ledger unknowns).
- EXIT_PARTIAL `original` → percent = share / remaining_before, where
  remaining_before = 1 − Σ consumed of the deal's TakeRecords strictly
  BEFORE this message (the ledger appends takes in processing order).
  Any prior consumed None → percent None + `unknown_fraction`. If
  remaining_before ≤ 0 → percent None + `overclose` note (the §3
  oversell guard — never emit a percent that would oversell).
- EXIT_PARTIAL share None → percent None + `unknown_fraction`.
- Never invent, never default (O12's 1-СП default is a SIZE default,
  not a share default — shares stay unstated).

## Part D — wire adapter (`src/analyst/adapters/output/`)

`serialize(result) -> dict` for JSON lines: the event's wire fields
under the pinned proto's snake_case names (strategy_source_id,
direction LONG/SHORT, stop_percent, stop_price, percent, created_at,
signal_price, execution_type), plus `kind`, `wire_support`
("carried" | "degraded" | "uncarryable"), `wire_notes` (the §6 gap
numbers / contract-readiness gaps that apply), and the local extension
fields under a `local` sub-object. Rules:

- execution_type is always explicit on entries (the proto comment: an
  absent value MUST be read as market — never rely on that default).
- percent renders as a string (proto type) with no silent rounding.
- A None that blocks wire-riding (created_at, signal_price on a
  deferred entry, source_id) ALWAYS produces a wire_note naming it.
- The classification matrix is data (a table the tests walk), not
  scattered ifs: kind × field-conditions → support class.

## Part E — CLI composition (Phase 6 local path)

`analyst events <export_dir> [--limit N]` (new subcommand beside
`observations`): read_export → `TradersTeamTextProfile().parse_all` →
facts list → `DealLedger.build(facts)` → project → serialize → one JSON
line per MessageResult. Exit code 0; stdlib only.

## Integrator corpus check (FINAL — computed on 1575f5d, exact)

- 576 MessageResults, one per observation; the one-of invariant holds
  on every record.
- No-signal tally: voice 2 (8787, 9284); unprocessed 1 (9165);
  commentary_only 51; channel_meta_only 4; no_facts 0; negated_only 0
  (8712/9277 are EVENTS via their ledger closures). Event messages:
  518 (516 fact-level + 8712 + 9277).
- Event tally: entry 108 (102 current + 6 hedge_short: 8808, 8809,
  8833 ×3, 8835 — all direction SHORT); deferred_entry 80;
  entry_resend 123; exit 288 (108 exit_partial + 79 exit_final +
  101 bulk-resolved); take_level 24; stop_out 3; stop_statement 53;
  size 8; correction 2. TOTAL 689 events.
- Exit percents: 1.0 → 80 fact-level (79 exit_final + 1 original-scope
  resolving exactly 1.0) + 101 bulk = 181; fractional 95 (8
  of_remainder + 87 original); None 12 (11 exit_partial share None +
  1 unknown-chain: a prior take with consumed None).
- Wire support: carried 412 (entry 108 + resend 123 + percent-1.0 exits
  181); degraded 187 (deferred 80 + fractional 95 + percent-None 12);
  uncarryable 90 (stop_out 3 + take_level 24 + stop_statement 53 +
  size 8 + correction 2).
- Spot ids (post-006 readings, exact): 8702 → exit percent 2/3
  (original scope, remaining 1.0); 8882 → exit percent 0.5
  (of_remainder), §6.1 mark; 8947 → exit percent 0.5; 8741/8941/9093/
  9226/9274 → exit percent 1.0; 8756/8757/8763/8791/8792 → two
  take_level events each (split halves, of_rung shares local); 8793 →
  two take_level events, share 0.5 original (O13a branch 1); 9015/9118
  → size events, source_id None, no_source_binding; 8712 → 2 exit
  events (1000pepe_l_25, wlfi_l_1), the 7 keep-members emit nothing;
  9277 → 82 exit events, the 8 keep-tickers' deals emit nothing;
  9165 → no_signal unprocessed; 8787/9284 → no_signal voice; 9293/
  9176/9283 → commentary-only results (no events).
- Ledger consistency: every CLOSED deal's closure message (174 deals,
  closed tuple) emitted a terminal event (exit or stop_out); no
  terminal event for OPEN deals (16); UNPROCESSED stays exactly 9165.

## Tests (constructed fixtures only — corpus files are not fixtures)

Per mapping row (each EventKind from a fixture fact, incl. the
hedge_short → entry SHORT + note row); no-signal classes (incl. the
empty-in-corpus negated_only); negated-facts-emit-nothing; bulk
resolution from deal states (a keep-list fixture: 2 closed + 1 kept);
coverage records for no-fact and voice observations; percent conversion
every rule of Part C (exit_final share None → 1.0; of_remainder → share
even with an unknown ledger chain; original → share/remaining with the
unknown-chain and overclose guards; share None partial → None); wire
classification matrix walked end-to-end; entry explicit execution_type;
None-blocking wire notes; CLI `events` on a constructed mini-export
(argv-patched main, stdout captured, JSON lines parsed back). Keep
every existing test green (119 at base).

## Constraints

Same as 002–006: stdlib only, pyright strict, ruff, no new deps, no
invented values. Gates green before the push; branch
`hermes/task-007-broker-events` pushed from musafir's own clone with
the explicit-URL recipe; report with the event-kind / no-signal /
wire-support tallies, the spot-id checks, pytest last line verbatim,
commit hash.
