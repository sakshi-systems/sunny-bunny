# MTProto relay — deploy & login runbook (O28, owner-gated)

Manager doc. Operative once task 026 (`analyst relay`) lands; the
runbook itself owns NO code — the login helper below is a scratch
script, never committed (the repo stays free of interactive-stdin code
by the 025 rule; `telethon` and the session stay out of git).

## What the relay is

`analyst relay` = the production intake for the real channel (O28): a
self-hosted MTProto userbot session subscribed to the channel, feeding
the SAME engine the export and Bot API paths feed. Gains over the Bot
API forward workaround: direct feed (no owner forwards), DELETES
observable (tombstone lines), no 24 h window (backfill), edit
re-projection live. The phase-1 forward listener is retired when the
relay feeds.

## Prerequisites (owner-provided, never committed)

1. `api_id` + `api_hash` from https://my.telegram.org (the owner's
   account → API development tools).
2. A one-time Telegram login code, relayed by the owner when the
   login step below asks (Telegram sends it to the owner's device).
3. The channel id of «Traders team by Mozart» — the SAME marked
   `-100…` id `ANALYST_CHANNEL_ID` already uses on the Bot API path
   (Telethon's marked ids come from the Bot API format; verified in
   telethon 1.46.0 `utils.get_peer_id`). If the owner only knows the
   @username, the login helper resolves it (step 2 prints the marked
   id — resolve `@<username>` → `get_peer_id`).

Secrets live in env / `~/projects/.secrets/` only. The session file is
FULL ACCOUNT ACCESS: outside the repo, mode 600, never printed, never
committed. Rotation = delete the session file + re-login.

## One-time login (manager-run, ~2 minutes)

Write this helper to scratch (NOT the repo) and run it foreground with
the owner standing by in chat:

```python
# ~/hermes scratch: mtproto_login.py — one-shot session authorizer
import asyncio, sys
from telethon import TelegramClient

API_ID = int(sys.argv[1]); API_HASH = sys.argv[2]
SESSION = "/home/hermes4/projects/.secrets/analyst-mtproto.session"
CHANNEL = sys.argv[3]  # @username or -100… id; printed resolved below

async def main() -> None:
    client = TelegramClient(SESSION, API_ID, API_HASH)
    await client.start(phone_callback=lambda: input("phone: "))
    entity = await client.get_entity(CHANNEL)
    peer = int(entity.id) if str(entity.id).startswith("-100") else -100_0000_0000_00 - int(entity.id)
    print("AUTHORIZED; channel marked id:", peer, file=sys.stderr)
    await client.disconnect()

asyncio.run(main())
```

(The exact peer-id line is the only wrinkle — prefer passing the
already-known `-100…` id so the helper just echoes it; if only the
@username is known, resolve and print, then set ANALYST_CHANNEL_ID to
the printed value. The owner's login code goes where Telegram sends
it — the `input()` prompts run in the manager's foreground terminal
with the owner relaying the code in chat.)

After the run: `~/projects/.secrets/analyst-mtproto.session` exists,
authorized. Never copy it, never commit it, never print its path in a
report alongside the api_hash.

## Launch (unattended, manager or driver)

```bash
export ANALYST_SOURCE_MODE=mtproto
export ANALYST_CHANNEL_ID=<marked id>
export ANALYST_MTPROTO_API_ID=<api_id>
export ANALYST_MTPROTO_API_HASH=<api_hash>
export ANALYST_MTPROTO_SESSION=/home/hermes4/projects/.secrets/analyst-mtproto.session
uv run analyst relay --charts --backfill 200 \
  --media-dir /home/hermes4/inbox/relay-media \
  >> ~/inbox/relay.jsonl 2>> ~/inbox/relay.err
```

Run as a background process with completion notification (the 013 live
recipe): stop with SIGTERM (clean exit 0); `--polls N` bounds it for
smoke runs. `--media-dir` should be a PERSISTENT dir (backfill photos
re-download on restart otherwise). Expect: an initial backfill delta
burst (one line per backfilled message), then live deltas and — the
O28 gain — tombstone lines `{"message_id": N, "deleted": true}` on
deletes. Exit 2 = config/connect/backfill failure: read
`~/inbox/relay.err` (missing-setting NAMES only; "login required" →
re-run the login helper; backfill failure → relaunch).

## What is owed after the relay feeds (acceptance surface)

- The delete-semantics oracle ruling (O28's own note): what a deleted
  deal message MEANS — the relay reports the fact, the engine does no
  interpretation; the owner rules at the relay's acceptance.
- The final verdict (the 16:25 re-order: verdict comes AFTER the relay
  lands and feeds).
