# OWNER GATE — FINAL (the mission is closed at the owner's word)

REWRITTEN 2026-12-03: the owner closed the testlab mission at the
current state — `hermes/build` tagged `hermes-final` is the final
point of this run, the definitive record is
**[FINAL-REPORT.md](FINAL-REPORT.md)**. This file keeps only what
remains live for the owner; every build/deploy ask below is DONE.

## Done — nothing is awaited from the owner's deploy side

- The relay is BUILT (024–028 + the 3bd5900 hotfix; gates: pyright
  0/0/0, ruff clean, **521 passed**; both corpus pins byte-identical
  on the final tree).
- The relay is DEPLOYED as a PRODUCTION service: `analyst-relay.service`
  (systemd, User=hermes4, Restart=always, RestartPreventExitStatus=3)
  running on the deploy pin 3bd5900 — credentials placed, the session
  is the owner's QR-authorized one, the channel id -1001444303154.
  The service runs regardless of this repository's state; only an
  explicit "stop the relay" from the owner stops it (the standing
  rule). Ops details: `hermes/DEPLOY-MTPROTO-RELAY.md`.

## Still owner-gated (never blocked the service, still open)

1. **The delete-semantics ruling** (O28's own note): what a deleted
   deal message MEANS for the engine. The relay reports deletions as
   tombstones — the wire fact; the engine interprets nothing. No
   ruling was given before the mission closed.
2. **The final verdict** on the whole build (`hermes/ACCEPTANCE.md`
   is the one-page brief; the oracle is ORACLE.md O1–O28). The
   mission closed at the owner's word without it.

If either ruling comes later, it lands wherever the owner directs —
no further commits happen on `hermes/build` (frozen at
`hermes-final`); future development, if any, goes to another
repository per the owner's word.
