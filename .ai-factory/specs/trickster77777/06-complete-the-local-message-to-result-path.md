# Phase 6 — Complete the local message-to-result path

## Gate

Phases 2 to 5 are composed here: saved-export input, the first profile and the common engine, behind a new CLI that prints the results. The Phase 1 result contract fixes what is printed. The phase closes by applying the [case set](../../../docs/workloads/telegram-signals-case-set.md) end to end, the local acceptance.

## Problem today

Nothing is composed. [ARCHITECTURE](../../ARCHITECTURE.md) ("Composition root") has one composition root and one output adapter that serializes the shared result form and marks which results today's wire supports; the adapter is not selected per profile, and it is not the later adapter to a trading engine. The CLI, which this phase adds, reads the export and prints structured results ("Layer/Module Communication"). `AnalystSettings` selects the source mode and the channel and nothing else.

## Contracts the phase rests on

- The result preserves the channel's meaning and marks the incompatibilities listed in [Telegram signals](../../../docs/workloads/telegram-signals.md) ("Contract readiness"), without substituting broker behavior, without gRPC transport, and without a running core or broker ("Product boundary").
- A result the current wire cannot express is still produced; the mark says the wire cannot carry it, never that the broker executed it.
- The local acceptance applies every case of the [case set](../../../docs/workloads/telegram-signals-case-set.md): each expected element, with its authority, is checked against the printed result, and a reading a case marks unchecked stays unchecked.
- The acceptance does not count as met the `market` execution kind of case 8936's close: only a fill drawn on the chart settles it and the chart evidence does not carry one ([Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts)).
- Nothing is transferred into the Analyst; the broker adapter is a later one, outside the product ([Experiments](../../../docs/experiments.md) "Later adapter").
- Phase 1's pinned decision (b) applies: mismatches are marked, not resolved. The owner's principle is quoted in the Phase 1 note (`### O19`) and the no-look-ahead ruling in the Phase 3 note (`### O26`).
- The application flow is a per-observation step driven by a thin loop over the source port, never "read the whole export, then process", so live receipt reuses the same flow; the architecture head is called at this phase's decomposition with this in hand.
- The flow tells observation kinds apart. An edit or a delete yields the not-processed outcome from the flow, for every channel alike ([Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes)), and only a message reaches the profile.
- The flow tells observation kinds apart in exactly one place: `Observation` has one kind after the Phase 2 task, and widening the union in Phase 7 is silent to pyright unless the consumer is exhaustive, so Phase 7 finds that place in the flow, not in the profile or the engine.
- One engine instance serves one source: the ledger is keyed by tag and the record by message id, so composition builds one `DealEngine` per source.
- The flow and the output adapter take only what `DealEngine.step` returns, and read no `DealEngine.ledger`.
- Cases 8768 and 8774 are both pending changes stating no stop, yet 8768 expects the stop `none` with a stop uncertainty and 8774 expects no stop. A stop-less change reports the stop its deal holds, which gives both cases their expected results ([Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Changes and cancels); the engine change lands in Phase 4.
- This phase declares `ChartEvidenceProtocol` in `ports/` with the flow that consumes it: one method that takes the observation's `Photo` and returns the domain's chart evidence type, or none for a photo that cannot be read, with nothing provider-shaped in it ([ARCHITECTURE](../../ARCHITECTURE.md) "What varies"). Phase 5 lands the evidence types in `domain/signals/` and the concrete adapter in `adapters/ocr/`.
- The flow obtains the chart evidence eagerly, once for every observation that carries a photo, and hands it to the profile beside the observation; an observation with no photo gets no evidence, and neither does one whose photo cannot be read. The flow passes the photo's reference through unread ([Observations](../../../docs/workloads/telegram-signals.md#observations), Media).

## Carried to this phase

- After a message of a deal's chain is not processed, the docs say nothing of what the deal's later results are worth: a missed partial take leaves the ledger's shares wrong with nothing marking what follows. This phase's deepening settles it in the docs beside [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning).
- Only the deal's state can tell a stale chart level from a live one, and the stateless profile cannot; the [chart grammar](../../../docs/workloads/telegram-signals.md#first-channel-chart-grammar) (Stale lines) states the limit and its measured size. This phase's deepening settles where the deal's state tells them apart, beside the point above.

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
