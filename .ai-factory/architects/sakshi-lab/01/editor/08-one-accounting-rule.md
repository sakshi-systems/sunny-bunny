Writer: `a6b6b317374039d7e`, relieved 2026-12-07.

# Editor hand snapshot — the one accounting rule for Phase 4's text vocabulary

What lies in no file. My predecessor's snapshot is `07-phase-4-vocabulary.md` in this folder (row derivation, the three-path accounting this round replaced, the first counts). My coordinator is the builder, head 01 (buffer `01/buffer.md`, read whole, never written). The work is committed and pushed as `34caca0` (amended onto `d542fc2`); at the relief the tree holds only another head's uncommitted buffer. I committed nothing.

## What the round was

The razor's cut, accepted by the builder: one accounting rule replaces the three unmatched-text paths (trailing clauses ignored; an unmatched line ignored only as Marks allows; the qualifier-only line with a leftover word). Four orders followed in the same session, each applied exactly: (1) the rule, case chatter as listed remarks, the worked clause split, note 04; (2) drop a restated sentence from the worked-example bullet; (3) the razor's catch that a listed remark may span a mark as a row's wording does; (4) the navigator's gaps: deal tag beside a remark, 8833's pin, four repeating action wordings, missing ids. The anchors are in `docs/workloads/telegram-signals.md`: § First channel text grammar → Reading the table ("Accounting" and the bullet after it, the references bullet), the table rows, "Repeating wordings with no row" (the Listed remarks bullet and the decided-outside bullets); § Result contract → Marks (the remark bullet, "Telling the profile's outcomes apart"). Note 04 (`.ai-factory/specs/trickster77777/04-interpret-the-first-channels-text.md`): "The bound" and item 3 of "Settled in the docs step" (item 8 already carried the `hedging remark` drop, so I left it).

## The engine's actual mechanics (ground truth for the doc's rule; where it is narrower than the doc)

Files: `eng3.py` (the one-rule engine, a subclass of `Eng` in `eng2.py`; read both).

- **Normalizing.** Casefold, ё to е, a tag is stripped from the line before matching wherever it stands (so a deal tag beside a row or a remark is just gone; its « - » is punctuation). `см.` and `т.к.` are rewritten to words with no mark (`eng3.py` patches `eng2.prenorm` for `т.к.`; `eng2.py` does `см.`).
- **Marks.** `. ! ? ; …` become a hard break and the line is split there before any matching. `, : ( )` become a soft break. So a row or a listed remark can span a comma, a colon or a bracket, and spans a sentence mark only through those two abbreviations. The doc says "unless the wording of one row or one listed remark spans it" for every mark; today the only wordings with a sentence mark are the row «На остаток поднял тейк повыше (см. скрин)» and the remark «Перечислять здесь досконально не буду, т.к. …». A future wording with a sentence mark of another kind needs an engine change, not a doc change. Said to the coordinator in the third order's report.
- **Matching.** Per segment all rows (A, Q and R, never O; only those whose reference the message has) are matched as whole-word regexes; longest match first, non-overlapping, ties by position then row index. Soft breaks inside a chosen match do not cut; the others cut clauses.
- **A clause is** `ok` when it holds a match and no leftover word (a leftover is any uncovered text with a word character, numbers included); `trivial` when it holds no match and every word is a number or an uppercase letters-and-digits token of the original line; otherwise `bad`. Pin lines (the three `PINLINE` patterns) and tag-only lines are skipped. «РИСК» and the other R rows now match in any clause, so «Высокий риск» is a `bad` clause (a leftover «высокий»).
- **A message** is `facts` when some A row is in an `ok` clause and nothing is `bad`; `outside` when facts exist and a `bad` clause exists; with no fact it is `outcome` when an O row matches the whole normalized text, else `outside`. An empty text is `voice` when the media says so.
- **Two places where the engine is looser than the doc, neither live today.** (a) A message whose only A match sits in a `bad` clause has no fact, so an O row can still make it an outcome; the doc says an unaccounted clause beats an outcome row. No export message is in that shape (the three outcomes are 8806, 8941, 9280, none with an A match). (b) 8833's 📌 line is not a pin by the pin patterns; the engine reads it as the row's wording with the listed tags as its reference. The doc now says so.

## Judgment calls and why

1. **A mark ends a clause unless a row or a listed remark spans it, sentence marks included.** Without it 9277's «…, т.к. …» cannot be listed (the abbreviation splits into «т» and «к»); the engine already treated «см.» whole for 9111. Flagged in the first report.
2. **"The pin line is the message's pin"** is in the row bullet of Accounting so the Серебро and Золото pins count as accounted. Else they would be a fourth thing beside the three.
3. **The rule's scope is "a message that matches an action row".** A message with none is told by the outcome rows (8806, 8941, 9280), which would otherwise be not processed.
4. **Case chatter listed only where no action is stated.** Listed with a note where the clause is an intention with nothing posted: 8790, 8794, 8807, 9164; 8804's «Возможно захэджируюсь шортом» is the owner's own hedging remark (O5). Borderline, listed: 9046's «Которые не откупились» (a relative clause that narrows no selector a cancel would not already narrow), 8753's «Попробую». The case files' own `basis` lines name these as remarks or intentions (`reference/telegram-signals/cases/`: 9164, 9277, 8790's case, xrp_l_16, eth_l_19). No case clause stated an action no row covers, so nothing was withheld.
5. **Qualifier «по текущим» instead of two full rows.** The two messages (9010, 9233) have different full wordings; only the tail repeats and its meaning is already decided (the row «закрыл остаток по текущим», «по текущей цене»). Execution kind `market`.
6. **«закрыл в микро-профит» mapped as 9104's row.** It keeps execution kind `not stated`; O21 says a trader's «микро-» exit is a market order, and the existing 9104 row plus its qualifier «считаю что в ноль» is how the table already reads that, so I did not widen it.
7. **«у финального тейка» decided outside, not a listed remark.** It names a place, not a price, and no ruling reads it as a level; a remark would drop the place unseen. 9238 stays not processed through it although «закрыл его руками» is a row.
8. **Qualifier «этого лонга» added as a row that changes no verdict today.** The navigator named «закрыл остаток этого лонга» as occurring in 9139 and 9199; the wording occurs once (9199 reads «закрыл половину этого лонга»). Only the tail repeats (9139, 9199, 9226), and it names the deal the tag already names. Added for consistency with 5, and flagged: both 9139 and 9199 carry other unaccounted lines, so no verdict moves. The coordinator may cut it; if so remove it from `rows3.py` and the Exits table line.
9. **8833's pin exception** is one sentence in the references bullet, not a change to the pin definition.
10. **Note 04 item 3** now says the `_change` held-stop change is part of "Phase 4's first engine task, with item 8". The order said "first task"; Phase 4 has no decomposed tasks yet, so the phrase mirrors item 8.
11. **The table cites messages that carry a wording, not only ones that give facts.** Exceptions: «закрыл в микро-профит» cites 9076 (not processed, «уже спорно выглядит»); «этого лонга» cites 9199 and 9226; «Поставил новую отложку по дневке» cites 8723 with "no pin, no fact" as before.

## Current counts (the export's 576 messages)

- All 576: 406 facts, 165 outside, 3 outcomes (8806, 8941, 9280), 2 voice (8787, 9284).
- The 520 tagged or pinned: 401 facts, 117 outside, 2 outcomes. The other 56: 5 facts (8703, 9001, 9025, 9046, 9277), 48 outside, 1 outcome, 2 voice.
- The 60 case messages classify as expected: 52 facts, 3 outside (9015, 9118, 9165), 3 outcomes, 2 voice. 8981, 8796, 9156, 9255, 8931 and 9242 are not processed.
- Against the old engine (417 facts, 154 outside) 17 messages differ. 14 went facts to outside: 8721, 8734, 8747, 8882, 8934, 8978, 8981, 8984, 9041, 9195, 9202, 9224, 9265, 9268, each by a clause that was trailing before and is unlisted now; none repeats across messages. 3 went outside to facts through the new rows: 9010, 9233, 9116.
- Partial-take check: final-exit rows next to a partial cue fire only in 8741 and 9045, whose wordings state the remainder. Synthetic tags: «закрыл половину, стоп в БУ» gives a partial take and the stop move; «закрыл, стоп в БУ», «закрыл четверть, стоп в БУ», «закрыл половину и стоп в БУ» and «закрыл половину позиции, стоп в БУ» leave the message outside.

## How to run (scratch, session-bound: `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/ed8/`; may be cleared)

Run each as `python3 -I <script>` from that directory. If the directory is gone, the export's two HTML pages are the source of `msgs.json` (576 messages, built by `parse.py` there).

- `rows3.py`: the table's single source. One `row(wording, kind, reference, section, class, fact-cell, case-ids, export-examples)` per row; kinds `A`, `Q`, `O`, `R`. Importing it gives the list `R`. The table lines of the doc were generated from it (`gen.py`, `gen.table(section)`), but the doc has been edited by hand since: the Listed remarks block is hand-written (the R rows must be kept in step with it by hand), and the three newest table lines were inserted by `apply6.py`. `rows3_before.py` and `rows3_before2.py` are copies before the case chatter and before the last three rows.
- `eng3.py`: the engine; imports `eng2.py` and `msgs.json`. Not run by itself.
- `t2n.py`: prints the verdict of every case message (reads the case files in the repository) plus the `bad` clauses. `python3 -I t2n.py | awk 'NR>1 && $2!="facts"{print $1,$2}'` must print exactly 8787, 8806, 8941, 9015, 9118, 9165, 9280, 9284.
- `counts.py`: the count table for all 576, the 520 tagged or pinned, the other 56; compares the old engine on `rows3_before2.py` with the new; lists the changed messages and the verdicts of the six residuals.
- `t3n.py` (per-row counts, repeating `bad` clauses), `t4n.py` (listed case ids against rows chosen; prints the «РИСК» chosen in 9280, harmless), `t5n.py` (the new-row occurrence check, which reports 8723's row as its one expected problem, and the partial-take check), `show.py <ids>` (the text, the verdict and the `bad` clauses of given messages).
- `apply5.py` and `apply6.py` are the edit scripts of this round, already applied and not rerunnable; `apply2.py` to `apply4.py` are older and would overwrite today's doc if rerun. A sync check for the doc is to compare every `gen.table(section)` line against the doc text and every R row's wording against the Listed remarks block.

## Open, not decided by me

- The two engine looseness points above; a mismatch only matters if the table grows a sentence-mark wording or an outcome wording beside an action clause.
- 8941 also carries «готово» (commentary through its row); the «готово» entry cites only the action messages.
- The Announcements table heading still says "(reference: tag; the message opens with the pin)" while two rows in it name listed tags; the references bullet carries the exception.

## Warnings for my successor

- The buffer's standing entries bind (`02/buffer.md` is the razor's; the builder's is `01/buffer.md`): closed lists, no counts measuring the tree in a spec, no position addresses, no "such as". Python edits with match-count asserts; `sed -i` on macOS needs `sed -i ''`.
- The listed remarks, the accounting bullet and the Marks remark bullet state one rule together; change them together.
- Every message count above is the export's, measured by this engine; re-run `counts.py` instead of trusting the numbers after any row change.
