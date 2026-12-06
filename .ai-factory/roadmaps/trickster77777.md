> Owner: trickster77777@gmail.com
> Highest pruned phase: 9

# Product Roadmap

> Build the signal engine of a Telegram channel from text and images, covering the channel's functionality and shaped with an eye on what tradeoxy roughly expects, with accepted behavior; connecting it to a trading engine is a later adapter.

## Telegram signal engine

[Architecture](../ARCHITECTURE.md) defines product boundaries and variation; [Telegram signals](../../docs/workloads/telegram-signals.md) governs the first channel and source contracts; [Experiments](../../docs/experiments.md) governs independent expectations and later comparisons. The default [project roadmap](../ROADMAP.md) holds Testlab preparation and experiment guidance. The verified scaffold starting state is established separately; it is not assumed here. This outline guides an exploratory first product build. After the pilot, Testlab can retain its corrections and polish this roadmap as a reference; a future authoring trial receives requirements and source data without the prepared roadmap, while an executor trial may use a reviewed fixed roadmap.

### Phase 1 — Settle input facts, results and representative cases

Agree a bounded set of linked Telegram text and image examples with original times and independently accepted results or explicit uncertainty. Govern in [Telegram signals](../../docs/workloads/telegram-signals.md) both the minimal channel-independent interpreted-fact input to the common engine and its broker-shaped result, no-signal and uncertainty contract across entries, changes, cancellations, stops and takes. Apply the [first-channel chart grammar](../../docs/workloads/telegram-signals.md#first-channel-chart-grammar) while leaving unknown chart evidence explicit. Start from broker forms and record extensions under [Contract readiness](../../docs/workloads/telegram-signals.md#contract-readiness) without claiming today's proto accepts them. These are planning contracts before code. The phase closes when the heads land the docs step and the case set; it is not decomposed and no orchestrator run executes it, because the implementer does not write the oracle it judges. Phase note: [Settle input facts, results and representative cases](.ai-factory/specs/trickster77777/01-settle-input-facts-results-and-representative-cases.md)

### Phase 2 — Read saved observations

Build the saved-export reader and shared observation path, preserving message identity, original time, media and edit, delete or reply relationships. The reader's own tests check import fidelity through the source-observation port. Preserve the future [Core window-pull seam](../../../../tradeoxy/tradeoxy_core/docs/backtest-replay/06-external-intake.md#3-pull-windowed-core-clocked) as a constraint, without a reader API or Core virtual clock. Phase note: [Read saved observations](.ai-factory/specs/trickster77777/02-read-saved-observations.md)

- [x] **2.1 — Read the saved export** — No observation code exists. Add frozen stdlib dataclass `MessageObservation` and content types in `src/analyst/domain/channel/observations.py` (aware times) and `SourceObservationProtocol` in `src/analyst/ports/source.py`, then `SavedExportReader(export_root, channel_id=None)` in `src/analyst/adapters/telegram/saved_export.py` on stdlib `html.parser`, no new dependency. Guards: pages in numeric order, both reply link forms, date separators and pin notices skipped, a loud error naming page and block for a block, media, time or reply link of an unknown kind. Covered by `tests/test_saved_export_reader.py`. Spec: `.ai-factory/specs/trickster77777/0008-read-the-saved-export.md`. [8m 8s]

---STOP---

### Phase 3 — Resolve the common temporal deal engine

Build the source-independent engine over the agreed already-interpreted facts. It relates prior deal context to market and deferred entries, level changes, cancellations, stops, partial takes and final exits, producing the agreed broker-shaped result or no signal. Check silent-result behavior at this phase while keeping channel grammar, chart colors and OCR outside the lifecycle. Phase note: [Resolve the common temporal deal engine](.ai-factory/specs/trickster77777/03-resolve-the-common-temporal-deal-engine.md)

### Phase 4 — Interpret the first channel's text

Implement the first profile's tags, text and accepted abbreviations so text observations yield the same interpreted-fact contract consumed by the common engine. Source-specific grammar remains in the profile; unresolved image evidence stays explicit for the image extraction phase. Another channel supplies another profile rather than branches in the temporal engine. Phase note: [Interpret the first channel's text](.ai-factory/specs/trickster77777/04-interpret-the-first-channels-text.md)

### Phase 5 — Extract the first channel's chart evidence

Add genuine image OCR and chart extraction behind provider ports, feeding the same first-channel profile and interpreted-fact contract as text. Apply the accepted [chart grammar](../../docs/workloads/telegram-signals.md#first-channel-chart-grammar) for purple entries, green takes and red stops, and the cyan and yellow entry zones, while preserving uncertainty when a level or rule is not settled. Image evidence does not create a second lifecycle. Phase note: [Extract the first channel's chart evidence](.ai-factory/specs/trickster77777/05-extract-the-first-channels-chart-evidence.md)

### Phase 6 — Complete the local message-to-result path

Compose saved-export input, profile and common engine behind a new CLI that prints the results, so linked observations yield structured broker-shaped results or no signal end to end. The result form preserves source meaning and marks the current incompatibilities governed by [Contract readiness](../../docs/workloads/telegram-signals.md#contract-readiness), without silently substituting broker behavior or adding gRPC transport; the adapter to the broker is a later one, outside the test. The phase closes by applying the case set end to end, the local acceptance. Phase note: [Complete the local message-to-result path](.ai-factory/specs/trickster77777/06-complete-the-local-message-to-result-path.md)

### Phase 7 — Receive live Telegram observations

Add live Telegram receipt as another input adapter to the same observation, profile, engine and result path. Environment configuration supplies channel identity and source/profile settings until Analyst owns its settings store. Live processing carries transient deal context and preserves source timestamps and relationships without an Analyst settings database or platform deployment. The phase closes by checking that live input yields the same meaning as the export. Phase note: [Receive live Telegram observations](.ai-factory/specs/trickster77777/07-receive-live-telegram-observations.md)

---WON'T FIX---
