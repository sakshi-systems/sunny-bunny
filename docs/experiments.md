# Experiments

## Reference inputs and expectations

A reference binds the workload requirements, captured input corpus, independently curated expected outcomes and evaluation rules to a frozen starting state. Reference prompts and prepared roadmaps/specs are versioned inputs. Candidate plans and generated tests do not redefine the oracle they are evaluated against. Each expected outcome names its authority, an owner ruling, a source observation or a recorded team decision, and a team decision is a visible reference change.

The [Telegram workload](workloads/telegram-signals.md#corpus-preparation) governs its corpus and product-specific readiness. Versioned reference inputs live under `reference/`, one folder per workload, outside the product's `src/` and `tests/` and the governing `docs/`, so a change to an input is a visible change of the reference. Input and expectation changes produce an explicitly different reference; comparisons identify which reference they use. A controlled negative scenario identifies its intentional fault and expected observation separately from normal product expectations.

## Comparison axes

| Experiment | Fixed input | Variable |
|------------|-------------|----------|
| Authoring | Reference prompt, workload, starting state and evaluation rules | Authoring runtime, model/effort and skill revision |
| Execution | Prepared roadmap/specs, workload, starting state and evaluation rules | Execution runtime, model/effort and orchestrator revision/configuration |
| Combined | Declared workload/reference and comparison rules | A recorded authoring result paired with an execution choice |

Planning outputs remain candidates until assessed against the same requirements and independent expectations. Execution-only comparisons use the same prepared planning input. Combined comparisons retain the generated plan identity so planning differences are visible rather than attributed entirely to execution.

## Isolated execution and provenance

Each run receives its own branch and checkout/worktree from the selected frozen start. A run's writable product state is separate from another run and from the reference. Dirty state is neither inherited silently nor shared between candidates.

Run provenance records the input baseline identity and content digests, workload/contract snapshot, reference prompt and planning identities, authoring and execution runtimes, effective models/effort/configuration, skill and orchestrator revisions, and the controlled scenario. Original captured message times remain input data. These controls make the experiment repeatable; they do not claim stochastic OCR or model outputs are identical on every execution.

Tool sessions and role-stage execution remain owned by the existing Sakshi skills and orchestrator. Testlab defines the experiment, supplies its isolated input and collects its outcome; it does not duplicate their role loop. Concrete workspace/process APIs and the controller stack are settled during decomposition against these requirements.

## Result retention

Reference inputs, expectations, manifests and retained results are versioned. Evidence includes planning artifacts, the resulting product changes, stage/attempt history, relevant test and independent evaluation results, underlying outcome and comparison settings. An interrupted or failed attempt remains part of that history.

Disposable worktrees/checkouts and raw local logs occupy explicitly local workspace/log locations. Cache and local disposal do not delete the versioned manifest, retained evidence or reference inputs. The Git ignore rules distinguish those local locations from retained results.

## Outcome interpretation

The underlying pipeline outcome is recorded honestly, with its native artifacts. A deliberate fault scenario can meet its expected observation while the underlying run fails or halts; the scenario verdict does not rewrite that run as a successful product implementation. A fault going undetected fails that scenario even if the pipeline emits PASS.

Comparisons use the same meaningful checks and report correctness alongside attempts and resource evidence. A first-attempt PASS is evidence of improvement only when the independent expectations and checks retain their meaning. Changes to the oracle or scenario are visible reference changes.

## Later adapter

The product an experiment builds is the engine of its channel. It covers the channel's functionality and is shaped with an eye on what tradeoxy roughly expects. Connecting it to tradeoxy, or to any trading engine up to an exchange directly, is a later adapter outside the experiment, and no product code is transferred into the Analyst. Reference prompts, fault mutations, controller logic and run metadata remain lab-owned.
