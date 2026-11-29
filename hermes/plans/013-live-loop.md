# Task 013 — Live Telegram receipt, Part B: session loop, delta emission, `analyst live` CLI (product Phase 7)

STATUS: **FINAL** (23:40 driver tick, on the landed 012 HEAD). Base
for musafir's branch: the hermes/build HEAD pushed by this tick
(verify with `git ls-remote origin refs/heads/hermes/build` and cut
from the same commit in your own clone) — that commit carries this
spec and the 012 integration (musafir's 42d425d cherry-picked linear
as 8aa7175). The landed 012 API matches every assumption this spec
made — verified at integration: module
`src/analyst/adapters/telegram/bot_api.py`;
`TelegramLiveSource(transport, channel_id, media_dir)` with
`poll(offset) -> tuple[list[SourceObservation], int | None]`;
`TelegramTransportError` in the same module; fixed `LONG_POLL_TIMEOUT
= 25` (do NOT change it — B2); `normalize_text` imported from
`export_html` (already shared); the `events.py` composition call
shapes exactly as Part B1 §3 quotes. Both output sha pins re-verified
on 8aa7175: default `10bc3932…` and `--charts` `aaf9399a…`,
byte-identical (576 lines each).

Context: product roadmap Phase 7 — live receipt as ANOTHER INPUT ADAPTER
to the same observation/profile/engine/result path
(`.ai-factory/ARCHITECTURE.md` § "What varies"). Part A (task 012) =
transport port, update→observation mapping, settings, fake-transport
tests. **This task is Part B**: the live session, delta emission, the
`analyst live` CLI, and the owner-gated real-smoke procedure. Roadmap
wording honored: "Live processing carries transient deal context and
preserves source timestamps and relationships" — the transient context
is the session buffer below, nothing persisted.

## Part B1 — `LiveSession` (new package `src/analyst/app/`)

- New `src/analyst/app/__init__.py` (empty, like the other packages) and
  `src/analyst/app/live_session.py`. Placement per the architecture
  folder outline: `app/` = "observation flow and environment-driven
  composition". Adapters stay at the edge; this module composes them.
- `class LiveSession` with constructor
  `__init__(self, chart_reader: ChartReader | None = None)` — the reader
  is session-fixed (constructed once by the CLI, injected here; tests
  inject fakes).
- Session state (all transient, in-memory only):
  - `_buffer: dict[int, SourceObservation]` — the LATEST revision per
    message id. An `edited_channel_post` (same `message_id`, `edited
    =True`, new text/photo) REPLACES the earlier entry: the revision
    supersedes, exactly as an export taken later would show that
    message once, in its final edited state.
  - `_emitted: dict[int, dict[str, JsonValue]]` — the last serialized
    result per message id, used ONLY as the delta-comparison basis
    (honesty note below).
- `def apply(self, observations: Iterable[SourceObservation]) ->
  tuple[MessageResult, ...]`:
  1. Empty input → return `()` WITHOUT recompute (idle polls stay
     cheap).
  2. Ingest: each observation replaces `_buffer[message_id]`.
  3. Recompute the whole composition over the buffer in SOURCE ORDER —
     `ordered = [self._buffer[k] for k in sorted(self._buffer)]`
     (ascending message_id = export order; out-of-order arrivals sort
     into place) — then `TradersTeamTextProfile().parse_all(ordered,
     chart_reader=self._chart_reader)` → `DealLedger.build(facts)` →
     `project(ordered, facts, ledger)`. Identical call shapes to
     `adapters/cli/events.py` — the same path, another adapter.
  4. Serialize every result; the DELTA = results whose `message_id` is
     new or whose serialized dict `!=` the stored one (deep equality).
     Replace `_emitted` wholesale with the current full mapping.
  5. Return the delta results in ascending `message_id` order.
- Invariants (tested): one result per buffer entry (the projection's
  one-record-per-observation contract ⇒ `_emitted` keys == `_buffer`
  keys after every recompute); emission order = source order.
- **Honesty note — no second history** (the standing rule): `_emitted`
  is transient delta-detection state, never persisted, never a
  reconstruction source. Reconstruction stays what it is: recompute
  over the observations (the buffer IS the session's source truth). A
  restart carries nothing over: a fresh session sees only what Bot API
  still delivers (its ~24 h update window) — deal context before
  session start is invisible to it. That live-boundary fact is recorded
  here and in the CLI docstring, not papered over. Deletes stay
  unobservable (012's wire-honesty gap: Bot API sends no delete events).
- Why recompute-all instead of incremental engine state: the engine is
  a pure function of the observation stream (the standing seam rule —
  no virtual clock, no stateful engine). Buffer growth is this
  channel's message volume; the profile/ledger/projection pass is
  seconds-scale without OCR, and Part B2's cache bounds OCR to
  new/changed photos.

## Part B2 — `analyst live` CLI (`src/analyst/adapters/cli/live.py` + registration in `adapters/cli/__init__.py`)

- Command: `analyst live [--charts] [--polls N] [--media-dir PATH]`.
  No `--limit` (meaningless for a delta stream), no `--poll-timeout`
  (long polling returns as soon as an update arrives; the source's
  fixed long-poll behavior from 012 stands — do NOT change its poll
  signature for this task; if a timeout knob is ever needed it is a
  separate decision).
- Startup, in order:
  1. `AnalystSettings()` from the environment. `source_mode !=
     "telegram"` or a validation error (missing `channel_id` /
     `telegram_bot_token` — the 012 validator) → one clear stderr
     message naming the missing env vars (the token's ABSENCE is
     named, never its value) → exit code 2. CONSTRUCT the message
     from the missing field names — NEVER print
     `str(ValidationError)` raw: pydantic's error context echoes the
     parsed input dict, which carries the token VALUE when some other
     field is the one missing (finding from the 012 verification,
     JOURNAL 23:40).
  2. `BotApiTransport(token)` → `TelegramLiveSource(transport,
     channel_id, media_dir)`.
  3. `media_dir`: `--media-dir` or `tempfile.mkdtemp(prefix=
     "analyst-live-media-")` (photos are transient session inputs;
     never cleaned by us, never persisted).
  4. Chart reader only with `--charts`:
     `CachingChartReader(RapidOcrChartReader())` — live photo paths are
     ABSOLUTE, so the export-relative `PathResolvingChartReader` is NOT
     used here. Without `--charts` the reader is `None` and the OCR
     stack never loads (import at call time, the `events.py` pattern).
- `CachingChartReader` (defined in this CLI module — a composition-
  boundary concern, the `PathResolvingChartReader` placement pattern):
  wraps a `ChartReader`; `read_chart(image_path)` keys the cache on
  `(path, st_mtime_ns, st_size)` from `os.stat` — an edited post's
  re-downloaded photo OVERWRITES the same path, the stat changes, the
  cache misses, the inner reader re-reads (a stale reading is never
  served after the file changed). A path that does not stat passes
  through uncached (the inner reader's graceful empty reading stands;
  the wrapper never raises and never invents a path). Cache lifetime =
  the session. Document in the class docstring why the key is not the
  bare path.
- Loop:
  ```
  offset = None; polls_done = 0; backoff = 1
  while --polls is None or polls_done < --polls:
      try:
          obs, nxt = source.poll(offset)        # 012 contract
      except TelegramTransportError as e:
          print ISO timestamp + error to stderr; sleep(backoff);
          backoff = min(backoff * 2, 60); continue
      backoff = 1; polls_done += 1
      offset = nxt if nxt is not None else offset
      for result in session.apply(obs):
          print(json.dumps(serialize(result), ensure_ascii=False), flush=True)
  ```
  `flush=True` is REQUIRED (a pipe must see each delta as it happens).
  The sleep callable is a `run_live` parameter (default `time.sleep`)
  so tests inject a no-op recorder — no real sleeping in the suite.
- Termination: `--polls N` stops after N successful poll calls;
  SIGINT and SIGTERM → clean exit 0 (install handlers; the current
  poll may finish or be interrupted — either is acceptable, stdout
  stays line-consistent). Exit codes: 0 normal end; 2 configuration
  errors; transport errors NEVER exit the loop (backoff, the 012 rule
  that retry belongs here).
- stdout carries ONLY the delta JSON lines — the exact `serialize`
  shape of `analyst events`, nothing added, nothing reformatted.
  Diagnostics go to stderr.
- Docs: the CLI module docstring states the live-boundary facts (24 h
  Bot API window bounds a fresh session's context; no delete events;
  photos transient under `--media-dir`/temp; edits re-emit).

## Part B3 — tests (`tests/test_live.py`; fake transport + fake reader, zero network)

Each numbered group its own test, no `skipif` gates (the real smoke is
the owner-gated procedure, not a test):

1. Delta emission over waves: `LiveSession.apply` wave 1 (k synthetic
   observations from the corpus grammar — reuse the existing synthetic
   message fixtures' style from `test_text_profile.py` /
   `test_deal_engine.py`) emits k results; wave 2 adds one message →
   exactly one line; no unchanged result is ever re-emitted.
2. Edit supersedes: an edit (same `message_id`, new text, `edited=True`)
   re-emits exactly that message's new result; the buffer holds ONE
   entry for the id.
3. Downstream propagation: an edit that changes a fact a LATER
   message's projection depends on re-emits BOTH lines (deep-diff
   honesty, not just the edited id) — e.g. editing an earlier take
   message changes the remaining share a later exit's percent is
   computed from (pick a concrete grammar pair that actually does
   this; if the cheapest genuine case is another dependency, use it
   and name it in the test docstring).
4. Out-of-order arrival: a higher `message_id` arriving before a lower
   one still yields results in ascending `message_id` order.
5. Invariant: after every recompute, one result per buffer entry
   (`_emitted` keys == `_buffer` keys); one-of no_signal/events
   preserved (reuse the existing one-of assertion style).
6. Export parity end-to-end (the "same path, another adapter"
   property, executable): one small synthetic export fixture (3–5
   messages, real grammar, UTC times) AND the equivalent Bot API update
   sequence → the live session's FINAL emission set equals
   `analyst events` on the export, per `message_id`, field-for-field,
   EXCEPT `source_page` (assert it differs explicitly; all else `==`).
   (No charts in this test — reader `None` both sides.)
7. CLI loop with a fake transport (monkeypatched construction or
   injected factory — keep `run_live` parameterized the `run_events`
   way): scripted update sequence across polls → stdout lines match
   the session deltas exactly; `--polls 2` terminates after two
   successful polls, exit 0.
8. Backoff: transport raising `TelegramTransportError` twice then
   succeeding → two stderr lines, injected sleep recorded with the
   1,2,1 schedule, stdout untouched, loop continues; sleep call count
   asserted.
9. Configuration gate: env without the token (or with
   `source_mode != telegram`) → exit 2, stderr names the missing vars,
   stdout empty, and the token VALUE never appears anywhere in output
   (scan captured streams for it).
10. Photo cache: fake counting reader; `--charts` live session over
    two polls with an unchanged photo → ONE `read_chart` call; after
    the file is overwritten (edit re-download, new mtime/size) → a
    second call (fresh reading, not the cached one).

## Hard contracts / non-goals

- Default path untouched: BOTH output sha pins from 011 integration
  (NOTES-ocr-composition.md) must hold on the branch before push —
  default `10bc39327b0ede429d0c9eae420c42aa932e2e2e58298f1936235313ac88b78a`,
  `--charts`
  `aaf9399a0b71ca8e18939dd91cc773611128cb3546812c2c56f10deae0a7d85b`
  (the `--charts` run is ~9 min).
- Module diff limited to: `src/analyst/app/` (new), `src/analyst/
  adapters/cli/live.py` (new), `src/analyst/adapters/cli/__init__.py`
  (registration), `tests/test_live.py` (new). `serialize.py`,
  `events.py`, `observations.py`, `export_html.py`, the profile, the
  engine, the projection and `bot_api.py` are NOT touched — if the
  landed 012 API forces an adaptation, record it in the response and
  keep it minimal (prefer constructor parameters over signature
  changes).
- NO new dependencies (stdlib only). NO persistence of any kind, NO
  virtual clock (polling gates INPUT arrival only), NO webhook mode,
  NO MTProto, NO delete synthesis, NO retry logic inside the transport
  (the loop owns backoff — the 012 rule).
- Real smoke = owner-gated procedure (below), NOT an automated test.

## Real smoke procedure (owner actions pending — flagged in STATE)

Owner provides: `ANALYST_TELEGRAM_BOT_TOKEN` in the env (never the
repo) for a bot added as ADMIN to an owner-controlled TEST channel
(the real Traders channel is the author's). Then:

```
ANALYST_SOURCE_MODE=telegram ANALYST_CHANNEL_ID=-100… \
ANALYST_TELEGRAM_BOT_TOKEN=… analyst live --charts
```

post a corpus-like 📌 message to the test channel → its JSON line
appears on stdout within one poll; edit it → the updated line
re-emits. This runs at the next owner touchpoint once the token
exists; until then the fake-transport suite is the delivery evidence.

## Integrator checks (manager, at integration)

- Gates: `uv run pyright` (0 errors), `uv run ruff check .`,
  `uv run pytest -q` (quote the last line verbatim).
- Both sha pins re-verified on the integrated HEAD.
- Module diff audit against the list above.
- Grep `tests/test_live.py` for network imports (`urllib`, `http`,
  `socket`) — expect none.
- Run the parity test group mentally against a manual case: one
  message, export vs live, field-for-field.
- Smoke readiness check: `analyst live --polls 1` against a fake
  transport is covered by the suite; the real smoke stays a named
  pending owner action in STATE until the token exists.
