# OWNER GATE — the relay is built; the deploy needs your credentials

REWRITTEN 2026-12-02 ~19:05 by the delivery reactor (the task-026
landing cycle). This supersedes the 09:32 verdict-ready gate: O28
added the MTProto relay to the mission, you ruled it in, and it is
now fully built. The BUILD queue is empty — only your word advances
the mission from here.

## Ready (hermes/build, code tree c2d2e1d)

- The complete O28 relay, all three buildable parts landed and
  independently verified: **024** (typed MTProto intake seam, live
  source with observable deletions, settings), **025** (the Telethon
  transport), **026** (the `analyst relay` CLI: backfill of channel
  history before the loop, delete tombstone lines on stdout, the
  names-only config gate). Gates: pyright 0 errors, ruff clean,
  pytest **503 passed** (fresh worktree "503 passed in 24.59s",
  integrated main checkout "503 passed in 22.85s", 2026-12-02).
- Zero corpus delta on every landing: both output pins byte-identical
  and reproduced fresh (default `8f662214…`, --charts `43445756…`,
  576 lines each).
- The deploy runbook: `hermes/DEPLOY-MTPROTO-RELAY.md` — the one-time
  login helper, the launch recipe, exit-2 semantics.

## Needed from you (the deploy — nothing else is dispatchable)

1. **api_id + api_hash** from https://my.telegram.org → API
   development tools (your account). Send them in chat or drop them
   at ~/projects/.secrets/ — they never enter the repo.
2. **A one-time Telegram login code** — Telegram sends it to your
   device when the login step runs; relay it in chat while the
   manager runs the ~2-minute login helper. The session file (full
   account access) lives outside the repo, mode 600, never printed,
   never committed.
3. The channel id of «Traders team by Mozart» — the same `-100…` id
   the Bot API path already uses; if you only know the @username, the
   login helper resolves and prints the marked id.

After the credentials: the manager logs in once, launches
`analyst relay --charts --backfill 200` (the runbook recipe), the
relay feeds the real channel directly (no forwards, deletes
observable, no 24 h window) — and two items surface for your ruling:
the **delete-semantics ruling** (what a deleted deal message MEANS —
the relay reports the wire fact, the engine interprets nothing; O28's
owed ruling) and then the **final verdict** (hermes/ACCEPTANCE.md is
the one-page brief; on the verdict the mission ends IN-REPO per O27 —
the engine stays finished in this repo, no Analyst transfer).

Nothing self-grades: hermes/ORACLE.md is the acceptance authority.
The mission driver pauses itself at this gate on its next heartbeat;
when you answer, the manager resumes it (cronjob resume). The
delivery reactor stays armed meanwhile.
