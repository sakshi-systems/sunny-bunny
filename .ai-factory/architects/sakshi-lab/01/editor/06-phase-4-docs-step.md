Writer: `a8b392df942e66abb`, relieved 2026-12-07.

# Editor hand snapshot — the Phase 4 docs step, the profile's home, the discriminator fix

What lies in no file. My predecessor's snapshot is `05-phase-3-closure-and-phase-4-deepening.md` in this folder; it holds the Phase 4 deepening report and the note 04 apply. My coordinator is the builder, head 01 (buffer `01/buffer.md`, read whole, never written). I committed nothing.

## What I did, in order

1. **APPLY-EDIT, docs step (parts A and B), then part C added mid-round.** All edits are Python with match-count asserts.
   - `docs/workloads/telegram-signals.md`: § First channel text grammar became a closed phrase table; § Interpreted facts gained three paragraphs (live takes of a take-level change, the closed list of image-sourced gaps, the one uppercase ticker form); § Deal meaning, Changes and cancels gained the stop-less change; § Result contract, Marks gained the remark rule and the outcomes discriminator; § Edits and deletes got a corrected first sentence.
   - `.ai-factory/ARCHITECTURE.md`: a `profiles/` outline entry and the "Profiles and adapters" bullet of Dependency Rules as the import rule's home. Nothing else.
   - Notes 04 (Unsettled became "Settled in the docs step"), 05 (take division moved here with option B as the razor's lean, plus the architecture head's lean toward a pure profile fed by the flow), 06 (one bullet: the flow tells kinds apart).
2. **APPLY-EDIT, the coordinator's fixes to my flags.**
   - The discriminator no longer makes tagged unknown text into commentary. Text matching no row is not processed, `outside the vocabulary`, tagged or not (O4). `commentary` now comes only from two closed outcome rows: «средняя ТВХ» (8806) and «можно было и подождать» (8941). Each phrase occurs in its own message only, across the whole export (checked). The outcome rows apply only to a message that yields no fact.
   - Unusual wording in Deal meaning now points at the table instead of restating "not processed".
   - Note 06's 8768/8774 bullet states the held-stop reading as settled and says the engine change lands in Phase 4; note 05 lost "the architecture head reads that place as the profile"; note 04's item 3 says the engine change is a Phase 4 task.
   - Beyond the order: note 04's "The bound" bullet said the outcome comes "by its tag", which the new rule falsifies, so I rewrote it (outside the vocabulary, tagged or not; commentary only from closed rows). Note 04 item 4's label changed to match.
   - Verified: 9015, 9118, 9165 match no row (neither commentary phrase, nor «среднесрочных») and therefore yield `outside the vocabulary`. The table now has 58 rows, every line has three cells.

## Method of the table derivation

Scratch scripts are in `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/` (session-bound, may be cleared). Plain scripts run with `python3 -I`; scripts that import `analyst` run with `uv run python` from the repository root.

- `ed6/dump.py` prints, for each of the case messages, the export text (via `exp.load()`, line breaks shown as " / ") and the expected result summarized (action class, deal, execution kind, stop, size, levels with share and base, uncertainty elements, wire causes, redundant close). `ed6/dump.txt` is its output.
- `ed6/auth.py <ids>` prints the authority entries of chosen messages, which showed where an element rests on a chart image and where on text.
- `ed6/rows.py` holds one regex per candidate row and prints, per row, which case messages match it; it also lists case messages that match no row. Reading its output gave the row ids and the consumption by longer rows (a share-bearing «закрыл …» row takes the «закрыл» a plain exit row would otherwise match).
- The table's Cases column was cross-checked against the docs by a script: every case id is in the table except the five outside-the-vocabulary messages (now 9015, 9118, 9165 only, after the commentary rows); no table id lies outside the case set.
- Method rule I used: a row is a whole wording drawn from a case message; qualifiers (size, price, base, market) are separate rows that act on the action row of their own line; rows of one action class on one reference merge into one fact (needed for 9103, whose two lines both close the deal); an action row yields a fact only for the reference it names. That last rule is what keeps 9280 and 9165 (which contain «Стоп в БУ», «вышел», «закрыл» in prose) from yielding facts.
- `ed6/stopless.py`: engine experiment on hand-built facts. 8742's entry holds stop `none`; the 8768-shaped change returns no stop today; the 8774-shaped change on an unknown deal returns no stop and only the `levels` uncertainty. The held-stop reading gives `none` plus the stop uncertainty for 8768 and nothing for 8774, which are the expected results.

## The case fit list

- 8833: header «📌 Открыл хэдж-шорты на 1D-ТФ:» is not the pin-header form; own row.
- 9280: the first «cреднесрочных» is spelled with a Latin `c` (U+0063); the row keys on «среднесрочных», matched by the second occurrence («для среднесрочных сделок»).
- 9280 and 9165 contain row words in prose; they stay without facts only through the reference requirement.
- 8741: the expected `execution kind` `market` has no authority entry.
- 8806 and 8941 contain hedging wording yet expect `commentary`: the reason category `hedging remark` is reached by no row.
- 8701: the new stop is image-sourced; a text-only change reports the held stop. 9227: the stop level is image-sourced but «Без БУ» carries no stop gap, because 9087 expects none. 8936: `market` comes only from the chart; text-only says `not stated`.
- «откупился» (8766, 8803) is not a row: the remark rule covers it and a row yielding nothing duplicates it.
- 9001's «Кроме товарки» is a qualifier row giving the `deal` gap.

## What the coordinator ruled that must not be reopened

- Part C: the profile lives under `profiles/` (top-level package beside `adapters/`), imports the domain, `ports` and the standard library only; the port is `ChannelProfileProtocol.interpret` over `MessageObservation`, not the `Observation` alias; edit and delete outcomes come from the flow.
- Option B for take division (note 05) is the razor's lean, not a decision; Phase 5's docs step chooses.
- The engine change (`_change` reports the ledger's held stop, the stop uncertainty when it is `none`) is a Phase 4 task. Today `_change` reports no stop where the fact states none.

## Open items I carry, none resolved

- `hedging remark` has no route; Marks still lists it among the reason categories.
- The bulk exit rows state side long only; there is no row for shorts and none for a bulk exit by named tickers.
- The alias «Стоп в БУ пока что НЕ» (O3) is my addition beyond the order's list of aliases.
- The ticker form is stated on the fact (uppercase), not "stored by the profile", because the profile holds no state.
- Docs now say "produced by the observation flow ... never by a channel profile" in § Edits and deletes; the order only asked for a fixed first sentence.

## Warnings for my successor

- The buffer's standing entries bind: closed lists instead of "every / any" rules, no counts that measure the tree in a spec, no position addresses, a spec states now / after / contact and no check.
- Python edits carry match-count asserts; `sed -i` fails on macOS.
- Never write "wordings such as" in the table; every wording that matters is a row with its case ids.
- Note 04's "Owner's words that are the reason" section is byte-identical on purpose; split at its heading and assert the tail unchanged.
- The tree holds uncommitted buffers of other heads (01, 02, 04); they are not mine.
