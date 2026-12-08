# Phase 7 — Receive live Telegram observations

## Gate

Phase 6: the live adapter feeds the same observation, profile, engine and result path. A deletion from live receipt yields no signal and is not processed ([Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes)). The phase closes by checking that live input yields the same meaning as the export.

## Problem today

- `AnalystSettings` accepts `source_mode` `telegram` and a required `channel_id`; constructing it needs no credentials, network access or database ([README](../../../README.md) "Repository setup"). A user-account relay needs credentials and a session that no setting carries.
- [Telegram signals](../../../docs/workloads/telegram-signals.md) ("Product boundary") and [ARCHITECTURE](../../ARCHITECTURE.md) ("What varies") say "live Telegram receipt" without naming a transport. The owner chose a transport (below), and no doc states it: the docs name neither the relay nor the account it runs under. The need for a docs step is named here; the pass does not write under `docs/`.
- No live adapter exists, and the repository holds no credentials (`.env` is ignored). A live smoke against a real or test channel needs access the repository does not supply; the run's own record says a test-channel token was needed (`### O20 — chart-doubt notes, per event or per fact (2026-11-30, point 8)`, Hermes's message).

## Contracts the phase rests on

- Live receipt is another input adapter to the same observation, profile, engine and result path. Environment configuration supplies the channel identity and the source and profile settings until the Analyst owns its settings store ([ARCHITECTURE](../../ARCHITECTURE.md) "Composition root").
- Source timestamps and relationships are preserved; deal context is transient; there is no settings database and no platform deployment.
- Historical reconstruction and live processing give the same input meaning ("Key Principles", item 2).
- The relay reports a deletion as a tombstone naming the deleted message, and the observation keeps that relationship ([Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes)).
- This phase's task adds the edit and delete observation classes and widens `Observation` where the relay first produces them; [Observations](../../../docs/workloads/telegram-signals.md#observations) states what they are.
- The flow tells observation kinds apart, and an edit or a delete yields the not-processed outcome from the flow, for every channel alike ([Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes)); only a message reaches the profile. The flow's one kind test is the `match` with `assert_never` that Phase 6 lands: widening `Observation` fails pyright there, so this phase finds the place in the flow, not in the profile or the engine.
- The final verdict on the build follows the live relay and is recorded as the owner's only when he gives it.
- A live photo carries the same meaning as an export `Photo`: the item of [the Phase 5 note](05-extract-the-first-channels-chart-evidence.md) ("Contracts the phase rests on") settles it. When the live adapter joins `adapters/telegram/`, re-exporting both adapters from its `__init__` would make importing the export reader import the relay SDK; this phase decides the package's exports.
- `app` exports the flow and the composition together, and the composition imports the OCR adapter at its top, so importing the flow loads the adapters. This phase decides that with the `adapters/telegram` exports the item above carries, before the live adapter's SDK joins the same import.

## Owner's words that are the reason

The owner's choice of path to the real channel, and his decision to build it now:

Owner, `### O28 — the production path to the real channel: forwarding or a userbot relay (2026-11-30)`:

> этот подход выглядит максимально архитектурно-правильным.

Owner, `### O28 — the production path to the real channel: forwarding or a userbot relay (2026-11-30)`:

> хочу именно это, сейчас. Давай делать.

The owner deferred the final verdict on the build until after the relay:

Owner, `### N3 — the final verdict`:

> это наверное после мтпрото сделаем.

The run's closing record lists the verdict as unanswered:

Run's closing owner-gate file, `## Questions that stayed open when the run closed`:

> 2. **The final verdict** on the whole build (`hermes/ACCEPTANCE.md`
>    is the one-page brief; the oracle is ORACLE.md O1–O28). The
>    mission closed at the owner's word without it.
