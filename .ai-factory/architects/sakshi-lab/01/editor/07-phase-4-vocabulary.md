Writer: `a56cf008cb45cc697`, relieved 2026-12-07.

# Editor hand snapshot — the Phase 4 vocabulary bound: repeating wordings, line accounting, closed remarks

What lies in no file. My predecessor's snapshot is `06-phase-4-docs-step.md` in this folder (the first phrase table, the discriminator fix). My coordinator is the builder, head 01 (buffer `01/buffer.md`, read whole, never written). I committed nothing; the tree holds my edits to `docs/workloads/telegram-signals.md` and note 04 uncommitted (the earlier hedging-remark and whole-word edits already went into `5fd1bb2`).

## Why the table changed (the navigator's objection, head 03)

The navigator measured the export against the 06 table: bare rows «закрыл»/«вышел» matched inside any line, and the old remark rule made all unmatched text of a matched message "a remark, whatever it says", so `#neo_l_3 - закрыл половину, стоп в БУ` read as a `final exit` with «половину» dropped. Second objection: the case set is the wrong source of "standard"; the owner's O5 criterion is «стандартные сообщения, которые повторяются». The builder accepted both. The owner's words behind it: O4 («если не парсятся стандартным словарём надо игнорировать с пометкой, что сообщение не обработано»), O5. The coordinator's rulings, which must not be reopened:

- Flags 1 and 2 of my second report are accepted: accounting is clause-level with the trailing-clause allowance, and single-use case wordings stand as full rows.
- The remark rule is a closed list (third order, done): an unmatched line inside an action message is ignored only as a listed remark or a trivial line; any other makes the message not processed.

## What the docs say now (anchors, no restatement)

- `docs/workloads/telegram-signals.md` § First channel text grammar: the source paragraph (threshold "at least two messages of the saved export", O5, case-set wordings stay), "Reading the table" (е/ё equal, whole words, **Accounting**, references, qualifier attach), the six table sections with a "Messages" column (case ids, then "export" examples), "Repeating wordings with no row" (the listed remarks, the two decided-outside families), Aliases.
- § Result contract → Marks: the remark bullet (closed list), the outcomes discriminator (outcome rows take no part in the accounting).
- § Deal meaning → Unusual wording: a pointer only.
- Note 04 `04-interpret-the-first-channels-text.md`, "The shape the phase needs": "The bound" and the profile-checks bullet.

## Row derivation (the method; the table is generated from data, not typed)

Scratch dir (session-bound, may be cleared): `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/ed8/`. Plain scripts run as `python3 -I <script>` from that directory. They were copied from the navigator's scratchpad (`.../c24af186-440b-4ccd-afb8-b3a4d0a5575e/scratchpad/`: `parse.py`, `rows.py`, `engine.py`, `run.py`, `classify.py`, `groups.py`, `p5.py`, `p6.py`, `msgs.json` = the export's two HTML pages parsed to 576 messages) with the paths rewritten; I did not run the navigator's own copies.

- `rows3.py`: the table's single source: one `row(wording, kind, reference, section, class, fact-cell, case-ids, export-examples)` per row. Kinds: `A` action, `Q` qualifier, `O` outcome, `R` listed remark. Templates use `<N> <M> <P> <price> <TICKER> <TF> <k>` slots.
- `gen.py`: renders the six tables from `rows3.py` (`python3 -I gen.py`). `apply.py`, `apply2.py`, `apply3.py`, `apply4.py` are the Python edit scripts with match-count asserts, in the order run; apply2 regenerates the table region and can be rerun to refresh it (it asserts the region markers).
- `eng2.py`: my engine (`eng2_v1.py` is the version before closed remarks). It normalizes (casefold, ё→е, punctuation to soft/hard breaks, `см.` kept whole), compiles each template to a whole-word regex, matches per line, picks the longest non-overlapping matches, cuts clauses at breaks outside matches, accounts every clause up to the line's last matched clause, classifies a message as `facts | outside | outcome | voice`.
- `lines.py`: the line-wording count that gave the repeating wordings. A wording = a line with tag removed and numbers/prices/tickers as slots; threshold ≥2 messages. 54 line keys repeat; the ones that are action wordings became rows; the rest are structure or the listed remarks.
- `t2.py` (every case message's verdict), `t3.py` (stats; imports `rows3`; prints per-row counts, repeating bad clauses, repeating remark clauses), `t4.py` (listed case ids vs rows chosen), `t5.py` (new-row occurrence check and the partial-take-vs-final-exit check). Run `t3.py` first for the counts; `t2.py | awk '$2!="facts"'` must print only 8787, 8806, 8941, 9015, 9118, 9165, 9280, 9284.

Derivation rules I used:
- A row is a whole wording of a clause; no bare word. Rows may span a comma (e.g. «откупился, но вышел около ноля»).
- Rows come from (a) case-set wordings, kept; (b) clause wordings that occur in ≥2 messages; each new row carries its authority in the Fact cell (owner ruling, a form of another row, or a team decision with its reason) and 2-3 export ids. Wordings that occur once are outside.
- Repeating wordings with no clear reading are decided in the docs block: «убрал отложку …» family and «готово» outside by decision; no-action wordings are listed remarks.
- Whole-line key counting for new rows is by clause occurrence; a row's examples must fire and give facts (the one exception is «Поставил новую отложку по дневке», whose 8723 has no pin and is cited as "no pin, no fact").

## Accounting semantics (as implemented, equals the docs)

- A line (tag stripped, pin line excluded) is cut into clauses: `. ! ? ;` always end a clause; `, : ( )` end it unless one row's wording spans it.
- A line with an action row must be accounted whole up to its last matched clause (no leftover word, no unmatched clause); the clauses after the last matched one are ignored. A leftover there makes the whole message `outside the vocabulary`.
- A line with no action row: if it is a listed remark (R rows, tried only when the line has no A row; they never count as "last matched clause" in a line with an A row) or holds only emoji, punctuation, numbers, uppercase tickers or tags, it is ignored; a qualifier-only line accounted whole attaches to the nearest action row before it; any other such line makes the message not processed.
- Rows whose reference the message lacks take no part (so 9280's «Стоп в БУ» has no tag and the message is told by the outcome rows). Outcome rows are matched anywhere in the text but only when no fact is yielded and nothing is outside.

## Counts (current)

- All 576 export messages: 417 facts, 154 outside, 3 outcomes (8806, 8941, 9280), 2 voice (8787, 9284).
- The 520 tagged or pinned messages: 412 facts, 106 outside, 2 outcomes. The other 56: 5 facts (8703, 9001, 9025, 9046, 9277), 48 outside, 1 outcome, 2 voice.
- Before this order (open remark rule): 430 facts, 141 outside. 13 messages moved facts→outside because an unlisted line is now outside: 8796, 8905, 8931, 9007, 9013, 9077, 9113, 9156, 9235, 9240, 9242, 9255, 9296.
- Before the whole second pass, on the navigator's own categories for the 520: 286 clean, 144+56 with leftover words (wrong signals), 34 unmatched.
- Table rows: 58 → 84 (with the voice row and 3 outcome rows); listed remarks: 10 repeating + 9 case wordings (not table rows, in the docs block).
- All 60 case messages classify as expected. 8796, 9156, 9255, 8931, 9242 are now not processed; 8981 is not (flag 1).
- No partial-take wording becomes a final exit: final-exit rows fire next to a fraction or «остатка» only in the case wordings 8741 and 9045, which state the remainder; `neo`-style tests: «закрыл половину, стоп в БУ» → partial take + stop move; «закрыл, стоп в БУ», «закрыл четверть, стоп в БУ», «закрыл половину и стоп в БУ», «закрыл половину позиции, стоп в БУ» → not processed.

## Flags (open, none decided by me)

1. **8981** (`закрыл половину, на остаток сделал 2 тейка (см. скрин)`): the second clause states a take-level change but sits after the line's last matched clause, so the trailing-clause allowance (accepted by the coordinator) ignores it: the message yields the partial take and the stop move and drops the take-level change. Same shape, harmless: 8882 («верхний ТП без изменений»), 8747 (stats).
2. Four old clean messages are outside because their pin wording occurs once: 8893 (Медь), 8946 (Нефть), 9295 (Озон), 9298 (Лукойл). Pins repeat for Серебро (3) and Золото (2) only.
3. The listed case remarks are single-use full-line wordings; the longer prose lines are listed by their first sentence only (the rest is trailing). 8794's «Поменяю отложку …» states an intention (listed, flagged in the docs as such).
4. Stats-line variants with a tail («Сняли … роста менее чем за 4 дня», «… за 6 дней») are single lines, hence unlisted: 9235, 9240 are outside, though «закрыл финальный тейк» is a row.
5. Messages whose action clause precedes prose in a message line without a break (e.g. «ладно, закрыл остаток по текущим») are outside (the leading clause is unaccounted). 9266 is one.
6. The listed remark «РИСК» is matched only as a whole line; «Высокий риск» after a sentence mark is a trailing clause (8934 stays facts).

## Warnings for my successor

- The buffer's standing entries bind: closed lists instead of "every / any" rules, no counts that measure the tree written into a spec, no position addresses, a spec states now / after / contact and no check. Python edits with match-count asserts; `sed -i` fails on macOS (use `sed -i ''` or Python).
- `rows3.py` is the source of the doc tables; edit it, rerun `apply2.py`-style region regeneration, then recheck sync (`gen.table(s)` lines are all in the doc block).
- The doc's Marks remark bullet, the accounting bullet and the "Repeating wordings with no row" block must change together: they state one rule.
- Never write "such as" or "wordings such as" in the table or its block; every wording that matters is a row or a listed remark with ids.
- The tree holds uncommitted buffers of other heads; they are not mine.
