Nearly done. Everything else matches the code. The one gap I found is that the planned composition tests read the process environment without clearing it first. I'm writing up the review now.

## Code Review Summary

**Files Reviewed:** 4 to change (`saved_export.py`, `app/composition.py`, `app/__init__.py`, the two test files), plus their surroundings: `app/flow.py`, `config/settings.py`, `ports/*`, `adapters/{ocr,output,telegram}/__init__.py`, `ocr/reader.py`, `ocr/tags.py`, `domain/channel/engine.py`, `tests/test_observation_flow.py`, `tests/test_saved_export_reader.py`, `tests/test_settings.py`, `tests/test_profile_entries.py`, `pyproject.toml`
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture: OK.** Under "Dependency Rules", `app` holds two modules with two rules: the flow uses only the domain and `ports`, and only composition may import adapters, profiles and `config`. The plan follows this. `flow.py` stays untouched, and the composition imports are limited to `adapters.{telegram,ocr,output}`, `profiles.traders_team`, `config`, `domain.channel` and `ports`. Nothing under `adapters/` imports `analyst.app`, so the new re-exports in `app/__init__.py` cannot create an import cycle.
- **Rules: OK.** `RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The plan's heading matches `.ai-factory/roadmaps/trickster77777.md`, task 6.9. Its `Spec:` tag points to `0052-…`, and the plan covers every "After" item in that spec: the identity property from one helper, `compose` as a plain function, `run_export`, `default_registry`, `TRADERS_TEAM_IDENTITY`, the telegram guard and both test files. It also agrees with **Source identity** in `docs/workloads/telegram-signals.md`.

Checks against the code that hold:
- `observations()` checks for a title on every page when `channel_id` is unset. The plan keeps that loop and reuses the first page's parsed document.
- `AnalystSettings` really does reject `telegram` without a `channel_id`, so the plan's assumption about the telegram test is correct.
- `map(serialize, flow.run(source))` produces a `map[str]`, which strict Pyright accepts as `Iterator[str]`.
- `RapidOcrChartReader(...)` builds the OCR engine as soon as it is constructed. Non-slow tests already do this (`tests/test_ocr_reader.py` builds the reader in a module fixture), so the non-slow `run_export` tests are consistent with the suite.
- The slow test reuses the marker `pyproject.toml` already registers. The first observation in the sample, 8700, is a deferred entry that turns into one fact, so the first line's `message_id` is well-defined.

### Critical Issues

**1. `tests/test_composition.py` depends on the process environment.**
`AnalystSettings` reads `ANALYST_SOURCE_MODE` and `ANALYST_CHANNEL_ID` from the environment every time it is constructed, and the README's "Repository setup" section tells developers to set these variables. Three planned tests are affected:
- **Slow test:** `next(run_export(SAMPLE))` uses `settings or AnalystSettings()`. If a developer has `ANALYST_CHANNEL_ID` exported, the identity becomes that number and the test raises `UnknownSourceIdentityError` instead of yielding a line.
- **Configured-channel test:** `run_export(SAMPLE, AnalystSettings(channel_id=12345))` overrides only `channel_id`. If `ANALYST_SOURCE_MODE=telegram` is set, the test gets the `ValueError` instead of `UnknownSourceIdentityError`.
- **Telegram test:** its `channel_id` is passed explicitly, so it is unaffected. The other two pass or fail depending on the developer's shell.

`tests/test_settings.py` already handles this with an autouse fixture, `clear_settings_environment`, that removes both variables. The plan should add the same fixture to `tests/test_composition.py`:

```python
@pytest.fixture(autouse=True)
def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.upper() in {"ANALYST_SOURCE_MODE", "ANALYST_CHANNEL_ID"}:
            monkeypatch.delenv(name)
```

Defining it locally in the test file is enough; moving it to a shared `conftest.py` is optional.

### Positive Notes
- `compose` is required to be a plain function, not a generator, and the "unregistered identity" test calls it without ever calling `next()`. Together they prove the error comes before the first line, which is the property the spec cares about.
- One `_source` helper feeds both `identity` and `observations()`, and the parsed first page is passed back in, so the page is not parsed twice. The two values cannot drift apart.
- The test helpers `FailingReader` and `FailingSource` turn "never called" into a loud failure instead of relying on the absence of a call.
- Storing `identity` on `UnknownSourceIdentityError` gives task 6.10's CLI what it needs to print the identity to standard error, without leaking that task's scope into this one.
- The telegram test checks both that a `ValueError` is raised and that it is *not* an `UnknownSourceIdentityError`. This catches the easy mistake of the subclass satisfying `pytest.raises(ValueError)`.