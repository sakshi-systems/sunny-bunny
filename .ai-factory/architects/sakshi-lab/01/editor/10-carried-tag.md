Writer: `a0d41c015851b28c3`, relieved 2026-12-07.

# Editor hand snapshot — the carried tag: measuring rule B and applying the repair of 4.9

What lies in no file. My predecessors' snapshots are `08-one-accounting-rule.md` (the scratch engine `eng3.py` and its counts) and `09-phase-4-decomposition.md` in this folder; read `08` first for the engine this round measured against. My coordinator is the builder, head 01 (buffer `01/buffer.md`, read whole, never written). My work is committed and pushed by the coordinator as `bb766b4`; I committed nothing and the run owns the tree.

## What the rounds were

1. **REPORT-ONLY**: measure rule B (a tagless line takes the tag of the nearest line above it that opens with a tag; a pinned message keeps its last-lone-tag-line rule; a line above every tag-opening line takes none) on the export through the landed `TradersTeamProfile.interpret`, on the 60 case messages, against the message-level reference rule the vocabulary bound was accepted on, and against the expectations of specs 0024 and 0026 to 0030. Writing nothing in the repository.
2. **APPLY-EDIT** (arrived mid-round): the coordinator took B with lone tag lines **not** opening a tag, and ordered the repair: docs references bullet, spec 0021 **Tag** pin, the split of 4.9 into 4.9.1 (new spec 0031) and 4.9.2 (spec 0026 kept), one pointer line each in 0026 and 0027, the full reset of the 4.9 plan and sidecar, and a `## 2026-12-07` section in the rescue report `/Users/Shared/sakshi-lab/skills/.ai-factory/rescue-reports/testlab-sakshi/0004-4-9-planner-escalated.md`. The anchors are in that report and in the diff `bb766b4`; they are not copied here.
3. **APPLY-EDIT**: this snapshot.

## The result, and why the coordinator's choice stands

- **B equals the accepted message-level rule on the whole export** when lone tag lines do not open a tag. The accepted bound's rule is `Eng.refs` in `ed8/eng2.py`: one flag set per message, `'tag'` true for every line once any non-lone line opens with a tag, or the message is pinned and holds a lone line; it assigns no deal at all. So "the first tag" of the escalation's option A is nowhere in the scratch engine; the deal question was never measured by the bound, only whether a tag reference exists. I measured the deal separately against the case results' `deal` field.
- **Reasoning for lone lines not opening**: with them opening, 9119 binds its tagless line to `theta_l_6` alone, one deal of three. Everything else was indifferent, so the choice rests on that one message and on principle (a list of lone tags is the `listed tags` reference's, not a carried tag's).

## Counts under each rule (the export's 576 messages)

Landed profile (`interpret`, rows of families 4.4 to 4.8 only), identical landed and under B, and under both lone-line variants:

- 280 messages with facts holding 283 facts (`deferred entry` 76, `pending change` 97, `market entry` 93, `pending cancel` 9, `add-on` 2, `entry` 5, `partial take` 1); 291 `not processed` / `outside the vocabulary`; 2 `no signal` / `voice message`; 2 `no signal` / `commentary`; 1 `no signal` / `companion label`.
- At `read`: 384 facts in 381 messages landed, 386 in 383 under B. The two added: 8947 (`partial take`, `chr_l_5`, wording «Закрыл еще половину остатка по текущей цене» under «#chr_l_5 - эх, каплю не достало до верхнего ТП на байбите») and 9113 (`partial take`, `xag_l_3`, «Закрыл 1/3 позы» under «#xag_l_3 - откупился и отскочил прямо от лимитки»). Neither is a case message; both stay not processed because their first line is unaccounted. The span-level diff (`spans.py`) shows these two lines are the only lines in the export whose references change at the landed rows.
- The repo's own 275 tests pass unchanged against the patched reader and against the landed one.
- Of the 60 case messages: landed and B are identical at both layers; 28 match the oracle through `interpret` at the landed rows, the rest wait for 4.9 to 4.12.

Scratch engine with all 136 rows (`eng4.py`, three modes; the message-level mode reproduces `08`'s counts):

| rule | facts | outside | outcome | voice |
|---|---|---|---|---|
| message-level (`eng3` as is) | 408 | 163 | 3 | 2 |
| B, lone lines opening | 408 | 163 | 3 | 2 |
| B, lone lines not opening | 408 | 163 | 3 | 2 |
| same-line rule (the landed reader's, approximately) | 328 | 243 | 3 | 2 |

- Same-line to B moves 80 messages from outside to facts (8702, 8713, 8743, 8746, 8776, 8779, 8831, 8832, 8864, 8895, 8917, 8936, 8942, 8948 and the rest of the 80, all the shape tagged first line plus a tagless «Стоп в БУ» or «Без БУ…» line). 94 messages bind a tag-reference row newly under B; the other 14 stay outside (8796, 8916, 8925, 8930, 8931, 8947, 8981, 9077, 9113, 9119, 9156, 9199, 9226, 9255) because another clause is unaccounted.
- Under B all 60 case messages give the case's class set, and every tag-reference fact's tag equals the case's `deal` except 8803, 8870, 9164, whose deals come from listed tags.
- Nine case messages gain a reference from B: 8702, 8776, 8779, 8936, 8948, 9087, 9103, 9111, 9227.

## Facts about the export that settle questions without a script

- All 178 pinned messages carry exactly one lone tag line, it is the last non-empty line, and none has an own-tagged line: pinned messages are untouched by every variant, and the scratch engine's "any lone line" and the reader's "last lone line" coincide there.
- No message has two non-lone lines opening with different tags. The 16 messages with several tags carry them as lone lines (8712, 8723, 8734, 8760, 8785, 8803, 8870, 8957, 8958, 8978, 9023, 9119, 9130, 9164, 9171, 9173); 8803 is the only one with an own-tagged line and lone lines. So "a multi-tag message where B picks a different deal than the first tag" has no instance but 9119 (lone-opening variant).
- No message has a tagless text line above its first non-lone tag-opening line.
- The reader's and `eng2`'s definitions of "opens with a tag" and "lone tag line" agree on every line of the export.
- In the landed code every qualifier row has reference `"none"`; in the scratch `rows3.py` qualifier rows have reference `tag`. So the scratch bindings of the qualifiers in 8779 and 9103 depend on B, the landed ones do not. The docs' Takes, Stops and Exits sections say "reference: tag unless the row says otherwise", and spec 0028 states no qualifier reference. I judged 0028 needs no line (any reading is satisfied by B); the coordinator confirmed.

## The exposures I named (both live only if a later row makes them so)

- **9119**: `#rsr_l_9` / `#arb_l_9` / `#theta_l_6` / «Эти 3 сделки закрыл по текущим, в небольшой убыток…». Under the lone-opening variant a tag-reference row on the last line would bind to `theta_l_6` alone. Resolved by the choice; 0031 tests that three lone lines plus «закрыл половину» read no fact.
- **9226**: «#eth_l_20 - закрыл вторую половину этого лонга по текущим» / «В итоге сняли более +30% чистого роста в эфире…» / «Сделка на 3 СП закрыта в полный профит» / «Well Done». The qualifier «на ⟨N⟩ СП» binds on the closing line to `eth_l_20` under B. It changes nothing today: a qualifier names no class of a close row, and the final-exit rows are not landed. A later row of reference `tag` on that closing line, or a size-effect that learns a close, would read the paragraph under the first line's deal. Spec 0031 Contact names the general case (a later paragraph takes the tag above it).
- **8803**: the line «А вот эти 2 лимитки снял:» takes `link_l_11` as its carried tag but its row has reference `listed tags` and ignores it; a tag-reference cancel wording on that line (none exists) would cancel `link_l_11`. Facts: `zec_l_10`, `trx_l_9`, nothing for `link_l_11`, in the landed profile and under every variant.

## The patched reader and its variants

`ed10/patched/analyst/profiles/traders_team/reading.py` is a copy of the landed reader with `_analyse` changed to keep `carried` (diff against `ed10/landed/analyst/profiles/traders_team/reading.py` shows the whole change) and a module dict `VARIANT`:

- `lone_opens` (default True, the literal reading: a lone tag line also sets the carried tag) and `lone_opens: false` (the repair as adopted: a lone tag line never sets it);
- `pin_falls_back` (default False): a pinned message whose last non-empty line is not a lone tag line takes the carried tag; irrelevant on the export (no such pinned message).

All variants give identical `interpret` and `read` output on the export, except that `lone_opens: true` binds 9119's `по текущим` qualifier span. The shipped code is not the patch: the implementer writes `_analyse` from spec 0031, and the adopted variant is the `lone_opens: false` one. The scratch engine's `Eng4(rows, mode, lone_opens)` has modes `msg`, `B`, `same`.

## Scripts in `ed10/` (scratchpad `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/ed10/`; session-bound, may be cleared)

Two interpreters. The landed-code scripts import the project package and pydantic, so run them with `/Users/Shared/sakshi-lab/testlab-sakshi/.venv/bin/python -I` from `ed10/`; the scratch-engine scripts are stdlib only, `python3 -I`. A script inserts its own `sys.path` entries, because `-I` ignores `PYTHONPATH` and cannot import a neighbour on its own.

Landed-code layer (copies of `src/analyst` in `landed/` and `patched/`, the oracle copy in `t/` with its `CASES` and `DOCS` paths set to the repository, since `parents[1]` lies in the scratch):

- `run.py <landed|patched> '<VARIANT json>' <out.json>`: every message through `TradersTeamProfile.interpret` and `read`; writes the per-message verdict and facts. `cmp.py <a> <b>` (names without `.json`) prints counts by kind and reason, per-class fact counts, and the messages that change at `interpret` and at `read`. Outputs kept: `r_landed.json`, `r_B.json`, `r_B2.json` (lone lines not opening), `r_B3.json` (pin fallback).
- `spans.py <which> '<variant>' <out.json>`: the reader's private `_analyse` spans per line (row wording, role, references); the diff of `sp_landed.json` against `sp_B.json` gives the lines whose references changed (8947 and 9113 only).
- `cases.py <which> '<variant>'`: the 60 case messages through `interpret` and the oracle (`mismatches`), plus a read-layer comparison on the landed classes only; writes `cases_<which>_x.json`.
- `proj_landed/` and `proj_patched/`: the scratch copies of the repo layout (src, tests, symlinked `reference` and `docs`); run `PYTHONPATH=<proj>/src .venv/bin/python -m pytest -p no:cacheprovider -q` inside each. I checked that the imported module is the scratch one.

Scratch-engine layer (all 136 rows; imports `ed8/eng3.py`, `rows3.py`, `msgs.json`):

- `eng4.py`: `Eng4`, the per-line reference engine with the three modes above.
- `full.py`: verdicts of all 576 under each mode and the lists of messages that change between modes (the table above, the 80).
- `bind.py`: messages whose chosen rows or clause kinds differ between message-level and B, and the multi-tag messages with the rows each tag-reference match gets (finds 9119).
- `deal.py`, `pin.py`: tagless lines above the first opener (none), tag-reference matches whose B tag differs from the first opener (9119 only), messages with several own-tagged lines (none), the pinned-message statistics.
- `casefull.py`, `casefull2.py`: per case message the class set under B against the case, and the tag-reference rows newly bound under B versus the same-line rule (`allB.json` keeps the 94 ids); `deals_vs_cases.py`: B's (class, tag) against the case's (class, `deal`).
- `cited.py`: for every row's cited case and export ids, whether the row stands on a tagless line and whether B binds it (25 tagless-line matches of the 113 tag-reference matches, none unbound under B).
- `dump94.py` writes `dump94.txt`: the text of the 94 newly bound messages with the row marks per line; this is what I read to judge point 5 (no fact the channel did not mean).

The class names of the scratch rows map from `cls` as in the head of `casefull.py` (`ptake` partial take, `tlchange` take-level change, `stopbe` stop move to breakeven, `suppress` breakeven suppression, `final` final exit, and so on).

## Judgment calls and how they were ruled

- I read "opens with a tag" literally first (lone lines included) and said so; the coordinator then chose the other variant. The Tag pin in 0021 and the docs bullet now say "opens with a tag and carries more than tags" / "is not a lone tag line".
- Spec 0031's Contact carries the sentence "every landed test stays green, and the verdict of `interpret` on each export message is unchanged at the landed rows". It is a measurement and a non-effect, against the buffer's standing entries; the coordinator ordered it and ruled it stays.
- The 4.9.1 contract line is 719 characters, over the ~600 target and inside the 400 to 1000 range; the coordinator ruled it stays.
- 0026 and 0027 got their pointer line in **Now**, not in Contact (the wording is what is true now with 4.9.1 landed). 0028 got none (above).
- The 0027 pointer names the case messages only; the cited export messages (`Пока что без БУ` at 8991, 8997, 8998, `Без БУ пока что` at 9005, 9032, 9035, `Без БУ пока` at 9161 and 9113) stand on tagless lines too and are covered by the pin in 0021, not by that sentence.

## Open, not decided by me

- 0031's tests do not assert `interpret` for 8947 and 9113 (only the Contact states they stay outside).
- Rows added by 4.9.2 to 4.12 that carry reference `tag` on a closing paragraph (9226's shape) are the one place the carried tag could read a fact the channel did not mean; a plan review of those tasks may meet it. The family specs 0028 and 0029 say nothing of it.
- Whether the scratch engine's `rows3.py` qualifier references (`tag`) should be reconciled with the code's `"none"` before the docs step of any later phase measures again.

## Warnings for my successor

- The buffer's standing entries bind: counts rule (the counts above are measurements of this export and of this engine, not for a spec), closed lists, no position addresses, a spec is Now / After / Contact.
- `python3 -I` cannot import a helper from the script's directory; every script of mine inserts its path first. Writing a `.pyc` into the scratch is harmless; none was written into the repository.
- If `ed10/` is gone, the export's two HTML pages are the source of `ed8/msgs.json`; the landed-code layer needs only a copy of `src/analyst`, the oracle `tests/profile_oracle.py` with its two paths pointed at the repository, and the project's `.venv`.
