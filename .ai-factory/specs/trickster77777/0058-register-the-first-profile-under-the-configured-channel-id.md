# Register the first profile under the configured channel id

## Now

`default_registry()` in `src/analyst/app/composition.py` returns `{TRADERS_TEAM_IDENTITY: TradersTeamProfile()}`. `run_export` builds `SavedExportReader(export_root, settings.channel_id)`, whose `identity` is `str(channel_id)` when one is set, and calls `compose(reader, identity, charts, default_registry())`, so `AnalystSettings(channel_id=12345)` raises `UnknownSourceIdentityError` naming `"12345"`; `test_run_export_fails_for_an_unregistered_configured_channel` in `tests/test_composition.py` pins that.

[Source identity](../../../docs/workloads/telegram-signals.md#observations) registers the first channel's profile under the title of its saved export and under the channel identity configured for it, so a live source and a saved export read with that identity set both find it; a source whose identity has no profile registered still stops the run, naming it.

## After

`default_registry(channel_id: int | None = None) -> dict[str, ChannelProfileProtocol]` returns the title entry and, when `channel_id` is not `None`, also `str(channel_id)` mapped to the same profile object. `run_export` passes `settings.channel_id`.

**Tests.** `tests/test_composition.py`:

- `default_registry()` holds the title alone; `default_registry(12345)` holds the title and `"12345"`, both mapping to one profile object;
- `test_run_export_fails_for_an_unregistered_configured_channel` becomes a test that `run_export(SAMPLE, AnalystSettings(channel_id=12345))` returns without raising; the stop for an identity with no profile stays pinned by `test_unregistered_identity_fails_before_the_first_line`;
- `compose` over a stub source whose observations carry `"12345"` prints through the first profile with `default_registry(12345)`.

## Contact

- While one profile exists any configured id finds it, so the selection is a tautology; a second profile needs a real mapping from identity to profile ([Source identity](../../../docs/workloads/telegram-signals.md#observations)).
- The live branch ([0062](0062-run-the-source-the-mode-names.md)) calls `default_registry` with the same configured id, and the identity it composes under is `str(channel_id)`.
