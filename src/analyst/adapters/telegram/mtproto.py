"""MTProto intake adapter: neutral events, transport seam, live source.

The production intake for the real channel is a userbot relay (ORACLE
O28): a self-hosted MTProto client subscribed to the channel as an
ordinary subscriber, feeding the engine in real time. This module is
that relay's INTAKE HALF — the typed seam between the MTProto wire
and the observation contract the rest of the engine already speaks
(the third input adapter beside the export reader and the Bot API
live source, per O28: same observation shape, selected at
composition, the core does not change).

What lives here and what does not:

- The NEUTRAL event model (:class:`MtprotoNewMessage`,
  :class:`MtprotoEditedMessage`, :class:`MtprotoDeletedMessages`) —
  wire-neutral records the transport layer converts wire objects into.
  This model is the CONTRACT the Telethon wrapper of the next task
  builds against; it deliberately carries no Telethon types (no
  ``telethon`` import anywhere in this module — the wrapper is the
  only place the dependency may appear).
- :class:`MtprotoTransport` — the Protocol the real wrapper
  implements and the tests fake: one batch poll, photo bytes, batch
  acknowledgement.
- :class:`MtprotoBatchQueue` — the shared, thread-safe, TESTED
  implementation of the batch/ack delivery contract; the wrapper
  uses it as-is, so no untested queue logic ships with it.
- :class:`MtprotoLiveSource` — the adapter itself: one batch of
  neutral events → the observations of the watched channel plus the
  list of deleted message ids.

Wire-honesty notes (recorded, not papered over):

- DELETES are observable here (O28's gain: a user client receives
  channel-message deletion events, unlike the Bot API). The source
  reports the deleted ids of the WATCHED channel and nothing more:
  WHAT a deleted deal message MEANS for the deal is a pending oracle
  ruling (O28's own note) — no retraction facts, no exit events, no
  invented semantics; the mechanical removal and recompute is the
  live session's business.
- A delete whose ``chat_id`` is ``None`` is a private-box delete:
  channel deletions carry the channel id on the MTProto wire, so a
  delete without one is unattributable to the channel — dropped
  honestly, never guessed onto it.
- ``thumb_paths`` is always ``()`` (012's decision): thumbnails are
  an artifact of the export format, not a signal of their own.
- ``time`` is the event's ``date`` verbatim: tz-aware UTC, never
  converted. Export observations keep their exported UTC offset
  instead: each source keeps its own original timestamps, so streams
  from different sources must not be mixed in one buffer (the 012
  note, unchanged).
- ``from_name`` is taken verbatim from the neutral event: the
  post_author → username → first_name resolution chain is the
  Telethon wrapper's conversion (next task); the neutral field is
  final by the time it reaches this module.

The batch/ack delivery contract (the 012 offset-advance analogue —
the property that makes a poll lossless):

``poll_events(timeout)`` waits up to ``timeout`` seconds for the
FIRST event, then returns every currently queued event as one batch.
An un-acked batch is re-served VERBATIM on the next call; ``ack()``
marks the batch delivered. The source calls ``ack()`` only after the
whole batch mapped without error — a photo-download failure
propagates out of :meth:`MtprotoLiveSource.poll`, ``ack()`` was
never called, and the next poll re-serves the same batch: nothing
observed is lost, nothing is half-applied (observations are built
fresh per poll; the live session's buffer is only mutated by the CLI
layer AFTER a successful poll).

Credentials (api_id / api_hash / the session string) are 025's
deploy concerns: they reach the real wrapper through its constructor
and never appear in a log line, an exception message, a ``repr`` or
a filename — :class:`MtprotoTransportError` is credential-free by
construction.
"""

from __future__ import annotations

import threading
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Protocol, runtime_checkable

from analyst.adapters.telegram.export_html import normalize_text
from analyst.domain.channel.observation import SourceObservation

SOURCE_PAGE = "telegram_mtproto"
MTPROTO_POLL_TIMEOUT = 25.0


@dataclass(frozen=True)
class MtprotoNewMessage:
    """A message as it arrived on the MTProto wire (a new post).

    Attributes:
        chat_id: the chat (channel) the message belongs to.
        message_id: the message id, verbatim from the wire.
        date: tz-aware UTC; never converted by any layer above.
        from_name: the sender's final display name (the Telethon
            wrapper resolves post_author → username → first_name
            before building the record; this field is final here).
        text: the raw message text; normalized at mapping time.
        photo_handle: an opaque transport-scoped media id, or
            ``None`` when the message carries no photo.
        reply_to_message_id: the replied-to message id, or ``None``.
    """

    chat_id: int
    message_id: int
    date: datetime
    from_name: str | None
    text: str
    photo_handle: str | None
    reply_to_message_id: int | None


@dataclass(frozen=True)
class MtprotoEditedMessage:
    """An edit of a previously delivered message (same fields as
    :class:`MtprotoNewMessage`; a distinct type so the kind is
    discriminable without a flag field)."""

    chat_id: int
    message_id: int
    date: datetime
    from_name: str | None
    text: str
    photo_handle: str | None
    reply_to_message_id: int | None


@dataclass(frozen=True)
class MtprotoDeletedMessages:
    """A batch of deleted message ids from one delete event.

    Attributes:
        chat_id: the chat the deletes belong to, or ``None`` when the
            event is unattributable (a private-box delete: channel
            deletions carry the channel id on the MTProto wire).
        message_ids: the deleted message ids, in wire order.
    """

    chat_id: int | None
    message_ids: tuple[int, ...]


type MtprotoEvent = (
    MtprotoNewMessage | MtprotoEditedMessage | MtprotoDeletedMessages
)


class MtprotoTransportError(RuntimeError):
    """An MTProto transport operation failed.

    Attributes:
        operation: the transport operation that failed (e.g.
            ``"poll_events"`` or ``"download_photo"``).
        reason: a short reason string, or ``None``.

    The message names the operation and the reason and NEVER carries
    credential material — api_id / api_hash / the session name are
    the next task's deploy concerns; this class is credential-free.
    """

    def __init__(self, operation: str, reason: str | None = None) -> None:
        self.operation = operation
        self.reason = reason
        message = f"mtproto {operation} failed"
        if reason is not None:
            message = f"{message}: {reason}"
        super().__init__(message)


class MtprotoTransport(Protocol):
    """The MTProto seam: one batch poll, photo bytes, batch ack.

    The delivery contract (implemented by :class:`MtprotoBatchQueue`
    and mirrored by every test fake): an un-acked batch is re-served
    VERBATIM; ``ack()`` marks the served batch delivered. A caller
    that maps a batch to anything with side effects acks ONLY after
    the whole batch succeeded — otherwise the next poll re-serves it.
    """

    def poll_events(self, timeout: float) -> list[MtprotoEvent]:
        """Wait up to ``timeout`` for the FIRST queued event, then
        return every currently queued event as one batch (an
        un-acked batch is re-served verbatim on the next call)."""
        ...

    def download_photo(self, handle: str) -> bytes:
        """The photo's raw bytes for an opaque transport-scoped handle."""
        ...

    def ack(self) -> None:
        """Mark the served batch delivered (the next poll waits for
        new events)."""
        ...


@runtime_checkable
class MtprotoBackfill(Protocol):
    """The backfill seam: the transport can serve channel history.

    A SEPARATE protocol (not a method on :class:`MtprotoTransport`)
    so the 024 contract and its fakes stay valid untouched; the relay
    gates on ``isinstance`` — a presence check only, the
    ``runtime_checkable`` semantics. The records are ASCENDING
    ``MtprotoNewMessage`` events (the current revision of each
    message), and the live batch/ack contract is untouched by
    backfill.
    """

    def backfill(self, limit: int) -> list[MtprotoNewMessage]:
        """The ``limit`` most recent channel messages as ascending
        neutral events, returned directly (never queued)."""
        ...


class MtprotoBatchQueue:
    """Thread-safe queue implementing the batch/ack delivery contract.

    ``push`` runs on the relay thread (wire events arriving
    asynchronously); ``serve`` and ``ack`` run on the polling thread.
    One lock/condition guards everything, so a push never loses an
    event to a concurrent serve and vice versa.

    ``serve(timeout)``: a pending un-acked batch is returned
    immediately without waiting; with none, it waits up to
    ``timeout`` for the first push and then drains the queued events
    into a new batch; a timeout with nothing queued returns ``[]``.
    ``ack()`` drops the served batch — the next ``serve`` waits for
    new events. The returned list is a COPY of the batch (same event
    objects, same order): the internal state stays intact for a
    verbatim re-serve until ``ack``.
    """

    def __init__(self) -> None:
        self._condition = threading.Condition()
        self._pending: list[MtprotoEvent] = []
        self._served: list[MtprotoEvent] | None = None

    def push(self, event: MtprotoEvent) -> None:
        """Queue one wire event; wakes a waiting ``serve``."""
        with self._condition:
            self._pending.append(event)
            self._condition.notify_all()

    def serve(self, timeout: float) -> list[MtprotoEvent]:
        """The next batch: re-served un-acked batch, or a fresh drain."""
        with self._condition:
            if self._served is not None:
                return list(self._served)
            if not self._pending:
                self._condition.wait(timeout)
            if not self._pending:
                return []
            self._served = self._pending
            self._pending = []
            return list(self._served)

    def ack(self) -> None:
        """Mark the served batch delivered (drops it)."""
        with self._condition:
            self._served = None


class MtprotoLiveSource:
    """Live input adapter: one MTProto batch → observations + deletions.

    ``poll`` maps one served batch: new/edited messages of the
    watched channel become :class:`SourceObservation` records (the
    mapping table mirrors 012's Bot API source — same normalizer,
    same photo naming, same absolute resolved paths); a deletion
    event of the watched channel appends its ids to the returned
    deletions list; every other event (foreign chat, an
    unattributable ``chat_id is None`` delete) is skipped.

    On FULL success — every watched event mapped without error — the
    source acks the batch and returns. A failure (a photo download
    raising :class:`MtprotoTransportError`) propagates out of
    ``poll`` BEFORE the ack: the transport re-serves the same batch
    on the next poll, so nothing observed is lost and nothing is
    half-applied (observations are built fresh per poll).
    """

    def __init__(
        self, transport: MtprotoTransport, channel_id: int, media_dir: Path
    ) -> None:
        self._transport = transport
        self._channel_id = channel_id
        self._media_dir = media_dir

    def poll(
        self, timeout: float = MTPROTO_POLL_TIMEOUT
    ) -> tuple[list[SourceObservation], list[int]]:
        """Map one batch; return ``(observations, deleted_ids)``.

        Observation order is batch order; deletions keep their wire
        order. The deleted ids carry no semantics here (O28's ruling
        is owed): they report the wire fact, nothing more.
        """
        events = self._transport.poll_events(timeout)
        observations: list[SourceObservation] = []
        deletions: list[int] = []
        for event in events:
            if isinstance(event, MtprotoDeletedMessages):
                # A delete without a chat id is a private-box delete:
                # unattributable, dropped honestly — never guessed
                # onto the watched channel.
                if event.chat_id == self._channel_id:
                    deletions.extend(event.message_ids)
                continue
            if event.chat_id != self._channel_id:
                continue
            observations.append(self._to_observation(event))
        self._transport.ack()
        return observations, deletions

    def backfill_observations(
        self, events: Iterable[MtprotoNewMessage | MtprotoEditedMessage]
    ) -> tuple[list[SourceObservation], list[int]]:
        """Map a history snapshot; return ``(observations, skipped_ids)``.

        The SAME mapping table as :meth:`poll` (single-sourced:
        :meth:`_to_observation` — the same normalizer, the same
        ``{channel_id}_{message_id}_0.jpg`` photo naming, the same
        absolute resolved paths), EXCEPT the photo policy: a snapshot
        is not the queued live wire — there is no batch to re-serve —
        so a :class:`MtprotoTransportError` raised by
        ``download_photo`` does NOT propagate and is NOT retried: the
        observation maps through the same table with the photo leg
        empty (``photo_paths=()``) and the message id lands in the
        returned skipped list — the caller logs the ids, nothing
        else. There is NO ack interplay: this method never calls
        ``ack()`` (the live batch contract is untouched by backfill).
        Order in = order out (the transport guarantees ascending).
        """
        observations: list[SourceObservation] = []
        skipped_ids: list[int] = []
        for event in events:
            try:
                observations.append(self._to_observation(event))
            except MtprotoTransportError:
                # The photo policy above: the same table, photo leg
                # empty, the id collected for the caller's log line.
                skipped_ids.append(event.message_id)
                observations.append(
                    SourceObservation(
                        message_id=event.message_id,
                        time=event.date,
                        from_name=event.from_name,
                        text=normalize_text(event.text),
                        photo_paths=(),
                        thumb_paths=(),
                        edited=isinstance(event, MtprotoEditedMessage),
                        reply_to_message_id=event.reply_to_message_id,
                        source_page=SOURCE_PAGE,
                    )
                )
        return observations, skipped_ids

    def _to_observation(
        self, event: MtprotoNewMessage | MtprotoEditedMessage
    ) -> SourceObservation:
        """The mapping table (the 012 mirror; pinned by tests)."""
        return SourceObservation(
            message_id=event.message_id,
            time=event.date,
            from_name=event.from_name,
            text=normalize_text(event.text),
            photo_paths=self._photo_paths(event),
            thumb_paths=(),
            edited=isinstance(event, MtprotoEditedMessage),
            reply_to_message_id=event.reply_to_message_id,
            source_page=SOURCE_PAGE,
        )

    def _photo_paths(
        self, event: MtprotoNewMessage | MtprotoEditedMessage
    ) -> tuple[str, ...]:
        """Download the photo, save it under ``media_dir``, return its path.

        A ``None`` handle means no photo (``()``). A download failure
        RAISES — the batch is not acked and the next poll re-serves
        it (the delivery contract).
        """
        if event.photo_handle is None:
            return ()
        data = self._transport.download_photo(event.photo_handle)
        self._media_dir.mkdir(parents=True, exist_ok=True)
        target = self._media_dir / f"{self._channel_id}_{event.message_id}_0.jpg"
        target.write_bytes(data)
        return (str(target.resolve()),)
