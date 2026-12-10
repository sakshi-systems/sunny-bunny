"""The live loop: the pipeline driven from outside, observation by observation (roadmap Phase 7).

``run_live(pipeline, on_result=...)`` is the long-running loop of a live session. Every observation the
composed source supplies is folded as it arrives and its results are handed to ``on_result`` at once;
the engine is kept across them (``LiveFold``), and nothing is stored beside the ledger — the
observations stay the only history, and a start, first or after a restart, leads no deal whose announce
it did not receive (O32).

**Stopping.** SIGINT and SIGTERM stop the loop gracefully. The request is taken where the loop stands
waiting for the next observation — at once — and nowhere else: an observation being folded and printed
is always finished first, so a result line is never half written and an observation never half folded.
The source is closed, the handlers the process had are restored, and the loop returns the ledger as it
stood and the signal that stopped it. A signal the parent process had ignored stays ignored. A second
signal while one is already waiting insists: the default action takes over.

**The log.** Two things make the loop log a message as important — ``on_important`` is called with the
observation and the reason. A chart that could not be read: the loop knows nothing of photos; it reads
the chart provider's count of reads that came back unreadable before and after an observation is
folded. When it rose, the message's chart is missing from its results — the message itself was read
from its text, a deal is born from the announce's words, and the levels wait for the chart with their
marker — and the loop logs the message with ``UNREAD_CHART``; the id is kept in ``LiveState.important``.
And a result the engine logged as important — the warning log (RES-8: the revision of an edited message,
O39; an unborn deal's record, O44; …) — logs its message with ``WARNING_LOG``, once its results are
handed over; the id is kept in ``LiveState.warned``.

The flow depends on the ports and the domain and nothing else (architecture, dependency rules): it
knows no Telegram, no client and no settings. A source that can be closed (``close``) is closed when
the loop ends, however it ends.
"""

from __future__ import annotations

import signal
from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass
from types import FrameType
from typing import Protocol, runtime_checkable

from analyst.app.pipeline import LiveFold, RunState, SignalPipeline
from analyst.domain.channel import SourceObservation
from analyst.domain.signals.results import Result

STOP_SIGNALS = (signal.SIGINT, signal.SIGTERM)
"""The signals that stop a live loop."""

UNREAD_CHART = "its chart could not be read — the message is read from its text alone and the chart's levels stay unresolved"
"""Why a live loop logs a message as important: its photo came back unreadable, so nothing of the chart is in
its results — a deal is still born from the announce's words, and the levels wait for the chart with their
marker, as with charts off (O8, UNC-1)."""

WARNING_LOG = "a result of this message is logged as important — the warning log"
"""Why a live loop logs a message as important: the engine logged one of its results with an importance —
the warning log (RES-8), the record the owner asked for with his «ворнинг» and «в лог как важное»: the
revision of an edited message (O39), an entry change whose chart gives no level (O41), an announce over a
chart of another grammar (O43), the record of a deal never announced (O44), an unclear bulk instruction (O33)
— and, by the task setter's decision under O46, a close the engine cannot size."""


class LiveError(ValueError):
    """The composition cannot run live: it holds no source to read."""


class LiveInterrupted(BaseException):
    """A stop signal asked the loop to end: raised in the main thread where it waits for the next
    observation. A ``BaseException`` on purpose — nothing between that wait and the loop may swallow the
    request, and the profile's own guard against throwing is an ``except Exception``."""

    def __init__(self, number: int) -> None:
        super().__init__(f"stopped by {signal.Signals(number).name}")
        self.signal = signal.Signals(number)


@dataclass(frozen=True)
class LiveState:
    """What a live loop leaves: the ledger as it stood when the loop ended, the signal that stopped
    it — ``None`` when the source ended the stream by itself — the messages it logged for their chart,
    by id — those whose chart the provider could not read (``UNREAD_CHART``) — and the ones it logged for
    a result the engine marked important — the warning log (``WARNING_LOG``)."""

    run: RunState
    stopped_by: str | None
    important: tuple[int, ...] = ()
    warned: tuple[int, ...] = ()


@runtime_checkable
class Closable(Protocol):
    """A source that holds something to release: closed when the loop ends."""

    def close(self) -> None: ...


class _Stopper:
    """The signal handler of a live loop. ``folding`` says the loop is inside an observation: a signal
    that arrives then is kept (``received``) and honored once the observation is complete; one that
    arrives while the loop waits is raised at once. A second signal while one is kept insists — the
    default action takes over."""

    def __init__(self) -> None:
        self.folding = False
        self.received: list[signal.Signals] = []

    def __call__(self, number: int, frame: FrameType | None) -> None:
        self.received.append(signal.Signals(number))
        if len(self.received) > 1:
            for other in STOP_SIGNALS:
                signal.signal(other, signal.SIG_DFL)
            signal.raise_signal(number)
        if self.folding:
            return
        raise LiveInterrupted(number)

    def kept(self) -> LiveInterrupted | None:
        """The stop kept while an observation was folded, once there is none in flight."""
        if not self.received:
            return None
        return LiveInterrupted(self.received[0].value)


Handler = Callable[[int, FrameType | None], object] | signal.Handlers | int | None


@contextmanager
def _handlers(stopper: _Stopper) -> Generator[None, None, None]:
    """Turn the stop signals into ``stopper`` for as long as the block runs, then put back what the
    process had. A signal the parent had ignored (``SIG_IGN``) is left ignored: not ours to take."""
    previous: dict[signal.Signals, Handler] = {}
    for number in STOP_SIGNALS:
        before: Handler = signal.getsignal(number)
        previous[number] = before
        if before is not signal.SIG_IGN:
            signal.signal(number, stopper)
    try:
        yield
    finally:
        for number, before in previous.items():
            if before is not signal.SIG_IGN:
                signal.signal(number, before if before is not None else signal.SIG_DFL)


def run_live(
    pipeline: SignalPipeline,
    *,
    on_result: Callable[[Result], None],
    on_observation: Callable[[SourceObservation], None] | None = None,
    on_important: Callable[[SourceObservation, str], None] | None = None,
) -> LiveState:
    """Run the live loop over the pipeline's source until a stop signal or the source's end.

    Each observation is handed to ``on_observation`` before it is folded, and each result the fold
    yields to ``on_result`` as it comes — nothing is held back until the end.

    A message whose chart the provider could not read — the reads that came back unreadable are counted
    (``ChartReads.unread``) — is logged as important once its results are handed over: ``on_important``
    receives the observation and ``UNREAD_CHART``, and the message's id is kept in the state. The message
    itself was read from its text, so nothing of it is lost; what is missing is its chart's prices, and
    the operator is told. With no chart provider nothing is unread.

    A message one of whose results the engine logged as important — the warning log (RES-8) — is logged
    the same way with ``WARNING_LOG``, once its results are handed over, and its id kept in ``warned``:
    the log of a live session is one, the result stream's importance and the loop's own line.
    """
    source = pipeline.source
    if source is None:
        raise LiveError("the composition holds no source to read")
    fold: LiveFold = pipeline.live()
    reads = pipeline.charts
    stopped_by: str | None = None
    important: list[int] = []
    warned: list[int] = []
    stopper = _Stopper()
    with _handlers(stopper):
        stream = source.observations()
        try:
            while True:
                try:
                    observation = next(stream)  # where the loop waits for the channel
                except StopIteration:
                    break
                stopper.folding = True
                try:
                    if on_observation is not None:
                        on_observation(observation)
                    unread_before = reads.unread if reads is not None else 0
                    logged = False
                    for result in fold.step(observation):
                        on_result(result)
                        logged = logged or result.importance is not None
                finally:
                    stopper.folding = False
                if reads is not None and reads.unread > unread_before:
                    important.append(observation.id)
                    if on_important is not None:
                        on_important(observation, UNREAD_CHART)
                if logged:
                    warned.append(observation.id)
                    if on_important is not None:
                        on_important(observation, WARNING_LOG)
                kept = stopper.kept()
                if kept is not None:
                    raise kept
        except LiveInterrupted as interrupt:
            stopped_by = interrupt.signal.name
        finally:
            stopper.folding = True  # the loop is over: a signal now is kept, and only a second one insists
            close = getattr(stream, "close", None)
            if callable(close):
                close()
            if isinstance(source, Closable):
                source.close()
    return LiveState(run=fold.state, stopped_by=stopped_by, important=tuple(important), warned=tuple(warned))


__all__ = ["Closable", "LiveError", "LiveInterrupted", "LiveState", "STOP_SIGNALS", "UNREAD_CHART", "WARNING_LOG", "run_live"]
