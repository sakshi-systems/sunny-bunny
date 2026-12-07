# Phase 6 — Complete the local message-to-result path

## Gate

Phases 2 to 5 are composed here: saved-export input, the first profile and the common engine, behind a new CLI that prints the results. The Phase 1 result contract fixes what is printed. The phase closes by applying the [case set](../../../docs/workloads/telegram-signals-case-set.md) end to end in its two modes, the local acceptance.

## Problem today

Nothing is composed. [ARCHITECTURE](../../ARCHITECTURE.md) ("Composition root") has one composition root and one output adapter that serializes the shared result form and marks which results today's wire supports; the adapter is not selected per profile, and it is not the later adapter to a trading engine. The CLI, which this phase adds, reads the export and prints structured results ("Layer/Module Communication"). `AnalystSettings` selects the source mode and the channel and nothing else.

## Contracts the phase rests on

- The result preserves the channel's meaning and marks the incompatibilities listed in [Telegram signals](../../../docs/workloads/telegram-signals.md) ("Contract readiness"), without substituting broker behavior, without gRPC transport, and without a running core or broker ("Product boundary").
- A result the current wire cannot express is still produced; the mark says the wire cannot carry it, never that the broker executed it.
- Phase 1's pinned decision (b) applies: mismatches are marked, not resolved. The owner's principle is quoted in the Phase 1 note (`### O19`) and the no-look-ahead ruling in the Phase 3 note (`### O26`).
- The application flow is a per-observation step driven by a thin loop over the source port, never "read the whole export, then process", so live receipt reuses the same flow. The step's parameter is `Observation`, narrowed by a `match` with `assert_never`, and the photo fetch and the profile call stand inside the message branch. `Observation` has one kind after the Phase 2 task, so this `match` is the one place where the kinds are told apart: when Phase 7 widens the union, pyright fails there, not in the profile or the engine ([the Phase 7 note](07-receive-live-telegram-observations.md)).
- `ChannelProfileProtocol.interpret` returns the facts, an `Outcome`, or a `MissedMessage`, a new channel-domain value that holds an `Outcome` and a tuple of `TagReference` and `ReplyReference`, the references the profile read from a message it does not process ([Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts), A message the profile does not process). The flow branches three ways on that return: facts go to `DealEngine.step`; an `Outcome` is returned as it is; a `MissedMessage` goes to a second `DealEngine` entry beside `step`, which resolves the references as `step` resolves a fact's, records the hole on every known deal it finds and returns the outcome ([Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), A hole in a deal's chain). `Outcome` gains the deals the engine resolved, empty by default and written only by the engine.
- The engine behaviour the docs now state, each at its home in [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning): a stop-out takes the stop its fact states over the ledger's, and the first channel's two stop-out rows state a `breakeven` stop (Stops); a bulk selector by side or by exception skips a deal known only from a later fact (Bulk selectors); an entry-class fact under an open deal's tag yields the not-processed outcome with the closed reason `repeated announcement`, a new member of `ReasonCategory`, and changes nothing in the ledger (Repeated announcement); the later results of a deal with a recorded hole mark `levels` on every level whose share base is the remainder whatever its share, `stop` on the stop a stop-out or a pending change takes from the deal, and `deal` on the `redundant close` mark (A hole in a deal's chain).
- One engine instance serves one source: the ledger is keyed by tag and the record by message id, so composition builds one `DealEngine` per source. The flow and the output adapter take only what the engine's entries return, and read no `DealEngine.ledger`.
- The output adapter in `adapters/output/` derives the wire-support marks from the result's content by the rules of "Contract readiness" (Deriving the wire-support marks) and serializes the [printed form](../../../docs/workloads/telegram-signals.md#result-contract) (Printed form); `Result` carries no wire support. `adapters/cli` imports only `app` and the standard library ([ARCHITECTURE](../../ARCHITECTURE.md) "Dependency Rules").
- The flow's step returns results and outcomes and serializes nothing: it imports the domain and `ports` only, and no output port exists. The inner composition layer passes what the step returns through the output adapter, so what the inner layer yields is the printed lines. The acceptance therefore checks the printed result through the inner layer, and the CLI imports no domain type.
- Composition has two layers. The inner layer takes a source, its identity and a chart reader, and wires the flow, the profile, one engine and the output adapter, passing what the flow's step returns through the adapter; the outer layer reads the settings, builds the real source, identity and reader, and calls the inner. The identity is read once, from the reader's own attribute and not from the port. The profile registry lives in composition, keyed by source identity, and one profile may stand under several identities: the first profile stands under the title of the saved export, and an identity with no profile stops the CLI loudly, naming it ([Observations](../../../docs/workloads/telegram-signals.md#observations), Source identity).
- The local acceptance applies every case of the [case set](../../../docs/workloads/telegram-signals-case-set.md) in the two modes of its "Applying the set": each compared field is checked against the printed result, and a reading a case marks unchecked stays unchecked. The slice mode feeds each case's messages to a fresh engine through the inner composition layer with the case feeder, and runs in the default gate with real OCR on the case photos. The whole-export mode feeds the whole export through one engine by the same inner layer and compares the case messages; it carries the `export` marker and is deselected by default, since its OCR takes minutes, and the acceptance task's verification and the phase closure run it.
- The acceptance declares its misses in both modes, in a set whose entry is the rule that leaves a message so, never what the reader outputs, as Phase 5 declares its chart gaps. The set holds 8763, 8768, 8774 and 8833, each for the chart rule that leaves its elements unfilled, and 8936 for its `market` execution kind alone: only a fill drawn on the chart settles it and the chart evidence does not carry one ([Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts)).
- Cases 8768 and 8774 are both pending changes stating no stop, yet 8768 expects the stop `none` with a stop uncertainty and 8774 expects no stop. A stop-less change reports the stop its deal holds, which gives both cases their expected results ([Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Changes and cancels); the engine change lands in Phase 4.
- This phase declares `ChartEvidenceProtocol` in `ports/` with the flow that consumes it: one method that takes the observation's `Photo` and returns the domain's chart evidence type, or none for a photo that cannot be read, with nothing provider-shaped in it ([ARCHITECTURE](../../ARCHITECTURE.md) "What varies"). Phase 5 lands the evidence types in `domain/signals/` and the concrete adapter in `adapters/ocr/`.
- The flow obtains the chart evidence eagerly, once for every observation that carries a photo, and hands it to the profile beside the observation; an observation with no photo gets no evidence, and neither does one whose photo cannot be read. The flow passes the photo's reference through unread ([Observations](../../../docs/workloads/telegram-signals.md#observations), Media).
- Nothing is transferred into the Analyst; the broker adapter is a later one, outside the product ([Experiments](../../../docs/experiments.md) "Later adapter").

## Carried points, now settled

- After a message of a deal's chain is not processed, the deal's later results mark the elements the engine took from the ledger; the profile yields the references the message names and the engine resolves them. [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning) (A hole in a deal's chain) states the rule, its stated limit and the limit's measured size.
- Only the deal's state can tell a stale chart level from a live one, and the stateless profile cannot. The limit stays where the [chart grammar](../../../docs/workloads/telegram-signals.md#first-channel-chart-grammar) (Stale lines) puts it, with its composed figure; the engine is not the place, and the profile stays stateless.

## Owner's words that are the reason

The wire is a guide, multi-level pendings stay visible, and the product is the channel's engine:

Owner, `### O25 — a multi-zone pending and the wire's one price slot (2026-11-30, Q18)`:

> ты всё правильно говоришь - мы строим то, что даёт канал. Провод для нас - ориентир. Если что то не будет потом совпадать - под это будет построен адаптер.
> То есть мой выбор :
> 2. O17-стратегия: многозонность должна оставаться видимой со стороны сигналов — тогда проводу придётся вырасти под неё (multi-level слот), а не нам сжаться под него
>
> и 3 - тоже логично звучит, только мы не строим адаптер. Наша задача - движок данного тг канала.

Nothing moves into the Analyst:

Owner, `### O27 — the transfer into the Analyst (2026-11-30)`:

> в аналиста мы ничего не будем переносить. Всё должно остаться в готовом виде в этом репо. Это точка в нашей миссии.
