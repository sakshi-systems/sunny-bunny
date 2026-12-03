# Task 027 — relay raw log + idempotent restarts (production service, O28)

Owner's standing rule 2026-12-03: the relay is a PRODUCTION systemd
service, not a mission job. Two gaps in today's `analyst relay` (026)
block that; both are this task.

## Gap 1 — the raw log (the point of the service)

Every message of the watched channel must be logged RAW, as it came,
next to the engine's events: id, date, text verbatim, edits,
deletions, media file path. Today the relay prints only tombstone +
delta lines (events); raw observations are not logged anywhere.

**Implement:** `analyst relay --raw-log PATH` (default: no raw log —
the 026 behavior is unchanged when the flag is absent).

- One JSON line per OBSERVED message (new or edited), appended,
  flushed immediately, shape:
  `{"message_id": N, "date": ISO-8601, "text": "...", "from": "...",
  "edited": true|false, "media": "/abs/path.jpg"|"", "source_page":
  "telegram_mtproto"}`
  — the observation's own fields, verbatim (from
  SourceObservation); text never transformed, from as resolved,
  media the absolute path the photo was saved to (empty string when
  none). Backfilled messages raw-log the same way (they are
  observations too).
- Deletions: one line per deleted id (wire order, no dedup — the
  tombstone contract): `{"message_id": N, "deleted": true, "date":
  ISO-8601}` (date = the deletion event's observation date).
- Stderr diagnostics unchanged (ids only); stdout discipline
  unchanged (tombstones + deltas only — the raw log is a FILE, never
  stdout).

## Gap 2 — restart idempotency (no re-emit across restarts)

Today `--backfill N` re-emits the N most recent messages as delta
lines on EVERY start (026's own docstring: "every backfilled message
is new to the session"). A production service restarting on crash/
reboot/deploy must not duplicate output.

**Implement:** at startup, when the raw log exists, load the set of
already-logged message ids (the raw log IS the seen-store — the
owner's rule: events are derived and recomputable, the raw log is the
truth). Backfill then:

- still feeds every backfilled observation into the live session's
  buffer (the engine's context must be rebuilt — deltas of LATER
  messages depend on it), BUT
- emits NO delta line for a NEW-message observation whose
  message_id is already in the seen set (edits are NOT skipped — an
  edit is a new wire event; deletions never skipped).

Live polls: Telethon's session update-state already prevents
redelivery after restart — no change there.

**Outcome:** first run with `--backfill 200` seeds context and logs
it; every later restart backfills the same window into the buffer but
emits zero duplicate deltas.

## Tests (the 012/013/026 fake-transport style)

- raw-log lines: field-by-field shape for new/edited/backfilled
  messages; media path; text verbatim (unicode kept); no raw lines on
  stdout.
- restart idempotency: same fake transport fed twice (fresh relay
  instances, same raw-log path) — second run's backfill emits no
  duplicate delta lines; an edit arriving after the restart DOES
  emit; a deletion after the restart tombstones (both raw + event).
- flag absent → byte-identical 026 behavior (no raw log file, same
  stdout).
- gates: `uv run pyright`, `uv run ruff check .`, `uv run pytest`;
  both corpus pins byte-identical (zero corpus delta — the relay
  never touches the export path).

## Deployment (manager side, after integration)

Deploy checkout `/home/hermes4/services/analyst-relay` pinned to the
integrated commit; env file `.secrets/analyst-relay.env`; unit
`analyst-relay.service` (already written, references `--raw-log` —
the service starts only after this task lands).
