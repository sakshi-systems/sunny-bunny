# Plan: 1.2 — Establish typed environment configuration

## Context

Implement [task 1.2](../ROADMAP.md#phase-1--prepare-the-transferable-product-project) against its [task spec](../specs/0002-environment-configuration.md), extending the existing installable, typed `src/analyst` package with construction-time environment validation. The [composition boundary](../ARCHITECTURE.md#composition-root) owns source/channel selection for future assembly; automated tests, development gates and command documentation belong to [task 1.3](../specs/0003-runnable-project-gates.md).

## Settings

- Testing: no
- Logging: minimal
- Docs: no

## Tasks

### Runtime dependencies

- [x] **Declare and lock the settings dependencies** (depends on completed roadmap task 1.1)
  Files: `pyproject.toml`, `uv.lock`.
  Add `pydantic>=2,<3` and `pydantic-settings>=2,<3` as direct runtime dependencies. Preserve the existing distribution identity, Python `>=3.12` requirement, Hatchling backend, explicit `src/analyst` wheel package selection and exact `[tool.uv].build-constraint-dependencies`. Generate the dependency closure with `uv lock --python 3.12`; do not hand-edit lock entries or introduce development tools, provider SDKs, transport or database dependencies. Run `uv lock --check` and `uv sync --locked --python 3.12` to verify that the resolved runtime dependencies install alongside the existing package and that the lock manifest retains its build constraints. Keep local environments and generated artifacts under the existing ignore rules.

### Typed configuration boundary

- [x] **Implement construction-time settings and live-source validation** (depends on Declare and lock the settings dependencies)
  Files: `src/analyst/config/settings.py` (create).
  Define the concrete `AnalystSettings(BaseSettings)` model with `source_mode: Literal["export", "telegram"] = "export"` and `channel_id: int | None = None`. Use `SettingsConfigDict(env_prefix="ANALYST_")` with the default case-insensitive environment-name matching so the specified uppercase variables populate the lowercase attributes. Preserve ordinary integer parsing from environment strings; do not use strict integer validation that rejects those strings. Leave empty values subject to validation rather than treating them as missing. Use the native settings mechanism described in [Pydantic settings management](https://docs.pydantic.dev/latest/concepts/pydantic_settings/#environment-variable-names); avoid manual environment reads and custom source loaders.

  Add a fully annotated instance validator, named `require_telegram_channel`, using `@model_validator(mode="after")` and returning `Self` from `typing`. When `source_mode == "telegram"` and `channel_id is None`, raise `ValueError` with a clear message naming `ANALYST_CHANNEL_ID`; otherwise return `self`. This follows Pydantic's [model-validator contract](https://docs.pydantic.dev/latest/concepts/validators/#model-validators) and produces a normal `ValidationError` on invalid construction. Check absence explicitly rather than truthiness: signed integers include negative IDs and zero, and this scaffold introduces no positivity, nonzero or platform-range restriction. Literal validation rejects unsupported modes; integer validation rejects malformed channel values in either mode. Export mode accepts an absent channel or a supplied integer.

  Read the environment only when a caller constructs the model. Do not create module-level instances, cached settings, environment-derived defaults or import-time initialization. Keep `.env` loading, secrets directories, credentials, network clients, logging setup, database settings and future provider fields unconfigured. The Analyst's platform credential-file mechanism is outside this task's process-environment-only scope, per the task spec; no sibling repository or platform service is needed.

- [x] **Expose the settings class through the typed package** (depends on Implement construction-time settings and live-source validation)
  Files: `src/analyst/config/__init__.py` (create); `src/analyst/config/settings.py` (verify).
  Explicitly re-export the class as `from .settings import AnalystSettings as AnalystSettings`, supporting `from analyst.config import AnalystSettings` and the later strict type gate. Keep the existing empty `src/analyst/__init__.py` and `py.typed` marker intact. Do not create an application composition root, CLI, source/profile registry or domain dependency on configuration; those consumers do not exist yet.

  Use temporary interpreter smoke checks through `uv run --locked python`, without adding test files or development dependencies: import the configuration package with invalid environment values and confirm import succeeds; construct settings with the two variables absent and observe `export`/`None`; construct live settings with a negative integer ID and observe its parsed integer value; confirm invalid mode, malformed channel and missing live-channel values raise `ValidationError`. Within one interpreter, change the environment after import and between constructions to confirm each new instance reads current values. Isolate and restore the environment used by these checks. Leave the persistent regression suite and project gate configuration to task 1.3.
