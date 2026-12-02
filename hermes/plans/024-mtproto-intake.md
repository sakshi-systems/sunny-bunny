# Task 024 — O28 part 1: the MTProto intake adapter (typed seam, source, session deletions, settings)

**Status: FINAL (2026-12-02 ~16:30, the 16:24 driver catch-up tick — drafted AND
finalized in one chunk, the 021/022 pattern; nothing in flight, musafir IDLE).**
Base: the pushed HEAD this spec rides (the code tree is 6bcf739 —
`git diff 6bcf739 HEAD -- src tests` = empty, verified this tick; docs-only
commits since). The go is the owner's 16:25 re-order (STATE "Gate re-ordered"):
the O28 MTProto relay is NOW THE ACTIVE BUILD («хочу именно это, сейчас»);
the final verdict moves after the relay.

**This task's distinguishing contract: ZERO corpus delta, ZERO new
dependencies.** The export composition path (profile → ledger → projection →
serialize) is untouched; both CLI pins stay byte-identical. What lands is the
intake ADAPTER LOGIC behind a typed seam — fully tested with fakes — plus the
LiveSession's delete support and the settings surface. No `telethon` import
anywhere in this task; the real Telethon transport, CLI wiring, login and
deploy are task 025 (below), per the 45–60 min task cap.

## Ruling (ORACLE O28 — read ORACLE.md's O28 entry first)

- The PRODUCTION intake for the real channel is a userbot relay: a
  self-hosted MTProto client (pure Python, Telethon-class, no external
  binaries — the same constraint as the OCR stack), subscribed to «Traders
  team by Mozart» as an ordinary subscriber, feeding the engine in real time.
- Architecturally a THIRD input adapter behind the existing observation
  contract (export reader, Bot API live, MTProto live) — same observation
  shape, selected at composition; the core does not change.
- Gains: DELETES become observable (a user client receives channel-message
  deletion events), and there is no 24-hour update window.
- When the relay lands, a NEW oracle ruling is owed: what a DELETED deal
  message MEANS for the deal. Until that ruling: the engine performs the
  MECHANICAL truth only — remove the observation, recompute, surface the
  deletion id — and invents NO semantics (no retraction facts, no exit
  events, no wire records for deleted messages).
- Relay credentials (api_id/api_hash + a dedicated account session) come
  from the owner when task 025's deploy starts; secrets never enter the repo.

## Measured facts (this tick, tree 6bcf739)

1. **The existing seams this adapter parallels** (read before writing):
   - `src/analyst/adapters/telegram/bot_api.py` — `TelegramTransport`
     Protocol (`get_updates`/`get_file`/`download_file`),
     `TelegramLiveSource.poll(offset) -> (observations, next_offset)`,
     `SOURCE_PAGE = "telegram_live"`, the fail-fast transport +
     offset-advances-only-on-success retry semantics, the photo naming
     `media_dir / f"{channel_id}_{message_id}_0.jpg"`, `normalize_text`
     imported from `export_html` (the shared text normalizer).
   - `src/analyst/app/live_session.py` — `LiveSession.apply(observations)`
     buffer/recompute/delta; the docstring's deletes-unobservable honesty
     note (Bot API limit).
   - `src/analyst/config/settings.py` — `source_mode: Literal["export",
     "telegram"]`, the `require_telegram_settings` model validator
     (plain ValueError messages naming ANALYST_* env names only — never
     echoing values).
   - `tests/test_live_source.py` — the FakeTransport in-memory style
     (zero network), `_post`/`_update` factories; `tests/test_live.py` —
     the 013 LiveSession factories; `tests/test_settings.py`.
2. **Dependency resolution probe (for 025, recorded here for provenance)**:
   `uv pip install --dry-run telethon` resolves **telethon==1.46.0**
   (+ pyaes 1.6.1, pyasn1 0.6.5, rsa 4.9.1) under this project's Python.
   024 itself adds NOTHING to pyproject.
3. **Current standing pins** (the zero-delta anchors):
   default `8f662214fd689b4bf89253e46120646ded2b38f21a78ca229a0bd39a29a1d606`,
   `--charts`
   `43445756c75786220c9543fe4dfc508be2494cd6922e2c7c6c24e5aa46b92711`
   (both reproduced byte-identical on this tree by the 09:32 tick, 576
   lines each). Gates on this tree: pyright "0 errors, 0 warnings, 0
   informations", ruff "All checks passed!", pytest "443 passed in 20.90s".

## The change

### Part A — `src/analyst/adapters/telegram/mtproto.py` (new module)

The neutral event model — THE contract task 025's Telethon wrapper builds
against; 024 owns it:

```python
@dataclass(frozen=True)
class MtprotoNewMessage:
    chat_id: int
    message_id: int
    date: datetime            # tz-aware UTC, never converted
    from_name: str | None
    text: str                 # raw text; normalized at mapping
    photo_handle: str | None  # opaque transport-scoped media id
    reply_to_message_id: int | None

@dataclass(frozen=True)
class MtprotoEditedMessage:   # same fields as MtprotoNewMessage

@dataclass(frozen=True)
class MtprotoDeletedMessages:
    chat_id: int | None       # None = unattributable (private-box delete)
    message_ids: tuple[int, ...]

MtprotoEvent = MtprotoNewMessage | MtprotoEditedMessage | MtprotoDeletedMessages
```

`MtprotoTransportError(RuntimeError)` — mirrors `TelegramTransportError`:
message names the failed operation and a short reason; NEVER contains
api_id/api_hash/session values (they are 025's credentials; the class is
credential-free now).

The transport seam (the Protocol the 025 Telethon wrapper will implement;
tests implement fakes):

```python
class MtprotoTransport(Protocol):
    def poll_events(self, timeout: float) -> list[MtprotoEvent]: ...
    def download_photo(self, handle: str) -> bytes: ...
    def ack(self) -> None: ...
```

**Delivery contract (the 012 offset-advance analogue — pin it in the
docstrings and tests):** `poll_events(timeout)` waits up to `timeout`
seconds for the FIRST event, then returns every currently queued event as
one batch; an un-acked batch is re-served VERBATIM on the next call;
`ack()` marks the batch delivered. The SOURCE calls `ack()` only after the
whole batch mapped without error — a photo-download failure propagates out
of `poll()`, `ack()` was never called, and the next poll re-serves the same
batch: nothing observed is lost, nothing is half-applied (observations are
built fresh per poll; the LiveSession buffer is only mutated by the CLI
layer AFTER a successful poll).

`MtprotoBatchQueue` — the shared, TESTED implementation of that contract
(025's wrapper uses it as-is, so no untested queue logic ships then):

```python
class MtprotoBatchQueue:  # thread-safe: push from the relay thread,
                          # serve/ack from the polling thread
    def push(self, event: MtprotoEvent) -> None: ...
    def serve(self, timeout: float) -> list[MtprotoEvent]: ...
    def ack(self) -> None: ...
```

`serve` semantics: pending batch non-empty → return it immediately without
waiting; empty → wait ≤ timeout for the first push, then drain; timeout
with nothing → `[]`. `ack` drops the served batch (the next `serve` waits
for new events).

`MtprotoLiveSource` — the adapter itself:

```python
SOURCE_PAGE = "telegram_mtproto"
MTPROTO_POLL_TIMEOUT = 25.0

class MtprotoLiveSource:
    def __init__(self, transport: MtprotoTransport,
                 channel_id: int, media_dir: Path) -> None: ...
    def poll(self, timeout: float = MTPROTO_POLL_TIMEOUT
             ) -> tuple[list[SourceObservation], list[int]]: ...
```

`poll` maps one batch: `MtprotoNewMessage`/`MtprotoEditedMessage` with
`chat_id == channel_id` → `SourceObservation` (field table below);
`MtprotoDeletedMessages` with `chat_id == channel_id` → its ids appended to
the deletions list; every other event (foreign chat, `chat_id is None`
deletes) is skipped — an unattributable delete is honestly dropped, never
guessed onto the channel (docstring records why: channel deletions carry
the channel id on the MTProto wire; box deletions without one are private
chat noise). `thumb_paths` is always `()` (012's decision — thumbnails are
an export artifact). On full success: `transport.ack()`, then return.

Mapping table (mirror of 012's, pinned by tests):

| SourceObservation | from | rule |
|---|---|---|
| message_id | event.message_id | verbatim |
| time | event.date | tz-aware UTC, never converted; docstring keeps the 012 note: mtproto and Bot API times are UTC, export observations keep their exported offsets — never mix sources in one buffer |
| from_name | event.from_name | verbatim (the post_author → username → first_name resolution is 025's telethon-side conversion; the neutral field is final) |
| text | event.text | `normalize_text(event.text)` — the SAME shared helper 012 uses |
| photo_paths | event.photo_handle | handle is not None → `transport.download_photo(handle)` → save `media_dir / f"{channel_id}_{message_id}_0.jpg"` (012 naming) → `(str(path.resolve()),)`; handle None → `()`; download failure RAISES (no ack — see the delivery contract) |
| edited | event kind | `MtprotoEditedMessage` → True, `MtprotoNewMessage` → False |
| reply_to_message_id | event.reply_to_message_id | verbatim |
| source_page | — | `"telegram_mtproto"` |

### Part B — `src/analyst/app/live_session.py`: deletions

`apply` gains a defaulted parameter (the 013 Bot API call sites are
unchanged — pure addition):

```python
def apply(self, observations: Iterable[SourceObservation],
          deletions: Iterable[int] = ()) -> tuple[MessageResult, ...]:
```

Semantics: `if not incoming and not removed: return ()` (idle polls stay
cheap — the existing behavior). Ingest observations (replace per id, as
today); for each deleted id: `self._buffer.pop(id, None)` and
`self._emitted.pop(id, None)`; then the SAME full recompute + delta as
today. The deleted id itself yields no result and no delta line — its
disappearance from the stream IS the delta; making the removal EXPLICIT in
the live output (the tombstone line) is task 025's CLI contract. Invariant
extended: after every recompute `_emitted` keys == `_buffer` keys
(deletions included; a deletion of an id never buffered is a no-op — the
session honestly ignores what it never saw, and the source's deletion list
still surfaces the wire fact).

Docstring: extend the honesty note — deletes are now OBSERVABLE on the
MTProto wire (O28); the session performs the mechanical removal and
recompute only; WHAT a deleted deal message MEANS is a pending oracle
ruling (O28's own note) — no retraction facts, no invented events, ever.

### Part C — `src/analyst/config/settings.py`: the mtproto surface

```python
source_mode: Literal["export", "telegram", "mtproto"] = "export"
mtproto_api_id: int | None = None
mtproto_api_hash: str | None = None
mtproto_session: str | None = None
```

Validator branch (mode == "mtproto"): require `channel_id`,
`mtproto_api_id`, `mtproto_api_hash`, `mtproto_session` — plain ValueError
messages naming the ANALYST_* env var names ONLY (the 012 no-value-echo
rule; env names: ANALYST_CHANNEL_ID, ANALYST_MTPROTO_API_ID,
ANALYST_MTPROTO_API_HASH, ANALYST_MTPROTO_SESSION). The session path is a
settings STRING; it points OUTSIDE the repo (deploy recipe, 025) — the
session file is a secret-bearing artifact and never enters the repository.
The CLI gate function (`_missing_setting_names`) is NOT touched — CLI
wiring is 025.

### Part D — tests

`tests/test_mtproto_source.py` (new; the test_live_source.py style — a
`FakeMtprotoTransport` implementing the delivery contract in-memory, zero
network, no telethon import anywhere):

1. New-message mapping, field-by-field (id, UTC time, from_name,
   normalize_text-collapsed text, reply_to, source_page, edited=False).
2. Edited event → `edited=True`.
3. Foreign-chat new/edited → skipped, no observation.
4. `photo_handle=None` → `photo_paths == ()`.
5. Photo: download → saved under media_dir as
   `f"{channel_id}_{message_id}_0.jpg"`, absolute resolved path, bytes
   verbatim.
6. The retry contract: fake's `download_photo` raises
   `MtprotoTransportError` → `poll()` propagates it, `ack()` NOT called;
   fake then serves bytes; the NEXT `poll()` re-serves the SAME batch and
   succeeds (assert the observation arrives and ack count == 1 total).
7. Deletions: watched-channel `MtprotoDeletedMessages` → ids returned, no
   observation; foreign-chat and `chat_id=None` deletes → skipped.
8. Mixed batch (new + edited + delete) → both return lists, order
   preserved.
9. Empty batch (timeout, nothing queued) → `([], [])`, ack still called
   once (an empty poll is a successful poll).
10. Cross-wire parity vs the Bot API seam: the same logical message built
    as equivalent fake inputs on BOTH seams maps to IDENTICAL observations
    except `source_page` (pins the neutral-field contract against 012's
    mapping — construct the Bot API side with its own fake transport).
11. `MtprotoBatchQueue` units: push/serve/ack; un-acked re-serve verbatim;
    serve-then-ack-then-wait; timeout → `[]`; a push from another thread is
    served (thread-safety).

`tests/test_live.py` (APPEND only — the existing 013 tests untouched):

12. Delete removes the buffered id: its result is gone from a subsequent
    apply's output, `_emitted` keys == `_buffer` keys.
13. A deletion that changes ANOTHER message's result → that message
    re-emits (use the 013 fixtures' grammar: e.g. delete a deal's
    announcement and assert the later message's serialized result changed
    and re-emitted).
14. A deletion with no downstream change → delta `()` (the recompute ran;
    nothing re-emitted).
15. Unknown-id deletion → `()` and no error (no-op).
16. Deletions-only poll (no observations) still recomputes.

`tests/test_settings.py` (APPEND only):

17. mtproto mode missing each required var → ValidationError whose message
    names the ANALYST_* env var and does NOT echo provided values (plant a
    sentinel value, assert its absence from the message).
18. mtproto mode with all four set → valid; the export default and the
    telegram branch behave exactly as before (the existing tests are the
    regression proof — untouched).

Expected: 443 → **≈461 passed** (≈18 new tests; merge adjacent cases if
cleaner, but EVERY behavior listed above must be pinned; quote the final
count and the last pytest line verbatim in the delivery report).

## Verification contract (the integrator re-runs all of it)

1. Zero corpus delta: BOTH pins reproduced byte-identical FIRST on the
   base, then byte-identical UNMOVED post-fix (default
   `8f662214…`, `--charts` `43445756…`; the 022 zero-delta pattern —
   the composition path is untouched, so the pins not moving is the
   acceptance proof).
2. `git diff --stat` vs base EXACTLY: `src/analyst/adapters/telegram/
   mtproto.py` (new), `src/analyst/app/live_session.py`,
   `src/analyst/config/settings.py`, `tests/test_mtproto_source.py` (new),
   `tests/test_live.py`, `tests/test_settings.py`. NOTHING else;
   `pyproject.toml` and `uv.lock` UNTOUCHED (no telethon in 024).
3. No telethon import anywhere under `src/` (`grep -rn 'import telethon'
   src/` empty); no network in any test.
4. Gates: pyright "0 errors, 0 warnings, 0 informations", ruff "All
   checks passed!", pytest N passed.
5. `analyst live` (Bot API path) unchanged: `run_live` signature and
   behavior untouched; its config gate untouched.

## NOT in scope (task 025 — spec on the landed-024 HEAD)

- `TelethonMtprotoTransport` implementing the seam: telethon==1.46.0 via
  `uv add telethon` (resolution recorded above), event handlers for
  NewMessage/MessageEdited/MessageDeleted converting telethon objects →
  the neutral events (post_author → username → first_name chain), the
  daemon-thread asyncio bridge feeding `MtprotoBatchQueue`,
  `download_photo` via `download_media(file=bytes)`, `connect()` with an
  injectable interactive-login callback, `close()`.
- CLI wiring: `analyst live` source_mode=mtproto branch (or a `relay`
  subcommand — decided in 025's spec), the delete tombstone line
  (`{"message_id": N, "deleted": true}` — a live-only line shape, export
  path untouched), backfill from channel history (no 24 h window), the
  config-gate extension, pyright-strict strategy for telethon's typing
  (narrow seam + narrowest pragmas, recorded).
- The real deploy/login: owner provides api_id/api_hash + the one-time
  code then; session file outside the repo. The delete-semantics oracle
  ruling is surfaced to the owner at the relay's acceptance (O28's note).

## Prohibitions (standing + task-specific)

- No telethon, no new dependencies, no pyproject/lock changes, no network.
- No CLI wiring, no login flow, no session-file or config writes.
- No delete SEMANTICS invented: no retraction/exit facts, no wire events,
  no tombstone lines in 024 — the source reports ids; the session removes
  and recomputes; that is all (the ruling is owed).
- No second history: the buffer/emitted stay transient in-memory only.
- No changes to profile/ledger/projection/serialize (zero corpus delta).
- Master untouched; branch `hermes/task-024-mtproto-intake` from the
  pushed HEAD; commits signed `Musafir (hermes-musafir)
  <hermes4@users.noreply.github.com>`; push via the explicit-URL recipe
  (no host config). Existing tests are APPENDED to, never edited.

## Deliverable

Branch `hermes/task-024-mtproto-intake` pushed to origin; a delivery
report stating: what was built, the exact new-test count and the last
pytest line verbatim, the zero-delta confirmation (both pins reproduced
on the base and unmoved post-fix), and any deviation from this spec
flagged honestly.
