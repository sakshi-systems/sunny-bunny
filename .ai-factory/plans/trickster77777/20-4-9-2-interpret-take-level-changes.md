# Plan: 4.9.2 — Interpret take-level changes

## Context
Take-placement wordings currently produce no fact, so these messages come back `not processed`/`outside the vocabulary`: 8757, 8763, 8792, 8793 and 8948 through `interpret`, and 8702, 8936 and 9111 at the `read` layer, where the 4.10 stop lines also stand. This task adds seven `take-level change` action rows to `rows/takes.py`, as the docs table in [Takes](docs/workloads/telegram-signals.md#first-channel-text-grammar) and the spec `.ai-factory/specs/trickster77777/0026-interpret-take-level-changes.md` describe. It also pins the results in `tests/test_profile_takes.py`.

Findings from reading the code that this plan relies on:
- `reading.py` already gathers `TAKE_ROWS` into `_ROWS`, and 4.9.1 gives the tagless line of 8948 its carried tag. `read` and `profile.py` therefore need no change.
- In `compile_wording`, `(` and `)` are separators, and `.` and `-` are matched as literal characters. So «(см. скрин)» compiles to a pattern that consumes the brackets, and «тейк - ⟨price⟩» matches `тейк - 77690$` literally. The `⟨price⟩` slot already takes the `$`.
- The listed remark «см. скрин» in `rows/remarks.py` overlaps the new rows. `_accept` keeps the longer span, which is the action row. That remark and the `_ABBREVIATION` rule would also cover a shortened wording's tail. So accounting alone cannot prove that the row's span holds its bracket and its point; a direct pattern check has to pin that.
- `ShareBase` already holds `"divided take"` and `ActionClass` holds `"take-level change"`. `gaps.LEVELS_ON_CHART` exists.
- The qualifiers «по ⟨price⟩» and «по текущим» do nothing to a non-`partial take` fact, so they need no change.
- In the case files, the take-level change results for all eight messages carry `execution_kind=None` and no stop. A fact with no price and a `levels` gap passes `assert_matches`, because only a stated price is compared.
- The spec lists no `tests/profile_expectations.py` entries for these rows, so none are added.

## Settings
- Testing: yes (the spec requires `tests/test_profile_takes.py`)
- Logging: none
- Docs: no

## Tasks

### Rows

- [ ] **Add the take-level change rows to `rows/takes.py`**
  Files: `src/analyst/profiles/traders_team/rows/takes.py`
  - Import `LEVELS_ON_CHART` from `..gaps`, next to `EXECUTION_KIND_NOT_STATED`. `Uncertainty`, `Level`, `price` and `Elements` are already imported.
  - Add a private helper `_take_level_change(levels: tuple[Level, ...], gaps: tuple[Uncertainty, ...]) -> Elements`. It returns `Elements(action_class="take-level change", execution_kind=None, levels=levels, size=None, stop=None, gaps=gaps)`. This mirrors `_partial_take`.
  - Add these build functions, each taking `slots: Mapping[str, str]`:
    - `_remainder_take_at_price`: one `Level(role="take", price=price(slots), share=Fraction(1), share_base="remainder")` and no gaps.
    - `_remainder_take_on_chart`: one `Level(role="take", price=None, share=Fraction(1), share_base="remainder")` with gaps `(Uncertainty("levels", LEVELS_ON_CHART),)`.
    - `_divided_take_halves`: two `Level(role="take", price=None, share=Fraction(1, 2), share_base="divided take")` with the same levels gap.
    - `_position_halves`: two `Level(role="take", price=None, share=Fraction(1, 2), share_base="position")` with the same levels gap.
    - Each function states its share explicitly. Put a short comment on the two halves functions: the halves of the take being divided for one, the halves of the position for the other.
  - Append the rows to `TAKE_ROWS` after «по текущим», in the docs table's order. Every row is `role="action"` and `reference="tag"`:
    - «На остаток тейк на ⟨price⟩» → `_remainder_take_at_price`
    - «На остаток ставлю тейк - ⟨price⟩» → `_remainder_take_at_price`
    - «На остаток поднял тейк повыше (см. скрин)» → `_remainder_take_on_chart`
    - «Последний ТП поднял повыше (см. скрин)» → `_remainder_take_on_chart`
    - «разделил тейк пополам» → `_divided_take_halves`
    - «это разделил на 2 тейка» → `_position_halves`
    - «выставил 2 равных тейка» → `_position_halves`
  - Keep the wording strings byte-exact to the docs table, including the brackets and the point of «см.».

### Tests

- [ ] **Pin the take-level changes in `tests/test_profile_takes.py`** (depends on the rows task)
  Files: `tests/test_profile_takes.py`
  - **Setup.**
    - Reuse the module's `sample`, `cases` and `hand_built` fixtures and helpers.
    - Add a `take_level_changes(observation)` filter next to `partial_takes`.
    - Import `TradersTeamProfile` from `analyst.profiles.traders_team.profile`, `LEVELS_ON_CHART` from `analyst.profiles.traders_team.gaps` and `TAKE_ROWS` from `analyst.profiles.traders_team.rows.takes`.
    - Define `LEVELS_GAP = (Uncertainty("levels", LEVELS_ON_CHART),)`.
    - Each test opens with a comment naming the ruling it pins from `reference/telegram-signals/owner-answers.md`. Each test's entry below gives its ruling.
  - **8757 (`hype_l_8`) and 8792 (`xrp_l_16`)**, parametrized with message id and expected tag. Ruling: `O13a — «разделил тейк пополам»`.
    - `TradersTeamProfile().interpret(obs)` returns a tuple holding exactly one `take-level change` fact on the expected tag.
    - It has two take levels, each with `price=None`, `share=Fraction(1, 2)` and `share_base="divided take"`.
    - `execution_kind is None`, `size is None` and `stop is None`.
    - `gaps == LEVELS_GAP`.
    - Then `assert_matches(obs, facts, cases[id])`.
  - **8763 (`rose_l_8`) and 8793 (`sol_l_24`)**, parametrized with message id, expected tag and ruling comment. Rulings: 8763 cites `O13 — «выставил 2 равных тейка» on a split`; 8793 cites `O3 — БУ and negation scope` (the ruling resting on 8793) and O13. The checks are the same as above, with `share_base="position"`.
  - **8948**. Ruling: `O8 — Prices` (the levels are on the chart).
    - `interpret` returns facts whose classes are exactly `["partial take", "take-level change"]`, in that order, both on tag `aero_l_1`.
    - The take-level change has one level with `price=None`, `share=Fraction(1)` and base `remainder`, and `gaps == LEVELS_GAP`.
    - Then `assert_matches` over the full tuple.
  - **8702 and 8936**, parametrized with expected prices `Decimal(103890)` and `Decimal(77690)`. Ruling: `O8 — Prices`.
    - Use `read`, because their stop lines belong to 4.10.
    - Filter to exactly one take-level change, with one level at the expected price, `share=Fraction(1)` and base `remainder`.
    - `gaps == ()` and `execution_kind is None`.
    - Then `assert_matches(obs, partial_takes(obs) + take_level_changes(obs), cases[id])`.
  - **9111**. Ruling: `O8 — Prices`.
    - Use `read`.
    - Filter to one take-level change with one level: `price=None`, `share=Fraction(1)`, base `remainder`, and `gaps == LEVELS_GAP`.
    - Then `assert_matches` as above.
  - **«(см. скрин)» wordings span their bracket and point**, parametrized over «На остаток поднял тейк повыше (см. скрин)» and «Последний ТП поднял повыше (см. скрин)». This test has no ruling comment; its comment names the clause rule: the point of «см.» ends no clause, and the wording spans its bracket.
    - Look up the row in `TAKE_ROWS` whose `wording` equals the exact docs wording. Assert that the lookup finds one, so a shortened wording fails the test.
    - Assert that `row.pattern.fullmatch(wording)` is not `None`.
    - Negative case: `read(hand_built("#x_l_1 - закрыл половину остатка\n\n<wording without its closing ')'>"))` yields no `take-level change`. A span that stops before `)` would let this through.
    - Positive case: `hand_built("#x_l_1 - закрыл половину остатка\n\n<wording>")` gives, through `read`, a take-level change on tag `x_l_1`, and `TradersTeamProfile().interpret(...)` returns facts, not an `Outcome`.
  - **Gates.** Run `uv run pytest`, `uv run pyright` and `uv run ruff check .` from the repository root. The existing tests on 8702, 8936, 8948 and 9111 filter to partial takes, so they keep passing.