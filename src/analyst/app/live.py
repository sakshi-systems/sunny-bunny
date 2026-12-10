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
    """What a live loop leaves: the ledger as it stood when the loop ended, and the signal that stopped
    it — ``None`` when the source ended the stream by itself."""

    run: RunState
    stopped_by: str | None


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
) -> LiveState:
    """Run the live loop over the pipeline's source until a stop signal or the source's end.

    Each observation is handed to ``on_observation`` before it is folded, and each result the fold
    yields to ``on_result`` as it comes — nothing is held back until the end.
    """
    source = pipeline.source
    if source is None:
        raise LiveError("the composition holds no source to read")
    fold: LiveFold = pipeline.live()
    stopped_by: str | None = None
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
                    for result in fold.step(observation):
                        on_result(result)
                finally:
                    stopper.folding = False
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
    return LiveState(run=fold.state, stopped_by=stopped_by)


__all__ = ["Closable", "LiveError", "LiveInterrupted", "LiveState", "STOP_SIGNALS", "run_live"]
