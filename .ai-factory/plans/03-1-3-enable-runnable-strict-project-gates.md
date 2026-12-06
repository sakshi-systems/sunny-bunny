# Plan: 1.3 — Enable runnable strict project gates

## Context

Implement [task 1.3](../ROADMAP.md#phase-1--prepare-the-transferable-product-project) against its [task spec](../specs/0003-runnable-project-gates.md), completing the existing typed Python scaffold with executable development gates and focused environment-selection tests. The package and construction-time `AnalystSettings` boundary already exist; the verified result supplies the future code-baseline commit boundary under [Isolated execution and provenance](../../docs/experiments.md#isolated-execution-and-provenance), without freezing a reference or inventing a commit identity here.

## Settings

- Testing: yes — the focused settings regression requested by this task, plus the three project gates.
- Logging: minimal
- Docs: yes — `CLAUDE.md` and `README.md` only.

## Tasks

### Development tooling

- [x] **Declare and resolve the development tools** (depends on completed roadmap task 1.2)
  Files: `pyproject.toml`, `uv.lock`.
  Add `pytest`, `pyright` and `ruff` to `[dependency-groups].dev`, following [uv's development dependency configuration](https://docs.astral.sh/uv/concepts/projects/dependencies/#development-dependencies), so plain `uv sync` installs the tools. Choose compatible releases supporting Python 3.12 and record their resolution through uv; do not hand-edit the lockfile. Preserve the distribution identity, Python `>=3.12` floor, existing Pydantic runtime requirements, Hatchling wheel package selection and exact `[tool.uv].build-constraint-dependencies`. Run `uv lock --python 3.12`, `uv lock --check` and `uv sync`; verify the manifest and lock agree and the package remains installed. No provider, transport, database, coverage or CI dependencies are required.

- [x] **Configure strict analysis, lint and test discovery** (depends on Declare and resolve the development tools)
  Files: `pyproject.toml`.
  Keep all gate configuration in the existing project file. Under `[tool.pyright]`, set `typeCheckingMode = "strict"`, `pythonVersion = "3.12"` and `include = ["src/analyst", "tests"]`; use repository-relative `venvPath = "."`, `venv = ".venv"` and `extraPaths = ["src"]` so the installed dependencies and package imports resolve from the repository root. Follow [Pyright configuration](https://github.com/microsoft/pyright/blob/main/docs/configuration.md); do not weaken diagnostics or exclude the tests to obtain a pass.

  Under `[tool.ruff]`, set `target-version = "py312"` and `src = ["src"]`; under `[tool.ruff.lint]`, explicitly select `E4`, `E7`, `E9`, `F` and `I` for basic correctness and import ordering. Retain normal Python discovery and default exclusions so `uv run ruff check .` checks both source and tests without entering `.venv` or generated caches. The `src` option establishes import roots, not the lint file selection; follow [Ruff configuration](https://docs.astral.sh/ruff/configuration/). Under `[tool.pytest.ini_options]`, set `testpaths = ["tests"]` using [pytest's project configuration](https://docs.pytest.org/en/stable/reference/customize.html). Tests import the uv-installed package rather than adding runtime `sys.path` patches.

### Settings regression and runnable gates

- [x] **Protect environment-driven source and channel selection** (depends on Configure strict analysis, lint and test discovery)
  Files: `tests/test_settings.py` (create).
  Exercise the public `from analyst.config import AnalystSettings` boundary with real environment values and parameterless construction, following the existing behavior in `src/analyst/config/settings.py` and [Environment configuration boundary](../specs/0002-environment-configuration.md). Use pytest's `monkeypatch` fixture to clear inherited names matching `ANALYST_SOURCE_MODE` and `ANALYST_CHANNEL_ID` case-insensitively before each case, set only the case's inputs, and restore the caller's environment automatically. Annotate fixture/test parameters and return values for strict Pyright. Keep the fixture local to this focused module; no shared testing framework is needed.

  Cover absent variables yielding `export` and `None`; explicit export without an ID; export with a supplied integer; and telegram with parsed signed integer IDs, including a negative ID and zero to guard against a truthiness-based missing-ID check. Assert both selected mode and parsed channel identity. Reject an unsupported or empty mode, telegram without a channel, and malformed or empty channel values with `pydantic.ValidationError`; use narrow field/error assertions rather than snapshots of complete exception text. Change the environment between two constructions after importing the class and assert each instance reflects its construction-time inputs. These cases guard source-selection behavior rather than mirroring declared constants.

  Run the exact repository-root commands `uv run pyright`, `uv run ruff check .` and `uv run pytest`, requiring successful exit statuses and collection of the meaningful settings cases. Confirm Pyright and Ruff include the new test file using their diagnostic/file-list output if necessary. Verify `uv lock --check` remains successful and `.venv`, bytecode and tool caches remain ignored by the existing `.gitignore`. Resolve configuration or test defects within these files without suppressing checks; the current settings implementation already supplies the specified behavior. Do not add product functionality or a separate gate/report artifact.

### Scaffold onboarding

- [x] **Document the verified setup and project gates** (depends on Protect environment-driven source and channel selection)
  Files: `CLAUDE.md`, `README.md`.
  Update the English onboarding text to describe the typed package, environment settings and runnable gates accurately. Replace the documentation-only/no-package/no-installation claims and remove README's obsolete assertion that the repository has no commits. Keep the verified origin link. Document Python 3.12+ and uv as prerequisites, `uv sync` as setup, and the exact three gate commands verified above, executed from the repository root. Put the setup procedure in README and have CLAUDE's Commands section name the commands and link to that procedure; retain the documentation index only in CLAUDE. `AGENTS.md` is a symlink to `CLAUDE.md`; preserve it rather than creating a separate copy.

  Distinguish the runnable product scaffold from the still-unbuilt signal engine and experiment controller. Link to [the roadmap](../ROADMAP.md#phase-3--freeze-portable-starting-state-and-contracts) for later baseline freezing; do not claim a frozen corpus, accepted benchmark or recorded baseline commit. No commit, roadmap completion update, sibling-repository change or additional documentation file is part of this task.
