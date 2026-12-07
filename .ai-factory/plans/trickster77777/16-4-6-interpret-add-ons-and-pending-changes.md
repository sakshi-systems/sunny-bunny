# Plan: 4.6 — Interpret add-ons and pending changes

## Context
At the moment, «добавлюсь еще», «доберу ⟨TICKER⟩ еще», «поменял отложку», «снова поменял отложку» and «поменял параметры добора и увеличил объем добора до ⟨N⟩ СП» produce no fact. This task adds them as action rows in a new `rows/pendings.py`, so the first channel's profile yields `add-on` and `pending change` facts.

The rules for reading a message are already in the shared pins of `.ai-factory/specs/trickster77777/0021-interpret-deferred-entries.md`:
- how lines are read and how tags resolve;
- how qualifiers act and how overlaps are resolved;
- which gaps a fact carries.

The qualifiers that act on these facts already exist in `rows/announcements.py`:
- `_size` already applies to `add-on` and `pending change`;
- `_by_colour` already gives an add-on the execution kind `limit`;
- `_without_take` leaves non-entry classes unchanged.

The engine already reports the held stop when a change states none (4.1). So no engine or qualifier change is needed.

Assumptions taken from the export:
- All five cited messages, and exports 8974/8975/9123, have no pin. Each opens with its deal tag (for example `#bnb_l_19 - по голубым линиям добавлюсь еще на 2 СП`), so the new rows use reference `"tag"` with `requires_pin=False`.
- The remark lines of 8804 are already covered by existing remark rows: «Если даст», «Средняя входа…», «Отскок будет в любом случае», «Если все это дело не может отскочить даже на ⟨N⟩-⟨P⟩%» and so on.

## Settings
- Testing: yes (the task names `tests/test_profile_pendings.py`)
- Logging: minimal
- Docs: no

## Tasks

### Rows

- [ ] **Add the add-on and pending-change rows**
  Files: `src/analyst/profiles/traders_team/rows/pendings.py` (new)
  Create `PENDING_ROWS: tuple[Row, ...]`. Follow the style of `rows/announcements.py`: private build functions `(slots: Mapping[str, str]) -> Elements`, gap reasons imported from `..gaps`, and `Row`/`Elements` from `..table`. Keep a comment saying that the order is the docs table's order (from «Add-ons and pendings» in `docs/workloads/telegram-signals.md`).
  - `_add_on`: `Elements(action_class="add-on", execution_kind=None, levels=(), size=None, stop=None, gaps=(Uncertainty("levels", LEVELS_ON_CHART),))`.
    - The ⟨TICKER⟩ slot is ignored. The deal is the tag's.
    - Leave `execution_kind` as `None`. Only the colour qualifier makes it `limit`.
  - `_pending_change`: `Elements(action_class="pending change", execution_kind="limit", levels=(), size=None, stop=None, gaps=(Uncertainty("levels", LEVELS_ON_CHART),))`.
    - It carries no stop and no stop gap.
  - `_pending_change_with_size`: `replace(_pending_change(slots), size=Decimal(slots["N"]))`.
  - The rows, each `role="action"`, `reference="tag"`, with no `requires_pin`:
    1. «добавлюсь еще» → `_add_on`
    2. «доберу ⟨TICKER⟩ еще» → `_add_on`
    3. «поменял отложку» → `_pending_change`
    4. «снова поменял отложку» → `_pending_change`. The longer wording wins the overlap, which gives the same fact.
    5. «поменял параметры добора и увеличил объем добора до ⟨N⟩ СП» → `_pending_change_with_size`

  Use each wording byte-for-byte from the docs table. The later task 4.7 will add its cancel rows to this same file.

- [ ] **Wire the rows into the reader** (depends on Add the add-on and pending-change rows)
  Files: `src/analyst/profiles/traders_team/reading.py`
  Import `PENDING_ROWS` from `.rows.pendings`. Set `_ROWS = (*ANNOUNCEMENT_ROWS, *PENDING_ROWS, *REMARK_ROWS)`, which keeps the tie-break in docs table order: announcements, then add-ons and pendings, then listed remarks.

  No other reading change is needed:
  - `_timeframe` already gives non-entry classes no timeframe.
  - A qualifier-only line such as «Без тейка» in 8779 already reaches the add-on and leaves it unchanged.

### Tests

- [ ] **Add the literal expectation for «снова поменял отложку»** (depends on Wire the rows into the reader)
  Files: `tests/profile_expectations.py`
  Add an `EXPECTED` entry written from the docs table and not copied from the code:
  ```
  "снова поменял отложку": Expectation(ExpectedFact(action_class="pending change", execution_kind="limit", size=None, levels=(), stop=None, gaps=("levels",)))
  ```
  `tests/test_profile_cited.py` already parametrises over `EXPECTED`, so the entry is checked at the cited exports 8974, 8975 and 9123 with no edit to that file.

- [ ] **Write the add-on and pending-change tests** (depends on Wire the rows into the reader)
  Files: `tests/test_profile_pendings.py` (new)
  Mirror `tests/test_profile_entries.py`:
  - `SAMPLE` path, plus `sample` and `cases` (`read_cases()`) module fixtures.
  - `PROFILE = TradersTeamProfile()`, and the `hand_built` and `only_fact` helpers.
  - `assert_matches` from `profile_oracle`, and gap constants from `analyst.profiles.traders_team.gaps`.
  - Each test carries a comment citing the ruling it pins: O17 (entry resends and execution_type), O18 (the blue zone of 8779), O24 (how far the chart arbitrates level counts).

  The cases:
  - **8779** (O18, O17). `PROFILE.interpret` gives one fact. Assert these by hand:
    - reference `TagReference("bnb_l_19", "BNB", "long")`;
    - `action_class == "add-on"`, `execution_kind == "limit"`, `size == Decimal(2)`;
    - `levels == ()`, `stop is None`, `timeframe is None`;
    - `gaps == (Uncertainty("levels", LEVELS_ON_CHART),)`;
    - source, message_id and time equal the observation's;
    - then `assert_matches` against `cases[8779]`.
  - **8804** (O18, O17). `interpret` returns a tuple, not an `Outcome`, which proves the remark lines are accounted for. It gives one `add-on` with reference `btc_l_22`/`BTC`, kind `limit` and size `Decimal(3)`. Then `assert_matches`.
  - **8701 and 8768**, parametrised (O17, O24). One `pending change` each:
    - deals `1000pepe_l_25` and `btc_l_23`;
    - `execution_kind == "limit"`, `stop is None`, `size is None`, `levels == ()`;
    - `gaps == (Uncertainty("levels", LEVELS_ON_CHART),)`, with no stop gap;
    - then `assert_matches`.
  - **8774** (O17, O24). One `pending change` with reference `eth_l_19`, kind `limit`, `size == Decimal(3)`, no stop, and the `levels` gap, all asserted by hand. Then `assert_matches`.
  - **Hand-built add-on under another ticker.** For example `hand_built("#btc_l_22 - доберу ETH еще")`. `PROFILE.interpret` gives exactly one `add-on` whose reference is `TagReference("btc_l_22", "BTC", "long")`: the ⟨TICKER⟩ slot does not rename the deal.

  Run `uv run pytest`, `uv run pyright` and `uv run ruff check .` and make sure all pass, including the existing `test_profile_cited.py`, `test_profile_entries.py` and `test_profile_outcomes.py`.