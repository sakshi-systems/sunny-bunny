# Phase 2 — Read saved observations

## Gate

For an edit and a delete the observation keeps the relationship that [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes) names, and Phase 2 needs nothing else from Phase 1's open questions. It does not consume the interpreted-fact contract: observations come before any profile.

## Problem today

- No code exists for it. `src/analyst` holds only `config/settings.py`; `ports/`, `adapters/` and `app/` of the module tree in [ARCHITECTURE](../../ARCHITECTURE.md) ("Folder Structure") are unbuilt, and `pyproject.toml` has no HTML-parsing dependency.
- `AnalystSettings` carries `source_mode` (default `export`) and `channel_id`. Nothing names where the saved export lies, and no doc says how the reader receives its location.
- [ARCHITECTURE](../../ARCHITECTURE.md) ("Layer/Module Communication") fixes the observation's content in a sentence: source and message identity, original timestamps, content, edit/delete/reply relationships. No doc fixes its fields; `SourceObservationProtocol` ("What varies") is the port, owned by the product core.
- The Core window-pull seam the roadmap preserves lies in a sibling `tradeoxy` repository that is unreachable here. [ARCHITECTURE](../../ARCHITECTURE.md) ("Layer/Module Communication") states the constraint in prose: observations read in original order, earlier ones included, no reader API, no Core clock.

## What the sample export shows

The rule behind each fact is stated, so a count or a position is taken fresh from the files in [the sample export](../../../reference/telegram-signals/ChatExport_2026-11-02_sample/):

- A message is a `message default` block with id `message<N>`; service blocks are `message service` blocks: date separators with negative ids and pin notices with positive ids; the reader treats both as service blocks, never as messages.
- The block's original time, with its UTC offset, is the `title` of its `date details` element. Every block has one, `joined` blocks included.
- The sender's `from_name` is present only on blocks that are not `joined`; a `joined` block inherits the sender above it.
- A reply is a `reply_to` element in one of two link forms: `GoToMessage(<N>)` for a target on the same page, and the cross-page link `messages<P>.html#go_to_message<N>` for a target on another page. The reader takes both. A target can be an id outside the export, so a reply reference can dangle and the reader keeps it as given.
- An image is an `a.photo_wrap` whose `href` is the full file; the `img` source is a thumbnail.
- Media is of more than one kind: photo, voice message, file, video and poll. A voice message is a `media_voice_message` block reading "Not included, change data exporting settings to download."; its content is not in the export. The reader recognizes each kind and does not assume a media block is a photo.
- An id gap between consecutive messages is not a deletion: an id missing from the sequence is no evidence of a delete, so the reader draws no conclusion from a gap.
- The pages are linked to each other and ordered by their number, so the reader orders the export by page number and then by position in the page.
- Deal tags are `ShowHashtag` links.
- The export carries no edit marker and no delete marker. The reader's behavior for them cannot be grounded on the sample; deletions can reach the product from live receipt (Phase 7).

## Pinned decisions

- Original message times are carried as given; no interpolation (Phase 1 pinned decision (c), which binds the observation first).
- The reader's own tests check import fidelity through the source-observation port; the CLI arrives in Phase 6.
- The saved-export reader is an input adapter behind the observation port; the composition root selects it ([ARCHITECTURE](../../ARCHITECTURE.md) "Composition root").

## Open

- An edit or a delete keeps its relationship in the observation, and what it yields is stated in [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes).
- The HTML-parsing dependency, and how the reader receives the export location: no doc says; the team decides.

## Owner's words that are the reason

The owner on continuation time; Phase 1's pinned decision (c) governs where it differs:

Owner, `### O6 — Continuation time`:

> acceptable

Voice messages are quoted in the Phase 4 note (`### O11 — Voice messages`); the reader preserves the media kind, and whether to ignore it is the profile's decision.
