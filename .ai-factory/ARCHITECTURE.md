# Architecture: Explicit Architecture (Technical Layer) with Ports and Adapters

## Overview

Testlab builds the signal engine of a Telegram channel from text, images, edits, deletes and replies, covering the channel's functionality and shaped with an eye on what tradeoxy roughly expects. A source observation passes through a selected channel profile to one temporal engine that relates the deal and yields an intelligible broker-shaped signal/result or no signal. The result starts from current broker signal forms and extends them where the channel requires more expression; it is not required to fit today's wire. Ports and adapters hold the input and extraction choices that vary, while Explicit Architecture packages the domain, application flow and external details in technical layers. [Telegram signals](../docs/workloads/telegram-signals.md#product-boundary) governs the product slice; the Analyst's [architecture](../../../tradeoxy/tradeoxy_analyst/.ai-factory/ARCHITECTURE.md) is a reference for its shape. Connecting the engine to tradeoxy, or to any trading engine up to an exchange directly, is a [later adapter](../docs/experiments.md#later-adapter) outside the test, and nothing is transferred into the Analyst. On `paperclip/build` the observation model, saved-export reader, live Bot API transport and source, interpreted facts, ledger, temporal engine (corrections and edits replayed as amendments), the first channel's text profile and its chart reader, the output adapter, the `run_export` and `run_live` flows and the `analyst run` / `analyst live` CLIs exist.

## What varies

| Axis | Port owned by the product core | Adapters and selection |
|------|--------------------------------|------------------------|
| Source intake | `SourceObservationProtocol` | Live Telegram receipt and the saved-export reader are input adapters of this slice. Both supply the same observation shape; the composition root selects one. |
| Channel interpretation | `ChannelProfileProtocol` | The first profile interprets this channel's tags, language and charts (`adapters/telegram/profile/`: the text, and the chart levels a `ChartReading` hands it). A later channel supplies its own profile, selected by configured channel identity. |
| OCR and extraction | `ChartReaderProtocol` (the first face of the architecture's OCR-and-extraction axis) | The Bybit chart reader (`adapters/ocr/`) locates the price axis's coloured labels by colour and reads them with RapidOCR offline; it returns a domain `ChartReading`, never a fact. The composition root selects the configured implementation from `AnalystSettings`; the second face, what levels mean for a deal, is the profile's. |

These are intended variation axes, not claims of built implementations. A new channel changes its profile and, if its source format differs, its intake adapter. The common deal engine contains no channel-name or provider-name branches.

## Composition root

The product composition root assembles source intake, channel profile, OCR/extraction providers, the temporal engine and one output adapter for the shared result form. The adapter marks which results today's wire supports and which remain unsupported; it is not selected per channel profile, and it is not the later adapter to a trading engine, which lies outside this slice. A local CLI reads the saved export and prints structured results; live Telegram receipt (`analyst live`, a bot over the Bot API's long polling) feeds the same engine and result form, with the deal context in memory for the process's life. Until Analyst owns source settings, environment configuration supplies the channel identity and other source/profile settings used at assembly. A settings database and a deployed service are outside this slice. Testlab's experiment setup chooses its inputs independently and never becomes a dependency of the product engine.

## The rule

The domain owns common observations, temporal deal rules, broker-shaped result meaning and the ports it needs. Source-specific interpretation and vendor calls implement those ports at the edge. A source or provider choice is resolved once at composition, not inside the temporal decision path; otherwise every new channel or OCR provider multiplies branches through deal logic.

## Invariants

- Product scope and its boundary: [Purpose](../docs/purpose.md#product-work-and-lab-work), [Telegram product boundary](../docs/workloads/telegram-signals.md#product-boundary)
- Independent examples and comparison inputs: [Experiments](../docs/experiments.md#reference-inputs-and-expectations)
- Broker execution semantics and wire gap: [Signal contract](../../../tradeoxy/tradeoxy_broker/docs/architecture/order-execution-model.md#signal-contract), [Contract readiness](../docs/workloads/telegram-signals.md#contract-readiness)
- Future Core-pulled timeline: [External-source intake](../../../tradeoxy/tradeoxy_core/docs/backtest-replay/06-external-intake.md#3-pull-windowed-core-clocked)

## Decision Rationale

- **Project type:** A product signal-engine slice built in Testlab, with a later adapter to a trading engine outside it; Testlab also retains independent experiment inputs and results.
- **Tech stack:** The product slice follows the Analyst's Python and typed-port conventions; Testlab's controller tooling remains undecided.
- **Key factor:** Channel grammar, image extraction and source mode change independently, while broker-shaped signal meaning stays shared.

## Folder Structure

The typed Python package lives at `src/analyst`, with `__init__.py` and the `py.typed` marker. Its `config/settings.py` defines `AnalystSettings` for construction-time source/channel validation, exposed through `config/__init__.py`. The module outline below fits the Analyst's existing ports-and-adapters organization as the convention the product is shaped after; its domain, ports, adapters and application directories are implemented except `adapters/llm/`:

```text
src/analyst/
  domain/channel/        common observations and temporal deal rules
  domain/signals/        broker-shaped results and extraction interpretation
  ports/                 typed source, transport, profile, extraction and engine Protocols
  adapters/telegram/     saved-export input, and live receipt (`live/`: the Bot API client behind the transport port, the live source)
  adapters/ocr/          chart reading: the price axis's coloured labels, read offline (numpy, Pillow, RapidOCR)
  adapters/llm/          text and image interpretation providers
  adapters/output/       shared result serialization with support marks
  adapters/cli/          saved-export and live commands and structured result printing
  app/                   export and live flows and environment-driven composition
  config/                source and channel profile selection
```

`tests/test_settings.py` protects environment-driven source and channel selection through the public configuration boundary. Gate configuration and development dependencies live in `pyproject.toml`, with their resolution in `uv.lock`.

Testlab's reference examples, planning inputs and evaluation evidence stay outside this product template.

## Dependency Rules

- The domain depends only on domain value types and its own `Protocol` contracts. The application flow depends on those contracts and the domain.
- Profiles and adapters depend on the core contracts they implement. The single output adapter consumes the shared result form across profiles. Only composition knows concrete implementations and environment settings.
- Vendor SDKs, Telegram HTML, image libraries, broker/core wire models and Testlab reference data stay outside the domain. Importing them into deal logic would make a source or platform change alter the shared behavior.

## Layer/Module Communication

The live Telegram adapter and saved-export reader both supply observations carrying source and message identity, original timestamps, content and edit/delete/reply relationships. The export reader is a working input boundary for end-to-end product checks; its thin CLI prints structured engine results. A test feeder supplies observations through that boundary; it does not own, advance or emulate Core's virtual clock. Profiles interpret observations using source-specific grammar; extraction adapters provide evidence from text and images without silently inventing missing levels. The temporal engine relates observations to a deal and yields broker-shaped results for market or deferred entry, level change or cancellation, partial or final take, stop change, or no signal. One output adapter serializes the shared result and marks support or unsupported outcomes under the current [signal wire](../../../tradeoxy/tradeoxy_core/proto/tradeoxy/v1/signal_contract.proto), while preserving the shared result meaning. It does not perform broker risk sizing or stop execution, or implement transport/RPC or an integration framework. The precise mismatches live in [Contract readiness](../docs/workloads/telegram-signals.md#contract-readiness).

Live Telegram receipt is part of the finished engine's input boundary, now built: a `TransportProtocol` port under `ports/` (long-polled `getUpdates` and `getFile`, with the `Update` it hands over) and a Bot API client over the standard library behind it in the adapter, so the application flow depends on the port and only the composition knows the client; `TelegramLiveSource` keeps the configured channel's posts, unpacks a forwarded post to its original channel, message id and date (O28), confirms the Bot API's backlog on a fresh start (unless asked to yield it) and yields the same observation shape as the export reader. A post delivered again is one message: the flow applies its first delivery and reports each later one as a `no_signal`, never a second signal. Edits arrive as their own updates and are applied as amendments through the engine's correction path (one `correction` result, never a second signal; a re-delivered edit is skipped as the re-delivery of its revision — message id, edit time and text — so the consumer never receives the same `correction` twice, while a same-second edit whose text differs goes through); deletions never arrive over long polling, and a relay that reports one gets a `no_signal`, not an exit. Live processing carries transient context needed to relate observations; it does not store an Analyst-owned history of emitted signals or infer broker position truth (a state file, when one is named, carries the update offset alone). Historical reconstruction reads source observations in original order, including any earlier observations needed to rebuild deal context before a requested interval. This preserves a future Core window-pull seam with original event times; it does not build a reader API, a separate time driver or Core's backtest clock. Broker gRPC is a later Analyst transport adapter and is not needed to verify local engine results.

## Key Principles

1. A channel profile owns source grammar; the shared engine owns deal meaning.
2. Source observations preserve identity, relationships and original time so revisions and historical reconstruction have the same input meaning.
3. Product results express what the channel says even when the current broker wire cannot transport every result.

## Anti-Patterns

- A channel-name switch in the temporal engine forces each new profile to change shared deal logic and risks divergent behavior.
- Sending raw OCR or provider output directly to broker wire bypasses deal interpretation and can turn an uncertain chart level into an asserted order.
- Storing emitted signals as a second Analyst history creates a source of truth that can diverge from the original observations used for historical reconstruction.
- Treating an export test feeder as Core's clock couples the product engine to replay scheduling and obscures the input-adapter boundary.

## Features
