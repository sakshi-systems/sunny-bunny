> Owner: trickster77777@gmail.com

# Product Roadmap

> Build a reusable Analyst signal engine from Telegram text and images, with accepted behavior and a reviewed patch ready for transfer.

## Telegram signal engine

[Architecture](../ARCHITECTURE.md) defines product boundaries and variation; [Telegram signals](../../docs/workloads/telegram-signals.md) governs the first channel and source contracts; [Experiments](../../docs/experiments.md) governs independent expectations and later comparisons. The default [project roadmap](../ROADMAP.md) holds Testlab preparation and experiment guidance. The verified scaffold starting state is established separately; it is not assumed here. This outline guides an exploratory first product build. After the pilot, Testlab can retain its corrections and polish this roadmap as a reference; a future authoring trial receives requirements and source data without the prepared roadmap, while an executor trial may use a reviewed fixed roadmap.

### Phase 1 — Settle input facts, results and representative cases

Agree a bounded set of linked Telegram text and image examples with original times and independently accepted results or explicit uncertainty. Govern in [Telegram signals](../../docs/workloads/telegram-signals.md) both the minimal channel-independent interpreted-fact input to the common engine and its broker-shaped result, no-signal and uncertainty contract across entries, changes, cancellations, stops and takes. Apply the [first-channel chart grammar](../../docs/workloads/telegram-signals.md#first-channel-chart-grammar) while leaving unknown chart evidence explicit. Start from broker forms and record extensions under [Contract readiness](../../docs/workloads/telegram-signals.md#contract-readiness) without claiming today's proto accepts them. These are planning contracts before code.

### Phase 2 — Read saved observations and expose a thin CLI

Build the saved-export reader and shared observation path, preserving message identity, original time, media and edit, delete or reply relationships. A thin CLI invokes the path and exposes structured observations so checks establish import fidelity and command usability before profile and engine results exist; it evolves with the product rather than becoming a second durable serializer. Preserve the future [Core window-pull seam](../../../../tradeoxy/tradeoxy_core/docs/backtest-replay/06-external-intake.md#3-pull-windowed-core-clocked) as a constraint, without a reader API or Core virtual clock.

### Phase 3 — Resolve the common temporal deal engine

Build the source-independent engine over the agreed already-interpreted facts. It relates prior deal context to market and deferred entries, level changes, cancellations, stops, partial takes and final exits, producing the agreed broker-shaped result or no signal. Check silent-result behavior at this phase while keeping channel grammar, chart colors and OCR outside the lifecycle.

### Phase 4 — Interpret the first channel's text

Implement the first profile's tags, text and accepted abbreviations so text observations yield the same interpreted-fact contract consumed by the common engine. Source-specific grammar remains in the profile; unresolved image evidence stays explicit for the image extraction phase. Another channel supplies another profile rather than branches in the temporal engine.

### Phase 5 — Extract the first channel's chart evidence

Add genuine image OCR and chart extraction behind provider ports, feeding the same first-channel profile and interpreted-fact contract as text. Apply the accepted [chart grammar](../../docs/workloads/telegram-signals.md#first-channel-chart-grammar) for purple entries, green takes and red stops, and any accepted blue-block convention, while preserving uncertainty when a level or rule is not settled. Image evidence does not create a second lifecycle.

### Phase 6 — Complete the local message-to-result path

Compose saved-export input, profile, common engine and CLI so linked observations yield structured broker-shaped results or no signal end to end. One minimal broker-facing support and serialization adapter preserves source meaning and identifies the current incompatibilities governed by [Contract readiness](../../docs/workloads/telegram-signals.md#contract-readiness), without silently substituting broker behavior or adding gRPC transport.

### Phase 7 — Receive live Telegram observations

Add live Telegram receipt as another input adapter to the same observation, profile, engine and result path. Environment configuration supplies channel identity and source/profile settings until Analyst owns its settings store. Live processing carries transient deal context and preserves source timestamps and relationships without an Analyst settings database or platform deployment.

### Phase 8 — Accept product behavior

Verify the product against the agreed action classes and independent expected results across local and live-input boundaries, including uncertain and currently unsupported outcomes. Earlier phase checks cover their own silent failures; this acceptance checks the composed product rather than deferring those checks until the end.

### Phase 9 — Prepare reviewed Analyst transfer

Prepare the reviewed patch for [transfer to Analyst](../../docs/experiments.md#product-transfer) with source and contract provenance from the accepted product. The patch preserves Analyst ownership and is separate from product acceptance; deployment and later reference-roadmap polishing remain outside this phase.
