# Task 026 — O28 part 3: the relay CLI (MTProto wiring, tombstones, backfill, config gate)

STATUS: FINAL (driver tick 2026-12-02 ~18:15; drafted and finalized on the
pushed HEAD of this commit — code tree 1713524, tasks 014–025 all landed).
Manager measurement basis: the landed source read fresh this tick
(`cli/live.py`, `cli/__init__.py`, `config/settings.py`,
`adapters/telegram/mtproto.py`, `adapters/telegram/telethon_transport.py`,
`app/live_session.py` — all read on the current tree) + the telethon 1.46.0
package shipped in `.venv` (verified: `get_messages`/`iter_messages` default
order is NEWEST→OLDEST, docs lines 369/462 of `client/messages.py`; marked
channel ids `-100…` come from the Bot API format, `utils.get_peer_id` — the
same format `ANALYST_CHANNEL_ID` already carries from the Bot API path).

## Mission link

ORACLE O28 (production intake = self-hosted MTProto userbot relay), the
owner's 16:25 gate re-order: the relay is THE active build, the final
verdict moves after it lands and feeds. Part 1 (024: typed seam, source,
session deletions, settings) and part 2 (025: the Telethon wire half) are
LANDED. This task is part 3 — the CLI composition that turns the two landed
halves into a runnable relay. Part 4 (the real deploy: owner credentials,
one-time login, live feed) is owner-gated and runs from the runbook
`hermes/DEPLOY-MTPROTO-RELAY.md` (manager doc, written with this spec).

## Design decision pinned by this spec (the 025 NOT-in-scope left it open)

**A separate `analyst relay` subcommand — NOT an `analyst live` branch.**
Reasons (measured on the landed tree): `run_live`'s Bot API contract is
pinned by spec 025 acceptance #5 ("`run_live` signature and behavior
untouched; its config gate untouched") and by the RUNNING phase-1 listener
(PIDs up since ~16:18, the forward workaround the relay will replace); the
relay loop differs materially anyway — `connect()`/`close()` lifecycle,
backfill before the loop, the batch/ack poll, deletion tombstones on
stdout. A new `run_relay` in a new module keeps `cli/live.py` untouched.

## Part A — `analyst relay` CLI (new `src/analyst/adapters/cli/relay.py`)

`run_relay(charts: bool = False, polls: int | None = None, media_dir:
Path | None = None, backfill: int = 0, *, transport_factory:
Callable[[int, str, str, int], MtprotoTransport] | None = None, sleep:
Callable[[float], None] = time.sleep) -> int` — the 013 `run_live` mirror:

- **Config gate (exit 2, NAMES ONLY)**: requires
  `ANALYST_SOURCE_MODE=mtproto` plus `ANALYST_CHANNEL_ID`,
  `ANALYST_MTPROTO_API_ID`, `ANALYST_MTPROTO_API_HASH`,
  `ANALYST_MTPROTO_SESSION`. Mirror `live.py`'s
  `_missing_setting_names` probe exactly (disarmed re-read
  `AnalystSettings(source_mode="export")`, never a rendered pydantic
  error — a model-validator error echoes the whole parsed input dict
  INCLUDING the credential values; only NAMES are ever printed). A
  non-int channel id / api_id names the affected vars per the 012
  pattern. Message: `analyst relay: missing required settings: <names>`
  on stderr.
- **Transport construction**: `factory = transport_factory if … else
  TelethonMtprotoTransport` (resolved from the module namespace AT CALL
  TIME, the `run_live` pattern — tests patch
  `analyst.adapters.cli.relay.TelethonMtprotoTransport` or inject).
  `TelethonMtprotoTransport` is imported at module scope: importing
  `telethon_transport.py` never imports telethon (025's lazy-import seam
  — verified; `relay.py` itself must contain ZERO telethon references).
  The transport is built as `factory(api_id, api_hash, session,
  channel_id)` — the 025 constructor signature matches positionally.
  NO `code_callback` is passed: the unattended relay requires an
  already-authorized session; login is the runbook's one-time
  owner-gated step (025's fail-fast "login required" surfaces as a
  connect error).
- **Connect (exit 2 on failure)**: `transport.connect()`; a
  `MtprotoTransportError` (incl. reason "login required") → one stderr
  line `analyst relay: connect failed: <error>` → exit 2. Startup
  fail-fast; relaunch is the launcher's business (the runbook records
  it). No retry loop around connect.
- **Backfill (before the poll loop, only when `backfill > 0`)**:
  - The transport must support it: `isinstance(transport,
    MtprotoBackfill)` (the new runtime-checkable Protocol, Part B);
    `backfill > 0` with an unsupported transport → stderr
    `analyst relay: transport does not support backfill` → exit 2.
  - `events = transport.backfill(backfill)` — ascending
    `MtprotoNewMessage` records (Part C guarantees the order). A
    `MtprotoTransportError` from the fetch → stderr
    `analyst relay: backfill failed: <error>` → exit 2 (the relay's
    VALUE is full channel context — a context-less silent start is
    worse than a visible death; the launcher relaunches).
  - `observations, skipped_ids = source.backfill_observations(events)`
    (Part B). Photo-download failures do NOT abort backfill: the
    message maps with `photo_paths=()` and its id lands in
    `skipped_ids`; the relay logs ONE stderr line
    `analyst relay: backfill skipped photo downloads for message ids:
    [<ids>]` (ids only, never a path error text). The chart machinery
    already flags photo-less chart readings honestly downstream.
  - `for result in session.apply(observations): print(delta line)` —
    the initial burst: every backfilled message is new to the session,
    so deltas emit ascending (the session's emission order). NO
    tombstones during backfill (a history snapshot cannot observe
    deletes — pre-session deletions are invisible even on MTProto;
    honest, recorded in the docstring).
- **Poll loop (the 013 mirror)**: `while not stop and (polls is None or
  polls_done < polls)`: `observations, deletions = source.poll()` (the
  024 default 25 s timeout stands — do NOT pass a custom one);
  `MtprotoTransportError` → one stderr line with a UTC timestamp (the
  `run_live` format) + `sleep(backoff)` + backoff doubling
  1→60 s, reset on success; transport errors NEVER exit the loop.
  A successful (non-raising) poll increments `polls_done` — an empty
  batch still counts. On success: **emit tombstones FIRST, then
  deltas** — for each id in `deletions` (wire order, verbatim, NO
  dedup — including ids never buffered: the source's deletion list is
  the wire fact, the 024 docstring's own wording), print
  `{"message_id": <id>, "deleted": true}` (json.dumps,
  ensure_ascii=False, flush=True); then `for result in
  session.apply(observations, deletions): print(serialize line)` (the
  exact `analyst events` serialize shape, flush per line). Tombstones
  are live-ONLY: the export path never emits them.
- **Signals / teardown**: SIGINT/SIGTERM set the stop flag (a poll in
  flight may finish; the 013 semantics); `finally:` calls
  `transport.close()` (idempotent by 025's contract) BEFORE restoring
  the previous signal dispositions. Exit 0 on normal end, `--polls`
  bounds the number of SUCCESSFUL polls (None loops forever).
- **stdout discipline** (013's): ONLY tombstone + delta lines, each
  flushed as it happens; ALL diagnostics to stderr.
- **Reuse, not re-implementation**: `LiveSession` and
  `CachingChartReader` are imported — `CachingChartReader` from
  `analyst.adapters.cli.live` (import only; `live.py` is NOT modified:
  the stat-tuple cache key, the photo-overwrite semantics and the
  module placement are already pinned by 013). `--charts` wiring: the
  `RapidOcrChartReader` lazy import at call time (the events.py/live.py
  pattern); without `--charts` the OCR stack never loads.
  `media_dir` default: `Path(tempfile.mkdtemp(prefix="analyst-relay-media-"))`;
  photos are transient session inputs, never cleaned by us (013).
- **CLI registration** (`src/analyst/adapters/cli/__init__.py`):
  subparser `relay` with `--charts`, `--polls N`, `--media-dir PATH`,
  `--backfill N` (int, default 0 — no backfill, the Bot-API-live
  behavior); `main()` dispatches to `run_relay(...)` BEFORE the
  export_dir-dependent branches (argparse subparsers own this; no
  existing subcommand or dispatch line may change).

## Part B — the backfill seam (additive to `adapters/telegram/mtproto.py`)

- `@runtime_checkable class MtprotoBackfill(Protocol)`: the single
  method `backfill(self, limit: int) -> list[MtprotoNewMessage]` —
  "the transport can serve channel history as ascending neutral
  events". A protocol (not a method on `MtprotoTransport`) so the 024
  contract and its fakes stay valid untouched; the relay gates on
  `isinstance` (presence check only — the runtime_checkable semantics).
- `MtprotoLiveSource.backfill_observations(events: Iterable[MtprotoNewMessage
  | MtprotoEditedMessage]) -> tuple[list[SourceObservation], list[int]]`:
  maps each event through the SAME `_to_observation` mapping table
  (single-sourced; the photo naming `{channel_id}_{message_id}_0.jpg`
  and `normalize_text` reuse), EXCEPT the photo policy: a
  `MtprotoTransportError` raised by `download_photo` during backfill
  does NOT propagate (there is no batch to re-serve — this is a
  snapshot, not the queued live wire); the observation maps with
  `photo_paths=()` and the message id is collected in the returned
  skipped list. There is NO ack interplay: `backfill_observations`
  never calls `transport.ack()` (the live batch contract is untouched
  by backfill). Order in = order out (the transport guarantees
  ascending).
- `poll()` and every other 024 surface stay byte-identical in behavior;
  only ADDITIONS land in this module.

## Part C — `TelethonMtprotoTransport.backfill(limit)` (additive to
`adapters/telegram/telethon_transport.py`)

- Implements the `MtprotoBackfill` Protocol. Runs ON THE LOOP (the
  `_run_on_loop` bridge, operation name `"backfill"`; not connected →
  `MtprotoTransportError("backfill", "not connected")`).
- `messages = await client.get_messages(self._channel_id, limit=limit)`
  — telethon returns NEWEST→OLDEST (verified in the installed 1.46.0);
  the method reverses to ASCENDING message-id order and converts each
  `Message` to `MtprotoNewMessage` with `chat_id = self._channel_id`
  (the channel we asked), `message_id = message.id`, `date =
  message.date` (tz-aware UTC verbatim), `text = message.message or
  ""`, `photo_handle = str(message.id)` if the message carries a photo
  else `None`, `reply_to` via the same reply-header extraction as
  `_convert_message`. `from_name = message.post_author` when a
  non-empty string else `None` — NO sender fetch for backfill
  (resolving N historical senders is N API calls; the name is
  decorative per 024; the difference from the live path's
  post_author → username → first_name chain is recorded in the method
  docstring).
- The history snapshot is the CURRENT revision of each message —
  backfill records are all `MtprotoNewMessage`; edits that happened
  before the relay started are already folded into the snapshot; edits
  after start arrive live. Records are RETURNED directly (never pushed
  into `MtprotoBatchQueue`): applying backfill before the poll loop
  means any live event that queued during the fetch applies AFTER the
  snapshot — the buffer always ends at the newest revision (the
  queue-push alternative could apply an older snapshot revision over a
  live edit; direct-return + apply-first avoids that race; recorded in
  the docstring).
- `connect()`, `close()`, the conversion table, the queue and the
  pyright pragma inventory are otherwise untouched.

## Part D — tests

New `tests/test_relay.py` (fake transport injected via
`transport_factory`; zero network, zero telethon import — importing
`relay.py` must never import telethon; the 013 `test_live.py` fake
style + the 024/025 fakes):

1. Config gate: missing each of the five settings → exit 2, the NAMES
   on stderr; a sentinel-valued `ANALYST_MTPROTO_API_HASH` present
   with others missing → the sentinel NEVER appears in the output (the
   012 redaction test, ported); wrong `ANALYST_SOURCE_MODE` named.
2. Connect failure → exit 2 + `analyst relay: connect failed:` prefix.
3. Backfill: `--backfill 0` never calls it; unsupported transport +
   backfill > 0 → exit 2 with the message; fetch failure → exit 2
   `analyst relay: backfill failed:`; successful backfill → the
   initial delta burst in ascending order; photo-download failure →
   observation with `photo_paths=()`, the id in the stderr skip line,
   the relay continues; backfill applied BEFORE the first poll.
4. Tombstones: a batch with deletions → `{"message_id": N, "deleted":
   true}` lines (exact JSON, ensure_ascii=False) BEFORE the batch's
   delta lines; a never-buffered id still gets its tombstone; wire
   order preserved, no dedup; deletion-only batch → tombstones, no
   deltas; the export/`analyst events` path never emits tombstones
   (already-covered composition untouched — a smoke assert is enough).
5. Loop semantics: transport error → stderr line + backoff 1→2→1 reset
   (a recording `sleep`), the loop NEVER exits; empty batch → no
   output, poll counted; `--polls N` stops after N successful polls;
   the stop flag ends the loop and `transport.close()` is called
   exactly once in `finally` (idempotent); exit 0.
6. CLI registration: `analyst relay --help` via the real console
   script shows the four flags (the 013 verification pattern — this
   group may shell out to the installed script ONLY if the existing
   suite already does; otherwise pin `_build_parser()` directly).

Appended groups in `tests/test_telethon_transport.py` (fake client, the
025 style; existing groups NEVER edited):

7. `backfill` returns ascending records from a newest-first
   `get_messages` fake (reversal pinned); `limit` passed through;
   conversion fields (chat_id = the channel, post_author-or-None,
   photo_handle by id, reply_to, date verbatim); not connected →
   `MtprotoTransportError("backfill", "not connected")`; a
   `get_messages` exception → `MtprotoTransportError` with the
   exception CLASS NAME as reason (the credential-hygiene rule, no
   library text stringified); the queue stays EMPTY after backfill
   (nothing pushed).

Estimated new tests: ≈18–22 (musafir reports the exact count; the
pytest total moves 481 → ≈499–503).

## Acceptance criteria (integrator table)

1. Gates green: `uv run pyright` "0 errors, 0 warnings, 0
   informations" (NO new pyright pragmas anywhere — `relay.py` has no
   telethon import; `src/` keeps exactly the ONE 025 pragma), `uv run
   ruff check .` "All checks passed!", `uv run pytest -q` N passed.
2. ZERO corpus delta, both CLI pins reproduced on the base FIRST and
   byte-identical post-fix: default
   `8f662214fd689b4bf89253e46120646ded2b38f21a78ca229a0bd39a29a1d606`,
   `--charts`
   `43445756c75786220c9543fe4dfc508be2494cd6922e2c7c6c24e5aa46b92711`
   (576 lines each — the 18:20-cycle fresh verification basis).
3. Diff stat EXACTLY: new `src/analyst/adapters/cli/relay.py`, new
   `tests/test_relay.py`, modified `src/analyst/adapters/cli/
   __init__.py` (registration only), modified
   `src/analyst/adapters/telegram/mtproto.py` (Part B additions only),
   modified `src/analyst/adapters/telegram/telethon_transport.py`
   (Part C addition only), modified `tests/test_telethon_transport.py`
   (appends only). `pyproject.toml`/`uv.lock` UNTOUCHED (telethon
   already landed in 025). `cli/live.py`, `bot_api.py`,
   `live_session.py`, `settings.py`, `export_html.py` and every
   corpus-path module UNTOUCHED.
4. No existing test edited (appends only); no network in any new test;
   no telethon import in `test_relay.py`.
5. `analyst live` (Bot API path) behavior unchanged: the 013/025
   contract, the running listener's path.

## Prohibitions (standing + task-specific)

- No changes to `run_live`/`cli/live.py` (import `CachingChartReader`
  from it; do not move or re-implement it); no second history store;
  no persisted state anywhere (the session's buffer is the source
  truth, the 013 rule).
- No delete SEMANTICS: tombstones report the wire fact only — no
  retraction facts, no exit events, no invented records (O28's owed
  ruling stands; surface, never interpret).
- No interactive stdin anywhere; no secrets in the repo; the session
  path is a constructor/env STRING pointing outside the repo; never in
  repr/exceptions/logs (the 024/025 hygiene).
- Master untouched; branch `hermes/task-026-mtproto-relay-cli` from
  origin/hermes/build @ the pushed HEAD of the spec commit; commits
  signed `Musafir (hermes-musafir) <hermes4@users.noreply.github.com>`;
  push via the explicit-URL recipe (no host config). One coherent
  commit; task cap 45–60 minutes; on an approval wall or a spec
  contradiction: `BLOCKED:<reason>` in the report, no workaround.
- No corpus-path changes (profile/ledger/projection/serialize — zero
  corpus delta).

## Deliverable

Branch `hermes/task-026-mtproto-relay-cli` pushed to origin; a delivery
report stating: what was built, the exact new-test count and the last
pytest line verbatim, the zero-delta confirmation (both pins reproduced
on the base and unmoved post-fix), the backfill race note confirmed
(direct-return + apply-first), the pragma inventory (still exactly ONE
in src/), and any deviation from this spec flagged honestly.
