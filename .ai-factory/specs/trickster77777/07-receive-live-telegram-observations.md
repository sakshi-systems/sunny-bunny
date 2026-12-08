# Phase 7 — Receive live Telegram observations

## Gate

The live adapter feeds the same observation, profile, engine and result path. A delete from live receipt yields the not-processed outcome and no other ([Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes)). The phase closes by checking that live input yields the same meaning as the export.

## Problem today

- `AnalystSettings` accepts `source_mode` `telegram` and a required `channel_id`; constructing it needs no credentials, network access or database ([README](../../../README.md) "Repository setup"). The user-account relay the owner chose (below) needs an account, its API credentials and a stored session, and a readable test channel to try it against, and the real channel's numeric id; no setting carries any of them, and the repository holds none (`.env` is ignored). The saved export carries no numeric channel id, so the id is not in the repository either.
- The token the run's record asks for (`### O20 — chart-doubt notes, per event or per fact (2026-11-30, point 8)`, Hermes's message; `### N1 — the OCR provider`, «токен бота + channel id») belongs to the Bot API path, where a bot sits as admin in a test channel. The owner did not choose that path for the real channel, and Hermes's own account in `### O28 — the production path to the real channel: forwarding or a userbot relay (2026-11-30)` is that a Bot API client does not see deletions while a user client does.
- The owner chose a transport (below), and the docs now state it: [Telegram signals](../../../docs/workloads/telegram-signals.md#product-boundary) (Product boundary) names the user-account relay, and [ARCHITECTURE](../../ARCHITECTURE.md#what-varies) ("What varies") links it. The account the relay runs under stays unpicked by any ruling, as Product boundary says.
- No live adapter exists. `Observation` in `domain/channel/observations.py` is an alias of `MessageObservation`, so no edit or delete type exists, although [Observations](../../../docs/workloads/telegram-signals.md#observations) (Kinds) says an observation is a message, an edit or a delete.
- The live identity has no profile. [Observations](../../../docs/workloads/telegram-signals.md#observations) (Source identity) makes the source the configured channel identity when one is set and registers the first channel's profile under the title of its saved export. `default_registry` in `app/composition.py` holds that title alone, so a numeric channel identity finds no profile and stops the run naming it; `tests/test_composition.py` pins this for `run_export` with a channel id set.
- Composition has no live path. `run_export` refuses `ANALYST_SOURCE_MODE` telegram with a `ValueError` (`test_run_export_rejects_telegram_mode` in `tests/test_composition.py`), and builds `SavedExportReader` and `RapidOcrChartReader` over the export root itself. The one entry point, `analyst-signals` in `pyproject.toml`, takes a saved-export path. `compose` itself takes any source, identity, chart reader and registry, and is lazy.
- A live photo has no root. `Photo` holds a path relative to a root, and `RapidOcrChartReader.read` in `adapters/ocr/reader.py` resolves it against the root it was constructed with and raises `FileNotFoundError` for a file that is not there; [Observations](../../../docs/workloads/telegram-signals.md#observations) (Media) leaves a live photo's reference to live receipt and its root to composition.

## Contracts the phase rests on

- Live receipt is another input adapter to the same observation, profile, engine and result path. Environment configuration supplies the channel identity and the source and profile settings until the Analyst owns its settings store ([ARCHITECTURE](../../ARCHITECTURE.md) "Composition root").
- Source timestamps and relationships are preserved; deal context is transient; there is no settings database and no platform deployment.
- Historical reconstruction and live processing give the same input meaning ("Key Principles", item 2).
- A delete names the deleted message or messages, and the observation keeps that relationship ([Observations](../../../docs/workloads/telegram-signals.md#observations), Kinds; [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes)). The word "tombstone" is the run's own, in its closing owner-gate record (`## Questions that stayed open when the run closed` of [owner-answers](../../../reference/telegram-signals/owner-answers.md)), not the docs'.
- This phase's task adds the edit and delete observation classes and widens `Observation` where the relay first produces them; [Observations](../../../docs/workloads/telegram-signals.md#observations) states what they are.
- The flow tells observation kinds apart, and an edit or a delete yields the not-processed outcome from the flow, for every channel alike ([Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes)); only a message reaches the profile. The flow's one kind test is the `match` with `assert_never` in `ObservationFlow.step` in `app/flow.py`: widening `Observation` fails pyright there, so this phase finds the place in the flow, not in the profile or the engine. `ChannelProfileProtocol.interpret` takes `MessageObservation`, and `ReasonCategory` already holds `edit` and `delete`.
- The owner deferred the final verdict on the build: «это наверное после мтпрото сделаем» (`### N3 — the final verdict`). It is recorded as given only when he gives it.
- A live photo's reference is whatever live receipt supplies, resolved by the image adapter against the root composition supplies for that source ([Observations](../../../docs/workloads/telegram-signals.md#observations), Media). When the live adapter joins `adapters/telegram/`, re-exporting both adapters from its `__init__` would make importing the export reader import the relay SDK; [ARCHITECTURE](../../ARCHITECTURE.md#dependency-rules) (Dependency Rules) now decides the package's exports.
- `app` exports the flow and the composition together, and the composition imports the OCR adapter, the output adapter and the telegram adapters at its top, and `adapters/cli` imports `app`, so importing the flow or running the CLI loads the adapters. [ARCHITECTURE](../../ARCHITECTURE.md#dependency-rules) (Dependency Rules) now decides that together with the `adapters/telegram` exports the item above carries, before the live adapter's SDK joins the same import.

## The shape the phase needs to land as one change

**What the change needs.** The observation union carries an edit and a delete beside the message. The flow yields the not-processed outcome for each of them. A live source adapter yields observations in order through `SourceObservationProtocol`. Composition builds a live source, its identity, a chart reader over a live photo root and the profile registered for that identity, and one entry runs it and prints the same lines. The profile, the engine and the output adapter stay as they are.

**What the code has.**
- The flow's single `match` is the one place the union's kinds are told apart, and `ReasonCategory` already holds `edit` and `delete`.
- `ObservationFlow.run` and `compose` are lazy, so a stream with no end fits the flow and the inner composition layer as typed.
- `DealEngine` keeps its context in memory, one per source, and reads a tag it has not seen as a deal from before ([Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Tags with no open deal).
- The inner `compose` takes the identity, the reader and the registry as arguments.

**What it lacks.** The edit and delete types; a live source; a composition path for telegram mode and an entry that runs it (the refusal in `run_export` and its test are what this changes); a registry key for a live identity; a place for the relay's credentials; a root for live photos.

**Preparations**, each a change to existing code with behaviour unchanged, and whether its after can be known now. The docs step has settled the forks that left an after unknown; each preparation names where.
- **Separate the saved-export path's imports from the relay's.** Not a preparation: `adapters/telegram/__init__` already exports the saved-export reader alone, so nothing in existing code changes. The property, that importing `analyst.app` or running `analyst-signals` on a saved export loads no relay SDK, is the live adapter's import site together with a `sys.modules` test, and lands with the task that adds the live branch ([ARCHITECTURE](../../ARCHITECTURE.md#dependency-rules), Dependency Rules).
- **Give the OCR reader's root a live meaning.** After: the reader resolves a live photo's reference against a root composition supplies for the live source, as it does for the export. The after is settled: where the relay puts a photo and whose root it is are stated in [Observations](../../../docs/workloads/telegram-signals.md#observations) (Media), and the reader's behaviour on a file that is not there stays as it is.
- **Let a live identity reach the first channel's profile.** After: a numeric channel identity configured for the first channel selects its profile, and an identity with no profile still stops the run naming it. The after is settled: [Observations](../../../docs/workloads/telegram-signals.md#observations) (Source identity) holds the registration.

The edit and delete types and the flow branch need no preparation; they are the phase's own change and can be written from the docs now, up to the forks below.

## Open forks

Each fork was open when this note was deepened and is settled by the docs step; each names the heading that now holds its decision, and what the docs or the owner's answers settled before stands beside it.

1. **The live identity and its profile.** Which identity string the first channel's profile is registered under for a live source, and where the real channel's id comes from. Settled: the source is the configured channel identity when one is set, a source whose identity has no profile stops the run naming it ([Observations](../../../docs/workloads/telegram-signals.md#observations), Source identity). No owner answer names the channel's id. Decided now in [Observations](../../../docs/workloads/telegram-signals.md#observations) (Source identity).
2. **The identity of an edit's and a delete's outcome.** Which message id the outcome names (an edit's own or the revised message's), whether a delete naming several messages prints one outcome or one for each, and which time it carries when the delete's time is not known. Settled: an edit links the message it revises and carries its own event time; a delete names the message or messages and carries its time when known; every not-processed outcome names its message ([Observations](../../../docs/workloads/telegram-signals.md#observations), Kinds; [Result contract](../../../docs/workloads/telegram-signals.md#result-contract), Marks). `Outcome` requires a timezone-aware time. Decided now in [Observations](../../../docs/workloads/telegram-signals.md#observations) (Kinds) and [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes).
3. **Whether an edit or a delete names deals and leaves a hole.** Settled: the outcome comes from the flow and never from a profile; earlier results are never revised; a delete is not an exit signal ([Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes)); a not-processed outcome names the deals the engine resolved for its message, and a hole is recorded for a message the profile does not process ([Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts), A message the profile does not process). Not stated: whether an edit's or a delete's revised message resolves to deals through the engine's record of which deals each message concerned, and whether a hole follows. The owner has not ruled what a deleted deal message means (the run's closing record, item 1 under `## Questions that stayed open when the run closed`), nor whether edits and deletes carry trading meaning. Decided now in [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning) (A hole in a deal's chain) and [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes).
4. **The live entry and where its lines go.** Settled: live receipt uses the same engine and output boundary, and the printed form is one JSON line per result or outcome in source order ([Product boundary](../../../docs/workloads/telegram-signals.md#product-boundary); [Result contract](../../../docs/workloads/telegram-signals.md#result-contract), Printed form). No doc names the command that runs live. Decided now in [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) (Printed form) and [ARCHITECTURE](../../ARCHITECTURE.md#composition-root) (Composition root).
5. **Where the credentials and the session live.** Settled: settings construction needs no credentials, network access or database ([README](../../../README.md) "Repository setup"); environment configuration supplies the channel identity and other source and profile settings ([ARCHITECTURE](../../ARCHITECTURE.md) "Composition root"). No owner answer says where credentials live. Decided now in [ARCHITECTURE](../../ARCHITECTURE.md#composition-root) (Composition root) and [README](../../../README.md) (Repository setup).
6. **Where a live photo is stored, and the root composition hands the reader.** Settled: a live photo's reference is what live receipt supplies and the root is composition's ([Observations](../../../docs/workloads/telegram-signals.md#observations), Media); the Analyst keeps no history of emitted signals ([ARCHITECTURE](../../ARCHITECTURE.md) "Layer/Module Communication"). No doc says where the relay writes a photo. Decided now in [Observations](../../../docs/workloads/telegram-signals.md#observations) (Media) and [ARCHITECTURE](../../ARCHITECTURE.md#layermodule-communication) (Layer/Module Communication).
7. **A media kind outside photo, voice message, video, file and poll.** Settled: those five are the media kinds, and the saved-export reader fails loudly on a kind it does not know ([Observations](../../../docs/workloads/telegram-signals.md#observations), Media and Saved export). The live analog is not stated. Decided now in [Observations](../../../docs/workloads/telegram-signals.md#observations) (Media).
8. **A live start and arrival order.** Settled: live processing carries transient context; historical reconstruction reads observations in original order, including earlier ones needed to rebuild deal context; original order is message id order; a tag the engine has not seen is a deal from before ([ARCHITECTURE](../../ARCHITECTURE.md) "Layer/Module Communication"; [Observations](../../../docs/workloads/telegram-signals.md#observations), Time; [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Tags with no open deal). Not stated: whether a live start replays history or starts empty, and what the adapter does when arrival differs from message id order. Decided now in [Observations](../../../docs/workloads/telegram-signals.md#observations) (Intake and Time).
9. **What the closing check compares.** Settled: the phase closes by checking that live input yields the same meaning as the export. The case set has two modes and neither is a live one ([case set](../../../docs/workloads/telegram-signals-case-set.md), "Applying the set"); a time prints with the offset its source gave, and the export's offset differs from what a live source may give, so an instant and its printed text are different comparisons. No doc or owner answer states the comparison. Decided now in [Observations](../../../docs/workloads/telegram-signals.md#observations) (Checking live receipt).
10. **The docs step for the transport and the account.** Settled: the owner chose the user-account relay and wants it now (O28 below); the relay's account is «твой или выделенный аккаунт» in the text he pasted back, and no answer picks one; the docs name neither the relay nor the account. The statement belongs in `docs/` before the phase's tasks; this pass does not write it. Decided now for the transport in [Product boundary](../../../docs/workloads/telegram-signals.md#product-boundary); the account that runs the relay stays unpicked by any ruling, as that section says.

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
