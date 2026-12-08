## Code Review Summary

The change matches spec `0053-add-the-saved-export-command.md`, the architecture's import rule for `adapters/cli` and the plan, and I found no defects.

**Files reviewed:** 5 code files (`pyproject.toml`, `src/analyst/adapters/cli/{__init__,__main__,main}.py`, `tests/test_cli.py`), plus the plan and sidecar files the run produced.
**Risk level:** 🟢 Low

I re-checked the gates in a separate worktree of commit `585e9b24`, which I removed afterwards. The run's HEAD was not moved.
- **Strict Pyright:** 0 errors across the whole project.
- **Ruff:** all checks passed.
- **pytest:** all 692 tests passed on the full suite. The implementer had only re-run `tests/test_cli.py` after the last edit, so this closes that gap.
- **`uv run analyst-signals --help`:** shows the single positional `export` argument.

### Context Gates
- **Architecture: OK.** The "Dependency Rules" section of ARCHITECTURE.md says `adapters/cli` imports only `app` and the standard library. `main.py` imports `argparse`, `sys`, `collections.abc.Sequence`, `pathlib.Path` and `analyst.app`. `__init__.py` and `__main__.py` use only relative imports. The `ast` scan test enforces this rule.
- **Rules: OK.** RULES.md has no project-specific rules this change could break.
- **Roadmap: OK.** Task 6.10 in `.ai-factory/roadmaps/trickster77777.md` is the open task at the seam. Its `Spec:` tag points to `0053`, and every item in the spec's "After" section is implemented:
  - the `main` signature and argparse parsing
  - printing each line with `flush=True`
  - exit code 2 on an unknown identity, with nothing on stdout and the message on stderr
  - all other exceptions propagate
  - the exact import list
  - the `[project.scripts]` entry
  - the three test surfaces

### Correctness checks
- **Unknown identity:** in `src/analyst/app/composition.py`, `run_export` → `compose` raises `UnknownSourceIdentityError` before it returns the lazy `map(serialize, …)`. A `try` around the `run_export` call alone therefore covers that path, and no error raised during iteration or printing is swallowed.
- **Other errors propagate:** `UnknownSourceIdentityError` is a subclass of `ValueError`. Because the `except` names only that subclass, other errors still propagate:
  - the `ValueError` raised in Telegram source mode
  - the `FileNotFoundError` for a missing export, which I confirmed by hand as a traceback with exit 1
- **Message names the identity:** `str(error)` is `no channel profile registered for source identity '<identity>'`.
- **Test 1:** the stub is a generator, so stdout is checked against the real lazy iteration order. The test also checks that the stub received `Path("some/export")` and that stderr is empty.
- **Test 2:** the stub has no `yield`, so it raises when called, like the real `compose`.
- **Patching:** `run_export` is replaced on the module obtained through `importlib.import_module("analyst.adapters.cli.main")`. That avoids the trap where `__init__` re-binds the name `main` to the function. `main` looks up `run_export` in its module globals at call time, so the patch takes effect.
- **Import scan:** it handles both `Import` and `ImportFrom` with `level == 0`, allows relative imports, and checks names against `sys.stdlib_module_names`. The `assert files` guard stops an empty glob from passing silently.

### Critical Issues
None.

### Positive Notes
- The `try` is kept as narrow as the plan asked, so no unrelated failure is turned into exit code 2.
- The CLI has no domain type and only prints what the serializer yields, so the result's shape keeps one home, as the spec's "Contact" section intends.
- The tests are fast, unmarked and cover only the surfaces that would fail silently: line order, exit code and the import boundary.

REVIEW_PASS