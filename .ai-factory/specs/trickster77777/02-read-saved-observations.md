# Phase 2 — Read saved observations

## Gate

For an edit and a delete the observation keeps the relationship that [Observations](../../../docs/workloads/telegram-signals.md#observations) (Kinds) states, and Phase 2 needs nothing else from Phase 1's open questions. It does not consume the interpreted-fact contract: observations come before any profile.

## Problem today

- No code exists for it. `src/analyst` holds only `config/settings.py`; `ports/`, `adapters/` and `app/` of the module tree in [ARCHITECTURE](../../ARCHITECTURE.md) ("Folder Structure") are unbuilt, and `pyproject.toml` has no HTML-parsing dependency.
- `AnalystSettings` carries `source_mode` (default `export`) and `channel_id`.
- `SourceObservationProtocol` ([ARCHITECTURE](../../ARCHITECTURE.md) "What varies") is the port, owned by the product core; what an observation is stands in [Observations](../../../docs/workloads/telegram-signals.md#observations).
- The Core window-pull seam the roadmap preserves lies in a sibling `tradeoxy` repository that is unreachable here. [ARCHITECTURE](../../ARCHITECTURE.md) ("Layer/Module Communication") states the constraint in prose: observations read in original order, earlier ones included, no reader API, no Core clock.

## What the sample export shows

The markup the reader recognizes; a count or a position is taken fresh from the files in [the sample export](../../../reference/telegram-signals/ChatExport_2026-11-02_sample/):

- A message is a `message default` block with id `message<N>`; service blocks are `message service` blocks: date separators with negative ids and pin notices with positive ids.
- The block's original time, with its UTC offset, is the `title` of its `date details` element. Every block has one, `joined` blocks included.
- A reply is a `reply_to` element; its link forms and its targets are settled in [Observations](../../../docs/workloads/telegram-signals.md#observations) (Relationships).
- An image is an `a.photo_wrap` whose `href` is the full file; the `img` source is a thumbnail.
- A voice message is a `media_voice_message` block reading "Not included, change data exporting settings to download."; its content is not in the export.
- Deal tags are `ShowHashtag` links.
- The export carries no edit marker and no delete marker; what an edit and a delete yield is stated in [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes).

## Pinned decisions

- What an observation is, and how the reader takes identity, time, text, media, relationships, the export's pages and unrecognized input, is stated in [Observations](../../../docs/workloads/telegram-signals.md#observations). Original message times are carried as given; no interpolation (Phase 1 pinned decision (c), which binds the observation first).
- The reader's own tests check import fidelity through the source-observation port; the CLI arrives in Phase 6.
- The saved-export reader is an input adapter behind the observation port; the composition root selects it ([ARCHITECTURE](../../ARCHITECTURE.md) "Composition root").
- The reader parses HTML with the standard library's `html.parser`; no HTML-parsing dependency is added.

## Owner's words that are the reason

The owner on continuation time; Phase 1's pinned decision (c) governs where it differs:

Owner, `### O6 — Continuation time`:

> acceptable

Voice messages are quoted in the Phase 4 note (`### O11 — Voice messages`); the reader preserves the media kind, and whether to ignore it is the profile's decision.
