## Plan Review Summary

**Files the plan touches:** 2. `src/analyst/app/composition.py` and `tests/test_composition.py`.
**Risk level:** 🟢 Low

### Context Gates
- **Architecture: OK.** ARCHITECTURE.md § "Dependency rules" says composition "selects a channel's profile from a registry keyed by source identity", and it is the only part that knows the profiles and `config`. The plan changes only the registry factory inside composition and the call that passes `settings.channel_id` into it. It adds no new dependency edge.
- **Rules: OK.** Nothing in the plan conflicts with a project convention. The test gates it names match the project CLAUDE.md commands: `uv run pyright`, `uv run ruff check .` and `uv run pytest`.
- **Roadmap: OK.** The plan matches task 7.2 in `.ai-factory/roadmaps/trickster77777.md` and its task spec `.ai-factory/specs/trickster77777/0058-register-the-first-profile-under-the-configured-channel-id.md`, point by point:
  - the signature `default_registry(channel_id: int | None = None)`;
  - one shared profile object under both keys;
  - `run_export` passes `settings.channel_id`;
  - the inverted `run_export` test;
  - registry tests with and without an id;
  - a `compose` test over a source whose observations carry `"12345"`.

  The governing spec, `docs/workloads/telegram-signals.md` § **Source identity**, states this behaviour already, so "Docs: no" is correct.

### What I checked against the code
- `default_registry()` today returns `{TRADERS_TEAM_IDENTITY: TradersTeamProfile()}`. `run_export` builds `SavedExportReader(export_root, settings.channel_id)` and composes under `reader.identity`. The plan's account of the current code is accurate.
- **No-argument callers.** They are `tests/test_case_acceptance.py` (both calls) and `test_lines_follow_the_flow_in_source_order`, `test_one_profile_serves_two_identities` and `test_unregistered_identity_fails_before_the_first_line` in `tests/test_composition.py`. All of them call `default_registry()` with no argument, so the default `None` keeps them working without edits.
- **The re-export in `analyst/app/__init__.py`.** It exports `default_registry` by name, so changing the signature needs no edit there.
- **Cost of the inverted `run_export` test.** `RapidOcrChartReader.__init__` calls `new_engine()`. The test being replaced already reaches that constructor before `compose` raises, so the new test costs no more. Leaving it unmarked is consistent, and the claim that `compose` returns a lazy `map` iterator without reading the source holds.
- **Building observations with `source="12345"`.** `MessageObservation` is a `@dataclass(frozen=True, slots=True)`, so `dataclasses.replace` works for that.
- **The source field in the output.** The source field on results and outcomes is copied from the observation, not from the registry key. So comparing against `ObservationFlow(TradersTeamProfile(), FailingReader(), DealEngine())` over the same `"12345"` source gives identical lines.
- **Telegram-mode test.** `test_run_export_rejects_telegram_mode` raises before the registry is built, so it is unaffected.

### Critical Issues
None.

### Positive Notes
- The plan requires both keys to point to one profile object, not two equal instances, and adds an `is` assertion to pin it. This is the same invariant that `test_one_profile_serves_two_identities` already exercises.
- The stop for an identity with no registered profile stays pinned by `test_unregistered_identity_fails_before_the_first_line`, so inverting the `run_export` test removes no coverage of the failure path.
- The "Leave these unchanged" list matches the task's guards exactly: `compose`, the flow, `UnknownSourceIdentityError` and the telegram-mode `ValueError`.

PLAN_REVIEW_PASS