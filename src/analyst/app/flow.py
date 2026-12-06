"""The application flow: one saved export through source → chart → profile → engine.

``run_export`` composes what the composition root selects and yields the results of each
observation in the export's original order; the CLI and the lab's case harness print them. The
engine applies every observation of the export, also those before a requested id range, so the
ledger is in the right state for the results that are yielded: the range filters what is
yielded, never what is applied. Nothing is persisted — the engine is the only holder of deal
state for the run, and its snapshot is read after the last observation. Chart photos are read
only when asked for; without a reading, chart-sourced prices stay ``None`` with their flags,
exactly as the text profile leaves them.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from analyst.app.composition import (
    chart_reading,
    select_chart_reader,
    select_profile,
    select_source,
)
from analyst.config import AnalystSettings
from analyst.domain.channel import DealEngine, LedgerSnapshot
from analyst.domain.signals.results import Result
from analyst.ports import MessageWindow

__all__ = ["ExportRun", "run_export"]


class ExportRun:
    """One run of the composed path over a saved export.

    Iterate :meth:`results` once, in the export's order; :meth:`snapshot` is the engine's ledger
    as it stands, complete once every observation has been applied. The run keeps the profile's
    and the engine's state between observations and is not re-iterable: a second pass would
    apply the export twice to the same engine.
    """

    def __init__(
        self,
        settings: AnalystSettings,
        export_dir: Path,
        *,
        photos: bool = False,
        from_id: int | None = None,
        to_id: int | None = None,
    ) -> None:
        self._source = select_source(settings, export_dir=export_dir)
        self._profile = select_profile(settings)
        self._reader = select_chart_reader(settings) if photos else None
        self._photo_root = export_dir if photos else None
        self._engine = DealEngine()
        self._from_id = from_id
        self._to_id = to_id
        self._iterated = False

    def results(self) -> Iterator[list[Result]]:
        """Yields the results of each observation whose id is in range, in original order.

        Every observation is applied to the engine as the export presents it; an observation
        outside the range yields nothing here but still changes the ledger.
        """
        if self._iterated:
            raise RuntimeError("an export run is iterated once: its engine already holds this export")
        self._iterated = True
        observations = list(self._source.observe())
        window = MessageWindow(frozenset(observation.message_id for observation in observations))
        for observation in observations:
            chart = chart_reading(self._reader, self._photo_root, observation, self._profile)
            results = self._engine.apply(self._profile.interpret(observation, window, chart))
            if (self._from_id is None or observation.message_id >= self._from_id) and (
                self._to_id is None or observation.message_id <= self._to_id
            ):
                yield results

    def snapshot(self) -> LedgerSnapshot:
        """The engine's ledger now: open positions, unfilled pendings, closed deals and the withdrawn tally."""
        return self._engine.snapshot()


def run_export(
    settings: AnalystSettings,
    export_dir: Path,
    *,
    photos: bool = False,
    from_id: int | None = None,
    to_id: int | None = None,
) -> ExportRun:
    """Composes the saved export in ``export_dir`` into a run whose ``results()`` yields per observation.

    ``photos`` reads each observation's chart with the configured OCR engine; ``from_id`` and
    ``to_id`` bound the ids whose results are yielded, inclusively. The source is selected when
    the run is built, so an unavailable source mode fails here; an unreadable export fails at
    the first observation.
    """
    return ExportRun(settings, export_dir, photos=photos, from_id=from_id, to_id=to_id)
