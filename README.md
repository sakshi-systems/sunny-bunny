# Testlab

> Repeatable product experiments for Sakshi's planning skills and orchestrator.

## Status — FINAL (this repository is a finished run)

This repository is a stand where different agents and agent systems
implement the same goal. The `hermes/build` branch (tagged
`hermes-final`) is the completed run of the Hermes team (manager
Hermes/hermes4 + implementer Musafir, 2026-11-29 → 2026-12-03):
a typed Python signal engine that turns the «Traders team by
Mozart» Telegram channel into broker-wire-compatible events, with
real chart OCR and a production MTProto intake relay.

**Read [hermes/FINAL-REPORT.md](hermes/FINAL-REPORT.md)** for the
mission outcome: what was built by phase, how to run it (export,
--charts, relay), the measured corpus result with control hashes,
the open owner-gated items (delete semantics, final verdict), the
known limitations, and the full process record.

The production relay service (`analyst-relay.service`) deployed from
this code continues running independently of this repository's state.

## Repository setup

The repository's `origin` is [mind-systems/testlab](https://github.com/mind-systems/testlab.git).

Install Python 3.12+ and [uv](https://docs.astral.sh/uv/getting-started/installation/). From the repository root, install the package and its development tools:

```sh
uv sync
```

Run the project gates from the same directory:

```sh
uv run pyright
uv run ruff check .
uv run pytest
```

These commands check strict typing, lint and import ordering, and the settings regression cases. Their configuration and dependency declarations live in [pyproject.toml](pyproject.toml).

The installed `analyst` package exposes `AnalystSettings` through `analyst.config`. Each construction reads the process environment: `ANALYST_SOURCE_MODE` selects `export` (the default) or `telegram`, and `ANALYST_CHANNEL_ID` supplies an optional signed integer. Telegram requires a channel ID; export does not. Invalid values fail validation. Constructing settings requires no credentials, network access or database.

The passing scaffold supplies the future reusable code starting state. A frozen baseline commit, canonical corpus and accepted benchmark result remain unrecorded; [baseline preparation](.ai-factory/ROADMAP.md#phase-3--freeze-portable-starting-state-and-contracts) governs freezing that state.

Start with [CLAUDE.md](CLAUDE.md) for the project context and documentation index, and [.ai-factory/ROADMAP.md](.ai-factory/ROADMAP.md) for the planning sequence.
