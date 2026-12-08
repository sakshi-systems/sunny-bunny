# Add the saved-export command

## Now

`src/analyst/adapters/` has no `cli` package and `pyproject.toml` declares no script. [ARCHITECTURE](../../ARCHITECTURE.md) ("Composition root", "Dependency Rules") has a local CLI that reads the saved export and prints structured results, importing `app` and the standard library only: no domain type, no port, no other adapter and no profile.

## After

`src/analyst/adapters/cli/__init__.py` exports `main`, defined in `cli/main.py`; `cli/__main__.py` runs `raise SystemExit(main())`. `main(argv: Sequence[str] | None = None) -> int` parses one positional `export` path with `argparse`, then prints each line of `run_export(Path(args.export))` with `print(line, flush=True)` as it is produced, and returns 0. An `UnknownSourceIdentityError` raised by `run_export` writes its message to standard error, prints nothing to standard output and returns 2. Every other exception propagates.

The module imports `argparse`, `sys`, `collections.abc`, `pathlib` and `from analyst.app import UnknownSourceIdentityError, run_export`, and nothing else. `pyproject.toml` gains `[project.scripts]` with `analyst-signals = "analyst.adapters.cli:main"`.

**Tests.** `tests/test_cli.py`, silent-failure surfaces, with `run_export` replaced in the CLI module by a stub: lines reach standard output in the order produced, one per line, and nothing else does; the unknown-identity path returns 2, leaves standard output empty and names the identity on standard error; an `ast` scan of every `.py` under `adapters/cli` finds no import outside `analyst.app` and the standard library.

## Contact

- The CLI prints what the inner layer yields and imports no domain type, so a result's shape has one home, the serializer.
- Phase 7 reuses `run_export`'s composition through a live reader; the CLI stays a saved-export command.
