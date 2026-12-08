# Architecture: Explicit Architecture (Technical Layer) with Ports and Adapters

## Overview

Testlab builds the signal engine of a Telegram channel from text, images, edits, deletes and replies, covering the channel's functionality and shaped with an eye on what tradeoxy roughly expects. A source observation passes through a selected channel profile to one temporal engine that relates the deal and yields an intelligible broker-shaped signal/result or no signal. The result starts from current broker signal forms and extends them where the channel requires more expression; it is not required to fit today's wire. Ports and adapters hold the input and extraction choices that vary, while Explicit Architecture packages the domain, application flow and external details in technical layers. [Telegram signals](../docs/workloads/telegram-signals.md#product-boundary) governs the product slice; the Analyst's [architecture](../../../tradeoxy/tradeoxy_analyst/.ai-factory/ARCHITECTURE.md) is a reference for its shape. Connecting the engine to tradeoxy, or to any trading engine up to an exchange directly, is a [later adapter](../docs/experiments.md#later-adapter) outside the test, and nothing is transferred into the Analyst.

## What varies

| Axis | Port owned by the product core | Adapters and selection |
|------|--------------------------------|------------------------|
| Source intake | `SourceObservationProtocol`: a synchronous iteration of observations | Live Telegram receipt, a user-account relay ([Product boundary](../docs/workloads/telegram-signals.md#product-boundary) homes the transport and its library), and the saved-export reader are input adapters of this slice. Both supply the same observation shape; the composition root selects one. The relay's event loop is private to it: nothing of the loop or the SDK crosses the port. |
| Channel interpretation | `ChannelProfileProtocol` | The first profile interprets this channel's tags, language and charts. A later channel supplies its own profile, selected by configured channel identity. |
| Chart evidence | `ChartEvidenceProtocol`: one method that takes the domain's `Photo` and returns the domain's chart evidence type, or none for a photo that cannot be read, with nothing provider-shaped in it | The image adapter reads a photo's price tags with an in-process OCR library and its bundled model, and resolves the photo's reference against a root that composition supplies. The composition root selects the implementation. |

These are intended variation axes, not claims of built implementations. A new channel changes its profile and, if its source format differs, its intake adapter. The common deal engine contains no channel-name or provider-name branches.

## Composition root

The product composition root assembles source intake, channel profile, the chart evidence adapter with the root its photo references resolve against, the temporal engine and one output adapter for the shared result form. The adapter marks which results today's wire supports and which remain unsupported; it is not selected per channel profile, and it is not the later adapter to a trading engine, which lies outside this slice. Two thin commands print: one prints structured results for either source ([Printed form](../docs/workloads/telegram-signals.md#result-contract)), and the owner's check prints whether live receipt matches the export ([Checking live receipt](../docs/workloads/telegram-signals.md#observations)). Composition's outer layer takes the optional saved-export path, reads the source mode and refuses a path and a mode that disagree with an error the command prints; in export mode it assembles the saved-export reader, and in telegram mode it assembles the relay and runs live, each result printing as its message arrives. One inner layer assembles the flow for both sources, and live Telegram receipt feeds the same engine and result form. Until Analyst owns source settings, environment configuration supplies the channel identity and other source/profile settings used at assembly. The relay's API credentials, session path and media root are a second settings class, built by composition in the telegram branch and in the owner's check only, so the settings every other path reads need no credential; the relay's constructor takes plain values and reads no environment, and the session file lies outside the repository. A settings database and a deployed service are outside this slice. Testlab's experiment setup chooses its inputs independently and never becomes a dependency of the product engine.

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

The typed Python package lives at `src/analyst`, with `__init__.py` and the `py.typed` marker. Its `config/settings.py` defines `AnalystSettings` for construction-time source/channel validation, exposed through `config/__init__.py`. The module outline below fits the Analyst's existing ports-and-adapters organization as the convention the product is shaped after:

```text
src/analyst/
  domain/channel/        common observations and temporal deal rules
  domain/signals/        broker-shaped results and extraction interpretation
  ports/                 typed source, profile and chart evidence Protocols
  adapters/telegram/     live Telegram input and saved-export input
  adapters/ocr/          chart evidence from a photo: price tags with measured colour, OCR text, position and tick-fit confirmation
  adapters/output/       shared result serialization with support marks
  adapters/cli/          two commands: the one that prints structured results for the saved export or live receipt, and the owner's check of live receipt against the export
  profiles/              one package per channel: its grammar from a message to interpreted facts
  app/                   observation flow, and the composition that assembles it from adapters, profiles and settings
  config/                the source mode and the channel identity; the relay's credentials, session path and media root; the profile is selected by the registry in composition
```

`tests/` holds the test suite that protects the product's behavior through its public boundaries. Gate configuration and development dependencies live in `pyproject.toml`, with their resolution in `uv.lock`.

Testlab's reference examples, planning inputs and evaluation evidence stay outside this product template.

## Dependency Rules

- The domain depends only on domain value types and its own `Protocol` contracts. The application flow depends on those contracts and the domain.
- Profiles and adapters depend on the core contracts they implement. A profile imports the domain (observations, facts, the outcome and its closed values, the chart evidence), `ports` and the standard library, and nothing else: no adapter, no `config`, no `app`, no third-party package and no other profile. Nothing in `domain/`, `ports/` or `adapters/` imports a profile; only composition does, selecting it by the configured channel identity. The single output adapter consumes the shared result form across profiles. Only composition knows concrete implementations and environment settings.
- `adapters/cli` imports `app` and the standard library, and nothing else: no domain type, no port, no other adapter, no profile and no settings.
- `app` holds two modules under two rules. The observation flow depends on the domain and `ports` only. Composition alone depends on the adapters, the profiles and `config`: it selects a channel's profile from a registry keyed by source identity, builds one engine for each source and hands the flow its parts.
- The live adapter's modules alone import the relay SDK, and composition imports each by its module path inside the function that needs it, the relay in the telegram branch and the history module in the owner's check. The telegram package's own exports name the saved-export reader alone, so importing `analyst.app` or the reader loads no relay SDK, and a saved-export run never loads it.
- Vendor SDKs, Telegram HTML, broker/core wire models and Testlab reference data stay outside the domain. Importing them into deal logic would make a source or platform change alter the shared behavior.

## Layer/Module Communication

The live Telegram adapter and saved-export reader both supply [observations](../docs/workloads/telegram-signals.md#observations). The export reader is a working input boundary for end-to-end product checks; the results command prints structured engine results for either source, and the owner's check is the other thin command ([Composition root](#composition-root)). A test feeder supplies observations through that boundary; it does not own, advance or emulate Core's virtual clock. Profiles interpret observations using source-specific grammar; the flow obtains a photo message's chart evidence through the chart evidence port and hands it with the observation to the profile, which fills its own gaps from it; the image adapter reports a tag its axis does not confirm as doubtful, never as a price, and invents no missing level. The temporal engine relates [interpreted facts](../docs/workloads/telegram-signals.md#interpreted-facts) to a deal and yields broker-shaped results for market or deferred entry, level change or cancellation, partial or final take, stop change, or no signal. One output adapter serializes the shared result and marks support or unsupported outcomes under the current [signal wire](../../../tradeoxy/tradeoxy_core/proto/tradeoxy/v1/signal_contract.proto), while preserving the shared result meaning. It does not perform broker risk sizing or stop execution, or implement transport/RPC or an integration framework. The precise mismatches live in [Contract readiness](../docs/workloads/telegram-signals.md#contract-readiness).

Live Telegram receipt is part of the finished engine's input boundary. A live photo has one media root, handed by composition to both the relay and the chart evidence adapter; [Observations](../docs/workloads/telegram-signals.md#observations) (Media) states the download-and-never-delete rule. Live processing carries transient context needed to relate observations; it does not store an Analyst-owned history of emitted signals or infer broker position truth. Historical reconstruction reads source observations in original order, including any earlier observations needed to rebuild deal context before a requested interval. This preserves a future Core window-pull seam with original event times; it does not build a reader API, a separate time driver or Core's backtest clock. Broker gRPC is a later Analyst transport adapter and is not needed to verify local engine results.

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
