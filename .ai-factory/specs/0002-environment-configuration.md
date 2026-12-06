# Environment configuration boundary

## Now

The queue begins this task after [Python package baseline](0001-python-package-baseline.md): `pyproject.toml`, `uv.lock` and the typed `src/analyst` package exist, with no settings surface. [Architecture](../ARCHITECTURE.md#composition-root) places channel and source selection at composition until Analyst owns a settings store. The Analyst [Stack](../../../../tradeoxy/tradeoxy_analyst/CLAUDE.md#stack) uses `pydantic-settings`.

## After

`pyproject.toml` declares compatible `pydantic` v2 and `pydantic-settings` runtime dependencies and `uv.lock` resolves them. `src/analyst/config/` holds a typed `AnalystSettings` based on `BaseSettings`: `source_mode` is the literal `export` or `telegram` from `ANALYST_SOURCE_MODE`, defaulting to `export`; `channel_id` is a signed integer or absent from `ANALYST_CHANNEL_ID`. Selecting `telegram` requires a channel ID; `export` needs none. Configuration is read from the process environment when settings are constructed, with validation errors for invalid mode or missing live-channel identity. No module import reads settings or opens a network connection. Credentials, source content and future provider settings remain outside this task.

## Contact

Treating an unset channel as a valid live source silently selects the wrong stream. Reading environment values at import time makes tests and later composition depend on import order. A committed `.env` or a database-backed settings path would break the intended portable scaffold boundary.
