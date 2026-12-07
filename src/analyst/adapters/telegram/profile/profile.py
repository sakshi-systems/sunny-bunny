"""The first channel's text profile: the :class:`~analyst.ports.profile.ChannelProfileProtocol` over its wording.

One profile instance reads one run in source order. It keeps only recall of what messages said
(:class:`~analyst.adapters.telegram.profile.reading.Recall`): which instrument a deal was
announced with; and which tags and header a message carried, so a reply that names neither can
be attributed to what it replies to. It never keeps a deal's state: whether a pending is a
position, which deal a reused tag routes to, what a bulk fact's targets are and whether a 📌 is
a re-post belong to the engine, which receives every announcement.

The profile reads text, and chart evidence when the composition hands it the observation's
:class:`~analyst.domain.signals.chart.ChartReading`: the levels then come from the chart's
labels (entries, takes, stop, zones) with source ``chart`` and the same fact contract. Without
a reading, chart-sourced prices stay ``None`` with source ``chart`` and their flags.
"""

from collections.abc import Sequence

from analyst.adapters.telegram.profile import vocabulary as v
from analyst.adapters.telegram.profile.reading import Reader, Recall, zone_in
from analyst.adapters.telegram.profile.tags import (
    header_instrument,
    read_header,
    tags_in,
)
from analyst.domain.channel.facts import Fact
from analyst.domain.channel.observations import SourceObservation
from analyst.domain.signals.chart import ChartReading
from analyst.ports.extraction import ChartHint
from analyst.ports.profile import ProfileContext

__all__ = ["TelegramTextProfile"]


class TelegramTextProfile:
    """Interprets the first channel's text observations into facts of the contract's vocabulary."""

    def __init__(self) -> None:
        self._recall = Recall()

    def interpret(self, observation: SourceObservation, context: ProfileContext, chart: ChartReading | None = None) -> Sequence[Fact]:
        """The observation's facts, in the message's own order.

        Every 📌 announcement reaches the engine as ``entry_announced``, marked ``pinned``: the
        engine alone decides whether it is a new deal, a new life under a reused tag or an
        immediate re-post. An edited message is read again as it stands, its facts carrying the
        message's original time; what the edit means for the deals is the engine's
        (:meth:`~analyst.domain.channel.DealEngine.amend`). A deleted one is no signal: no
        ruling says what a deletion means, and the result says so in its reason. ``chart`` is
        the reading of the observation's photo when the composition made one; it prices what the
        text leaves to the chart and never overrides a price the text states (O24).
        """
        reader = Reader(observation, context, self._recall, chart)
        facts = list(reader.read())
        self._remember(observation)
        return facts

    def chart_hint(self, observation: SourceObservation) -> ChartHint:
        """What the message's text says about its chart: the colour it names, the entry kind, a deferred take."""
        text = observation.text or ""
        entry_kind = (
            "deferred"
            if v.DEFERRED.search(text) is not None
            else "market"
            if v.MARKET.search(text) is not None or v.HEDGE_OPENED.search(text) is not None
            else None
        )
        return ChartHint(zones=zone_in(text), entry_kind=entry_kind, take_deferred=v.TAKE_DEFERRED.search(text) is not None)

    def _remember(self, observation: SourceObservation) -> None:
        text = observation.text or ""
        if not observation.edited and not observation.deleted:
            # the time the message was first seen at: an edit of it keeps this time on its facts
            self._recall.message_times[observation.message_id] = observation.time
        tags = tuple(tag.deal_id for tag in tags_in(text))
        if tags:
            self._recall.message_tags[observation.message_id] = tags
        if text.lstrip().startswith("📌"):
            first = text.lstrip().split("\n", 1)[0].strip()
            header = read_header(first, tags_in(text)[0].ticker if tags_in(text) else None)
            if header.timeframe is not None or header.ticker is not None:
                self._recall.message_instruments[observation.message_id] = header_instrument(header, text)
