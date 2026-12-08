# 7.4 — plan-review exhausted

**Project:** testlab-sakshi
**Date:** 2026-12-08
**HEAD:** 2d92bd6d1e04353318c44b2ded412478e8680354
**Stopped at:** planned:3 — the plan-review cycle spent at its round 3
**Elapsed before the rescue:** 545
**Sessions:** planner: 29dde3b3-f232-4615-9d1c-973908d9cc6f, plan-reviewer-1: a0bc2d23-a51a-40cb-aa7b-b45392311a97, plan-reviewer-2: 7a3488da-5dfe-4669-ada7-cd0af1b6cb9e, plan-reviewer-3: 84c65b04-92ec-4ab0-aac6-1b223566faa7

The Phase 7 run landed 7.1, 7.2 and 7.3 and then planned 7.4, the relay of new messages from a live channel. The first plan-review found four issues, all in the relay's lifecycle against Telethon 1.46: the plan ran `loop.run_until_complete(client.disconnect())`, which never disconnects the real client because the library's `disconnect()` returns a shielded task bound to the loop it was called in; it left unsaid where the client reference is kept, so cleanup could not reliably disconnect an unauthorized client or one whose `connect` failed; a hung bounded test could still keep pytest from exiting; and it did not say which wins when a queued message and the `disconnected` future complete in the same wait.

The second round fixed all four and found four smaller ones: the cleanup ran `gather` outside the loop, which touches the global event loop when nothing is pending; the builder's `chats` test as written failed strict Pyright; the bounded disconnect test did not say how the fake's future completes; and the plan's wording of what `disconnect()` returns was wrong. None of these recurs from round one.

The third round fixed those, re-checked the plan's Telethon claims against the installed sources and confirmed them, and praised the loop discipline ("every asyncio call runs on the relay's loop is stated once and applied everywhere"). It found two remaining issues. The first is that the plan promises `observations()` "only raises `SourceFailedError`", yet building the client sits outside the wrap: `TelegramClient(...)` opens its SQLite session in the constructor and raises `sqlite3.OperationalError` for a missing parent directory, and creating the media root can raise `OSError`. The second is that the fake's scripted `connect` failure is used by no test, while the cleanup path after a failed `connect` is the one the plan names. The budget ended there.

Severity fell every round and no finding recurred: the plan converged on a hard lifecycle. The last finding traces to the spec itself. Its step 5 says "a client call that raises raises `SourceFailedError`", and its steps 1 and 2 put building the client and creating the media root in the open step without saying whether they count as client calls. The planner was left to decide what "the source can no longer deliver" covers in the open step, and the reviewer read it one way. The spec's Tests also name no case for a `connect` that raises. Spec 0064's history fetch carries the same sentence ("a client call that raises raises `SourceFailedError`") over the same open step.

The last review's deferred observations would be lost with the plan-reviews: a link preview (`MessageMediaWebPage`) converts to `AbsentMedia("file")`, while the saved export renders the same post as text with no media (the sample's HTML holds no preview markup on its link posts), so the owner's check would report every link post as a difference; and a data-center migration completes the captured `disconnected` future with no error and ends the relay, which only the owner's live run can show.

## Intended repair

Spec repair in 0060: every failure of the open step (building the client, connecting, creating the media root) as well as every client call raises `SourceFailedError` with the original exception as its cause, the client disconnected when one was built; Tests gain a `connect` that raises, giving that error, a disconnect inside the running loop and a closed loop. The plan gets the same two corrections, so its round-three state stands.

Rollback state: `planned:1` (spec and plan repaired, planning on). The plan stays; the three plan-reviews are deleted; `step` becomes `planned:1`.

Question five: 0064's fetch step gains the same clause for its open step (building the client, `start`, `get_dialogs`). The link-preview observation is routed into 0061, the task that next changes `conversion.py`, with the docs' Media rule saying a link preview is not media; the migration observation goes into 0060's unknowns, for the owner's run.

## 2026-12-08

The repair is applied as intended. Spec 0060's step 5 raises every open-step failure (building the client, `connect()`, creating `media_root`) and every client call as `SourceFailedError` with its cause, the client disconnected when one was built. Its Tests gain a `connect` that raises, and its unknowns gain the data-center migration. Spec 0064's fetch step 6 carries the same rule for its open step (building the client, `start`, `get_dialogs`). The plan wraps `new_client` and the media root's creation, adds the `connect`-raises case, and points the link preview to 0061. The docs' Media rule says a link preview is not media, as a team decision. Spec 0061 reads `types.MessageMediaWebPage` as no media and tests it.

Rollback state: `planned:1`. The three plan-reviews of `52-7-4-relay-new-messages-from-a-live-channel` are deleted. The plan and its sidecar stay, with `step` set to `planned:1`. No review or implementer answer existed, and the working tree held no product change from this task.
