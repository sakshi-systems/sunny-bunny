# Task 028 — relay exit code 3 ("login required") + per-line flush hardening

Owner's ops requirement (2026-12-03, before the service install): a
lost/revoked session must STOP the service — never retry against
Telegram every 10 s. Exit 3 is the service's stop signal; the unit
already carries `RestartPreventExitStatus=3`.

## Part A — exit code 3 for "login required"

Today `analyst relay` maps EVERY connect failure to exit 2 (the 026
contract: "a transport error (including the 025 `login required`
reason) is one stderr line and exit 2"). Split it:

- connect failure with the transport reason **"login required"** →
  one stderr line (same discipline: names, no secrets) + **exit 3**
- every other connect/config/backfill failure → exit 2 (unchanged)

Implementation freedom (subclass, reason constant, or reason check
at the CLI boundary — the seam's contract stays: the transport
raises `MtprotoTransportError` naming the operation and a short
reason; the CLI classifies). The docstring's exit-code table and
the runbook gain the 3 row: exit 3 = unauthorized session — the
service stops itself, the owner re-authorizes; nothing else may act.

## Part B — flush hardening (verify, strengthen, test)

The unit runs with PYTHONUNBUFFERED=1, but the CODE must not depend
on it: every stdout line (tombstone + delta) and every raw-log line
must be flushed at the moment it is written — a SIGKILL between
lines may lose the line being formed, never the lines already
emitted. If 026/027 already flush per line (the 026 docstring
claims "each flushed as it happens"), ADD the test that pins it
(fake stdout capture without PYTHONUNBUFFERED, assert the line is
visible immediately); if any path buffers, fix it.

## Tests (the 026 fake-transport style)

- fake transport raising "login required" at connect → SystemExit
  code 3, the one stderr line, no stdout lines, no raw-log lines
- fake transport raising another connect error → exit 2 (the 026
  behavior pinned)
- a full poll cycle with lines written → every line visible without
  PYTHONUNBUFFERED (flush pinned)
- gates: `uv run pyright`, `uv run ruff check .`, `uv run pytest`;
  both corpus pins byte-identical (zero corpus delta)

## Deployment note (manager side)

After integration: bump the deploy pin, signal "деплой поднят".
The unit already has RestartPreventExitStatus=3.
