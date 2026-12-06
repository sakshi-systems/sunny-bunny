# Plan: 1.1 — Establish the Python package baseline

## Context
Implement [task 1.1](../ROADMAP.md#phase-1--prepare-the-transferable-product-project) under its [task spec](../specs/0001-python-package-baseline.md): the repository currently has no Python package, and the [architecture](../ARCHITECTURE.md#folder-structure) places transferable product code in `src/analyst`, following the [Analyst stack](../../../../tradeoxy/tradeoxy_analyst/CLAUDE.md#stack). This establishes an installable typed package only; settings, development gates and command documentation belong to subsequent roadmap tasks, and freezing an experiment reference remains governed separately by [Experiments](../../docs/experiments.md#isolated-execution-and-provenance).

## Settings

- Testing: no
- Logging: minimal
- Docs: no

## Tasks

### Package definition

- [x] **Define the distribution and typed import package** — DEVIATION: the plan excludes documentation edits, but the required module-map maintenance reflects the new package root in `ARCHITECTURE.md`.
  Files: `pyproject.toml` (create), `src/analyst/__init__.py` (create), `src/analyst/py.typed` (create).
  Create minimal project metadata with name `tradeoxy-analyst-signals`, initial version `0.1.0` (the task does not prescribe a version), `requires-python = ">=3.12"` and an empty runtime dependency list. Declare `hatchling` in `[build-system].requires` with `build-backend = "hatchling.build"`. Explicitly set `[tool.hatch.build.targets.wheel].packages = ["src/analyst"]`: the distribution name differs from the import name, so package discovery must not depend on name inference. Keep `__init__.py` empty or limited to a package docstring, and create an empty `py.typed` marker that ships with the package. Do not add entry points, product modules, import-time behavior, settings dependencies, development tools or dependencies on sibling repositories. Hatchling is a build requirement, not a runtime dependency.

### Dependency resolution and installation

- [x] **Generate the portable lockfile and verify the package deliverable** (depends on Define the distribution and typed import package)
  Files: `uv.lock` (create), `pyproject.toml` (add resolved build constraints); `.gitignore` (inspect and preserve).
  Resolve the complete build dependency closure before generating the final lockfile. In a temporary directory outside the checkout, prepare a requirements input containing `hatchling` and `editables` (Hatchling requests the latter during editable builds). Run `uv pip compile <temporary-input> --universal --python-version 3.12 --no-header --no-annotate --output-file <temporary-resolution>` to obtain exact versions for those requirements and all transitive dependencies, retaining any environment markers. Check the isolated build hooks for additional requirements and include their closure if present. This covers installation as well as source-distribution and wheel builds; resolving Hatchling's static dependencies alone misses editable-build requirements.

  Store those exact `name==version` requirements, including applicable markers, in `[tool.uv].build-constraint-dependencies` in the root `pyproject.toml`. Keep `[build-system].requires = ["hatchling"]`; the constraints select build versions without adding runtime dependencies or development groups. Use uv's [build-constraint setting](https://docs.astral.sh/uv/reference/settings/#build-constraint-dependencies), which constrains dependencies requested by the build rather than installing all constrained packages unconditionally. Keep temporary resolution inputs and outputs outside the deliverables.

  Generate `uv.lock` with `uv lock --python 3.12` from the repository root; retain the declared Python range rather than narrowing it to the resolving interpreter. Verify that uv records every exact build constraint under the generated lockfile's `[manifest].build-constraints`, in addition to identifying the local `tradeoxy-analyst-signals` project. Do not hand-author lock entries or expect build requirements to appear as runtime package dependencies. Check agreement with the metadata and the absence of absolute checkout paths, sibling-project sources and unexpected runtime dependencies. `uv lock --check` must pass, but lock freshness alone is not evidence that the build dependency closure is complete.

  Verify actual reuse with an isolated installation and distribution build from the project root. Run `uv sync --locked --python 3.12 --no-cache --reinstall-package tradeoxy-analyst-signals -v` and `uv build --python 3.12 --no-cache -v --out-dir <temporary-directory>`, keeping build isolation enabled. Inspect the verbose resolver selections for the editable build, source distribution and wheel: every selected build dependency must have an applicable exact constraint matching both `pyproject.toml` and the lock manifest, including dynamically requested `editables`. If any build dependency is unrecorded, complete the temporary universal resolution, regenerate the constraints and lock, and repeat the affected checks. Disabling the cache and forcing reinstallation prevents an already-built package from bypassing this verification.

  Run `uv run --locked python -c "import analyst"`. Inspect the built artifacts to confirm the source distribution carries the package files and `pyproject.toml` with its build constraints, and the wheel contains `analyst/__init__.py` and `analyst/py.typed`. Install the wheel into a temporary Python 3.12 environment and import `analyst` from outside the checkout with no `PYTHONPATH` override, confirming the installed marker and distribution metadata are available and no build tools appear as runtime requirements. These are packaging smoke checks, not a new test suite or project gate configuration.

  Preserve the existing `.gitignore` rules, which already cover `.venv/`, Python bytecode, tool caches and local environment files. Use `git check-ignore` on representative local paths and confirm the four deliverable files remain visible to Git; keep generated build artifacts and temporary environments outside tracked paths. Finish with the lockfile still current and no application logic, documentation edits, frozen-reference claims or commits.
