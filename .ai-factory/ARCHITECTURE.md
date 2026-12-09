# Architecture: Explicit Architecture (Technical Layer) with Ports and Adapters

## Overview

The product is the signal engine of a Telegram channel, built from text, images, edits, deletes and replies, covering the channel's functionality and shaped with an eye on what tradeoxy roughly expects. A source observation passes through a selected channel profile to one temporal engine that relates the deal and yields an intelligible broker-shaped signal/result or no signal. The result starts from current broker signal forms and extends them where the channel requires more expression; it is not required to fit today's wire. Ports and adapters hold the input and extraction choices that vary, while Explicit Architecture packages the domain, application flow and external details in technical layers. [Telegram signals](../docs/workloads/telegram-signals.md#product-boundary) governs the product slice; the Analyst's [architecture](https://github.com/mind-systems/tradeoxy_analyst/blob/f956328fbc035616708779360c3a2fd4339784ee/.ai-factory/ARCHITECTURE.md) is a reference for its shape. Connecting the engine to tradeoxy, or to any trading engine up to an exchange directly, is a [later adapter](../docs/workloads/telegram-signals.md#later-adapter) outside this product, and nothing is transferred into the Analyst. No engine code exists yet.

## What varies

| Axis | Port owned by the product core | Adapters and selection |
|------|--------------------------------|------------------------|
| Source intake | `SourceObservationProtocol` | Live Telegram receipt and the saved-export reader are input adapters of this slice. Both supply the same observation shape; the composition root selects one. |
| Channel interpretation | `ChannelProfileProtocol` | The first profile interprets this channel's tags, language and charts. A later channel supplies its own profile, selected by configured channel identity. |
| OCR and extraction | `ImageTextProtocol` and `SignalExtractionProtocol` | Provider implementations handle images and uncertain text behind the ports. The composition root selects their configured implementations. |

These are intended variation axes, not claims of built implementations. A new channel changes its profile and, if its source format differs, its intake adapter. The common deal engine contains no channel-name or provider-name branches.

## Composition root

The product composition root assembles source intake, channel profile, OCR/extraction providers, the temporal engine and one output adapter for the shared result form. The adapter marks which results today's wire supports and which remain unsupported; it is not selected per channel profile, and it is not the later adapter to a trading engine, which lies outside this slice. A local CLI reads the saved export and prints structured results; live Telegram receipt feeds the same engine and result form. Until Analyst owns source settings, environment configuration supplies the channel identity and other source/profile settings used at assembly. A settings database and a deployed service are outside this slice. The channel reference under `reference/` is test input and never a dependency of the product engine.

## The rule

The domain owns common observations, temporal deal rules, broker-shaped result meaning and the ports it needs. Source-specific interpretation and vendor calls implement those ports at the edge. A source or provider choice is resolved once at composition, not inside the temporal decision path; otherwise every new channel or OCR provider multiplies branches through deal logic.

## Invariants

- Product scope and its boundary: [Telegram product boundary](../docs/workloads/telegram-signals.md#product-boundary)
- Channel examples and the owner's answers: [Corpus preparation](../docs/workloads/telegram-signals.md#corpus-preparation)
- Broker execution semantics and wire gap: [Signal contract](https://github.com/mind-systems/tradeoxy_broker/blob/760df951f4cf5a30a08d09a23327c3770ebbde40/docs/architecture/order-execution-model.md#signal-contract), [Contract readiness](../docs/workloads/telegram-signals.md#contract-readiness)
- Future Core-pulled timeline: [External-source intake](https://github.com/mind-systems/tradeoxy_core/blob/1aa1e999813626942343039881a27c9cc77b08e3/docs/backtest-replay/06-external-intake.md#3-pull-windowed-core-clocked)

## Decision Rationale

- **Project type:** A product signal-engine slice, with a later adapter to a trading engine outside it.
- **Tech stack:** The product slice follows the Analyst's Python and typed-port conventions.
- **Key factor:** Channel grammar, image extraction and source mode change independently, while broker-shaped signal meaning stays shared.

## Folder Structure

The typed Python package lives at `src/analyst`, with `__init__.py` and the `py.typed` marker. Its `config/settings.py` defines `AnalystSettings` for construction-time source/channel validation, exposed through `config/__init__.py`. The module outline below fits the Analyst's existing ports-and-adapters organization as the convention the product is shaped after; its domain, ports, adapters and application directories are not implemented yet:

```text
src/analyst/
  domain/channel/        common observations and temporal deal rules
  domain/signals/        broker-shaped results and extraction interpretation
  ports/                 typed source, profile and extraction Protocols
  profiles/              channel profiles: the source-specific grammar behind the profile port
  adapters/telegram/     live Telegram input and saved-export input
  adapters/ocr/          image text extraction
  adapters/llm/          text and image interpretation providers
  adapters/output/       shared result serialization with support marks
  adapters/cli/          saved-export command and structured result printing
  app/                   observation flow and environment-driven composition
  config/                source and channel profile selection
```

`tests/test_settings.py` protects environment-driven source and channel selection through the public configuration boundary. Gate configuration and development dependencies live in `pyproject.toml`, with their resolution in `uv.lock`.

The channel reference under `reference/` stays outside this product template.

## Dependency Rules

- The domain depends only on domain value types and its own `Protocol` contracts. The application flow depends on those contracts and the domain.
- Profiles and adapters depend on the core contracts they implement. The single output adapter consumes the shared result form across profiles. Only composition knows concrete implementations and environment settings.
- Vendor SDKs, Telegram HTML, broker/core wire models and reference corpus data stay outside the domain. Importing them into deal logic would make a source or platform change alter the shared behavior.

## Layer/Module Communication

The live Telegram adapter and saved-export reader both supply observations carrying source and message identity, original timestamps, content and edit/delete/reply relationships. The export reader is a working input boundary for end-to-end product checks; its thin CLI prints structured engine results. A test feeder supplies observations through that boundary; it does not own, advance or emulate Core's virtual clock. Profiles interpret observations using source-specific grammar; extraction adapters provide evidence from text and images without silently inventing missing levels. The temporal engine relates observations to a deal and yields broker-shaped results for market or deferred entry, level change or cancellation, partial or final take, stop change, or no signal. One output adapter serializes the shared result and marks support or unsupported outcomes under the current [signal wire](https://github.com/mind-systems/tradeoxy_core/blob/1aa1e999813626942343039881a27c9cc77b08e3/proto/tradeoxy/v1/signal_contract.proto), while preserving the shared result meaning. It does not perform broker risk sizing or stop execution, or implement transport/RPC or an integration framework. The precise mismatches live in [Contract readiness](../docs/workloads/telegram-signals.md#contract-readiness).

Live Telegram receipt is part of the finished engine's input boundary. Live processing carries transient context needed to relate observations; it does not store an Analyst-owned history of emitted signals or infer broker position truth. Historical reconstruction reads source observations in original order, including any earlier observations needed to rebuild deal context before a requested interval. This preserves a future Core window-pull seam with original event times; it does not build a reader API, a separate time driver or Core's backtest clock. Broker gRPC is a later Analyst transport adapter and is not needed to verify local engine results.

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
