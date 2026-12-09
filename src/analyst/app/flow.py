"""Observation flow over the intake port: a window read with the earlier context it needs.

The future Core window pull — "including any earlier observations needed to rebuild deal context before a
requested interval" — stays a seam and nothing more: a window is served in process, from the same ordered
stream, with original times. There is no reader API, no Core clock and no scheduling here, and nothing
is stored: the observations are the only history (architecture, anti-patterns).
"""

from collections.abc import Iterator
from datetime import datetime

from analyst.domain.channel import SourceObservation
from analyst.ports import SourceObservationProtocol


def observation_window(
    source: SourceObservationProtocol,
    since: datetime,
    until: datetime,
    *,
    context: bool = True,
) -> Iterator[SourceObservation]:
    """Yield the window ``[since, until)`` of a source, preceded by every earlier observation flagged ``context_only``.

    The source supplies observations in original order (OBS-4), so one pass suffices: an observation
    observed before ``since`` is context — supplied first, flagged, as the source showed it — one
    observed inside the window is yielded as is, and the first one at or after ``until`` ends the read.
    Nothing is duplicated, nothing is looked ahead of, and the context is every earlier observation,
    not a chosen subset: which of it matters is the engine's to say.
    """
    if since.tzinfo is None or until.tzinfo is None:
        raise ValueError("window bounds must be timezone-aware")
    if since >= until:
        raise ValueError("since must be before until")
    for observation in source.observations():
        if observation.observed_at < since:
            if context:
                yield observation.model_copy(update={"context_only": True})
        elif observation.observed_at < until:
            yield observation
        else:
            return
