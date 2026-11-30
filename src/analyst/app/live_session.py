"""Live session composition: the buffer, the recompute, the delta (013 B1).

The ``app`` layer per the architecture folder outline — observation
flow and environment-driven composition. Adapters stay at the edge:
``bot_api`` (012) maps Bot API updates to observations; this module
composes them through the SAME path ``adapters/cli/events.py`` runs —
``TradersTeamTextProfile().parse_all`` → ``DealLedger.build`` →
``project`` → ``serialize``. Live receipt is another input adapter to
that path, not a second engine.

Session state is TRANSIENT, in-memory only:

- ``_buffer`` holds the LATEST revision per message id — the session's
  source truth. An ``edited_channel_post`` (same ``message_id``,
  ``edited=True``, new text/photo) REPLACES the earlier entry: the
  revision supersedes, exactly as an export taken later would show
  that message once, in its final edited state.
- ``_emitted`` holds the last serialized result per message id, used
  ONLY as the delta-comparison basis.

Honesty note — no second history (the standing rule): ``_emitted`` is
transient delta-detection state, never persisted, never a
reconstruction source. Reconstruction stays what it is: recompute
over the observations (the buffer IS the session's source truth). A
restart carries nothing over — a fresh session sees only what Bot API
still delivers (its ~24 h update window); deal context before session
start is invisible to it. Deletes stay unobservable (012's
wire-honesty gap: Bot API sends no delete events).

Why recompute-all instead of incremental engine state: the engine is
a pure function of the observation stream (the standing seam rule —
no virtual clock, no stateful engine). Buffer growth is this channel's
message volume; the profile/ledger/projection pass is seconds-scale
without OCR, and the CLI's session caching reader (013 B2) bounds OCR
to new/changed photos.
"""

from __future__ import annotations

from collections.abc import Iterable

from analyst.adapters.output.serialize import JsonValue, serialize
from analyst.domain.channel.chart import ChartReader
from analyst.domain.channel.observation import SourceObservation
from analyst.domain.engine import DealLedger
from analyst.domain.signals import MessageResult, project
from analyst.profiles.traders_team import TradersTeamTextProfile


class LiveSession:
    """One live channel's session: buffer, recompute, delta emission.

    Invariants: after every recompute there is one result per buffer
    entry (the projection's one-record-per-observation contract ⇒
    ``_emitted`` keys == ``_buffer`` keys), and emission order is
    source order — ascending ``message_id``, the order an export (and
    ``analyst events``) yields.
    """

    def __init__(self, chart_reader: ChartReader | None = None) -> None:
        """The chart reader is session-fixed: constructed once by the
        CLI (the 013 B2 caching wrapper) and injected here; tests
        inject fakes. Without a reader the OCR stack never loads."""
        self._chart_reader = chart_reader
        self._buffer: dict[int, SourceObservation] = {}
        self._emitted: dict[int, dict[str, JsonValue]] = {}

    def apply(
        self, observations: Iterable[SourceObservation]
    ) -> tuple[MessageResult, ...]:
        """Ingest a poll's observations; return the CHANGED results.

        Empty input returns ``()`` without recompute (idle polls stay
        cheap). Otherwise: ingest (each observation REPLACES its id's
        buffer entry — an edit supersedes), recompute the whole
        composition over the buffer in source order (ascending
        ``message_id``: out-of-order arrivals sort into place), and
        return the results whose ``message_id`` is new or whose
        serialized record differs from the stored one (deep equality)
        — in ascending ``message_id`` order. A change upstream
        propagates: an edited take moves the base a later exit's
        percent divides by, and that later message re-emits too.
        """
        incoming = list(observations)
        if not incoming:
            return ()
        for observation in incoming:
            self._buffer[observation.message_id] = observation
        ordered = [self._buffer[key] for key in sorted(self._buffer)]
        facts = list(
            TradersTeamTextProfile().parse_all(
                ordered, chart_reader=self._chart_reader
            )
        )
        ledger = DealLedger.build(facts)
        results = project(ordered, facts, ledger)
        current = {result.message_id: serialize(result) for result in results}
        delta = tuple(
            result
            for result in results
            if current[result.message_id] != self._emitted.get(result.message_id)
        )
        self._emitted = current
        return delta
