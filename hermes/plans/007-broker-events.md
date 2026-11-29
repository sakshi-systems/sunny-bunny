# Plan 007 — broker-shaped events + no-signal output (DRAFT on 318aca8)

Seventh task. Builds the emission surface of the product roadmap: the
domain result form (broker-shaped events + explicit no-signal), the
projection from (observations, facts, ledger), the wire-support
classification per CONTRACTS.md §6, and the composed end-to-end CLI path
(roadmap Phase 3's output contract "broker-shaped result or no signal,
silent-result behavior checked" + Phase 6's local composition with one
minimal broker-facing serialization adapter). Executor: musafir, branch
`hermes/task-007-broker-events`. STATUS: DRAFT — task 006 is in flight;
before dispatch, finalize this spec on the landed 006 HEAD (recompute the
integrator tallies, pin the exact base sha in the dispatch payload).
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
`negated_only` (only negated facts; expected 0 in this corpus).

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
| `entry` | DEAL_ANNOUNCED mode=current | carried (execution_type "market") |
| `deferred_entry` | DEAL_ANNOUNCED mode=pending (отложка) | degraded: limit semantics only (§6.2) |
| `entry_resend` | ENTRY_CHANGE (and re-stated corrections) | carried: same (source_id, direction), new signal_price — stateless correlation (§3, §6.4) |
| `exit` | EXIT_PARTIAL / EXIT_FINAL / bulk-resolved EXIT_BULK (one event per deal) | carried only when percent resolves to 100; fractional → §6.1 mark |
| `stop_out` | STOP_OUT | uncarryable: broker-side execution report, no producer carrier |
| `take_level` | TP_CHANGE (incl. O13a splits) | uncarryable (§6.5: no per-level carrier at this pin) |
| `stop_statement` | STOP_SET / BREAKEVEN_MOVE | uncarryable (§6.5/§6.7; BU conflicts with the broker's automatic post-take move — contract readiness) |
| `size` | SIZE_OVERRIDE / SIZE_REPORT | uncarryable: source-relative size (contract readiness) |
| `correction` | CORRECTION | uncarryable: local note; the corrected re-send comes from the re-stated fact |

## Part B — projection (`project(observations, facts, ledger)`)

Pure function in `domain/signals/` (name the module as fits):
- Materialize observation ids once; every observation id gets exactly
  one MessageResult (facts grouped by message_id in source order;
  observations with no facts → no_signal by class: voice → `voice`,
  else `no_facts`).
- Per fact kind → event per the Part A table. Stacked facts stack
  events. Negated facts (keep-list «кроме:», the stop-stays fact of
  «Без БУ» O3) NEVER emit events — the ledger consumed them as filters.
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
- `exit`: one event per target deal (EXIT_BULK resolves per O7 through
  the ledger — the projection reads the ledger's applications log, it
  does NOT re-resolve). `percent` per Part C. exit_final → note
  `full_close_is_cancel_then_exit_100` (§3). Stub deals
  (never_announced) → note `never_announced_deal`. Untargeted exit
  facts → source_id None + `no_source_binding` note.
- Deal-level statements that the ledger already consumed (SIZE_REPORT
  denominators) → `size` event with size_kind report (informational,
  still an event — the channel said something structured).
- «Без БУ» (O3): the exit fact emits its exit event; the negated
  stop-stays fact emits nothing but the EXIT event carries the note
  `auto_bu_suppression_requested_not_carryable` (the broker moves the
  stop to BU automatically after the first take — contract readiness).

## Part C — percent-of-what-remains (CONTRACTS §3, O2/O13)

For an `exit` event, `percent` is the share of the deal's remaining
free volume at that message, from the LEDGER's accounting (TakeRecord
shares/consumed in order; remaining_before = 1 − Σ prior consumed):

- share_scope `of_remainder` → percent = share (the text already
  fractions the remainder).
- share_scope `original` → percent = share / remaining_before
  (e.g. «треть» then «треть» → 1/3, then (1/3)/(2/3) = 0.5 — the §3
  grid convention "50 then 100, not 50/50").
- share_scope `all_remainder` → percent = 1.0.
- Any unknown in the chain (share None, a prior consumed None,
  remaining None) → percent None + note `unknown_fraction` — never
  invented, never defaulted.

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

## Integrator corpus check (DRAFT — recompute on the landed 006 HEAD)

- 576 MessageResults, one per observation; the one-of invariant holds
  on every record.
- No-signal tally: voice 2 (8787, 9284); unprocessed 1 (9165);
  commentary-only / channel_meta-only / no_facts / negated_only —
  recompute (commentary facts exist inside action messages too; only
  commentary-ONLY messages count here).
- Event tally per kind and wire_support tally per class — recompute.
- Spot ids (post-006 readings): 8882 → one exit, percent 0.5
  (of_remainder), §6.1 mark; 8756/8757/8763/8791/8792 → two take_level
  events each (split halves, of_rung shares local); 9015/9118 → size
  events, source_id None, no_source_binding; 9274 → exit event with the
  owner reading point carried in notes; 9277 → exit events for each
  closed long deal, kept deals emit nothing; 8793 → two take_level
  events, share 0.5 original (O13a branch 1); 8741/8804/8941 (btc_l_22)
  → announce/entry_resend/exit chain; 9165 → no_signal unprocessed;
  8787 → no_signal voice.
- Ledger consistency: every CLOSED deal's closure message emitted a
  terminal event (exit or stop_out); no terminal event for OPEN deals
  (16 post-006); UNPROCESSED stays exactly 9165.

## Tests (constructed fixtures only — corpus files are not fixtures)

Per mapping row (each EventKind from a fixture fact); no-signal
classes; negated-facts-emit-nothing; coverage records for no-fact and
voice observations; percent conversion all four scopes + the
unknown-chain case; wire classification matrix walked end-to-end;
entry explicit execution_type; None-blocking wire notes; CLI
`events` on a constructed mini-export (argv-patched main, stdout
captured, JSON lines parsed back). Keep every existing test green.

## Constraints

Same as 002–006: stdlib only, pyright strict, ruff, no new deps, no
invented values. Gates green before the push; branch
`hermes/task-007-broker-events` pushed from musafir's own clone with
the explicit-URL recipe; report with the event-kind / no-signal /
wire-support tallies, the spot-id checks, pytest last line verbatim,
commit hash.
