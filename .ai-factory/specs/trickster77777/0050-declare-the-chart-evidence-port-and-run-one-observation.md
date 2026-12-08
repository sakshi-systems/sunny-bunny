# Declare the chart evidence port and run one observation

## Now

`src/analyst/ports/` holds `ChannelProfileProtocol` and `SourceObservationProtocol` and no chart port; `RapidOcrChartReader` in `src/analyst/adapters/ocr/reader.py` exposes `read(photo: Photo) -> ChartEvidence | None`. No `app/` package exists, so nothing calls the profile with evidence, nothing hands a profile's facts to `DealEngine.step`, and `Observation` (an alias of `MessageObservation` in `domain/channel/observations.py`) has one kind.

The [Phase 6 note](06-complete-the-local-message-to-result-path.md) (Contracts) states the flow: a per-observation step driven by a thin loop over the source port; the step's parameter is `Observation`, narrowed by a `match` with `assert_never`, and the photo fetch and the profile call stand inside the message branch; the flow obtains chart evidence eagerly, once for every observation that carries a photo, and hands it to the profile beside the observation; it branches three ways on the profile's return; it imports the domain and `ports` only and serializes nothing.

## After

**Port.** `src/analyst/ports/chart.py`: `class ChartEvidenceProtocol(Protocol)` with `def read(self, photo: Photo) -> ChartEvidence | None: ...`; `ports/__init__.py` re-exports it as the other two are.

**Flow.** `src/analyst/app/flow.py` and an `app/__init__.py` that exports `ObservationFlow` from it. `ObservationFlow(profile: ChannelProfileProtocol, charts: ChartEvidenceProtocol, engine: DealEngine)` with:

- `step(observation: Observation) -> tuple[Result | Outcome, ...]`: `match observation:` `case MessageObservation():` reads `media = observation.content.media` and `evidence = self._charts.read(media) if isinstance(media, Photo) else None`, calls `self._profile.interpret(observation, evidence)` and returns `(got,)` for an `Outcome`, `(self._engine.step_missed(got),)` for a `MissedMessage`, else `self._engine.step(got)`; `case _:` `assert_never(observation)`.
- `run(source: SourceObservationProtocol) -> Iterator[Result | Outcome]`: for each observation of `source.observations()` in order, yields every entry of `step(observation)`.

The module imports `analyst.domain.channel`, `analyst.domain.signals`, `analyst.ports` and the standard library, and nothing else.

**Typing, probed.** Under the repo's strict Pyright, with `Observation = MessageObservation`, the `match` with `case MessageObservation():` and `case _: assert_never(observation)` reports 0 errors; with the union widened to a second class, the same `match` reports `Argument of type "<second class>" cannot be assigned to parameter "arg" of type "Never"` at the `assert_never` line, which is where Phase 7 finds the place. `RapidOcrChartReader` and `SavedExportReader` satisfy `ChartEvidenceProtocol` and `SourceObservationProtocol` structurally. The probe files are `ed17/decomp/probe/probe_typing.py` and `probe_widen.py`.

**Tests.** `tests/test_observation_flow.py` with a recording stub profile and reader and the real `DealEngine`, silent-failure surfaces: a photo message calls the reader once with its `Photo` before the profile whatever the profile returns; a message with no media, a poll or an absent media never calls the reader; a reader returning `None` hands the profile `evidence=None`; a profile returning facts yields the engine's results, an `Outcome` yields itself, a `MissedMessage` yields the engine's named outcome and marks its deal's hole; `run` yields entries in source order across observations.

## Contact

- Every later task composes this flow; the composition task wires the output adapter around it and the acceptance tasks feed it.
- Identity, registry and settings live in composition ([Phase 6 note](06-complete-the-local-message-to-result-path.md), Contracts); the flow holds none, and no output port exists.
