# Plan: Declare the chart evidence port and run one observation

## Context
Add the chart evidence port and the first `app/` module, `ObservationFlow`. The flow takes one `Observation`: for a photo message it reads the chart evidence once, eagerly. It then calls the channel profile and sends the profile's return down one of three branches: facts go to `DealEngine.step`, an `Outcome` is returned as it is, and a `MissedMessage` goes to `DealEngine.step_missed`. A thin `run` loop drives `step` over a source. The governing documents are the task spec `.ai-factory/specs/trickster77777/0050-declare-the-chart-evidence-port-and-run-one-observation.md` and the Phase 6 note (`06-complete-the-local-message-to-result-path.md`, "Contracts the phase rests on"). The `.ai-factory/ARCHITECTURE.md` "Dependency Rules" say the flow depends on the domain and `ports` only.

Assumption: the spec names the probe files `ed17/decomp/probe/probe_typing.py` and `probe_widen.py`, but they are not in the repo. The Pyright probe is a check run while implementing, from a temporary directory outside the repo. It is not committed.

## Settings
- Testing: yes (the task names `tests/test_observation_flow.py`)
- Logging: none
- Docs: no

## Tasks

### Port

- [ ] **Declare `ChartEvidenceProtocol`**
  Files: `src/analyst/ports/chart.py`, `src/analyst/ports/__init__.py`
  - Follow `ports/profile.py`: write `class ChartEvidenceProtocol(Protocol)` with a single method, `def read(self, photo: Photo) -> ChartEvidence | None: ...`.
  - Import `Photo` from `analyst.domain.channel` and `ChartEvidence` from `analyst.domain.signals`. Nothing provider-shaped goes in the module.
  - In `ports/__init__.py`, add `from .chart import ChartEvidenceProtocol as ChartEvidenceProtocol`, in the same redundant-alias style as the other two re-exports and in sorted order (Ruff `I`).

### Flow

- [ ] **Add `ObservationFlow`** (depends on Declare `ChartEvidenceProtocol`)
  Files: `src/analyst/app/__init__.py`, `src/analyst/app/flow.py`
  - `app/__init__.py` re-exports it: `from .flow import ObservationFlow as ObservationFlow`.
  - Constructor: `ObservationFlow(profile: ChannelProfileProtocol, charts: ChartEvidenceProtocol, engine: DealEngine)`, stored as `self._profile`, `self._charts` and `self._engine`.
  - `step(self, observation: Observation) -> tuple[Result | Outcome, ...]` matches on `observation`:
    - `case MessageObservation():`
      1. `media = observation.content.media`
      2. `evidence = self._charts.read(media) if isinstance(media, Photo) else None`. This calls the reader exactly once per photo message, before the profile. It never calls the reader for `None`, `AbsentMedia` or `Poll`.
      3. `got = self._profile.interpret(observation, evidence)`
      4. If `got` is an `Outcome`, return `(got,)`.
      5. If `got` is a `MissedMessage`, return `(self._engine.step_missed(got),)`.
      6. Otherwise return `self._engine.step(got)`.
    - `case _: assert_never(observation)`, with `assert_never` from `typing`. Python is 3.12.
  - `run(self, source: SourceObservationProtocol) -> Iterator[Result | Outcome]`: for each observation in `source.observations()`, in order, `yield from self.step(observation)`.
  - Guards:
    - Imports only `analyst.domain.channel`, `analyst.domain.signals`, `analyst.ports`, `collections.abc` and `typing`.
    - No serialization, no `DealEngine.ledger` access, no identity or settings.
  - The engine signatures come from `src/analyst/domain/channel/engine.py`: `step(facts: Sequence[Fact])` and `step_missed(missed) -> Outcome`.

- [ ] **Run the strict-Pyright probe** (depends on Add `ObservationFlow`)
  Files: none committed. Use a temporary directory outside the repo.
  1. Run `uv run pyright` on the repo. It must report 0 errors.
  2. Copy the `match` shape into a temporary probe with a widened alias, `Observation = MessageObservation | Other`, where `Other` is a second frozen dataclass.
  3. Run Pyright in strict mode on the probe, with `src` on its path. It must report `Argument of type "Other" cannot be assigned to parameter ... of type "Never"` at the `assert_never` line, and no error anywhere else.
  4. Also confirm that `RapidOcrChartReader` (`adapters/ocr/reader.py`) and `SavedExportReader` structurally satisfy `ChartEvidenceProtocol` and `SourceObservationProtocol`: a temporary assignment into the protocol types must type-check.
  5. Delete the probe.

### Tests

- [ ] **Add `tests/test_observation_flow.py`** (depends on Add `ObservationFlow`)
  Files: `tests/test_observation_flow.py`
  - Fixtures:
    - A recording stub reader that logs `("read", photo)` into a shared call list and returns a configured `ChartEvidence | None`.
    - A recording stub profile that logs `("interpret", observation, evidence)` into the same list and returns a configured `tuple[Fact, ...] | Outcome | MissedMessage`.
    - The real `DealEngine`.
    - Build observations with `MessageObservation`/`Content`/`Photo`/`AbsentMedia`/`Poll` and a timezone-aware time. Build facts and outcomes the way `tests/test_deal_engine_binding.py` does (`make_fact`-style helper, `TagReference`, `Outcome`).
  - Cases, all silent-failure surfaces:
    1. A photo message calls the reader once with its `Photo`, before the profile. This holds whatever the profile returns: parametrize over facts, an `Outcome` and a `MissedMessage`.
    2. A message with no media, an `AbsentMedia` message and a `Poll` message never call the reader, and the profile gets `evidence=None`.
    3. A reader returning `None` for a photo hands the profile `evidence=None`. A reader returning evidence hands the profile that same object.
    4. A profile returning an entry fact yields what `DealEngine.step` yields: a `Result` for the opened deal.
    5. A profile returning an `Outcome` yields exactly `(outcome,)`.
    6. A profile returning a `MissedMessage` with a `TagReference` to a deal opened by an earlier step yields the engine's outcome. That outcome's `deals` names the tag, and the deal's `hole` is `True`. The deal is looked up only for the assertion, through `engine.ledger.get`.
    7. `run` over a stub source of several observations yields entries in source order across observations.
  - Gates: `uv run pytest`, `uv run pyright` and `uv run ruff check .` all pass.