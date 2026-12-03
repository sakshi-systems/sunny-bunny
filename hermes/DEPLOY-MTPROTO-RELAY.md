# MTProto relay — PRODUCTION deploy & ops runbook (O28, owner's standing rule 2026-12-03)

Manager doc. The relay is a PRODUCTION SERVICE, not a mission job:
it must run on its own, survive reboots and crashes, and keep running
no matter what happens in the agent chat. An owner's "stop" in chat
stops agent work (loops, crons, driver, builds) — it NEVER stops the
relay. Only an explicit "stop the relay" from the owner stops it.

## What the relay is

`analyst relay` = the production intake for the real channel (O28): a
self-hosted MTProto userbot session subscribed to the channel, feeding
the SAME engine the export and Bot API paths feed. Gains over the Bot
API forward workaround: direct feed (no owner forwards), DELETES
observable (tombstone lines), no 24 h window (backfill), edit
re-projection live.

## Where everything lives

- Deploy checkout: `/home/hermes4/services/analyst-relay` — a
  separate clone, detached-pinned to an exact commit. NEVER run the
  service from the working clone `~/projects/testlab` (branch work
  must not touch running code). NOTE: origin `main` is frozen
  pre-mission (handoff docs, no relay code) — the pin is the
  `hermes/build` head that holds the relay (024–026 + 027).
  Deploying = move that checkout to the new commit +
  `systemctl restart` (owner's ops side; the manager has no root).
- Unit file: `/home/hermes4/services/analyst-relay.service`
  (User=hermes4, EnvironmentFile, Restart=always, RestartSec=10,
  stdout → append `/home/hermes4/relay/events.jsonl`, stderr →
  journal). Written by the manager; INSTALLING and ENABLING is the
  owner's ops side (needs root).
- Env: `/home/hermes4/projects/.secrets/analyst-relay.env` (600):
  ANALYST_SOURCE_MODE=mtproto, ANALYST_CHANNEL_ID=-1001444303154
  («Traders team by Mozart», owner-provided), ANALYST_MTPROTO_API_ID
  / _API_HASH, ANALYST_MTPROTO_SESSION.
- Session: `/home/hermes4/projects/.secrets/
  analyst-mtproto.session` — AUTHORIZED (the owner logged in on his
  Mac by QR; codes requested FROM THIS SERVER do not arrive).
  NEVER run a login, NEVER request a code, NEVER delete or copy the
  session. If the relay reports "login required": it stops ITSELF
  (exit 3 — the unit's RestartPreventExitStatus=3 keeps systemd from
  restarting it; no 10 s retry loop against Telegram on a dead
  session); tell the owner — nothing else.
- Logs: events `/home/hermes4/relay/events.jsonl` (tombstones +
  deltas); raw observations `/home/hermes4/relay/raw.jsonl`
  (`--raw-log`, task 027 — id, date, text, edits, deletions, media
  path, verbatim; THE point of the service: events are derived and
  recomputable from the raw log); media `/home/hermes4/relay/media`
  (persistent — backfill photos re-download otherwise).

## Restarts must be idempotent

Telethon's session update-state prevents live redelivery after a
restart; the duplicate risk is `--backfill` (re-emits its window as
deltas on every start by the 026 design). Task 027 fixes this: the
raw log is the seen-store — backfill still rebuilds the engine
buffer but emits no delta for an already-logged NEW message (edits
and deletion tombstones are never skipped). The unit's
`--backfill 200` is safe only WITH 027 deployed: the service start
is gated on the 027 landing (the unit references `--raw-log`, which
does not exist before 027 — the process would die on the unknown
flag; that is intended: do not enable before the 027 deploy bump).

## Login rule (absolute)

No login flows from this server. No code requests. The session file
is the owner's account access — outside the repo, 600, never
printed, never committed, never copied. "login required" in the
journal → stop the relay, tell the owner, nothing else.

Exit-code table (what the unit's restart policy reads):

- **0** — normal end (`--polls` cap, SIGINT/SIGTERM): systemd
  restarts it (Restart=always, RestartSec=10).
- **2** — configuration/backfill failure (missing settings, bad
  path, transport without backfill, backfill fetch error): one
  stderr line, systemd restarts it — a config fix or a Telegram
  blip should heal by retry.
- **3** — unauthorized session (task 028): `connect()` failed with
  the "login required" reason. The service stops itself — the unit
  carries `RestartPreventExitStatus=3`, so systemd does NOT restart
  it: a lost/revoked session must never retry against Telegram
  every 10 s. Re-authorization is the OWNER's step (a fresh QR
  login on his Mac, the runbook above); nothing else may act.

## Retired

- The phase-1 Bot API forward listener (PIDs 3388359/3388362,
  killed 2026-12-02 19:15 — the pause): retired; the relay replaces
  it.
- The scratch login helper (`mtproto_login.py`): deleted — codes
  from this server never arrive; the session came from the owner's
  QR login.

## Still owner-gated (do NOT block the service)

The delete-semantics ruling (what a deleted deal message MEANS) and
the final verdict (the 16:25 re-order: verdict comes AFTER the
relay feeds). The service runs and logs regardless.
