## Code Review Summary

**Files Reviewed:** 0 changed (plan review). I read the task spec `0062-run-the-source-the-mode-names.md`, `composition.py`, `app/__init__.py`, `cli/main.py`, `config/settings.py`, `config/__init__.py`, `adapters/telegram/__init__.py`, `relay.py`, `ports/source.py`, `serializer.py`, `tests/test_cli.py`, `tests/test_composition.py`, `tests/test_settings.py` and README "Repository setup".
**Risk Level:** 🟡 Medium

### Context Gates
- **Architecture:** OK. "Composition root" says the relay settings are built in the telegram branch only, and one media root goes to both the relay and the chart adapter. The plan's telegram branch builds `RelaySettings` there and passes `media_root` to both `TelegramRelay` and `RapidOcrChartReader`, which matches.
- **Rules:** OK. `RULES.md` sets no project rules.
- **Roadmap:** OK. Line 7.6 in `.ai-factory/roadmaps/trickster77777.md` names this spec, and the plan's scope matches the contract line and the spec's "After" section.

Ground-truth checks I ran:
- **Pyright ignore:** strict Pyright reports `reportCallIssue` on a bare `RelaySettings()`, and `# pyright: ignore[reportCallIssue]` suppresses it.
- **Error locations:** with only `ANALYST_TELEGRAM_API_ID=abc` set, `ValidationError.errors()` gives one `loc[0]` per field in field order. The planned `"ANALYST_TELEGRAM_" + str(loc[0]).upper()` mapping works.
- **Import boundary:** `python -I -c "import analyst.app, analyst.adapters.telegram, analyst.adapters.cli"` loads no `telethon` module.

### Critical Issues

1. **The telegram-path composition test asserts the wrong field and will fail** (Tests → "Composition tests" → "Telegram path test")

   The plan asserts "a `result` whose `deals` are non-empty" and outcomes "whose `deals` equal the result's". I ran the planned fixture (message 30 `"📌 VET / USDT - 4H\n\nОтложка\n\n#vet_l_5"`, then edit 30, then delete 30, source `-100123`) through `compose`. The result line has `"deal": "vet_l_5"` and `"deals": []`. Only the two outcomes have `"deals": ["vet_l_5"]`:

   ```
   {"type": "result", ..., "deal": "vet_l_5", "deals": [], "action_class": "deferred entry", ...}
   {"type": "outcome", ..., "reason_category": "edit", "deals": ["vet_l_5"]}
   {"type": "outcome", ..., "reason_category": "delete", "deals": ["vet_l_5"]}
   ```

   As written, the first assertion fails, and the implementer would have to guess which fixture or field to change. The spec's wording "an outcome of reason `edit` naming the deal" points to the result's `deal` field:

   ```python
   result, edit, delete = parsed
   assert result["type"] == "result" and result["deal"] == "vet_l_5"
   assert edit["type"] == "outcome" and edit["reason_category"] == "edit"
   assert edit["deals"] == [result["deal"]]
   assert delete["type"] == "outcome" and delete["reason_category"] == "delete"
   assert delete["deals"] == [result["deal"]]
   ```

2. **`SourceModeMismatchError`'s constructor signature is not fixed, yet a test depends on it** (Composition → "New error classes"; Tests → "CLI tests" → "Refusals")

   The plan fixes `MissingRelaySettingsError(variables: tuple[str, ...])`. For `SourceModeMismatchError` it only describes the message, and the CLI test is written as `SourceModeMismatchError(...)`. The implementer has to invent the arguments (mode plus a "path given" flag? a preformatted message?), and the composition code and the CLI test must agree on them. Pin one form, for example `SourceModeMismatchError(mode: str, path_given: bool)`, which builds `f"ANALYST_SOURCE_MODE is {mode} but {'a' if path_given else 'no'} saved-export path was given"`. Then the CLI test can construct it as `SourceModeMismatchError("telegram", True)`.

3. **Minor: the content of the fake `EditObservation` is not specified** (Tests → "Telegram path test")

   `EditObservation` requires `content: Content`, but the plan lists the edit only as "`EditObservation` 30". The probe gives the `edit` outcome for the same text, a changed text and an unrelated text, so any value works. Name one, such as the original text, so the fake can be built without guessing.

### Positive Notes
- Making `run` a plain function means `compose`'s identity check and both refusals are raised before any line prints. That keeps the CLI's exit-2 path clean, with empty standard output.
- The deferred relay import works with test patching: the module is imported by path inside the branch, `TelegramRelay` is looked up on it at call time, and `RapidOcrChartReader` is patched at its composition-level name. Running the boundary tests in a subprocess is the right choice, since `test_telegram_relay.py` loads `telethon` into the pytest process.
- The CLI keeps the `ast` import scan and imports `SourceFailedError` through the `app` re-export, which matches the "command imports `analyst.app` only" constraint.
- The plan replaces `str(args.export)` with a `None`-aware conversion. Keeping the old line would turn an absent path into the string `"None"`.
- Every caller of `run_export` is listed, and the closing step searches `src` and `tests` for the name.

## Deferred observations
- Affects: unknown — `pyproject.toml` `addopts = "--strict-markers -m 'not export'"` already selects `slow` tests in a plain `uv run pytest`, so the extra `uv run pytest -m slow` step reruns them. That is harmless, but the gate list could say so instead of implying the slow tests are otherwise skipped.