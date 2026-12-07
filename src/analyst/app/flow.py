"""The application flows: one saved export, or the live channel, through source → chart → profile → engine.

``run_export`` composes what the composition root selects and yields the results of each
observation in the export's original order; the CLI and the lab's case harness print them. The
engine applies every observation of the export, also those before a requested id range, so the
ledger is in the right state for the results that are yielded: the range filters what is
yielded, never what is applied. Nothing is persisted — the engine is the only holder of deal
state for the run, and its snapshot is read after the last observation. Chart photos are read
only when asked for; without a reading, chart-sourced prices stay ``None`` with their flags,
exactly as the text profile leaves them.

``run_live`` composes the same profile, chart reader and engine over the live source and yields
the results of each of the channel's posts as it arrives. A post delivered again — forwarded twice,
posted and then forwarded, the same update twice — is one message: the first delivery is applied,
each later one yields one ``no_signal(reason="duplicate_delivery")`` and the engine never sees it,
so the ledger never applies a message twice. An edited post is applied as an amendment of its
earlier facts (``DealEngine.amend``), never as a second signal; the same edit delivered again is
skipped like any re-delivery — a revision is known by its message id, edit time and text, so an
edit of the same second whose text differs is another revision and goes through, while two genuine
edits with the same edit time and the same text are one by that key's definition and are applied
once. A deleted post is the profile's no-signal: the report is informational — it never touches
the ledger and never blocks a later edit of the message, which amends as any edit does — and a
deletion report is never a re-delivery of the message it names, only of itself. The ledger lives
for the process only: a restart finds earlier deals as never announced, and nothing of what was
emitted is stored — a state file, when one is named, carries the source's offset alone.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

from analyst.app.composition import (
    chart_reading,
    select_chart_reader,
    select_live_source,
    select_profile,
    select_source,
)
from analyst.config import AnalystSettings
from analyst.domain.channel import (
    DealEngine,
    FactSource,
    Instrument,
    LedgerSnapshot,
    SourceObservation,
)
from analyst.domain.signals.results import NoSignalResult, Result, Wire
from analyst.domain.vocabulary import LEDGER_ONLY
from analyst.ports import MessageWindow, TransportProtocol

__all__ = ["ExportRun", "LiveRun", "run_export", "run_live"]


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


class _LiveWindow:
    """A :class:`~analyst.ports.profile.ProfileContext` over the messages the live run has received so far.

    A reply to a message the process saw is in the window; one to a message from before the
    process started is not, and the profile marks it unresolved rather than guessing at it.
    """

    def __init__(self) -> None:
        self._ids: set[int] = set()

    def add(self, message_id: int) -> None:
        self._ids.add(message_id)

    def has_message(self, message_id: int) -> bool:
        return message_id in self._ids


class LiveRun:
    """One live run of the composed path: the channel's posts as they arrive, through the same profile and engine as an export.

    Iterate :meth:`results` once: it blocks on the transport, yields the results of each of the
    channel's posts as it arrives, and ends when the source ends (its limit) or the transport
    fails; the caller's interrupt ends it from outside. A post delivered again — a re-delivered
    edit included — yields one ``no_signal`` saying so and is not applied. :meth:`snapshot` is
    the engine's ledger as it stands. The ledger lives for the process only — a restart finds
    earlier deals as never announced — and nothing of what was emitted is stored; ``state_file``
    carries the source's offset alone, when one is named. The source's photo directory is removed
    when the iteration ends.
    """

    def __init__(
        self,
        settings: AnalystSettings,
        *,
        transport: TransportProtocol | None = None,
        photos: bool = True,
        limit: int | None = None,
        from_backlog: bool = False,
        state_file: Path | None = None,
    ) -> None:
        self._source = select_live_source(settings, transport=transport, limit=limit, from_backlog=from_backlog, state_file=state_file)
        self._profile = select_profile(settings)
        self._reader = select_chart_reader(settings) if photos else None
        self._photo_root = self._source.photo_dir if self._reader is not None else None
        self._engine = DealEngine()
        self._window = _LiveWindow()
        self._deleted: set[int] = set()
        self._edits: set[tuple[int, datetime, str | None]] = set()
        self._iterated = False

    def results(self) -> Iterator[list[Result]]:
        """Yields the results of each of the channel's posts as it arrives, until the source ends or fails."""
        if self._iterated:
            raise RuntimeError("a live run is iterated once: its engine already holds what it received")
        self._iterated = True
        return self._follow()

    def snapshot(self) -> LedgerSnapshot:
        """The engine's ledger now: open positions, unfilled pendings, closed deals and the withdrawn tally."""
        return self._engine.snapshot()

    def _redelivered(self, observation: SourceObservation) -> bool:
        """Whether the run already received this message: a post's id seen before, an edit's revision seen before, or a deletion already reported.

        An edit is a revision, never a re-delivery of the post it edits — but the same revision
        delivered again (message id, edit time and text) is a re-delivery of itself: its first
        delivery already amended the facts, and a second identical correction would say nothing
        new, however many times it arrives. An edit of the same second whose text differs is
        another revision and goes through; two genuine edits with the same edit time and the
        same text are one by the key's definition.
        A deletion is not a re-delivery of the message it names — the first report goes through
        — only of itself; and it is informational: it is recorded as reported, nothing more, so
        a later edit of the message is not a re-delivery and amends as any edit does.
        """
        if observation.deleted:
            return observation.message_id in self._deleted
        if observation.edited:
            return _revision(observation) in self._edits
        return self._window.has_message(observation.message_id)

    def _follow(self) -> Iterator[list[Result]]:
        try:
            for observation in self._source.observe():
                if self._redelivered(observation):
                    # a forward of a post already received, the same update or the same edit again: one message, applied once
                    yield [_duplicate_delivery(observation)]
                    continue
                if observation.deleted:
                    self._deleted.add(observation.message_id)
                self._window.add(observation.message_id)
                if observation.edited:
                    self._edits.add(_revision(observation))
                chart = chart_reading(self._reader, self._photo_root, observation, self._profile)
                facts = self._profile.interpret(observation, self._window, chart)
                if observation.edited:
                    # an edit amends the message's earlier facts; the engine replays and reports one correction
                    yield self._engine.amend(observation.message_id, facts)
                else:
                    yield self._engine.apply(facts)
        finally:
            self._source.close()


def _revision(observation: SourceObservation) -> tuple[int, datetime, str | None]:
    """The revision an edit is known by: its message id, the edit's time and its text."""
    return observation.message_id, observation.time, observation.text


def _duplicate_delivery(observation: SourceObservation) -> NoSignalResult:
    """The result of a post the run already received: reported, never applied, so the skip is visible."""
    return NoSignalResult(
        deal_id=None,
        side=None,
        instrument=Instrument(),
        flags=(),
        wire=Wire(support="uncarryable", notes=(LEDGER_ONLY,)),
        state_after=None,
        source=FactSource(message_id=observation.message_id, time=observation.time, reply_to=observation.reply_to, photo=observation.photo),
        reason="duplicate_delivery",
    )


def run_live(
    settings: AnalystSettings,
    *,
    transport: TransportProtocol | None = None,
    photos: bool = True,
    limit: int | None = None,
    from_backlog: bool = False,
    state_file: Path | None = None,
) -> LiveRun:
    """Composes live Telegram receipt into a run whose ``results()`` yields per post as it arrives.

    ``transport`` is the :class:`~analyst.ports.transport.TransportProtocol` to poll — the Bot
    API client the settings name when none is given; a relay or a test feeder passes its own.
    ``photos`` reads each post's chart with the configured OCR engine as the photo arrives;
    ``limit`` stops the run after that many updates were processed. A fresh start confirms the
    Bot API's backlog so nothing old is emitted as new, unless ``from_backlog`` is given;
    ``state_file`` carries the last confirmed offset between runs, and nothing else. ``telegram``
    mode with its channel id and bot token is required; another mode fails here.
    """
    return LiveRun(settings, transport=transport, photos=photos, limit=limit, from_backlog=from_backlog, state_file=state_file)
