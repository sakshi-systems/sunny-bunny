I added the saved-export command as the `analyst-signals` console script, and the three gates pass. Pyright strict reports 0 errors and ruff passes. pytest passed all 692 tests on the full run. I then removed a pyright-ignore comment from `main.py` and re-ran `tests/test_cli.py` (3 passed), pyright and ruff, but not the full suite.

- **CLI package** (`src/analyst/adapters/cli/`):
  - `main.py` implements `main(argv)` as the plan describes. It exits `0` after printing each line with `flush=True`. On `UnknownSourceIdentityError` it writes the error to stderr and returns `2`. The `try` covers only the `run_export` call.
  - `__init__.py` re-exports `main` and `__main__.py` runs `raise SystemExit(main())`.
  - `main.py` imports only `argparse`, `sys`, `Sequence`, `Path`, and `analyst.app`.
- **Console script:** `pyproject.toml` now has `[project.scripts]` with `analyst-signals = "analyst.adapters.cli:main"` after the `[project]` table. After `uv sync`, `uv run analyst-signals --help` and `uv run python -m analyst.adapters.cli --help` both show the single positional `export` argument.
- **Tests:** `tests/test_cli.py` has three fast, unmarked tests. They cover line order with the stub receiving `Path("some/export")`, the unknown-identity path (exit `2`, empty stdout, identity on stderr), and the import scan with a non-empty-file guard. The stubs go onto the `analyst.adapters.cli.main` module through `importlib` and `monkeypatch.setattr`, so the re-bound `main` name in `__init__` doesn't interfere.

No `DEVIATION` points: the files matched the plan, with one non-disagreement. The plan says "Check by hand" for the `--help` commands, and I ran both.