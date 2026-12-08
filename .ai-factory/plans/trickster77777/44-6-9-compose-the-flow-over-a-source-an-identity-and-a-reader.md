# Plan: 6.9 — Compose the flow over a source, an identity and a reader

## Context
Give `SavedExportReader` a read-only `identity`, the same string `observations()` stamps, produced by one shared helper. Add the two-layer composition in `src/analyst/app/composition.py`:
- `compose(source, identity, charts, registry)` checks the identity first. It then wires one profile, one `DealEngine`, one `ObservationFlow` and `serialize` into lazy printed lines.
- `run_export(export_root, settings)` builds the real reader and the OCR reader from `AnalystSettings`.

This follows the task spec `.ai-factory/specs/trickster77777/0052-compose-the-flow-over-a-source-an-identity-and-a-reader.md`, the Phase 6 note's "Contracts the phase rests on", ARCHITECTURE "Dependency Rules" and "Source identity" in `docs/workloads/telegram-signals.md`.

Assumptions taken from the code:
- Today `observations()` raises on any untitled page when `channel_id` is unset, not only the first one. That per-page check stays, and only the first page's title becomes the shared source.
- `AnalystSettings` rejects `source_mode="telegram"` without a `channel_id`. The telegram test therefore builds `AnalystSettings(source_mode="telegram", channel_id=<any int>)` to reach `run_export`'s own `ValueError`.
- `AnalystSettings` reads `ANALYST_SOURCE_MODE` and `ANALYST_CHANNEL_ID` from the environment every time it is constructed. The composition tests therefore clear both variables, as `tests/test_settings.py` already does.

## Settings
- Testing: yes (the task names `test_composition.py` and `test_saved_export_reader.py`)
- Logging: minimal
- Docs: no

## Tasks

### Reader identity

- [ ] **Add `SavedExportReader.identity` and a shared source helper**
  Files: `src/analyst/adapters/telegram/saved_export.py`
  - Add a private method, for example `_source(self, first: Path, document: _Node | None = None) -> str`:
    - When `self._channel_id` is set, return `str(self._channel_id)` without parsing anything.
    - Otherwise, parse `first` if no document was passed (`_parse(first.read_text(encoding="utf-8"))`) and return `_channel_title(document)`.
    - If there is no title, raise `UnrecognizedExportInputError(f"{first.name}: the page has no channel title")`. This is the message `observations()` raises today.
  - Add `@property identity -> str`:
    - Call `pages = self._pages()`, which raises the "no export page found" error on an empty root.
    - Return `self._source(pages[0])`.
    - It parses only the first page in the numeric order of `_pages()` and stores no state.
  - Refactor `observations()`:
    - Parse every document as now, then set `source = self._source(documents[0][0], documents[0][1])`. This reuses the first document already parsed.
    - When `self._channel_id is None`, keep the loop that raises `UnrecognizedExportInputError` naming any later page with no channel title. Current behavior and `test_missing_title_names_the_page` stay unchanged.
    - Delete the inline `str(channel_id)` / title derivation, so `identity` and the stamped `source` come from one place.
  - Guards:
    - Do not touch `src/analyst/ports/source.py` (`SourceObservationProtocol`).
    - Add no new exports to `adapters/telegram/__init__.py`. `identity` lives on the class.

- [ ] **Test the reader identity** (depends on Add `SavedExportReader.identity`)
  Files: `tests/test_saved_export_reader.py`
  Use the existing `SAMPLE`, `write_page`/`PAGE` and `read_sample` helpers. Add these tests:
  - On `SAMPLE`, `SavedExportReader(SAMPLE).identity == "Traders team by Mozart"`. It also equals `item.source` for every observation the same reader returns.
  - `SavedExportReader(SAMPLE, 12345).identity == "12345"`.
  - On a `tmp_path` whose `messages.html` has no page header (as in `test_missing_title_names_the_page`), `identity` raises `UnrecognizedExportInputError` with a message matching `"messages.html"`. Assert that `observations()` raises the same type with the same message, for example by comparing `str(excinfo.value)` of both.

### Composition

- [ ] **Add `app/composition.py` with the registry, `compose` and `run_export`** (depends on Add `SavedExportReader.identity`)
  Files: `src/analyst/app/composition.py`, `src/analyst/app/__init__.py`
  - Define the constant `TRADERS_TEAM_IDENTITY = "Traders team by Mozart"`.
  - Define `class UnknownSourceIdentityError(ValueError)`:
    - Its constructor takes the identity, and its message names it, e.g. `f"no channel profile registered for source identity {identity!r}"`.
    - Store `self.identity = identity` so the later CLI (6.10) can print it.
  - Define `default_registry() -> dict[str, ChannelProfileProtocol]`. It returns `{TRADERS_TEAM_IDENTITY: TradersTeamProfile()}`, importing `TradersTeamProfile` from `analyst.profiles.traders_team`.
  - Define `compose(source: SourceObservationProtocol, identity: str, charts: ChartEvidenceProtocol, registry: Mapping[str, ChannelProfileProtocol]) -> Iterator[str]`:
    - Make it a plain function, not a generator.
    - Look up `profile = registry.get(identity)` and raise `UnknownSourceIdentityError(identity)` when it is missing. This happens before anything calls `source.observations()`.
    - Then build `flow = ObservationFlow(profile, charts, DealEngine())` and `return map(serialize, flow.run(source))`. The output is lazy, one line per entry, in flow order.
    - Annotate the return type so strict Pyright accepts `map` as `Iterator[str]`.
  - Define `run_export(export_root: Path, settings: AnalystSettings | None = None) -> Iterator[str]`:
    - Take `settings = settings or AnalystSettings()`.
    - If `settings.source_mode == "telegram"`, raise a `ValueError` naming `ANALYST_SOURCE_MODE`, e.g. "ANALYST_SOURCE_MODE telegram is not supported by the saved-export run".
    - Build `reader = SavedExportReader(export_root, settings.channel_id)` and `charts = RapidOcrChartReader(export_root)`.
    - Read `identity = reader.identity` once and `return compose(reader, identity, charts, default_registry())`.
  - This module imports only:
    - `analyst.adapters.telegram`, `analyst.adapters.ocr` and `analyst.adapters.output` (`serialize`);
    - `analyst.profiles.traders_team` and `analyst.config`;
    - `analyst.domain.channel` (`DealEngine`), `analyst.ports` and `.flow`;
    - the standard library.
  - Leave `app/flow.py` untouched, so the flow keeps its domain-and-`ports`-only rule.
  - In `app/__init__.py`, keep the `ObservationFlow` re-export. Add re-exports, in the existing `X as X` style, of `TRADERS_TEAM_IDENTITY`, `UnknownSourceIdentityError`, `default_registry`, `compose` and `run_export`.

- [ ] **Test the composition** (depends on Add `app/composition.py`)
  Files: `tests/test_composition.py`
  Follow the stub style of `tests/test_observation_flow.py`: `StubSource`, `observe`-like builders with `source="Traders team by Mozart"`, and a fixed `TIME`. Add the following.
  - **Environment isolation.** Add an autouse fixture copied from `tests/test_settings.py` that removes any inherited `ANALYST_SOURCE_MODE` / `ANALYST_CHANNEL_ID`. Without it, `AnalystSettings()` and `AnalystSettings(channel_id=12345)` would pick up the developer's shell variables:
    ```python
    @pytest.fixture(autouse=True)
    def clear_settings_environment(monkeypatch: pytest.MonkeyPatch) -> None:
        for name in tuple(os.environ):
            if name.upper() in {"ANALYST_SOURCE_MODE", "ANALYST_CHANNEL_ID"}:
                monkeypatch.delenv(name)
    ```
  - **Stubs.**
    - A `FailingReader` stub whose `read` raises `AssertionError`. No message carries a `Photo`, so it is never called.
    - A `FailingSource` stub whose `observations()` raises `AssertionError`.
  - **Order and lines.** Build a stub source of three messages with `media=None` and distinct ascending `message_id`s:
    1. An entry with tag `#1000pepe_l_25`, using the text `"📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25"`.
    2. A message outside the vocabulary: text `"среднесрочные"`, as in `test_wording_matches_whole_words_only`, with no tag and `reply_to=None`. The profile returns a plain `Outcome` of kind `"not processed"`, not a `MissedMessage`. Do not use a commentary message, because commentary yields `"no signal"`.
    3. A second entry under a different tag: `"📌 VET / USDT - 4H\n\nОтложка\n\n#vet_l_5"`, as in `test_profile_entries.py`. A different tag is required, because reusing `#1000pepe_l_25` would yield a "repeated announcement" outcome.

    Run `list(compose(source, TRADERS_TEAM_IDENTITY, FailingReader(), default_registry()))`. Assert that:
    - the lines equal `[serialize(e) for e in ObservationFlow(TradersTeamProfile(), FailingReader(), DealEngine()).run(source)]`;
    - the parsed `message_id`s follow source order;
    - the first and last lines have `"type": "result"`;
    - the middle line has `"type": "outcome"` and `"kind": "not processed"`.
  - **One profile under two identities.** Build a registry `{"a": p, "b": p}` holding the same `TradersTeamProfile()`. `compose` yields lines for both `"a"` and `"b"`.
  - **Unregistered identity.** `compose(FailingSource(), "unknown", FailingReader(), default_registry())` raises `UnknownSourceIdentityError` matching `"unknown"` on the call itself, without calling `next()`. This proves the error comes before the first line.
  - **`run_export` with a configured channel.** `run_export(SAMPLE, AnalystSettings(channel_id=12345))` raises `UnknownSourceIdentityError` matching `"12345"`. `SAMPLE` is the same path constant as in `test_saved_export_reader.py`.
  - **Telegram mode.** `run_export(SAMPLE, AnalystSettings(source_mode="telegram", channel_id=12345))` raises a `ValueError` matching `"ANALYST_SOURCE_MODE"` that is not an `UnknownSourceIdentityError`. Use `pytest.raises(ValueError)` and also check `not isinstance(err, UnknownSourceIdentityError)`.
  - **One slow test** (`@pytest.mark.slow`; the marker is already registered in `pyproject.toml`):
    - `first = next(iter(SavedExportReader(SAMPLE).observations()))` and `line = next(run_export(SAMPLE))`.
    - Assert that `json.loads(line)` is a `dict` whose `"message_id"` equals `first.message_id`.
  - Run the gates: `uv run pyright`, `uv run ruff check .` and `uv run pytest`.