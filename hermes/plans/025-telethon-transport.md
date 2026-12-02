# Task 025 — O28 part 2: the Telethon transport (the real MTProto wire half)

**Status: FINAL (2026-12-02 ~17:30, the 17:18 driver tick — drafted AND
finalized in one chunk, the 021/022/024 pattern; nothing in flight,
musafir IDLE — verified before acting).**
Base: the pushed HEAD this spec rides. The code tree is aa25f36
(`git diff aa25f36 HEAD -- src tests` = empty — docs-only commits
since; 024's integration). The go is the owner's standing 16:25
re-order: the O28 relay is THE active build; task 024 (the typed seam)
landed and was independently verified by the ~17:10 reactor cycle
(both CLI pins byte-identical, gates 461 passed). This task builds the
real WIRE HALF against that seam.

**This task's distinguishing contract: ZERO corpus delta (the
composition path is untouched — both CLI pins stay byte-identical),
but `pyproject.toml` + `uv.lock` DO change: `uv add telethon` — the
first dependency addition since task 010.** No CLI wiring, no
backfill, no tombstone lines, no deploy/login runbook — those are
task 026 on the landed-025 HEAD (the 45–60 min cap demands the split).

## Ruling (ORACLE O28 — recap; read ORACLE.md's O28 entry first)

The production intake is a self-hosted MTProto userbot relay (pure
Python, Telethon-class, no external binaries — the same constraint as
the OCR stack), subscribed to «Traders team by Mozart» as an ordinary
subscriber. This task implements the relay's TELETHON HALF: the class
that owns the real TelegramClient, converts wire events into the
neutral 024 event model, and satisfies the 024 `MtprotoTransport`
Protocol. Credentials (api_id/api_hash/session) reach it through its
constructor and NEVER appear in a repr, exception message, log line or
filename; the session artifact lives OUTSIDE the repo (a settings
STRING per 024 Part C). The real login/deploy (owner's one-time code)
is owner-gated and comes with task 026's runbook — this task's
`connect()` must never hang on interactive stdin.

## Measured facts (tree aa25f36, this tick)

1. **The contract being implemented** (read before writing):
   `src/analyst/adapters/telegram/mtproto.py` — the neutral event
   model (`MtprotoNewMessage` / `MtprotoEditedMessage` /
   `MtprotoDeletedMessages`, exact fields in the dataclasses),
   `MtprotoTransportError(operation, reason)` (credential-free by
   construction), the `MtprotoTransport` Protocol
   (`poll_events(timeout) -> list[MtprotoEvent]`,
   `download_photo(handle) -> bytes`, `ack() -> None`), the
   thread-safe TESTED `MtprotoBatchQueue` (push/serve/ack — an
   un-acked batch is re-served VERBATIM; USE IT AS-IS: no new queue
   logic ships with this task), and `MtprotoLiveSource` (the filter
   and mapping that sit ABOVE this transport). 024's
   `tests/test_mtproto_source.py` `FakeMtprotoTransport` is the
   in-memory style this task's tests parallel on the client side.
2. **Dependency resolution (probed fresh this tick, and in spec 024
   for provenance)**: `uv pip install --dry-run telethon` resolves
   **telethon==1.46.0** (+ pyaes 1.6.1, pyasn1 0.6.5, rsa 4.9.1) under
   this venv (Python 3.14.9). telethon ships NO type stubs → the
   pyright strategy below is part of the contract.
3. **Standing pins (zero-delta anchors)**: default
   `8f662214fd689b4bf89253e46120646ded2b38f21a78ca229a0bd39a29a1d606`,
   `--charts`
   `43445756c75786220c9543fe4dfc508be2494cd6922e2c7c6c24e5aa46b92711`
   (both reproduced byte-identical on this exact tree by the ~17:10
   reactor cycle, 576 lines each). Gates on this tree (this tick):
   pyright "0 errors, 0 warnings, 0 informations", ruff "All checks
   passed!", pytest "461 passed in 23.51s". `src/` currently contains
   ZERO `pyright: ignore` pragmas (measured — the strategy check
   below starts from a clean slate).
4. **Style references**: `BotApiTransport` in
   `src/analyst/adapters/telegram/bot_api.py` (credential-free repr,
   fail-fast transport, error taxonomy); the lazy-import pattern in
   `src/analyst/adapters/cli/events.py` (import at CALL time so the
   heavy dependency never loads unless used) and `cli/live.py`
   (`RapidOcrChartReader` behind `--charts`).

## The change

### Part A — `src/analyst/adapters/telegram/telethon_transport.py` (new module)

`TelethonMtprotoTransport` — implements the 024 `MtprotoTransport`
Protocol with a real Telethon client:

- **Constructor**
  `(api_id: int, api_hash: str, session: str, channel_id: int, *,
  client_factory: Callable[..., "Any"] | None = None,
  code_callback: Callable[[], str] | None = None,
  poll_timeout: float = MTPROTO_POLL_TIMEOUT)`.
  The `client_factory` default lazily imports telethon INSIDE the
  function body (the events.py pattern) and builds
  `TelegramClient(session, api_id, api_hash)` — importing THIS MODULE
  must never import telethon; tests inject a factory returning a fake
  client and the real import path is never exercised there. The
  `code_callback` (deploy-time one-time login code source, task 026's
  runbook wires the owner's side) defaults to `None`.
- **The asyncio bridge**: telethon is async; the engine's poll is
  sync. The transport owns ONE daemon thread running its own event
  loop; the client lives on that loop; every client call from the
  sync surface runs on the loop (`run_coroutine_threadsafe(...)` +
  `.result()`); a dead/stopped loop surfaces as
  `MtprotoTransportError` (named operation, short reason).
- **`connect()`**: build (via the factory) and start the client ON
  the loop thread, register the three event handlers, then serve
  until `close()`. Login: pass the `code_callback` through to the
  client's start sequence when provided; with NO callback an
  unauthorized session must fail FAST with `MtprotoTransportError`
  (e.g. "login required") — NEVER block on interactive stdin (an
  unattended relay process must never prompt). Existing session file
  → no login needed (telethon's own behavior; pin with the fake).
- **Event handlers** (registered for ALL chats — unfiltered; the
  024 source's watched-channel filter and unattributable-delete drop
  already do their work above): `events.NewMessage`,
  `events.MessageEdited`, `events.MessageDeleted`. Each handler
  converts the telethon object → the neutral record and pushes it
  into the internal `MtprotoBatchQueue` (thread-safe push from the
  loop thread; serve/ack from the polling thread — exactly the
  bridge 024's queue was built for).
- **The conversion table (pinned; tests are field-by-field)**:
  - NewMessage → `MtprotoNewMessage(chat_id=<chat id>,
    message_id=<message.id>, date=<message.date verbatim: tz-aware
    UTC, never converted>, from_name=<post_author → username →
    first_name chain, else None; may need an async get_sender() on
    the loop>, text=<message.message or "">, photo_handle=<str of the
    message id when the message carries a photo, else None — the
    handle is opaque and transport-scoped per 024's field doc>,
    reply_to_message_id=<message.reply_to.reply_to_msg_id or None>)`.
  - MessageEdited → `MtprotoEditedMessage`, same fields.
  - MessageDeleted → `MtprotoDeletedMessages(chat_id=<event chat id —
    may be None (private-box delete; pushed verbatim, the SOURCE
    drops it>, message_ids=<tuple of deleted ids, wire order>)`.
- **`poll_events(timeout)`**: delegate to `queue.serve(timeout)`
  (timeout with nothing → `[]`). **`ack()`**: delegate to
  `queue.ack()`. The 024 batch/ack delivery contract carries over
  UNCHANGED — an un-acked batch re-serves verbatim.
- **`download_photo(handle) -> bytes`**: run on the loop; resolve the
  message by id (the handle) on the watched channel, download its
  photo as bytes (`download_media(..., file=bytes)`); failure →
  `MtprotoTransportError` (operation + short reason, credential-free).
- **`close()`**: disconnect the client and stop the loop thread;
  idempotent (second call is a no-op).
- **Credential hygiene (the 012/024 rule)**: `repr` and every error
  message carry no api_id/api_hash/session values (sentinel tests).

### Part B — the dependency: `uv add telethon`

`pyproject.toml` `[project] dependencies` gains telethon (the
constraint `uv add` writes stands — resolution recorded above);
`uv.lock` updates; `uv sync` must pass with no drift. This is the
ONLY pyproject/lock change in the task.

### Part C — the pyright-strict strategy (recorded in the module docstring)

telethon==1.46.0 is untyped (no stubs; verified by the resolution
probe). The strategy — narrow seam, narrowest pragmas:

- This module is the ONLY place in `src/` that imports telethon (the
  lazy import inside the default factory).
- The telethon import line and the values crossing the seam carry the
  NARROWEST pragmas/casts needed to keep strict mode green (e.g.
  `# pyright: ignore[reportMissingTypeStubs, ...]` at that import
  site; `cast()`/`Any` at the boundary only) — every method
  signature and public surface of the module stays FULLY typed
  (`MtprotoEvent`, `bytes`, `float`, `None`).
- The module docstring RECORDS the pragma list and why each exists
  (provenance for the integrator).
- Verification: pyright "0 errors, 0 warnings, 0 informations" on the
  whole tree WITH telethon installed; `grep -rn "pyright: ignore"
  src/` shows telethon-related ignores ONLY in
  `telethon_transport.py` (src/ starts at ZERO today — measured).

### Part D — `tests/test_telethon_transport.py` (new; zero network, zero telethon)

A `FakeTelethonClient` (injected via `client_factory`) exposing the
surface the wrapper uses — event registration, start/authorized
state, message fetch, media download, disconnect — plus a way for the
test to FIRE the registered handlers with fake wire objects. Groups:

1. Construction + connect + poll with the injected fake NEVER imports
   telethon (`'telethon' not in sys.modules` after the exercise).
2. NewMessage conversion → neutral fields, field-by-field (the table
   above: ids, tz-aware date verbatim, text, photo handle, reply_to).
3. MessageEdited → the edited neutral record, same fields.
4. MessageDeleted → chat_id + ids verbatim, wire order; a chat_id
   None delete is PUSHED (the source above drops it — the transport
   must not pre-filter).
5. The from_name chain: post_author wins; else username; else
   first_name; else None (four cases).
6. Photo presence: a photo message → handle == str(message id); no
   photo → None.
7. A handler firing on the loop thread is served by a poll_events on
   the main thread (the cross-thread bridge through the real queue).
8. poll_events timeout with nothing queued → [] (and does not
   consume the poll budget elsewhere).
9. download_photo returns the bytes the client yields (called with
   the handle); a client-side failure → MtprotoTransportError whose
   message names the operation and carries NO credential (plant
   sentinel api_hash/session strings, assert absence).
10. ack() delegates: after ack the batch is NOT re-served (the 024
    contract through the real transport).
11. close(): the client is disconnected, the loop thread stops (join
    with timeout), a second close() is a no-op.
12. connect() with a code_callback passes it through (the fake
    records the callback; its return value reaches the login path);
    with NO callback and an unauthorized fake session →
    MtprotoTransportError, and the process NEVER reads stdin.
13. repr(transport) carries no api_hash/session (sentinels).

Expected: 461 → **≈477 passed** (≈16 new tests; merge adjacent cases
if cleaner, but EVERY behavior listed above must be pinned; quote the
final count and the last pytest line verbatim in the delivery
report). The existing tests are NEVER edited (this task only ADDS a
test file).

## Verification contract (the integrator re-runs all of it)

1. Zero corpus delta: BOTH pins reproduced byte-identical FIRST on
   the base, then byte-identical UNMOVED post-fix (default
   `8f662214…`, `--charts` `43445756…` — the composition path is
   untouched, so the pins not moving is the acceptance proof).
2. `git diff --stat` vs base EXACTLY:
   `src/analyst/adapters/telegram/telethon_transport.py` (new),
   `tests/test_telethon_transport.py` (new), `pyproject.toml`,
   `uv.lock`. NOTHING else — `mtproto.py`, `live_session.py`,
   `settings.py`, `cli/live.py`, every existing test file UNTOUCHED
   (024's contract rides unchanged; if the Protocol seems to need a
   change, STOP and report `BLOCKED:<reason>` instead).
3. No telethon import anywhere in `src/` or `tests/` EXCEPT inside
   `telethon_transport.py`'s default factory; no network in any test;
   no test imports telethon (group 1 proves it).
4. Gates: `uv sync` (no drift), pyright "0 errors, 0 warnings, 0
   informations" (pragmas per the strategy: telethon-related ignores
   ONLY in the wrapper module — grep recorded), ruff "All checks
   passed!", pytest N passed.
5. `analyst live` (Bot API path) unchanged: `run_live` signature and
   behavior untouched; its config gate untouched.

## NOT in scope (task 026 — spec on the landed-025 HEAD)

- CLI wiring: the `analyst live` mtproto branch (or a `relay`
  subcommand — decided in 026's spec, measured on the landed-025
  HEAD), the delete tombstone line shape
  (`{"message_id": N, "deleted": true}` — live-only, export path
  untouched), the config-gate extension for ANALYST_MTPROTO_*.
- Backfill from channel history (no 24 h window) — the design
  (transport method vs client-side) is decided in 026's spec.
- The deploy/login runbook (manager docs) and the real deploy itself
  (owner-gated: api_id/api_hash + one-time code; session file
  outside the repo). The delete-semantics oracle ruling is surfaced
  to the owner at the relay's acceptance (O28's note).

## Prohibitions (standing + task-specific)

- No CLI wiring, no backfill, no tombstone lines, no runbook, no
  session-file or config writes, no interactive stdin anywhere.
- No changes to 024's modules (`mtproto.py`, `live_session.py`,
  `settings.py`) or any existing test — the transport IMPLEMENTS the
  Protocol; on any apparent Protocol mismatch: `BLOCKED:<reason>`.
- No corpus-path changes (profile/ledger/projection/serialize,
  zero corpus delta).
- No secrets in the repo; the session path is a constructor STRING
  pointing outside the repo; never in repr/exceptions/logs.
- Master untouched; branch `hermes/task-025-telethon-transport` from
  the pushed HEAD; commits signed `Musafir (hermes-musafir)
  <hermes4@users.noreply.github.com>`; push via the explicit-URL
  recipe (no host config).
- One coherent commit; task cap 45–60 minutes.

## Deliverable

Branch `hermes/task-025-telethon-transport` pushed to origin; a
delivery report stating: what was built, the exact new-test count and
the last pytest line verbatim, the zero-delta confirmation (both pins
reproduced on the base and unmoved post-fix), the pyright strategy
record (the pragma list and why), and any deviation from this spec
flagged honestly.
