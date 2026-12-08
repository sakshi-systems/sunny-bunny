# Plan: 6.10 — Add the saved-export command

## Context
Add the local CLI that runs one saved export through `analyst.app.run_export` and prints each result line as it is produced. It also exposes the CLI as the `analyst-signals` console script. The CLI is the outermost adapter: it imports `analyst.app` and the standard library only (per `.ai-factory/ARCHITECTURE.md` "Dependency Rules" and spec `0053-add-the-saved-export-command.md`).

Facts checked in the code:
- `run_export(export_root: Path, settings: AnalystSettings | None = None) -> Iterator[str]` in `src/analyst/app/composition.py` raises `UnknownSourceIdentityError` while it is being called. `compose` checks the identity before returning the lazy `map(serialize, …)`. So the error comes before any line is printed.
- The error message is `no channel profile registered for source identity '<identity>'`, so writing `str(err)` to standard error names the identity.
- `analyst.app` already re-exports `UnknownSourceIdentityError` and `run_export`.
- `pyproject.toml` has no `[project.scripts]`.

## Settings
- Testing: yes (the spec requires `tests/test_cli.py`)
- Logging: minimal
- Docs: no

## Tasks

### CLI package

- [ ] **Add the `cli` adapter package**
  Files: `src/analyst/adapters/cli/__init__.py`, `src/analyst/adapters/cli/main.py`, `src/analyst/adapters/cli/__main__.py`
  - `main.py` imports exactly:
    - `argparse`
    - `sys`
    - `from collections.abc import Sequence`
    - `from pathlib import Path`
    - `from analyst.app import UnknownSourceIdentityError, run_export`

    It imports nothing else: no domain, port, adapter, profile or `config` import.
  - `main(argv: Sequence[str] | None = None) -> int` does the following:
    - It builds an `argparse.ArgumentParser` (prog `analyst-signals`) with one positional `export` argument and parses `argv`.
    - Inside `try`, it calls `lines = run_export(Path(args.export))`.
    - On `UnknownSourceIdentityError as error`, it runs `print(error, file=sys.stderr)` and returns `2`, printing nothing to standard output.
    - Otherwise it runs `for line in lines: print(line, flush=True)` and returns `0`.
    - Every other exception propagates.
    - Keep the `try` around the `run_export` call only, not around the print loop, so no other error gets swallowed. Since `run_export` raises the error eagerly, this covers the spec'd path.
  - `__init__.py` uses `from .main import main as main`, matching the re-export style in `adapters/output/__init__.py` and `adapters/telegram/__init__.py`.
  - `__main__.py` is `from .main import main` followed by `raise SystemExit(main())`.
  - Use relative imports inside the package so the `ast` scan sees only `analyst.app` and the standard library as absolute imports.
  - Typing must pass strict Pyright. `args.export` comes out of `argparse.Namespace` as `Any`, so bind it to a `str` variable with an explicit annotation or a `str(...)` call.

- [ ] **Declare the console script** (depends on Add the `cli` adapter package)
  Files: `pyproject.toml`
  - Add `[project.scripts]` with `analyst-signals = "analyst.adapters.cli:main"`, right after the `[project]` table.
  - Run `uv sync` so the editable install registers the entry point.
  - Check by hand that `uv run analyst-signals --help` and `uv run python -m analyst.adapters.cli --help` both show the one positional argument.

### Tests

- [ ] **Add `tests/test_cli.py`** (depends on Add the `cli` adapter package)
  Files: `tests/test_cli.py`
  Use pytest's `capsys` and `monkeypatch`, with strict-Pyright-clean annotations as in `tests/test_composition.py`.

  Watch for this pitfall: `analyst.adapters.cli.__init__` re-binds the name `main` to the function. So get the module with `importlib.import_module("analyst.adapters.cli.main")`, or with `sys.modules`, and patch it through `monkeypatch.setattr(cli_module, "run_export", stub)`. Do not patch by dotted string path.

  Tests:
  1. **Order and nothing else.** A stub `run_export` records the `Path` it receives and returns a generator yielding `'{"a":1}'`, `'{"b":2}'`, `'{"c":3}'`.
     - `main(["some/export"])` returns `0`.
     - The stub received `Path("some/export")`.
     - `capsys` stdout equals exactly the three lines joined by `"\n"` plus a trailing `"\n"`, in yield order.
     - stderr is empty.
  2. **Unknown identity.** A stub raises `UnknownSourceIdentityError("Some other channel")`, imported from `analyst.app`. `main([...])` returns `2`, stdout is `""`, and stderr contains `Some other channel`.
  3. **Import scan.** Walk every `*.py` under `Path(analyst.adapters.cli.__file__).parent` and parse each with `ast.parse`.
     - For each `ast.Import`, check every alias name.
     - For each `ast.ImportFrom` with `level == 0`, check the module.
     - A checked name passes if it equals `analyst.app` or starts with `analyst.app.`, or if its top-level name is in `sys.stdlib_module_names`.
     - Relative imports (`level > 0`) count as intra-package and are allowed.
     - Assert that no offending import is found, and that at least one file was scanned so an empty glob cannot pass silently.
  - Do not touch the real reader or OCR. These tests are fast and unmarked.

### Verification

- [ ] **Run the gates** (depends on all above)
  Run `uv run pyright`, `uv run ruff check .` and `uv run pytest`, and fix any findings in the new files only.