# Plan: 4.10 — Interpret stops and stop-outs

## Context
Stop wordings in the first channel currently yield no fact. Every message that has one (8702, 8703, 8776, 8936, 9087, 9090, 9111, 9227, 9274) comes back `not processed` / `outside the vocabulary` (checked against the sample at base `52e24cb`). This task adds the stop rows and the stop-out rows to the profile, and teaches `compile_wording` the СЛ / ГП word aliases. After it, those messages yield `stop move to breakeven`, `stop set`, `breakeven suppression` and `stop-out` facts next to their take facts, and no fact ever carries a stop of kind `none`.

The governing sources are the task spec `.ai-factory/specs/trickster77777/0027-interpret-stops-and-stop-outs.md`, the docs table `docs/workloads/telegram-signals.md` § First channel text grammar (**Stops** rows and **Aliases**), § Deal meaning (**Stops**), and owner rulings O3, O4 and O15 in `reference/telegram-signals/owner-answers.md`.

Assumptions, from reading the code:
- The reader needs no change for `"reply"` references. `_references_of` in `reading.py` already builds `ReplyReference(observation.reply_to)` and returns `None` when `reply_to` is `None`, so the row takes no part.
- The carried tag from 4.9.1 already gives the tagless lines «Стоп в БУ» and «Без БУ пока» their tag.
- The «пока что» prefix question is already handled: `_accept` lets the longer wording win, so «Без БУ пока что» beats «Без БУ».
- The announcement qualifiers (`_size`, `_without_take`, `_by_colour`) and the take qualifiers (`_at_price`, `_at_current_price`) already skip facts of other action classes, so they leave stop facts alone.

## Settings
- Testing: yes (the task names `tests/test_profile_stops.py`)
- Logging: minimal
- Docs: no

## Tasks

### Word aliases and stop rows

- [ ] **Read «стоп» and «БУ» through their aliases in `compile_wording`**
  Files: `src/analyst/profiles/traders_team/table.py`
  - Extend `compile_wording` so a whole word «стоп» in a wording compiles to `(?:стоп|СЛ)` and a whole word «БУ» compiles to `(?:БУ|ГП)`, per the spec's **Aliases** paragraph and the docs table's **Aliases** (O4).
    - Detect the word at a word start: the previous wording character is not a word character, or there is none.
    - Match it case-blind, and only when the next character is not a word character, or there is none. «Стопы» or «БУк» must not be rewritten.
    - Emit the alternation and move `position` past the word. Slots and separators keep their current handling.
  - Put the word → alternatives map in one module-level constant, e.g. `_WORD_ALIASES`. The existing `IGNORECASE` covers letter case.
  - Expected effect (spec § Contact): every row wording that holds «стоп» or «БУ» also matches СЛ / ГП in its place, including the stop-out row «…вылетела в БУ» and alias wordings in `Row.aliases`, since those also go through `compile_wording`.
  - No other existing row wording holds these words (grep of `rows/*.py` finds none), so the existing rows are unaffected.

- [ ] **Add `rows/stops.py` with the stop and stop-out rows** (depends on the alias task)
  Files: `src/analyst/profiles/traders_team/rows/stops.py` (new)
  - Follow the layout of `rows/takes.py` and `rows/pendings.py`: private build functions returning `Elements`, then one `STOP_ROWS: tuple[Row, ...]` in the docs table's order, with the comment "The order is the docs table's order, the final tie-break between two wordings."
  - Every build sets `execution_kind=None`, `size=None` and `gaps=()`.
  - The rows (all `role="action"`):
    - «Стоп в БУ», reference `"tag"`: `stop move to breakeven`, `levels=()`, `stop=FactStop(kind="breakeven", level=None)`.
    - «Стоп в БУ, на ⟨price⟩», reference `"tag"`: the same, with `level=price(slots)` (the `price` helper in `table.py`).
    - «БУ на ⟨price⟩ имеется ввиду», reference `"reply"`: `stop set`, `levels=()`, `stop=FactStop(kind="breakeven", level=price(slots))`.
    - «Без БУ», reference `"tag"`, with `aliases=(("Стоп в БУ пока что НЕ", ()),)`: `breakeven suppression`, `levels=()`, `stop=None`.
    - «Без БУ пока что», «Без БУ пока», «Пока что без БУ», reference `"tag"`: the same build as «Без БУ». Each is its own `Row`, because 4.13 compares the code's wordings to the docs table.
    - «оставшаяся треть вылетела в БУ» and «эта также спустя долгое время наконец-то вышла в ноль», reference `"tag"`: `stop-out`, `stop=None`, `levels=(Level(role="exit", price=None, share=Fraction(1), share_base="remainder"),)`.
  - No build ever produces `FactStop(kind="none")`.

- [ ] **Register the stop rows in the reader** (depends on the `rows/stops.py` task)
  Files: `src/analyst/profiles/traders_team/reading.py`
  - Import `STOP_ROWS` and put `*STOP_ROWS` into `_ROWS` between `*TAKE_ROWS` and `*REMARK_ROWS`. This follows the docs table's section order (Takes, then Stops) and `_SECTIONS` in `tests/profile_oracle.py`.
  - No other reader change.
  - Facts come out in line order, because `bases` keeps insertion order and each `(reference, action_class)` key is distinct. For 8702 that gives partial take, take-level change, stop move to breakeven.

### Tests

- [ ] **Add `tests/test_profile_stops.py`** (depends on registering the rows)
  Files: `tests/test_profile_stops.py` (new)
  - Mirror the fixtures and helpers of `tests/test_profile_takes.py`: the `sample` and `cases` fixtures, `hand_built`, and `assert_matches` / `read_cases` from `profile_oracle`.
  - Each test carries a comment citing the ruling it pins: `O3 — БУ and negation scope`, `O4 — Vocabulary absent from the sample`, or `O15 — «вышла в ноль» (2026-11-30, point 2)`.
  - Tests:
    - **8702, 8776, 9111** through `TradersTeamProfile().interpret`:
      - The result is a tuple of facts.
      - The stop fact follows the take facts in message order.
      - The stop fact is `stop move to breakeven` on the message's tag (carried from line 1), with `FactStop("breakeven", None)`.
      - `assert_matches(obs, facts, cases[id])` passes on the whole tuple.
    - **9087 and 9227** through `interpret`:
      - A `breakeven suppression` fact with `stop is None` and no levels, after the partial take.
      - `assert_matches` on the whole tuple. 9227's remark line «Тоже еще из старых лонгов, на 2 СП» stays accounted.
    - **8936**: a `stop move to breakeven` with level `Decimal(64330)`. The whole wording «Стоп в БУ, на 64330$» is one clause.
    - **8703**: one `stop set` fact on `ReplyReference(8702)` with `FactStop("breakeven", Decimal(86230))`, then `assert_matches`.
    - **9090 and 9274**: exactly one `stop-out` fact each, with `stop is None` and one `exit` level of share 1 on `remainder`, then `assert_matches`. Their remark lines and the parenthesised clause of 9274 stay accounted.
    - **Hand-built aliases**:
      - «#x_l_1 - СЛ в БУ» and «#x_l_1 - Стоп в ГП» each yield one `stop move to breakeven` with no level.
      - «#x_l_1 - Стоп в БУ пока что НЕ» yields one `breakeven suppression`, and `interpret` returns facts, not an outcome.
    - **Prefix**: a hand-built «#x_l_1 - Без БУ пока что» yields exactly one `breakeven suppression`, and `interpret` returns facts.
    - **No `none` stop**: over all nine cited messages, no fact from `read` carries a `FactStop` of kind `none`.

- [ ] **Add the literals for the «пока» forms and let the cited check cover them** (depends on registering the rows)
  Files: `tests/profile_expectations.py`
  - Add `EXPECTED` entries keyed by the exact docs table wordings «Без БУ пока что», «Без БУ пока» and «Пока что без БУ».
  - Each is `Expectation(ExpectedFact(action_class="breakeven suppression", execution_kind=None, size=None, levels=(), stop=None, gaps=()))`, written from the docs table, not copied from the code.
  - `tests/test_profile_cited.py` then checks them automatically through `table_row(...).case_ids` and `.export_ids`: 9005, 9032, 9035; 9087, 9113, 9161; 8991, 8997, 8998. No edit to that file is needed.

- [ ] **Fix the carried-tag test that now sees a second fact** (depends on registering the rows)
  Files: `tests/test_profile_carried_tag.py`
  - `test_third_of_the_position_below_a_tagged_line_takes_its_tag` asserts `len(read(sample[9113])) == 1`. Its line «Без БУ пока» now also yields a `breakeven suppression` under `xag_l_3`.
  - Narrow that assertion to the partial-take facts, e.g. `[f for f in facts if f.action_class == "partial take"]` has length 1.
  - Keep the test's intent: the take below the tagged line takes `xag_l_3`.
  - Then run `uv run pytest`, `uv run pyright` and `uv run ruff check .`. Fix any other test that counted the facts of a message now carrying a stop wording. The known ones in `tests/test_profile_takes.py` (8702, 8776, 8936, 9087, 9111, 9227) already filter by action class.