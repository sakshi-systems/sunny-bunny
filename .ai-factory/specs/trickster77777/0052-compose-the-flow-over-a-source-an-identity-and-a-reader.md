# Compose the flow over a source, an identity and a reader

## Now

`SavedExportReader` in `src/analyst/adapters/telegram/saved_export.py` takes `export_root` and an optional `channel_id`; `observations()` derives the source string inside its body: `str(channel_id)` when set, else the channel title of the first page (`_channel_title`, which raises `UnrecognizedExportInputError` for a page with no title), stamped on every observation. No attribute exposes it before the observations are read.

`src/analyst/app/` holds the flow only. `AnalystSettings` (`src/analyst/config/settings.py`) holds `source_mode` (`export` or `telegram`) and `channel_id`; nothing builds a reader, a profile registry or an engine from them. [Source identity](../../../docs/workloads/telegram-signals.md#observations) states: the source is the configured identity when one is set and otherwise the export's channel title; the profile that reads a source is the one registered under that identity; a source whose identity has no profile registered stops the run, naming it. [ARCHITECTURE](../../ARCHITECTURE.md) ("Dependency Rules") lets only composition import adapters, profiles and `config`.

## After

**Reader identity.** `SavedExportReader.identity` is a read-only property returning the same string `observations()` stamps: `str(channel_id)` when set, else the title of the first page by the numeric page order of `_pages()` (only that page is parsed). A missing or untitled first page raises `UnrecognizedExportInputError` as `observations()` does; `observations()` takes its source from the same helper, so the two cannot differ. `SourceObservationProtocol` is unchanged: identity is the reader's own attribute and the port does not carry it ([Phase 6 note](06-complete-the-local-message-to-result-path.md), Contracts).

**Composition.** `src/analyst/app/composition.py`, exported from `app/__init__.py`:

- `TRADERS_TEAM_IDENTITY = "Traders team by Mozart"`, the title of the saved export; `class UnknownSourceIdentityError(ValueError)` whose message names the identity; `default_registry() -> dict[str, ChannelProfileProtocol]` mapping that identity to a `TradersTeamProfile()`.
- Inner layer: `compose(source: SourceObservationProtocol, identity: str, charts: ChartEvidenceProtocol, registry: Mapping[str, ChannelProfileProtocol]) -> Iterator[str]`. It looks `identity` up in `registry` and raises `UnknownSourceIdentityError` before returning, builds one `DealEngine` and one `ObservationFlow`, and returns `map(serialize, flow.run(source))`: an iterator of printed lines, lazily. It is a plain function, never a generator, so the error stops the run before any line. One profile may stand under several identities.
- Outer layer: `run_export(export_root: Path, settings: AnalystSettings | None = None) -> Iterator[str]`. It takes `settings or AnalystSettings()`, raises `ValueError` naming `ANALYST_SOURCE_MODE` when `source_mode` is `telegram` (live receipt is Phase 7), builds `SavedExportReader(export_root, settings.channel_id)` and `RapidOcrChartReader(export_root)`, reads `reader.identity` once and returns `compose(reader, identity, charts, default_registry())`.

**Tests.** `tests/test_saved_export_reader.py`: on the sample export `identity == "Traders team by Mozart"` and equals the `source` of each observation read; with `channel_id=12345` it is `"12345"`; on a page with no title it raises the same error `observations()` raises. `tests/test_composition.py`, silent-failure surfaces: with a stub source, a stub reader that fails if called and the real profile, lines come in source order, each an entry's `serialize` output, and a not-processed message prints between the results around it; a registry holding one profile under two identities serves both; an unregistered identity raises the error naming it, before the first line is read; `run_export` on the sample export with `AnalystSettings(channel_id=12345)` raises the error naming `"12345"` (the identity read parses the first page only), and with `source_mode="telegram"` raises the `ValueError`. One test marked `slow`: `run_export` on the sample export yields as its first line a JSON object whose `message_id` is the first observation's.

## Contact

- The registry key is the one place the profile choice is made ([ARCHITECTURE](../../ARCHITECTURE.md) "What varies"); a channel identity set by settings has no profile until Phase 7 registers its numeric id.
- Both layers are the acceptance's seam: the slice and whole-export tasks call `compose` with a case feeder or the real reader.
- The photo root is the export root, which `RapidOcrChartReader` resolves a `Photo.path` against.
- Phase 7's live adapter supplies its numeric id the same way, as its own `identity`; the registry keys on this string, and the title is the sample export's header text, held as the one constant `TRADERS_TEAM_IDENTITY`.
