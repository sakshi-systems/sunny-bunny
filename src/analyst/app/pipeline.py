"""The message-to-result pipeline: the application flow over the profile port and the engine (roadmap Phase 6).

``SignalPipeline.run(observations)`` is the contract's flow in one line — observations → profile, with the
chart evidence of the observation's photo when a provider is composed → facts → engine → results — in the
order the source supplies them, which the intake port's contract makes the original order (OBS-4). Each
observation is read against the ledger's state before it, built from the engine's public snapshot and its
journal (``InterpretationContext.from_ledger``), and every fact is applied before the next observation is
read: the engine never looks ahead, and a result is emitted at its message's own observed time (O26,
RES-10). The flow depends on the ports and the domain and nothing else (architecture, dependency rules):
it knows no source format, no channel grammar and no vendor, and it holds no branch per source or
provider — those are resolved once at composition (``composition.py``).

**A window read's context.** An observation flagged ``context_only`` (``flow.observation_window``) is
carried through the profile and the engine like any other — the ledger is rebuilt from it, the deals it
announces are born, the pendings it cancels are gone before the window opens — but the results it yields
are not returned: ``run`` returns the results of the window alone. This is the one of the brief's two
readings that is taken, and it is taken because the marker vocabulary is closed and holds no
``context_only`` marker (§6.3): a result cannot say of itself that it is context, so the context says
nothing, and the count of what was carried does (``RunState.context_observations``, the CLI summary).
The ledger at the end (``RunState.deals``, ``delete_log``) reflects context and window both: it is the
state a live run would have reached by the window's end.

**``run`` depends on nothing but its input.** Each call folds a fresh ``DealEngine``, so the same
observations read twice yield the same results whatever ran before, and a result's event id derives from
its fact's id (RES-1): the stream is reproducible from the source alone.

**A live source feeds one observation at a time.** ``live()`` is the same fold with its loop driven from
outside (roadmap Phase 7): the engine is kept across the observations and each is folded as it arrives
(``LiveFold.step``; the application's ``live.run_live`` drives it). What was folded is never revised and
nothing is stored beside the ledger — the observations stay the only history — and a start, first or
after a restart, leads no deal whose announce it did not receive (O32).

``ChartReads`` counts and times the chart provider's reads: with charts on, the images are the cost of a
run (the OCR runs in process, N1), and the summary reports the per-image cost it measures. It also
counts the reads that came back unreadable — a photo the source does not hold, or one a live client
could not deliver — which is what lets the live loop say which message's chart it could not read.
"""

from __future__ import annotations

import copy
import time
from collections.abc import Iterable
from dataclasses import dataclass

from analyst.domain.channel import Deal, DealEngine, DeletedMessage, SourceObservation
from analyst.domain.channel.observations import MediaReference
from analyst.domain.signals.results import Result
from analyst.ports import (
    ChannelProfileProtocol,
    ChartEvidence,
    InterpretationContext,
    SignalExtractionProtocol,
    SourceObservationProtocol,
)


@dataclass
class ChartReads:
    """A chart provider that counts and times its reads — a ``SignalExtractionProtocol`` over another one.
    ``images`` is the extracts asked of it, ``seconds`` the time they took, ``unread`` how many came back
    unreadable — no bytes to read: a photo the source does not hold, or one a live client could not
    deliver; the provider's own markers pass through untouched."""

    provider: SignalExtractionProtocol
    images: int = 0
    seconds: float = 0.0
    unread: int = 0

    def extract(self, image: MediaReference) -> ChartEvidence:
        started = time.perf_counter()
        try:
            evidence = self.provider.extract(image)
            if "image_unreadable" in evidence.markers:
                self.unread += 1
            return evidence
        finally:
            self.images += 1
            self.seconds += time.perf_counter() - started

    @property
    def per_image_seconds(self) -> float | None:
        """The mean cost of one chart read; ``None`` when nothing was read."""
        return self.seconds / self.images if self.images else None


@dataclass(frozen=True)
class RunState:
    """What a run leaves beside its results: the ledger as it stands at the end — context and window
    both — the delete log, and how many observations were read and carried."""

    deals: dict[str, Deal]
    delete_log: tuple[DeletedMessage, ...]
    observations: int = 0
    context_observations: int = 0


class SignalPipeline:
    """The composed flow: a source, a channel profile over its chart provider, and the engine's fold.
    Built by ``composition.compose`` — only composition knows the concrete implementations."""

    def __init__(
        self,
        profile: ChannelProfileProtocol,
        *,
        source: SourceObservationProtocol | None = None,
        reads: ChartReads | None = None,
    ) -> None:
        self.profile = profile
        self.source = source
        self.charts = reads
        self.state: RunState | None = None
        """The state the most recent ``run`` left; ``None`` before the first run."""

    def live(self) -> LiveFold:
        """The same fold driven from outside: the engine kept across the observations this pipeline's
        live source supplies one at a time."""
        return LiveFold(self.profile)

    def run(self, observations: Iterable[SourceObservation]) -> list[Result]:
        """Fold the observations, in the order given, and return the results of those that are not
        ``context_only``; the ledger at the end is kept in ``state``."""
        engine = DealEngine()
        results: list[Result] = []
        seen = 0
        carried = 0
        for observation in observations:
            emitted = _fold(self.profile, engine, observation)
            seen += 1
            if observation.context_only:
                carried += 1
            else:
                results.extend(emitted)
        self.state = RunState(
            deals=engine.deals,
            delete_log=engine.delete_log,
            observations=seen,
            context_observations=carried,
        )
        return results


class LiveFold:
    """``SignalPipeline.run`` with the loop driven from outside: one engine kept across the observations,
    each folded as it arrives. What a step returns is final — nothing already folded is revised — and the
    ledger is all the fold keeps: the observations stay the only history."""

    def __init__(self, profile: ChannelProfileProtocol) -> None:
        self.profile = profile
        self._engine = DealEngine()
        self._seen = 0
        self._carried = 0

    def step(self, observation: SourceObservation) -> list[Result]:
        """Fold one observation and return its results — none for a ``context_only`` observation, which
        is carried into the ledger and says nothing, as in a window read."""
        emitted = _fold(self.profile, self._engine, observation)
        self._seen += 1
        if observation.context_only:
            self._carried += 1
            return []
        return emitted

    @property
    def state(self) -> RunState:
        """The ledger as it stands: a copy, so the fold goes on whatever the caller does with it."""
        return RunState(
            deals=copy.deepcopy(self._engine.deals),
            delete_log=self._engine.delete_log,
            observations=self._seen,
            context_observations=self._carried,
        )


def _fold(profile: ChannelProfileProtocol, engine: DealEngine, observation: SourceObservation) -> list[Result]:
    """One observation through the profile, against the ledger's state before it, and the engine: the
    one fold ``run`` and ``LiveFold.step`` share."""
    context = InterpretationContext.from_ledger(engine.deals, engine.journal)
    return [result for fact in profile.interpret(observation, context) for result in engine.apply(fact)]


__all__ = ["ChartReads", "LiveFold", "RunState", "SignalPipeline"]
