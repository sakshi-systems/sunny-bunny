# Python package baseline

## Now

The repository has documentation, planning artifacts and `.gitignore`, but no `pyproject.toml`, `uv.lock` or `src/analyst` package. [Architecture](../ARCHITECTURE.md) assigns the transferable product code to an Analyst-shaped Python package; [Analyst Stack](../../../../tradeoxy/tradeoxy_analyst/CLAUDE.md#stack) selects Python 3.12+ and `uv`.

## After

`pyproject.toml` defines the `tradeoxy-analyst-signals` distribution with `requires-python = ">=3.12"`, `hatchling` as its build backend and the import package at `src/analyst`. `src/analyst/__init__.py` and `src/analyst/py.typed` make the package importable and marked typed. `uv.lock` records the resolved build environment. The existing `.gitignore` keeps local virtual environments and Python/tool caches out of version control. This is a package baseline, with no product behavior or provider, transport or database dependencies.

## Contact

A distribution that does not install `src/analyst` is an empty shell rather than the starting package. A lockfile generated against a different Python floor or left out of the task makes later runs begin from a different dependency state. The package path must remain suitable for reviewed transfer into Analyst.
