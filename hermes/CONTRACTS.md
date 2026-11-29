# CONTRACTS — tradeoxy wire contracts at the pinned revisions

Manager-read contract notes for the signal engine's wire-facing surfaces
(product roadmap Phases 6-7). Read from the read-only tradeoxy clones at
the pinned revisions (see JOURNAL run card):

- tradeoxy_core @ 1aa1e99 — `proto/tradeoxy/v1/{signal_contract,signal,
  common,external}.proto`, `docs/grpc-contract.md`,
  `docs/backtest-replay/06-external-intake.md`
- tradeoxy_broker @ 760df95 — `docs/architecture/order-execution-model.md`,
  `docs/design/telegram-signal-producer.md`
- tradeoxy_analyst @ f956328f — `CLAUDE.md`, `README.md`,
  `.ai-factory/handoffs/04-live-signal-producer.md`

Authority rule (analyst CLAUDE.md, hard rule): **the broker repo is the
final authority on endpoint paths and wire contracts** — never "correct"
them from other sources. This file records what the sources say, plus the
reading points where they disagree and what the wire cannot carry.

## 1. Live door — gRPC `SignalIngressService.PushSignals`

(`signal.proto` @1aa1e99; analyst handoff 04; telegram-signal-producer.md)

```
service SignalIngressService {
  rpc PushSignals(stream SignalEvent) returns (PushSignalsResponse);
}
message PushSignalsResponse { int64 accepted = 1; }
```

Proto comment verbatim: "Analyst live-signal push. Broker-hosted,
analyst-called — core defines only, does not implement or boot-load a
server."

- Transport: **internal gRPC, service-key tier** — a static
  `ANALYST_API_KEY` authenticates the channel, the acting `userId`
  travels per request, ownership checked server-side. Never the public
  webhook (third-party path), never the GUI JWT door.
- **Core is not involved in the live path** (handoff 04: a relay through
  core adds a hop for zero value). Analyst → broker directly.
- The analyst is a *producer-agnostic* producer — same class as
  TradingView, `origin: system`; nothing analyst-shaped in the broker's
  data. It rides the standard entry/exit strategies, nothing custom.
- The return is a single count (`accepted`); no per-signal ids, no
  receipts. Channel↔source bindings and parsing profiles live in the
  analyst project, never broker-side.
- Diversification (symbol ceiling per exchange account) is the broker's
  policy, checked at subscription activation; the producer pre-checks
  via the provisioning surface and parks a refused market rather than
  retry-spamming.

## 2. Wire messages (`signal_contract.proto` @1aa1e99)

`SignalEvent` is a oneof: `filter_indicator = 1 | strategy_entry = 2 |
strategy_exit = 3`.

`StrategyEntrySignal` (field numbers verbatim):

| field | type | notes |
|---|---|---|
| 1 `strategy_source_id` | string | correlation key |
| 2 | **reserved "symbol"** | symbol is NOT on the signal |
| 3 `direction` | Direction | LONG=1 / SHORT=2 |
| 4 `stop_percent` | string | stop distance as percent (scale) |
| 5 `stop_price` | string | absolute stop price |
| 6 `percent` | string | share of what remains (see §3) |
| 7 `created_at` | int64 | Unix seconds |
| 8 `signal_price` | optional string | "MultiChan always sets it; `percent` (field 6) unchanged"; for a deferred entry it is the limit/trigger price |
| 9 `execution_type` | optional OrderType | "Absent or ORDER_TYPE_UNSPECIFIED MUST be read as market — a wrong default silently flips existing market strategies to limit" |

`OrderType` (`common.proto` @1aa1e99) has exactly: UNSPECIFIED=0,
MARKET=1, LIMIT=2. `Direction`: UNSPECIFIED=0, LONG=1, SHORT=2.

`StrategyExitSignal`: `strategy_source_id = 1`, reserved "symbol" = 2,
`direction = 3`, `stop_price = 4`, `created_at = 5` — **no percent
field, no execution_type** (wire-honesty gap, §6).

`FilterIndicatorSignal`: `owner_id`, `symbol`, `name`, `value`,
`created_at` (this one *does* carry symbol).

Also in `signal.proto`: `SignalService.SubscribeSignals` (empty request
→ stream `SignalEvent`) — the broker→consumers stream; the analyst is
the *caller* of the ingress door, not a subscriber.

## 3. Semantics the engine's emissions must respect

(order-execution-model.md @760df95, "Signal contract")

- **Percent of what remains, never of the original.** For a level that
  opens: available liquidity; for a level that closes: the position's
  free volume (whatever isn't already claimed by pending levels). Grid
  conventions state two equal levels as 50 then 100, not 50/50. The
  convention is the guard: a percent of what remains can never oversell.
- **Entry command**: `execution_type` market | limit (gRPC face — §6 on
  the triggered types), market is the default; `signal_price` is the
  limit price for a deferred entry. "Placing an entry intent is the
  ordinary entry signal" — no separate placement verb.
- **Stateless correlation** (handoff 04, load-bearing): the signal path
  is one-way and returns no ids; the producer holds zero broker-side
  state. Correlation is `(strategySourceId, direction)`; at most one
  pending entry intent per (subscription, direction). Channel events
  map: **edited message (new price) → re-send the entry signal** with
  the same `(strategySourceId, direction)` and the new `signal_price`;
  **deleted message → exit signal** (cancels the pending intent). Never
  `PATCH /intents/:id` (take-only, `origin: user`-only).
- **Changing a level is cancel plus place, never a reprice** — "a
  repeated signal at a new price does not reprice a pending level in
  place" (broker model). Reading point: analyst handoff 04 says the
  broker "reprices the pending intent in place (the frozen risk
  decision is retained)" — contradicts the broker doc; broker is
  authority, but the producer-side action is identical either way
  (plain re-send), so the engine is unaffected. Flagged for the
  adapter spec.
- **Direction-scoped matching**: a signal matches only the order in its
  own direction; opposite direction asks for a new position.
- **Exit acts on free volume and cancels nothing**: an exit is a take
  at its own percent of free volume, never the whole position. A full
  close is two deliberate steps: cancel pending take levels, then exit
  at 100% of what's newly free. A deferred exit places a level rather
  than executing — how callers build their own grid, one level at a
  time.
- **A take filling retires pending entry levels** (an exit that closes
  a position is itself a take that filled) — orphan protection.
- **Order lifecycle**: an order is born on the first entry fill; no
  pending-open state. A pending entry intent counts exactly as an open
  order (in-flight checks, deactivation/deletion guards).
- **Stops**: a stop is a take at 100% — not a separate role or intent
  kind; trigger direction by side (`market_triggered_down` protects a
  long, `market_triggered_up` a short); **the first take's fill
  replaces the stop at breakeven** — moving to breakeven changes the
  price, never what the level is for; a stop always covers the
  remaining percent, so no residue is left uncovered by construction.
  Trailing/indicator-driven stops are outside the broker: the indicator
  sends an ordinary exit signal when its condition is met.
- **Anchor**: every take price is measured from the position's realized
  average open price (never a planned/requested price); the take grid
  and stop relay onto the new anchor when further entries fill. A
  supplied plan does not relay: its prices are literal producer values.
- **Authorship**: a grid the signal does not carry is settings-derived
  (the default); a supplied grid is authored by the producer; both
  complete. The seam is geometry (producer) against sizing (broker).

## 4. Time on the wire

(docs/grpc-contract.md @1aa1e99): an instant is a **Unix second count**
(int64) in every service of the tree and in both directions; an
unsuffixed field is seconds, without exception (`duration_ms` /
`timestamp_ms` name their units). `created_at` on every signal message.

## 5. Backtest face — core-pulled windowed reader

(`external.proto` @1aa1e99 + 06-external-intake.md; this is the
window-pull seam the testlab feeder must preserve)

```
service ExternalSourceService {
  rpc readSignals(ReadSignalsRequest) returns (stream SignalEvent);
  rpc register(RegisterRequest) returns (RegisterAck);
}
message ReadSignalsRequest { symbol, exchange, window_from (incl), window_to (excl) }  // Unix seconds, half-open [from, to)
message RegisterRequest { repeated source_ids, serve_from, serve_to }
message RegisterAck { bool accepted }
```

- **Core is the client and pulls**; core drives the cursor; the reader
  is stateless, never holds a clock, answers per window — a pull with
  nothing returns an empty stream **definitively** (pull-vs-push
  determinism), never silently.
- External records enter the replay stream as the live `SignalEvent`
  contract **verbatim**, `createdAt` already on the record — external-
  born and indicator-born signals indistinguishable at the broker's
  door; `external.proto` is never imported by `replay.proto`.
- Core rounds each sub-minute timestamp **up to the containing 1m
  close** at intake (fill realism, not lookahead). Core's job, not the
  producer's.
- The analyst self-registers on core's `register` (served source ids +
  window only; internal tier — endpoint is core env config; entries
  soft/idempotent). Auth: service-key-as-identity, not on the wire
  (`CORE_API_KEY` on readSignals metadata; `ANALYST_API_KEY` on
  register).
- Starter-is-the-producer: a run pulls exactly one producer's timeline
  (service-key start = the analyst's reader).
- Multi-symbol is not core's surface: N per-symbol dials/reads; the
  per-symbol subscriptions are created by the analyst's setup hat over
  the broker's gRPC provisioning surface.
- Live path never touches this face: live signals go broker-door
  directly, core uninvolved.

## 6. What the wire cannot carry (mark it, never silently substitute)

1. **Partial-exit fractions.** `StrategyExitSignal` at this pin has no
   percent field — the channel's "треть/половина" exit fractions cannot
   ride the exit wire. The broker model's "an exit is a take at its own
   percent of free volume" needs a carrier the pinned exit message does
   not give the analyst's door. The engine must mark the fraction
   uncarryable here (owner reading point; ties to EXAMPLE-SET Q's on
   partial exits).
2. **Triggered execution types.** The producer vocabulary is four
   (market, limit, market_triggered_up, market_triggered_down) but the
   gRPC `StrategyEntrySignal.execution_type` reuses `OrderType` =
   MARKET|LIMIT only — direction-triggered deferred entries (breakout/
   dip) cannot ride the pinned gRPC face; a deferred entry there is
   LIMIT + `signal_price` only. Отложка-class pending entries land as
   limit semantics on this door.
3. **No symbol on the signal** (field 2 reserved on both strategy
   messages): the symbol binding lives in the strategy source /
   subscription (setup graph), decided provisioning-side — the engine's
   deal→source mapping must be established there, not on the wire.
4. **No edit/delete events**: message edits and deletes are analyst-
   internal facts mapping to re-send/exit (§3); the wire never learns a
   message was edited.
5. **No declaration variant on the pinned proto**: the whole-structure
   "declaration" signal (authoritative plan statement, omissions
   remove) is designed in order-execution-model.md but absent from the
   pinned `signal_contract.proto` — only filter/entry/exit events
   exist. Take ladders have no per-level carrier on the pinned entry
   wire (entry carries one stop: `stop_price` + `stop_percent`); the
   channel's multi-level take ladder is settings-derived broker-side or
   uncarrried at this pin.
6. **No per-signal receipts**: `PushSignals` answers a count; stream
   status semantics (subscription-scoped status classes,
   subscribed-frame protocol in grpc-contract.md) are the transport's
   own contract, not signal-level acks.
7. **No exit execution_type** (pinned `StrategyExitSignal` has none):
   a deferred exit / grid-extension exit cannot declare its type on
   this message at this pin.

## 7. Analyst conventions (target shape for the future adapter)

(analyst CLAUDE.md @f956328f — stack decided and frozen on their side)

Python 3.12+; **pyright strict** in CI; **pydantic v2** at every
process boundary (decimals as strings, UUIDs lowercase — illegal wire
states unrepresentable); typed `Protocol`/ABC ports with adapters for
LLM/OCR/gRPC (messy ML quarantined); **grpcio + grpcio-tools** (not
betterproto) with **stubs regenerated from core's proto, never
hand-written**; SQLAlchemy 2.0 + Alembic (asyncpg), kept separate from
wire/domain types; manual constructor injection in the composition
root; **uv**; **ruff**; pydantic-settings; structlog (JSON lines);
**Telethon** (MTProto) for Telegram; pytest. Internal service-key tier,
never the PAT/external tier. Their hard rule "never commit without
explicit permission" is theirs, not ours (our repo has its own rules).

## 8. Implications for the testlab engine

- The 002 text profile stays wire-agnostic by design: `InterpretedFact`
  keeps price/percent/uncertainty explicit so the adapter can decide
  what rides the wire and what is marked uncarryable (§6).
- The emission surface (product Phases 6-7) targets
  `SignalIngressService.PushSignals` with `StrategyEntry/ExitSignal`
  and the §3 semantics; deal identity maps to `strategy_source_id` +
  direction; the stateless correlation contract means the engine never
  holds broker-side state — edits/deletes/corrections become
  re-sends/exits, and chart-level changes become new `signal_price`
  values.
- Every §6 gap needs an explicit owner decision in the oracle loop —
  never a silent substitution (wire honesty rule,
  references/domain-rules.md).
- Provenance for this file: revisions above; re-read the actual repos
  before implementing any wire semantics (testlab's own summaries are
  orientation, not the contract).
