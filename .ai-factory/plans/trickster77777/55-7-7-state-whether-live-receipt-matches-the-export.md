# Plan: 7.7 — State whether live receipt matches the export

## Context
Add a pure comparison in `src/analyst/adapters/telegram/comparison.py`. It pairs the export's observations with converted live history by message id. It reports which messages differ and in which fields. It then renders the owner's statement described in the docs section "Checking live receipt" (`docs/workloads/telegram-signals.md#observations`). The governing task spec is `.ai-factory/specs/trickster77777/0063-state-whether-live-receipt-matches-the-export.md`; its "After" section pins the types, rules and statement lines. The fetch that produces live `Seen` values and the command that prints the statement belong to task 7.8 (spec 0064) and are out of scope here. 7.8 uses only `Seen`, `compare`, `statement` and `Comparison.same`, and nothing outside `compare` builds a `Comparison`.

Assumptions (the spec leaves these open; neither blocks the plan):
- Each side holds each message id at most once. Pairing builds one mapping per side, keyed by `observation.message_id`.
- `edited` counts every live `Seen` whose `edited` is true, paired or not, as the spec words it.

**One deliberate departure from the spec.** The spec's Types section pins `Comparison(messages, differences, edited)`. Its Statement collapse rule ("every such paired message differs in `photo size` alone") and its test "per-message lines when one photo message agrees" both need the number of paired photo messages, and those three fields do not carry it: a photo message that agrees never appears in `differences`. The plan adds one field, `photo_messages`, pinned below. The implementer records it in the implementation summary as `DEVIATION: spec pins Comparison(messages, differences, edited) / statement needs the paired photo count / added photo_messages`. The spec's Types section should gain this field too; that belongs to the review's deferred observation.

## Settings
- Testing: yes (the spec names `tests/test_telegram_comparison.py` and its cases)
- Logging: none (pure functions)
- Docs: no

## Tasks

### Comparison module

- [ ] **Types `Seen`, `Difference`, `Comparison`**
  Files: `src/analyst/adapters/telegram/comparison.py` (new)
  - Imports: the standard library (`dataclasses`, `collections.abc.Sequence`) and `analyst.domain.channel` (`MessageObservation`, `Photo`) only. No Telethon import, so no `# pyright: reportMissingTypeStubs=false` header.
  - Do not re-export from `adapters/telegram/__init__.py`. The spec says the module "is reached by its module path".
  - Follow the dataclass style of `domain/channel/observations.py`: `@dataclass(frozen=True, slots=True)`.
  - `Seen(observation: MessageObservation, photo_size: tuple[int, int] | None, edited: bool)`.
  - `Difference(message_id: int, fields: tuple[str, ...], export: Seen | None, live: Seen | None)`.
  - `Comparison(messages: int, differences: tuple[Difference, ...], edited: int, photo_messages: int)` with a `@property same -> bool` that returns `not self.differences`.
    - `photo_messages` is public, required and has no default. A public name, because a single-underscore name trips strict Pyright's `reportPrivateUsage` when `statement` or a test reads it. No default, so a `Comparison` built without the count cannot silently skip the collapse.
    - It is the number of paired messages (ids present on both sides) where either side's `content.media` is a `Photo`. Only `compare` sets it.
    - Give it a one-line comment stating that meaning.
  - Keep the field names as module-level string constants in the spec's closed order: `source`, `time`, `text`, `reply`, `media`, `photo size`. The one-side markers are `missing in export` and `missing live`.

- [ ] **`compare(export, live) -> Comparison`** (depends on Types)
  Files: `src/analyst/adapters/telegram/comparison.py`
  - Build one id→`Seen` mapping per side.
  - Walk the sorted union of ids:
    - id only live → `Difference(id, ("missing in export",), None, live)`.
    - id only in the export → `Difference(id, ("missing live",), export, None)`.
    - id on both sides → count it toward `photo_messages` if either side's media is a `Photo`, then collect fields in the closed order:
      - `source`: `observation.source` unequal.
      - `time`: `a.time != b.time`. Aware datetimes compare as instants, so the same instant at another offset is equal.
      - `text`: `content.text` unequal.
      - `reply`: `reply_to` unequal.
      - `media`: if both are `Photo`, they are equal and the paths are never read. Otherwise they differ unless `a == b`. Dataclass equality covers both `None`, `AbsentMedia` of one kind, `Poll` with one question and answer tuple, and mismatched classes.
      - `photo size`: only when both are `Photo` and (`photo_size` values are unequal or either is `None`).
    - Append a `Difference` only when the field list is non-empty.
  - Set the counts:
    - `messages` is the size of the id union.
    - `edited` is `sum(1 for s in live if s.edited)`.
    - `photo_messages` is passed explicitly from the count above.
  - Return the differences as a tuple, in message id order.

- [ ] **`statement(comparison) -> tuple[str, ...]`** (depends on `compare`)
  Files: `src/analyst/adapters/telegram/comparison.py`
  Output lines, in this order:
  1. If `same`: `Same meaning as the export in all {messages} messages.` Otherwise: `Differs from the export in {len(differences)} of {messages} messages.`
  2. Difference lines, in message id order: `Message {id}: {", ".join(fields)}`.
     - The photo differences are the differences where both `export` and `live` are set and either side's `content.media` is a `Photo`.
     - Collapse when all of these hold:
       - `photo_messages > 0`;
       - the number of photo differences equals `photo_messages`;
       - every photo difference has `fields == ("photo size",)`.
     - On a collapse, drop those messages' lines and place this line first: `All {k} photo messages differ in pixel size alone; the first, message {id}, is {W} in the export and {L} live.`
       - `k` is `photo_messages`.
       - `id` is the lowest such id.
       - `{W}` and `{L}` are `f"{w}x{h}"` for that message's export and live `photo_size`, or `unknown` when it is `None`.
     - Any remaining difference lines follow in id order.
  3. `Telegram reports {edited} messages of the range as edited.`
  4. `A live start is empty: deals open at the start are read as deals from before the source, so the marks of the first days are not defects.`
  5. `Not compared: the arrival path, meaning new, edit and delete updates and the photo download before the yield, which first runs when the relay is left on.`

  Copy the literal strings byte-exact from the spec's "Statement" list.

### Tests

- [ ] **`tests/test_telegram_comparison.py`** (depends on all module tasks)
  Files: `tests/test_telegram_comparison.py` (new)
  - Build `MessageObservation`/`Content` values directly from `analyst.domain.channel`, using a small local `seen(...)` helper with defaults.
  - Import from `analyst.adapters.telegram.comparison`. No Telethon is needed, so no pyright pragma.
  - Every case goes through `compare(...)`, and the statement cases go through `statement(compare(...))`. Never build a `Comparison` by hand.
  - Cases:
    - Equal sequences give `same` and the first line `Same meaning as the export in all N messages.`
    - The same instant at UTC and at `+03:00` is the same.
    - A differing text, reply, source, media kind (for example `Photo` against `AbsentMedia("file")`) and poll answer each name only their own field.
    - Unequal photo sizes, and one size `None`, give `photo size`.
    - Photos with different paths and equal sizes are the same.
    - An export-only id gives `missing live`, and a live-only id gives `missing in export`. Each counts in `messages`.
    - `edited` counts the live side only; an export `Seen` with `edited=True` is not counted.
    - On a difference, `statement` returns the five parts in order.
    - The photo collapse:
      - Every paired photo message differs in size alone → exactly one cause line, placed first, with `k`, the lowest id and both sizes (one case with `unknown`). It is followed by the other differences' lines.
      - One photo message agrees → per-message `Message {id}: photo size` lines, no cause line.
      - A photo message also differs in its text → per-message lines.

- [ ] **Run the gates** (depends on the tests)
  Run `uv run pyright`, `uv run ruff check .` and `uv run pytest`. All must pass. This includes `tests/test_import_boundary.py`, which must still see no Telethon load from `analyst.adapters.telegram`.