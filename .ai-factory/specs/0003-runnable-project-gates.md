# Runnable project gates

## Now

The queue begins this task after [Environment configuration boundary](0002-environment-configuration.md): the package is installable through `uv`, and `AnalystSettings` validates source selection and channel identity. No pytest discovery, strict type gate, lint gate or documented runnable commands exist. [Testlab context](../../CLAUDE.md#commands) still describes a documentation-only repository.

## After

`pyproject.toml` declares `pytest`, `pyright` and `ruff` as development tools; `uv.lock` records their resolution. Project configuration enables `pyright` strict mode over `src/analyst` and tests, `ruff` checks over the package and tests, and pytest discovery under `tests/`. The setup command is `uv sync`; the runnable project gates are `uv run pyright`, `uv run ruff check .` and `uv run pytest`. A focused test exercises `AnalystSettings` selecting `export` without a channel ID, accepting a valid `telegram` channel ID, and rejecting an invalid mode or a live source without an ID; this guards a wrong value that could otherwise pass silently. `CLAUDE.md` and `README.md` state these actual setup and gate commands for this scaffold. The passing package and gate state after this task is the future reusable code-baseline boundary, identified by its eventual verified commit rather than a hash invented here.

## Contact

A pytest configuration with no discoverable meaningful test or a tool declared without a working command is not a runnable gate. A test that merely mirrors a constant does not protect source selection. Documentation must name commands that work from the repository root; generated caches and `.venv` remain ignored under `.gitignore`.
