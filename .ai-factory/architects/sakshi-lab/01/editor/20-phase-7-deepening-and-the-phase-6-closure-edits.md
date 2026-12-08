Writer: `a661e3e0540f199d9`, relieved 2026-12-08.

# Editor hand snapshot — the Phase 6 closure edits and the Phase 7 deepening

Repo `/Users/Shared/sakshi-lab/testlab-sakshi`, branch `product/signal-engine`. I (this editor) committed nothing. Predecessor: `19-rescue-6-12-repair-and-the-c-measurement.md`. HEAD when I read the tree was `d0620ad` (one commit past the `e25395a` the order named; it touched buffers and the roadmap only). My edits are uncommitted: the docs line, the roadmap marker and note 07. I ran no gate in this stretch; none was pinned.

## The three applies before the deepening (all small, all verified by diff)

1. `docs/workloads/telegram-signals.md` § Deal meaning, "A hole in a deal's chain": the sentence "A bulk result is marked when any deal it acts on has a hole" was deleted. The reason is the architect's: a bulk result carries no levels and no stop and is a redundant close only when it selects no deal, so it takes no element from the ledger (`test_bulk_exit_over_a_holed_deal_carries_no_mark` in `tests/test_deal_engine_holes.py`). "no result is withheld" first stood bare, then by a second order became "A hole withholds no result." I grepped `docs/` sentence by sentence (bulk with hole, uncertain, marked, acts on, not processed) and found no other sentence saying a bulk result carries a hole mark; the 8712 clause in the same paragraph (a not-processed bulk exit by exception leaves no hole on unlisted deals) agrees with the repair.
2. `.ai-factory/roadmaps/trickster77777.md`: `---PR---` plus a two-sentence description inserted after 6.12 and above `---STOP---`, a blank line above and below, same form as Phase 5's. Later the roadmap also holds a `---RELEASE---` line between the PR block and `---STOP---` (not mine; `d0620ad`).
3. Note 07, below.

## Phase 7 deepening: method

Ran `roadmap-outline-deep` as analysis, then (second order) applied it to the note. Read in this order: the skill; `.ai-factory/ARCHITECTURE.md` whole; the roadmap's phase headings and intros; the note; `docs/workloads/telegram-signals.md` § Product boundary, Observations, Interpreted facts, Deal meaning (Tags with no open deal, the hole paragraph), Result contract (Marks, Printed form), Edits and deletes, Contract readiness; the case-set page; README; then the code leaf by leaf: `domain/channel/observations.py`, `ports/source.py`, `ports/profile.py`, `ports/chart.py`, `app/flow.py`, `app/composition.py`, `app/__init__.py`, `config/settings.py`, `adapters/telegram/__init__.py` and the reader's `_source`/`identity`, `adapters/cli/main.py`, `adapters/ocr/reader.py`, `adapters/output/serializer.py`, `domain/signals/results.py` (`Outcome`, `ReasonCategory`), `DealEngine.step`/`step_missed`, `DealLedger.record`/`concerned`, `profiles/traders_team/profile.py`, `pyproject.toml`, `.gitignore`, and the tests that pin the telegram refusal and the unknown identity (`tests/test_composition.py`). In `reference/telegram-signals/owner-answers.md`: O28, N1, N3, O27, O20 and the closing "Questions that stayed open when the run closed". Greps used to prove absences: "relay|userbot|MTProto|Bot API|tombstone|edit|delet" over `docs/`, ARCHITECTURE and README; "channel id/peer" in the export pages; `\bObservation\b` over `src` and `tests` for the union's consumers.

## What the reading found (the anchors live in note 07's Open forks; this is the reasoning)

- The code is closer than the note thought on the flow side: `Observation` is a one-member alias, the flow's single `match`/`assert_never` is the only place widening fails pyright, `ReasonCategory` already holds `edit` and `delete`, `ObservationFlow.run` and `compose` are lazy, and the engine reads an unseen tag as a deal from before (§ Deal meaning, Tags with no open deal), so an empty ledger at a live start is already handled by behaviour. It is the identity, composition, photo-root and credentials sides that have no shape.
- The sharpest divergence the note missed: the live identity has no profile. Docs register the first channel's profile under the export's title only; `default_registry` has that one key; a test pins `UnknownSourceIdentityError` for `channel_id=12345`. The real channel's numeric id is nowhere in the repository (no id in the export pages).
- Bot API versus user client: the "token" the record asks for (O20, O27, N1 «токен бота + channel id») belongs to the Bot API smoke path Hermes recommended in O28; the owner pasted back and approved the MTProto user-client path instead, and per Hermes only a user client sees deletions. So the access gap is an account, API credentials, a stored session, a readable test channel and the channel's id, not a bot token. Which account («твой или выделенный») is nowhere decided.
- Edit and delete outcomes: the docs say the flow yields them and a profile never does; they also say a not-processed outcome names the deals the engine resolved and that a hole follows a message the profile does not process. Whether an edit or a delete resolves deals through `ledger.concerned` and leaves a hole is not stated; `step_missed` handles only `TagReference` and `ReplyReference`. `Outcome` has one `message_id` and a required aware `time`, the docs give a delete several messages and a time "when known".
- Time: the export prints `UTC+06:00`; a live source may give another offset; `Outcome`/`Result` print `isoformat()`, so "same meaning" compared as text and as instants differ. No doc says which.
- I did not measure anything numeric; no count was written into the note (the buffer's counts rule).

## The tombstone finding

The old note 07 cited § Edits and deletes for "the relay reports a deletion as a tombstone naming the deleted message". The word "tombstone" is not in `docs/`. It is the run's own word, in the closing owner-gate record (`owner-answers.md`, section "Questions that stayed open when the run closed", item 1: «The relay reports deletions as tombstones — the wire fact; the engine interprets nothing»). The note's bullet was rewritten to ground the relationship in § Observations (Kinds) and § Edits and deletes and to say where the word comes from. My first report on the deepening did not flag this; I found it while composing the note.

## Judgment calls on note 07 (the order's list plus mine)

- Added to the order: a line that `ChannelProfileProtocol.interpret` takes `MessageObservation` and `ReasonCategory` already has `edit`/`delete`; the app-imports bullet widened to name the output adapter, the telegram adapters and `adapters/cli` importing `app` (verified in code).
- "Real channel's numeric id" appears in Problem today, in the identity bullet and in fork 1.
- Preparations: three, the import split (after known as a property, not as a form, since no SDK is chosen), the live photo root (after not known: depends on fork 6), the identity rule (after not known: fork 1 and the real id). The edit/delete types and the flow branch I called the phase's own change, no preparation.
- Gate keeps "closes by checking live yields the same meaning as the export"; fork 9 says the comparison is not stated.
- Fork 10 (the docs step for transport and account) is stated as a need, the pass writes nothing under `docs/`.
- O28, N3 and closing-record quotes kept byte for byte.

## What lies in no file / what will slip

- Note 07 now holds all of the above; this snapshot adds only the method and reasoning. The forks are the architect's and the owner's to settle, none is decided by me.
- The buffer's ruling set may want a decision on forks 1, 2, 3, 6 first: they decide whether the phase's tasks can be written without a docs step.
- The roadmap's `---RELEASE---` line and the Phase 6 `---PR---` marker are the heads' work; I only placed `---PR---`.
- My context was moderate, no compact.
