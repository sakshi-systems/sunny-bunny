# Project Roadmap

> Repeatable, independently evaluated product experiments for Sakshi authoring and execution.

## Reference workload and comparative experiments

[Purpose](../docs/purpose.md) governs the project boundary, [Experiments](../docs/experiments.md) the comparison/evidence, and [Telegram signals](../docs/workloads/telegram-signals.md) the initial product slice. This is a strategic outline; no executable task or accepted benchmark result is implied. Once the verified scaffold starting state exists, the user's named product roadmap can guide an exploratory first build of the useful engine. The later oracle, reference and comparison phases prepare repeatable experiments; they do not gate that first build.

### Phase 1 — Prepare the transferable product project

Initialize a minimal Python 3.12+ project aligned with the Analyst's conventions: `uv`, strict `pyright`, `ruff`, `pytest`, a typed package and an environment/configuration boundary. Configure and enable pytest discovery and the project gates so task-level tests can run when product behavior arrives; establish repository hygiene for source, generated and local files. The verified scaffold commit becomes the reusable code starting state for later experiments; this phase does not assume that commit already exists. Product signals, an Analyst settings database and live deployment belong to later work.

- [x] **1.1 — Establish the Python package baseline** — The repo has no runnable Python package. Define `tradeoxy-analyst-signals` in `pyproject.toml` for Python 3.12+ with `hatchling`, create importable typed `src/analyst/__init__.py` and `src/analyst/py.typed`, and resolve `uv.lock`; keep the baseline free of product logic and unnecessary provider, transport or database dependencies. The existing `.gitignore` continues to exclude local environments and caches. This task leaves a portable package for later settings and gates; it does not claim a frozen experiment reference. Spec: `.ai-factory/specs/0001-python-package-baseline.md`. [9m 19s]
- [x] **1.2 — Establish typed environment configuration** — With the package from 1.1 installed, `src/analyst/config/` gains a `pydantic-settings` `AnalystSettings` boundary for `ANALYST_SOURCE_MODE` (`export` or `telegram`, default `export`) and optional signed-integer `ANALYST_CHANNEL_ID`. Live selection requires a channel ID; invalid modes fail validation. Add `pydantic` v2 and `pydantic-settings` to `pyproject.toml` and refresh `uv.lock`. Read settings at construction, not module import; keep credentials, network access and a settings database outside this scaffold. Spec: `.ai-factory/specs/0002-environment-configuration.md`. [5m 47s]
- [x] **1.3 — Enable runnable strict project gates** — With 1.2 settings in place, add `pytest`, `pyright` and `ruff` development tools to `pyproject.toml`/`uv.lock`; configure strict type checking, lint and pytest discovery for `src/analyst` and `tests/`. Add a focused test of source/channel selection and invalid environment values, where a wrong setting could silently pass. Make `uv run pyright`, `uv run ruff check .` and `uv run pytest` runnable, and document actual setup/gate commands in `CLAUDE.md` and `README.md`. The verified result of this last scaffold task becomes the future code-baseline commit boundary. Spec: `.ai-factory/specs/0003-runnable-project-gates.md`. [6m 42s]

---STOP---

### Phase 2 — Settle the workload corpus and expected outcomes

The user selects captured Telegram text/images and the source profile, including edit/delete examples, original times and signal/no-signal expectations. Independently curate the oracle under [Corpus preparation](../docs/workloads/telegram-signals.md#corpus-preparation), and resolve the [edit/delete and execution-type contract contact](../docs/workloads/telegram-signals.md#contract-readiness) against broker behavior while identifying today's wire gaps. A canonical corpus, OCR choice and extraction configuration remain unsettled.

### Phase 3 — Freeze portable starting state and contracts

Record the verified scaffold commit as the code starting-state identity and prepare a reproducible source and contract snapshot with repository/path/revision provenance and content identities under [Isolated execution and provenance](../docs/experiments.md#isolated-execution-and-provenance). The observed source revisions are not imported baselines. The selected corpus and independent expectations remain distinct from this starting-state snapshot; the prompt and prepared plan complete the later reference package.

### Phase 4 — Reference prompts and reference planning

Version the authoring prompt and prepared roadmap/specs for the settled workload. Together with the selected data, independent expectations and source/contract starting state, these complete the reference package. Compare planning candidates against the same requirements and expectations under [Comparison axes](../docs/experiments.md#comparison-axes). Preserve the distinction between candidate authoring output and reference planning input used to compare execution choices.

### Phase 5 — Isolated execution and retained results

For repeatable experiment execution, settle the modest controller stack and concrete invocation/workspace contracts, then provide separate branch/checkouts from the frozen code start. Run the workload specified by the named product roadmap and retain versioned manifests, stage/attempt history, resulting product changes and independent correctness evidence under [Result retention](../docs/experiments.md#result-retention). Existing Sakshi skills/orchestrator own the native role loop.

### Phase 8 — A foreign system implements the product roadmap on its own branch

Hermes, the user's own agent on his external server, takes the named product roadmap as it stands now, phases only and no tasks, with the documents it names and the frozen code start, and builds it in two variants, on a dedicated profile with isolated memory and on the shared instance as it is, each on its own branch, in its own way, without Sakshi's skills. The run's go and Hermes's access are the user's alone, and its results are retained as Phase 5 retains Sakshi's. Phase note: [what the foreign run takes and retains](.ai-factory/specs/0004-a-foreign-system-implements-the-product-roadmap-on-its-own-branch.md)

### Phase 9 — The foreign system's finished code is compared with Sakshi's

The same independent expectations judge Sakshi's build and each Hermes variant, and the variants are read against each other; beyond correctness the measure is how the code is built, parts with their own invariants as the architecture declares its variation or branches on a kind, and the time, cost and the user's touches each took. Phase note: [what the comparison measures](.ai-factory/specs/0005-the-foreign-systems-finished-code-is-compared-with-sakshis.md)

### Phase 6 — Controlled failure, resume and comparison

Exercise declared negative mutations and interruption/resume scenarios against the same reference expectations. Retain honest underlying outcomes separately from expected-scenario verdicts under [Outcome interpretation](../docs/experiments.md#outcome-interpretation). Compare authoring, execution and recorded combinations without weakening checks to improve first-attempt PASS.

### Phase 7 — Reviewed product transfer

Review the [named product roadmap's transfer phase](roadmaps/trickster77777.md#phase-9--prepare-reviewed-analyst-transfer) and record the outcome under [Product transfer](../docs/experiments.md#product-transfer). Preserve product paths and contract provenance while lab prompts, scenarios and run evidence remain here. Transfer depends on demonstrated product correctness rather than an experiment branch merely finishing.
