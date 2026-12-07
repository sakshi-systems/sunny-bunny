# Plan: Interpret listed-tag and bulk exits

## Context
Five closing wordings from the [Exits table](docs/workloads/telegram-signals.md#first-channel-text-grammar) still yield nothing. Three of them close each deal named by a lone tag line. The other two close every open long except the tickers named after the wording. This task adds those rows to `rows/exits.py`, following the task spec `.ai-factory/specs/trickster77777/0029-interpret-listed-tag-and-bulk-exits.md`. Today 8870, 9164, 9277 and 9025 all come back as `not processed`/`outside the vocabulary`. The listed remarks for 9164 and 9277 are already in `rows/remarks.py`.

Two code facts shape the plan:
- **A row's selector is fixed in advance.** `Row.bulk` holds one constant `BulkReference`, and `_references_of` in `reading.py` reads it before any match. A tickers-by-exception selector has to be built from what each match captured.
- **The ticker list must be part of the match.** The row's pattern comes from its docs wording through `compile_wording`. The list after «КРОМЕ:» contains the word «и», and `_line_accounted` treats any word outside a match as unaccounted. Uppercase tickers alone count as symbols, but «и» does not. So the pattern has to match the list too, while the row's `wording` stays exactly the docs string, because 4.13 compares the two.

## Settings
- Testing: yes (the task names `tests/test_profile_exits.py`, `tests/profile_expectations.py` and the cited check)
- Logging: minimal
- Docs: no

## Tasks

### Row machinery

- [ ] **Build a row's bulk selector from its match**
  Files: `src/analyst/profiles/traders_team/table.py`, `src/analyst/profiles/traders_team/reading.py`, `src/analyst/profiles/traders_team/rows/pendings.py`
  - Change `Row.bulk` from `BulkReference | None` to `Callable[[Mapping[str, str]], BulkReference] | None`, a function of the match's slot values.
    - Keep the `__post_init__` check that a bulk action row has a selector and only it has one.
    - Update that check's comment.
  - In `pendings.py`, the two «all remaining pendings» rows pass a function that returns the existing `_ALL_REMAINING_PENDINGS`. Their behaviour stays the same, and `tests/test_profile_pendings.py` (9001, 9046) must still pass.
  - In `reading.py`, `_references_of` no longer reads `row.bulk` up front.
    - For `"bulk"` it returns a marker meaning "resolved per match", for example `()` for a bulk action row.
    - In `_candidates`, each match of a bulk action row gets `references=(row.bulk(slots),)`. This includes alias matches, which use their stated slots.
    - Keep the guard that raises when an action row's reference has no reading. Apply it so that a bulk row whose references are set per match is never flagged as unreadable.

- [ ] **Let a row's pattern take a trailing ticker list** (depends on Build a row's bulk selector from its match)
  Files: `src/analyst/profiles/traders_team/table.py`
  - Add a slot `TICKERS` to `_SLOTS`: one or more `[0-9A-Za-z]+` tickers. They are separated by a comma (with optional spaces) or by the whole word «и». Because the pattern is compiled with `re.IGNORECASE`, «И» also matches.
  - Add an optional field to `Row`, e.g. `trailing: str = ""`. It holds slot text that is appended to the wording only when the pattern is compiled. `__post_init__` compiles `compile_wording(self.wording + self.trailing)`, and `wording` stays the docs string.
  - Add a helper next to `price`, e.g. `tickers(slots) -> tuple[str, ...]`.
    - It splits the `TICKERS` value **without regard to case**, matching the case-blind pattern: `re.split(r"\s*,\s*|\s+и\s+", value, flags=re.IGNORECASE)`.
    - It trims each part, uppercases it and keeps the written order.
    - With this split, «BTC И ETH» gives `("BTC", "ETH")`, not one ticker `"BTC И ETH"`. That single ticker would except nothing, so the BTC and ETH longs would close with no error.
  - Check two things about the match:
    - The wording's trailing «:» (a separator run) followed by the slot matches `КРОМЕ: BTC, ETH, … и AVAX` as one span.
    - The span still ends at a word boundary.

### Exit rows

- [ ] **Add the listed-tags exit rows** (depends on Build a row's bulk selector from its match)
  Files: `src/analyst/profiles/traders_team/rows/exits.py`
  Add these rows at the end of `EXIT_ROWS`, in the docs table order:
  - «Вот эти ⟨N⟩ позы закрыл около ноля и в микро-убыток в случае с ⟨TICKER⟩», reference `"listed tags"`, `build=_position_at_market`.
    - It gives one `final exit` per listed tag, as «вышел в ноль» does: one exit level with no price, share 1 on `position`, kind `market`, no gaps.
    - Its ⟨N⟩ and ⟨TICKER⟩ state nothing.
  - «Закрыл все эти оставшиеся лонги в общий убыток» and «Закрыл эти лонги», reference `"listed tags"`, `build=_remainder_not_stated`. Each gives share 1 on `remainder`, kind `not stated`, and the `execution kind` gap (`EXECUTION_KIND_NOT_STATED`).

  `_accept` prefers the longer span, so the 8870 wording must win over the shorter «закрыл около ноля» and «около ноля» inside it. Those tag rows do not take part anyway, because a lone tag line never sets the carried tag.

- [ ] **Add the tickers-by-exception bulk exit rows** (depends on Let a row's pattern take a trailing ticker list, Add the listed-tags exit rows)
  Files: `src/analyst/profiles/traders_team/rows/exits.py`
  - Add a build `_bulk_exit(slots)` that returns `Elements` with:
    - `action_class="bulk exit"`
    - `execution_kind="not stated"`
    - `levels=()`, because the engine rejects levels on a bulk exit
    - no size and no stop
    - the `execution kind` gap
  - Add «Закрыл все оставшиеся лонги, КРОМЕ:» with reference `"bulk"`, the ticker-list trailing slot, and `bulk=lambda slots: BulkReference("tickers by exception", tickers(slots), "long")`.
  - Add «из последних лонгов оставил только ⟨TICKER⟩» with reference `"bulk"` and a `bulk` that gives `BulkReference("tickers by exception", (slots["TICKER"].upper(),), "long")`.
  - Both rows state direction `long`, read from «лонгов», and never `None`: a `None` direction would select both sides. Tickers are uppercase because the engine compares tickers by spelling.
  - Check the result with `read` and `accounted`. Each input below must yield its facts and be fully accounted:
    - messages 8870, 9164, 9277 and 9025;
    - the hand-built «Закрыл все оставшиеся лонги, КРОМЕ: btc и eth» and «…КРОМЕ: btc И eth».

    The tails of 9164 and 9277 must be covered by the existing remarks, and the «—» line counts as symbols only.

### Tests

- [ ] **Profile tests for the listed-tag and bulk exits** (depends on Add the tickers-by-exception bulk exit rows)
  Files: `tests/test_profile_exits.py`
  Follow the file's existing style: the `sample`/`cases` fixtures, `interpreted_facts`, `hand_built` and `assert_matches`. Each test carries a comment citing its ruling heading:
  - `### O7 — Bulk exits`
  - `### O16 — redundant closes (2026-11-30, point 4)`
  - `### O21 — «вышла в ноль» and «я вышел в ноль» (2026-11-30, point 9 / Q14)`

  The tests:
  - **8870:** three `final exit` facts with `TagReference` tags `zro_l_2`, `super_l_7` and `theta_l_4`, in that order.
    - Each is kind `market` with no gaps.
    - Each has one exit level: price `None`, share 1 on `position`.
    - Then `assert_matches` with `cases[8870]` (`zro_l_2__super_l_7__theta_l_4.json`).
  - **9164:** one `final exit` per listed tag, twelve in listed order.
    - Each has share 1 on `remainder`, kind `not stated` and the `execution kind` gap.
    - Then `assert_matches` with `cases[9164]`.
  - **9277:** exactly one `bulk exit` fact.
    - Its reference is `BulkReference("tickers by exception", ("BTC", "ETH", "BNB", "XMR", "SOL", "ADA", "TRX", "AVAX"), "long")`, checked by hand because the oracle does not compare bulk references.
    - It has `levels == ()`, kind `not stated` and the gap.
    - Then `assert_matches` with `cases[9277]`.
  - **9025:** the same as 9277 with the ticker `("ICP",)`, then `assert_matches` with `cases[9025]`.
  - **Hand-built:** parametrize over «Закрыл все оставшиеся лонги, КРОМЕ: btc и eth» and «Закрыл все оставшиеся лонги, КРОМЕ: btc И eth». Each reads the tickers `("BTC", "ETH")`.

- [ ] **Literal expectation and cited check for «Закрыл эти лонги»** (depends on Add the listed-tags exit rows)
  Files: `tests/profile_expectations.py`
  - Add `"Закрыл эти лонги": Expectation(_exit("remainder"))` to `EXPECTED`, next to the other exit literals and written from the docs table.
  - `tests/test_profile_cited.py` then checks it automatically at export messages 8734 and 8978, which the table cites. That test runs through `read`, so the other clauses of those messages do not matter.
  - Run `uv run pytest`, `uv run pyright` and `uv run ruff check .`, and make all three pass.