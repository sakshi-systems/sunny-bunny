# Task 012 — Live Telegram receipt, Part A: Bot API transport + observation mapping (product Phase 7)

STATUS: **FINAL** (22:37 driver tick, on the landed 011 HEAD — see
below). Base for musafir's branch: the hermes/build HEAD pushed by
this tick (011 integrated + verified as 1531f6a; verify with `git
ls-remote origin refs/heads/hermes/build` and cut from the same
commit in your own clone).

Product roadmap Phase 7: live Telegram receipt as ANOTHER INPUT
ADAPTER to the same observation/profile/engine/result path
(`.ai-factory/ARCHITECTURE.md` § "What varies": SourceObservation
port; live receipt and the saved-export reader are both input
adapters). Environment configuration supplies channel identity
(`AnalystSettings.source_mode == "telegram"` + `channel_id` — the
seam already exists and is test-protected). No Analyst settings
database, no platform deployment, no gRPC.

Decomposition per the task-size cap: **this task is Part A only** —
the Bot API transport port, the update→observation mapping, settings,
and fake-transport tests. Part B (the live session loop, delta
emission, `analyst live` CLI, real smoke) is task 013 on a spec
written after this lands.

## Part A1 — transport port + Bot API implementation (stdlib only)

- New module `src/analyst/adapters/telegram/bot_api.py`.
- Protocol `TelegramTransport` (typing.Protocol):
  - `get_updates(offset: int | None, timeout: int) -> list[dict]`
    — raw parsed `result` list from Bot API `getUpdates`, in update
    order. `offset=None` means no confirmation yet.
  - `get_file(file_id: str) -> str` — the `file_path` from `getFile`.
  - `download_file(file_path: str) -> bytes` — the raw file bytes
    from `https://api.telegram.org/file/bot<token>/<file_path>`.
- `BotApiTransport(token: str, base_url: str =
  "https://api.telegram.org")` implements it with stdlib
  `urllib.request` only — NO new dependencies (pyproject untouched).
  JSON via `json.loads`; HTTP != 200 or bad JSON → raise
  `TelegramTransportError(RuntimeError)` carrying the status code and
  the API's `description` field when present. `getUpdates` is sent
  with `timeout=` AND an HTTP read timeout of `timeout + 30` (long
  poll: the server holds the connection). No retry logic — error
  handling belongs to the Part B loop.
- The token is NEVER logged, never in an exception message, never in
  `repr` (define a redacting `__repr__` or use a plain class with no
  dataclass repr). It reaches the transport only via constructor
  argument; the CLI (Part B) reads it from the environment.

## Part A2 — update → SourceObservation mapping

- New class `TelegramLiveSource(transport, channel_id: int,
  media_dir: Path)` with `poll(offset: int | None) -> tuple
  [list[SourceObservation], int | None]`: calls `get_updates`,
  converts each applicable update, returns new observations and the
  next offset (`last update_id + 1`; `None` when the result list is
  empty).
- Applicable updates: `channel_post` and `edited_channel_post`
  whose `chat.id == channel_id`. Everything else (message,
  callback_query, my_chat_member, other channels) is skipped —
  silently for foreign kinds, but a post in ANOTHER chat with the
  same update_id still advances the offset (it was consumed).
- Field mapping (each row is a contract; deviations are bugs):
  | SourceObservation | from Bot API channel post |
  |---|---|
  | `message_id` | `post["message_id"]` |
  | `time` | `datetime.fromtimestamp(post["date"], tz=timezone.utc)` — the epoch IS the original time; live mode never converts it (export observations keep their export offset; each source keeps its own original — do not mix sources in one buffer) |
  | `from_name` | `post.get("author_signature")` else `post["from"].get("username")` else `post["from"].get("first_name")` else `None` (channel posts may be anonymous) |
  | `text` | `normalize_text(post.get("text") or post.get("caption") or "")` — a photo post's caption IS its text (export photo messages carry text divs); voice posts have none → `None` (the profile's voice/no-signal classes already handle it) |
  | `photo_paths` | for `post["photo"]` (list of sizes, ascending): take the LAST (largest) size's `file_id` → `get_file` → `download_file` → write to `media_dir / f"{channel_id}_{message_id}_{index}.jpg"` → the ABSOLUTE path string. `download_file` is called at most once per file_id per poll (memo per call). Non-photo media (voice/video/animation) contributes NO photo path |
  | `thumb_paths` | `()` — live mode has no HTML thumbnails (documented difference, not a gap) |
  | `edited` | `True` for `edited_channel_post`, `False` otherwise |
  | `reply_to_message_id` | `post["reply_to_message"]["message_id"]` when present, else `None` |
  | `source_page` | the constant `"telegram_live"` (pinned provenance value; the observations CLI prints it) |
- Text normalization must EXACTLY match the export reader's contract:
  `<br>` → newline semantics arrive as real newlines in Bot API text;
  horizontal whitespace collapsed to single spaces, stripped,
  empty → `None`. Do this by extracting the shared helper
  `normalize_text(raw: str) -> str | None` from
  `export_html.py::_close_text`/`_close_from_name`
  (`_HORIZONTAL_WHITESPACE_RE.sub(" ", raw).strip() or None`) and
  using it in BOTH places — the default export path must stay
  byte-identical (pinned sha below).
- Mapping is TOTAL over applicable updates: every channel post maps
  to one observation, whatever its media. Only update KINDS are
  filtered, never content.
- Deletes: Bot API sends NO event when a channel post is deleted —
  a wire-honesty GAP (record in the module docstring; the export
  reader also cannot see deletes — no behavior invented to paper
  over it).

## Part A3 — settings

- `AnalystSettings` gains `telegram_bot_token: str | None = None`
  (env `ANALYST_TELEGRAM_BOT_TOKEN`).
- Validator: `source_mode == "telegram"` now requires BOTH
  `channel_id` (existing rule) and `telegram_bot_token`. Error
  wording in the existing validator style.
- The token never appears in validation errors (only its absence).

## Part A4 — tests (fake transport, zero network)

- Fake `TelegramTransport` (in-memory update queue + canned files)
  in the test module; NO real HTTP anywhere; no `skipif` gates in
  this task (the real-bot smoke is Part B).
- Coverage (each as its own test):
  1. text post → full field mapping incl. `source_page`,
     UTC time, `edited=False`;
  2. `edited_channel_post` → `edited=True`, same message_id;
  3. photo post: caption → text; largest size downloaded ONCE
     (fake counts calls), file written under `media_dir`,
     absolute path in `photo_paths`; empty `thumb_paths`;
  4. voice post → `text=None`, `photo_paths=()`;
  5. `author_signature` vs `from.username` vs anonymous →
     from_name falls through correctly;
  6. `reply_to_message` present/absent;
  7. foreign update kinds and other-channel posts skipped, offset
     still advances past them; empty result → offset unchanged;
  8. whitespace collapse + empty caption → `None` (normalize_text
     parity, incl. a newline-preserving case);
  9. export parity: one synthetic message built BOTH as a minimal
     HTML export fixture (same shape as `test_export_reader.py`
     fixtures) and as a Bot API update dict → the two
     SourceObservations equal field-by-field except `source_page`
     and `photo_paths` (absolute vs href) — assert those two
     explicitly, all others `==`;
  10. transport error path: HTTP 401 with `description` →
      `TelegramTransportError` (token itself absent from the
      message); malformed JSON → same error type;
  11. settings: telegram mode without token → ValidationError at
      `telegram_bot_token`; with token+channel → loads
      (extend `tests/test_settings.py` in its existing style).
- `tests/test_live_source.py` (new) + `tests/test_settings.py`
  (extended). Run the full suite; keep pyright strict clean.

## Hard contracts / non-goals

- Default path untouched: `analyst events <export_dir>` output
  sha256 stays byte-identical to the pins verified at 011
  integration (NOTES-ocr-composition.md): default (no reader)
  `10bc39327b0ede429d0c9eae420c42aa932e2e2e58298f1936235313ac88b78a`
  AND `--charts`
  `aaf9399a0b71ca8e18939dd91cc773611128cb3546812c2c56f10deae0a7d85b`
  (re-run both on your branch before pushing — the `--charts` run is
  ~9 min; if either differs, the normalize_text extraction changed
  behavior: fix before pushing).
- NO loop, NO CLI command, NO persistence, NO buffer — Part B.
- NO webhook mode, NO MTProto, NO retry/backoff, NO delete
  synthesis, NO new dependencies (stdlib urllib).
- The engine/profile/ledger/projection/serialize are NOT touched
  (module list in the diff: `bot_api.py`, `export_html.py` (helper
  extraction only), `config/settings.py`, tests).
- No clock: polling gates INPUT arrival only; the engine stays a
  pure function of the observation stream (no virtual clock — the
  standing seam rule).

## Integrator checks (manager, at integration)

- Gates: `uv run pyright` (0 errors), `uv run ruff check .`,
  `uv run pytest -q` (quote the last line verbatim).
- Default-path sha re-verified on the integrated HEAD.
- New tests actually present and network-free
  (grep the new test module for `urllib`/`http` imports — expect
  none outside the transport module).
- Mapping table spot-check: one manual update dict → observation
  rendered against the table above.
- Token-absence scan: `git grep -n "telegram_bot_token" src/` shows
  it only as a settings field + constructor parameter name.
