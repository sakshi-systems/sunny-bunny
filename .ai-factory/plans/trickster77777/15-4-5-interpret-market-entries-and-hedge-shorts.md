I read the task spec, the 0021 shared pins it builds on, `reading.py`, `table.py`, `rows/announcements.py`, the current tests and the eight export messages. The plan follows.

# Plan: 4.5 — Interpret market entries and hedge-shorts

## Context
Right now «С текущих», «Хэдж-шорт» and the hedge-short list of 8833 produce no fact. This task adds the two pinned action rows to `rows/announcements.py`. It also adds the `"listed tags"` reference to `reading.py`, together with the list row «Открыл хэдж-шорты на ⟨TF⟩-ТФ:» and its list-line qualifier «⟨k⟩) ⟨TICKER⟩ - на ⟨N⟩ СП». The list then yields one `entry` per listed tag, with the list's timeframe and the size of the list line whose ticker that tag names. The authorities are the task spec `.ai-factory/specs/trickster77777/0022-interpret-market-entries-and-hedge-shorts.md`, the **Shared pins** in `0021-interpret-deferred-entries.md`, and the Announcements table and "Reading the table" in `docs/workloads/telegram-signals.md` § First channel text grammar.

Assumptions, based on what the code does now:
- `_TAG` in `reading.py` already accepts a one-letter ticker (`#h_l_1`). It must stay that way.
- The remarks of 8720, 8722 and 8753 («Но это рисковая сделка», «Но это тоже рисковая сделка», «Хотя сейчас мало вариантов для торговли», «В любом случае», «Попробую») are already in `rows/remarks.py`, so no remark work is needed.
- In 8833 the `📌 Открыл хэдж-шорты на 1D-ТФ:` line is not a pin: `_pin_timeframe` returns `None`. It is read as an ordinary line, and the 📌 counts as a separator. The tags row `#btc_s_6 | #eth_s_5 | #xrp_s_2` is already a lone tag line under `_is_lone_tag_line`.

## Settings
- Testing: yes (the task spec requires `tests/test_profile_entries.py` cases)
- Logging: none
- Docs: no

## Tasks

### Rows of a single tag

- [ ] **Add «С текущих» and «Хэдж-шорт» action rows**
  Files: `src/analyst/profiles/traders_team/rows/announcements.py`
  - Add two builds next to `_deferred_entry`:
    - `_market_entry`: `action_class="market entry"`, `execution_kind="market"`, no levels, size or stop, gaps `(Uncertainty("levels", LEVELS_ON_CHART), Uncertainty("stop", STOP_ON_CHART))`.
    - `_hedge_short` (`entry`): `action_class="entry"`, `execution_kind="not stated"`, no levels, size or stop, gaps in this order: `action class` (`ACTION_CLASS_NOT_STATED`), `execution kind` (`EXECUTION_KIND_NOT_STATED`), `levels` (`LEVELS_ON_CHART`), `stop` (`STOP_ON_CHART`).
  - Import the gap constants from `..gaps`. Never write a reason as a literal.
  - Add the rows `Row("С текущих", role="action", reference="tag", requires_pin=True, build=_market_entry)` and the same for `"Хэдж-шорт"` with `_hedge_short`.
  - Put them in `ANNOUNCEMENT_ROWS` in the docs table's order: after «Поставил новую отложку по дневке» and before the qualifier rows. That order is the final tie-break.
  - `compile_wording` puts `(?!\w)` after the wording, so «Хэдж-шорт» never matches inside «хэдж-шорты».
  - The existing `_size`, `_without_take` and `_by_colour` effects already cover both classes through `ENTRY_CLASSES`.

### The listed-tags reference and the list rows

- [ ] **Let `Elements` carry a stated timeframe**
  Files: `src/analyst/profiles/traders_team/table.py`, `src/analyst/profiles/traders_team/reading.py`
  - Add `timeframe: str | None = None` as the last field of the frozen, slotted `Elements`. Every existing construction uses keywords and stays valid.
  - In `read`, set a fact's `timeframe` only for `ENTRY_CLASSES`: use `elements.timeframe` when it is not `None`, otherwise `reading.timeframe`. Facts of any other class still have no timeframe.

- [ ] **Resolve the `"listed tags"` reference to one fact per tag** (depends on: Let `Elements` carry a stated timeframe)
  Files: `src/analyst/profiles/traders_team/reading.py`
  - **Collect the tags.** `_analyse` collects the message's listed tags: every `_TAG` match on every line where `_is_lone_tag_line` holds, in message order. This covers tags alone on their lines and several tags in one row separated by «|». Normalize each tag through `_tag_reference` and keep the result on `_Reading`, or pass it into `_candidates`.
  - **Resolve the reference.** `_reference_of` returns that tuple for `"listed tags"`, or `None` when it is empty. A row with this reference needs at least one tag; without one it takes no part.
  - **Let a span hold several references.** Change `_Span.reference` to `references: tuple[Reference, ...]`:
    - a tag or reply row gets a 1-tuple;
    - a bulk or none row gets `()`;
    - a listed-tags row gets the listed tags.
    - The guard "an action row's reference has no reading" now checks for an empty tuple on an action row.
  - **Key one fact per tag.** In `read`, an action span adds one key `(reference, action_class)` per reference, in the listed order. All its keys use the same `build(slots)` result.
  - **Let a qualifier line reach every fact of the row.** The nearest-action-row-before rule now needs every key of that row. Replace `last_key`/`line_last` with the key list of the last action span: `last_keys`/`line_last_keys`. A qualifier line then targets all of them.
  - **Join a ticker-naming qualifier to its tag.** When a qualifier span's slots hold `TICKER`, apply its effect to a key only if the key's reference is a `TagReference` whose `ticker` equals `slots["TICKER"].upper()`. The ⟨TICKER⟩ slot names which tag takes the size and states no ticker of its own. A tag that no list line names keeps no size.
  - **Keep fact order.** Facts still follow `bases` insertion order, so the listed tags come out in the order the tags row gives them.
  - **Keep reading free of a veto.** `read` must stay without any veto, as the 0021 Contact requires.

- [ ] **Add the hedge-short list rows** (depends on: Resolve the `"listed tags"` reference to one fact per tag; Add «С текущих» and «Хэдж-шорт» action rows)
  Files: `src/analyst/profiles/traders_team/rows/announcements.py`
  - **List row.** Add `Row("Открыл хэдж-шорты на ⟨TF⟩-ТФ:", role="action", reference="listed tags", build=_hedge_short_list)` with no `requires_pin`, because its own 📌 line is its wording. `_hedge_short_list(slots)` returns `replace(_hedge_short(slots), timeframe=slots["TF"])`.
  - **List-line qualifier.** Add `Row("⟨k⟩) ⟨TICKER⟩ - на ⟨N⟩ СП", role="qualifier", reference="none", effect=_size)`. The reader routes it to the tag whose ticker matches.
  - **Placement.** Put both rows in docs-table order: after «Хэдж-шорт» and before «на ⟨N⟩ СП».
  - **Overlap.** The longer list-line wording wins over «на ⟨N⟩ СП» through `_accept`, so a list line is a qualifier line accounted as a whole.

### Tests

- [ ] **Extend `tests/test_profile_entries.py`** (depends on: Add the hedge-short list rows)
  Files: `tests/test_profile_entries.py`
  - **General pattern.** Follow the existing fixtures and helpers (`sample`, `cases`, `hand_built`, `pinned`, `only_fact`, `assert_matches`). Each test cites its ruling in a comment by heading: `### O1 — Tickers`, `### O4 — Vocabulary absent from the sample`, `### O5 — Hedge semantics`, `### O12 — «на всю малину» (2026-11-29, Q12)`. Import `ACTION_CLASS_NOT_STATED` and `EXECUTION_KIND_NOT_STATED` from `gaps`.
  - **Market entries.** Parametrize over 8720 (`h_l_1`, ticker `H`), 8722 (`at_l_1`, `AT`), 8753 (`cc_l_1`, `CC`) and 8884 (`aave_l_17`, `AAVE`):
    - `interpret` gives one `market entry` with kind `market`, the pin's timeframe `4H`, direction `long`, no levels, size or stop, and gaps levels/stop;
    - the remarks are ignored;
    - `assert_matches` against `cases[id]` holds.
    - 8720 carries ticker `H` (O1).
  - **8808.** One `entry` with kind `not stated`, gaps on action class, execution kind, levels and stop (that order), reference `hype_s_1`/`HYPE`/`short`, timeframe `1D`; `assert_matches` holds (O5).
  - **9202.** `read` yields one `market entry` with reference `ltc_l_8`, not `ltc_l_7` from inside the bracket. `interpret` gives `not processed`/`outside the vocabulary`.
  - **9286.** `read` gives `()`: prose «с текущих» with no pin and no tag.
  - **Hand-built commodity pin.** `pinned("С текущих", "#xag_s_3", "📌 Серебро (XAG) - 4H")` gives the `market entry` timeframe `4H`.
  - **8833.** `interpret` gives three `entry` facts, in order `btc_s_6`, `eth_s_5`, `xrp_s_2`:
    - tickers `BTC`, `ETH`, `XRP`, direction `short`, timeframe `1D`, kind `not stated`, the four hedge gaps;
    - sizes `Decimal(3)`, `Decimal(3)`, `Decimal(1)`, asserted by hand;
    - `assert_matches` against `cases[8833]` holds (O5, O12).
  - **Hand-built list, tags on separate lines.** A list whose tags each stand on their own line gives the same facts, in line order.
  - **Hand-built list, unnamed ticker.** A list where one tag's ticker appears on no list line gives that tag an `entry` with `size is None`.
  - **Existing tests.** They stay green, including 8712's no-fact assertion: no listed-tags row matches its wording.
  - **Gates.** Run `uv run pytest`, `uv run pyright` and `uv run ruff check .`. `tests/test_profile_cited.py` and the `tests/test_deal_engine_*.py` suites must stay unchanged and passing.