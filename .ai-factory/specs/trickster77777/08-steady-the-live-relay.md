# Phase 8 — Steady the live relay

## Gate

An edit update that carries no edit date is not a revision, and the relay yields nothing for it; an edit's time is its edit date ([Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes)). The relay and the history fetch end their private loop through one shared teardown in `adapters/telegram/client.py`, in the order this note decides. The phase closes before the owner's live run, which it makes safe to leave running.

## Problem today

- The relay's edit handler yields an `EditObservation` for every edit update. `on_edit` in `TelegramRelay.observations` (`adapters/telegram/relay.py`) queues an `_EditArrival` for each `MessageEdited` event with the relay clock's reading, and the consumer yields `edit_observation(...)` for it. `edit_observation` in `adapters/telegram/conversion.py` takes its time as `message.edit_date or received`, so an update with no edit date becomes an edit observation stamped with the arrival time.
- The docs now say the opposite. [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes) holds the team decision: Telegram also sends edit updates for reactions, reply counters and pins, these carry no edit date, and read as revisions they would hole nearly every live post's deals. [Observations](../../../docs/workloads/telegram-signals.md#observations) (Kinds) has an edit carry its own event time and has the adapter supply the time the source leaves open.
- Holing is idempotent, so the damage of the fallback is bounded in kind: `Deal` holds the hole as a bool (`Deal.hole`, set by `record_hole()` in `domain/channel/deals.py`), and a later counter update on an already-edited message only repeats an outcome line. A counter update on a message never edited is what first holes its deals, and nearly every live post gathers such updates. The edit rate is unmeasured, and the owner's check counts edited messages from history through `edit_date`, so it does not show this live-only noise.
- Two teardowns, in different orders. The relay's `finally` in `TelegramRelay.observations` runs `_cancel_pending` first, then disconnects the client when one was built, then `loop.close()`. The history fetch's `finally` in `fetch_history` (`adapters/telegram/history.py`) disconnects the client when one was built first, then runs `_cancel_pending`, then `loop.close()`. Each carries its own copies of `_cancel_pending` and `_disconnect`, with the errors of the first two steps swallowed. The relay's order cancels the library's own tasks before it asks the client to disconnect.
- `client.py` holds the facade, `ClientProtocol`, and `new_client`, and no teardown. Nothing in the docs or in ARCHITECTURE names a teardown order.

## Contracts the phase rests on

- The relay and the history fetch each run their own private event loop and call `new_client` inside it; nothing of the loop or the SDK crosses the port ([ARCHITECTURE](../../ARCHITECTURE.md) "Dependency Rules"; spec [0060](0060-relay-new-messages-from-a-live-channel.md)). A client call the library runs only while its loop runs is why a disconnect is awaited inside that loop.
- `fetch_history` reads `message.edit_date is not None` as the history's `edited` flag, so the history side already treats an edit date as the mark of a revision; the rule makes the live side agree.
- A deletion carries no time of its own, so the relay clock and `delete_observations` stay as they are.
- Team decision, the teardown's order: disconnect the client first, when one was built, so the library stops its own loops and saves the session; then cancel what remains pending; then close the loop. The reason is the library's: its disconnect is what ends its receive and send tasks and writes the session, and cancelling them from outside first interrupts that work. No doc holds the teardown's order beyond this note.

## The shape the phase needs to land as one change

**What the change needs.** `TelegramRelay` queues nothing for an edit update whose message has no edit date, and the edit's time is its `edit_date` alone: `edit_observation` has no fallback to the arrival time, and the relay clock serves deletions only. One teardown helper lives beside `new_client` in `adapters/telegram/client.py`: disconnect the client when one was built, then cancel what remains pending, then close the loop, each of the first two with its errors swallowed as today, and both `relay.py` and `history.py` call it instead of carrying their own.

**What the code has.**
- The three arrival kinds pass through one queue in the relay, and the edit handler is the one place an edit enters it.
- The two teardown copies are the same three steps, so the helper is a move and one order, with no new behaviour beyond the order.
- Tests pin the fallback today: `test_telegram_conversion.py` (an edit without an edit date carries the received time), `test_telegram_relay.py` (an edit without an edit date carries the clock's time) and spec [0061](0061-convert-and-relay-edits-and-deletions.md), which states both.

**What it lacks.** The rule in the relay's edit handler and in `edit_observation`; the shared teardown; a test of the teardown's order on a fake client; the two tests above inverted.

**Preparations.** None. The extraction is not behaviour-preserving, because the two copies disagree and the helper takes one order, and nothing else waits on a prior change to existing code; the helper and the order land with the phase's own change.
