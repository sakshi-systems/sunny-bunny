## Purpose

`sunny-bunny` is the clean assignment of a Telegram signal engine: the product's governing docs, architecture, roadmap, channel reference and starting scaffold, with nothing of how it is evaluated. `main` is the reference spec an agent system builds against; a build lives on a branch of its own from `main` and never lands on `main`. [README](README.md) tells what the repository is and how it grows.

## Status

The signal engine is built, composed end to end and accepted against the corpus (roadmap Phase 8): the saved-export reader, the first channel's profile (text and chart evidence through in-process OCR), the temporal deal engine and the JSON output adapter are assembled by the composition root (`analyst.app.compose`), `analyst run` prints the results over a saved export with a summary, and live Telegram receipt (Phase 7) feeds the same engine behind the same intake port. The acceptance harness runs the composed pipeline over the export against the accepted corpus, and the acceptance report (`docs/acceptance.md`) is rendered from an actual run and held to the build by tests. The live smoke against the test channel was performed on 2026-12-10, and its evidence — the sessions, the observations and results, the comparisons with the export and the scripted paths — is in `docs/live-smoke.md`. Deletions are unobservable on the Bot API path. [Repository setup](README.md#repository-setup) covers installation, settings and the configured origin; [Running the engine](README.md#running-the-engine) the result CLI; [Running live](README.md#running-live) the live one.

## Commands

From the repository root, use `uv sync` for setup, `uv run pyright` for strict type checking, `uv run ruff check .` for lint and import ordering, and `uv run pytest` for the test suite (the acceptance harness included), `uv run analyst run --export DIR --summary` to run the engine over a saved export, and `uv run analyst run --live --summary` to read the channel as it posts. `uv run python tests/acceptance_report.py results.jsonl --in-place docs/acceptance.md` renders the acceptance report's tables from a run. Prerequisites and the setup procedure live in [Repository setup](README.md#repository-setup).

## Stack

The product scaffold follows the Analyst's Python conventions, with Pydantic environment settings, uv, strict Pyright, Ruff and pytest declared in [pyproject.toml](pyproject.toml). The [Telegram signal workload](docs/workloads/telegram-signals.md#product-boundary) inherits the relevant Analyst conventions.

## Architecture

[Architecture](.ai-factory/ARCHITECTURE.md) defines the product signal engine's variation, composition and module boundaries, and the later adapter that lies outside it.

## Documentation

| Doc | What it covers |
|-----|----------------|
| [Telegram signals](docs/workloads/telegram-signals.md) | Product boundary, first-channel chart grammar, source observations, contract readiness, corpus and the later adapter |
| [Telegram signals contract](docs/workloads/telegram-signals-contract.md) | Source observations, interpreted facts, temporal ledger rules, the broker-shaped result, readiness marks, no-signal and uncertainty, and the rulings index |
| [Acceptance report](docs/acceptance.md) | The composed product accepted against the corpus and the action classes (Phase 8): the measured run, the results by action class, the declared differences, the uncertain and unsupported outcomes, the anomaly markers, the lifecycles, the provenance and the rulings O30–O44 and O46 |
| [Live smoke](docs/live-smoke.md) | The live smoke as it was run against «Mozart Analyst Test» on 2026-12-10 (session D: the eight probes, the edit's warning, the comparisons with the export and the scripted paths), the sessions before it, and the rehearsal on the export's own bytes |
| [Acceptance corpus](reference/telegram-signals/expectations/README.md) | The accepted expected results — each marked read or derived — or explicit uncertainty for a bounded set of channel messages, the cases that pin the delete and the edit semantics, and the readings re-derived under the rulings of 2026-12-09 and of the closing card (O37–O44) |
| [Architecture](.ai-factory/ARCHITECTURE.md) | Variation axes, composition root, dependency rules and the module template |
| [Product roadmap](.ai-factory/roadmaps/trickster77777.md) | The phases from input facts to accepted product behavior |
| [Rules](.ai-factory/RULES.md) | Project-specific counter-default rules, none established |
| [Channel reference](reference/telegram-signals/owner-answers.md) | The owner's answers beside the saved channel export |
