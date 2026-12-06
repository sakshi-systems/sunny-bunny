# Telegram signal extraction

## Product boundary

The workload is the Analyst's Telegram signal-producer face: captured message text and images pass through genuine OCR/extraction and product logic to an intelligible broker-shaped signal/result or no signal. The result covers the channel's entries, changes, cancellations, stops and takes by starting from current broker signal forms and extending fields or variants where needed. Input includes edits and deletes under the applicable broker behavior; [Contract readiness](#contract-readiness) governs the unresolved wire contact. Saved inputs carry original message times and message relationships.

This slice inherits the relevant frozen Python stack and ports-and-adapters conventions from the Analyst's [project context](../../../../tradeoxy/tradeoxy_analyst/CLAUDE.md#stack) and [architecture](../../../../tradeoxy/tradeoxy_analyst/.ai-factory/ARCHITECTURE.md). The lab controller's stack is independent. The first channel's [chart grammar](#first-channel-chart-grammar) is defined below; an OCR provider and extraction prompt/model are not selected, and the canonical corpus is the saved export named under [Corpus preparation](#corpus-preparation).

The broker governs signal behavior and core owns the current wire definition. A thin local CLI reads the saved export through the engine and prints structured results for inspection and end-to-end checks. Live Telegram receipt uses the same engine and output boundary. The future Analyst transport is broker-hosted internal service-key gRPC `SignalIngressService.PushSignals`; core defines that proto and is not a live relay. Forming and validating local output needs no running core or broker and does not require every result to fit today's proto. Broker gRPC transport, live platform rollout, provisioning, backtest initiation and trading-history analysis remain separate work. A future Core window pull can reconstruct results from source observations; this slice builds no reader API or Core clock.

## First channel chart grammar

In this channel's profile, purple chart lines mark entry points. They may indicate the current price, pending levels, or both, according to the chart and accompanying message. When a trade has multiple entries, each receives an equal share of the allocated trade volume.

Green chart lines mark take-profit levels. By default, each closes an equal share of the original allocated position: one level closes all of it, and two levels close half each. An explicit share in the message overrides that default. The profile and output preserve those source shares when expressing them under the broker's [percentage-of-free-remaining convention](../../../../tradeoxy/tradeoxy_broker/docs/architecture/order-execution-model.md#signal-contract); equal shares of the original position are not repeated equal percentages of the remaining volume. This interpretation does not imply support from the current wire.

Red marks a stop. Most stops act when a candle closes on the applicable timeframe; a fixed stop is distinct and is used when the trade explicitly identifies one. If the timeframe needed for a candle-close stop is absent or unclear, the profile leaves it unresolved. Color identifies a candidate level, not its price or complete execution rule: OCR and chart interpretation must read the actual level and retain uncertainty when the image or message does not settle it.

## Source observations

These are source revision observations, not imported or frozen baselines. Origin links identify repositories without claiming every local commit is remotely reachable. The relative file links describe the discovery checkout only; a prepared baseline captures its selected contracts portably and has no dependency on an absolute host path.

| Repository | Observed revision | Relevant source homes |
|------------|-------------------|-----------------------|
| [tradeoxy_analyst](https://github.com/mind-systems/tradeoxy_analyst.git) | `f956328fbc035616708779360c3a2fd4339784ee` | [Bootstrap](../../../../tradeoxy/tradeoxy_analyst/.ai-factory/handoffs/01-bootstrap-context.md), [roadmap — producer track](../../../../tradeoxy/tradeoxy_analyst/.ai-factory/ROADMAP.md#telegram-producer-track-additional), [live-producer handoff](../../../../tradeoxy/tradeoxy_analyst/.ai-factory/handoffs/04-live-signal-producer.md), [setup handoff — symbol state machine](../../../../tradeoxy/tradeoxy_analyst/.ai-factory/handoffs/03-setup-hat.md#5-the-symbol-state-machine-yours-pure) |
| [tradeoxy_broker](https://github.com/mind-systems/tradeoxy_broker.git) | `760df951f4cf5a30a08d09a23327c3770ebbde40` | [Analyst design](../../../../tradeoxy/tradeoxy_broker/docs/design/telegram-signal-producer.md), [Order execution model — Signal contract](../../../../tradeoxy/tradeoxy_broker/docs/architecture/order-execution-model.md#signal-contract) |
| [tradeoxy_core](https://github.com/mind-systems/tradeoxy_core.git) | `1aa1e999813626942343039881a27c9cc77b08e3` | [signal_contract.proto](../../../../tradeoxy/tradeoxy_core/proto/tradeoxy/v1/signal_contract.proto), [signal.proto — SignalIngressService](../../../../tradeoxy/tradeoxy_core/proto/tradeoxy/v1/signal.proto), [common.proto](../../../../tradeoxy/tradeoxy_core/proto/tradeoxy/v1/common.proto) |

## Contract readiness

The dated producer handoff describes edited-price resend as in-place repricing and deleted messages as exit signals. The current broker [Signal contract](../../../../tradeoxy/tradeoxy_broker/docs/architecture/order-execution-model.md#signal-contract) governs changing a level as cancel plus place, with no in-place repricing from a repeated signal, and defines execution types beyond the current proto's market/limit set. Broker governing behavior outranks that handoff; a missing proto surface is an implementation gap, not a different behavioral authority.

The broker's documented plan and today's proto/runtime are distinct. The current integration cannot request a source-relative `2 СП` size override, suppress the broker's automatic move of its stop to breakeven after the first take, or express a stop that triggers on a candle close. A price-crossing triggered order is not candle-close confirmation. The channel profile and engine retain these distinctions in the local result and mark the integration limits; they do not silently turn one behavior into another or claim that the broker executed it. The broker's governing model permits a position without a stop when neither signal nor settings supply one, although the current `SignalEvent` input shape carries stop fields; the product does not turn those fields into a universal stop requirement.

The engine's broker-shaped result covers the channel's meaning even where today's `SignalEvent` cannot express it. Extensions are local product output, not claims that the current broker proto or RPC accepts them. Accepted expected results follow the selected channel observations and broker behavior; unsupported wire mappings remain explicit rather than narrowing the product cases. Reference preparation records the authoritative behavior and the current wire snapshot. No source repository is changed by this scaffold.

## Corpus preparation

The user selects the source channel/export or examples and their expected behavior. Preparation retains the relevant text, images, original times and edit/delete relationships, then independently curates signal/no-signal outcomes and the matching product expectations under the [first channel chart grammar](#first-channel-chart-grammar). Ambiguous cases and unsupported observed content are settled explicitly against the chosen source profile rather than guessed by generated implementation tests.

The corpus, expectations and extraction configuration become versioned reference inputs under [Experiments](../experiments.md#reference-inputs-and-expectations). Captured inputs supply repeatable messages; OCR and extraction remain real product work. The canonical export is [reference/telegram-signals/ChatExport_2026-11-02_sample/](../../reference/telegram-signals/ChatExport_2026-11-02_sample/), and the questions an earlier run put to the owner, with his answers, are in [owner-answers.md](../../reference/telegram-signals/owner-answers.md). No labeled fixture set, provider or prompt exists yet.

## Later adapter

The initial implementation remains a lab regression/comparison workload. It builds the channel's engine, covering the channel's functionality and shaped with an eye on what tradeoxy roughly expects. Connecting it to tradeoxy, or to any trading engine up to an exchange directly, is a [later adapter](../experiments.md#later-adapter) outside the workload, and nothing is transferred into the Analyst. The lab's experimental controls, expectations and fault mutations retain their own ownership.
