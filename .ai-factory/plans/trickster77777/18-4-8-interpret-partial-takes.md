# Plan: 4.8 — Interpret partial takes

## Context
Today a take wording produces no fact. This task adds `rows/takes.py`, which holds the partial-take action rows and the qualifiers «по ⟨price⟩» and «по текущим». Each row builds a `partial take` fact as the [task spec](.ai-factory/specs/trickster77777/0025-interpret-partial-takes.md) states, following the reading pins in [0021 Shared pins](.ai-factory/specs/trickster77777/0021-interpret-deferred-entries.md) and the [Takes table](docs/workloads/telegram-signals.md#first-channel-text-grammar). The new rows are checked at the `read` layer, and the literals of the rows the docs table cites are checked at their export messages.

Assumptions:
- **Scope.** Only the `partial take` class is in scope. «по ⟨price⟩» and «по текущим» change only a `partial take` in their line for now; task 4.11 widens them to `final exit`.
- **Why the tests use `read`.** A take message also holds clauses that later tasks cover, such as «Стоп в БУ», «Без БУ» and «На остаток …». So `interpret` still returns `outside the vocabulary` for most of these messages, and the tests read through `read`, as the spec requires.
- **Registry override.** The expectation registry has one `ExpectedFact` per wording. That cannot express the rows whose stated values change with the slot or the qualifier:
  - «закрыл ⟨N⟩/⟨M⟩» is 2/3 at 9003 and 9204 but 1/3 at 9207.
  - «закрыл ⟨P⟩% позы» is 3/4 at 8713 but 4/5 at 9068.
  - «закрыл половину» has the price 4540 at 8832 and no price at 8864 and 8881.
  - «по текущим» is 1/3 on `position` at 9010 but 1/2 on `remainder` at 9233.

  So `Expectation` gains a per-message override. Its literals are still written by hand from the message text, never from the rows in the code.
- **Comma prices.** The `price` slot accepts a comma between digits («0,45»), and `Decimal` rejects that string. This task reads the `price` slot for the first time, so it adds one shared conversion that reads the comma as the decimal point. Later price rows (4.9, 4.10, 4.11) reuse it.
- **Zero denominator.** «закрыл 1/0» matches the ⟨N⟩/⟨M⟩ rows. A zero ⟨M⟩ states no share, so the fact carries no take level instead of raising `ZeroDivisionError`. This is a guard against crashing, not a reading the docs rule on; no export message has it.

## Settings
- Testing: yes (the task names its tests)
- Logging: minimal
- Docs: no

## Tasks

### Rows

- [ ] **Add the gap-removal and price helpers**
  Files: `src/analyst/profiles/traders_team/table.py`
  - Next to `with_gap`, add `without_gap(elements: Elements, element: UncertaintyElement) -> Elements`. It returns `elements` with any gap on that element removed and everything else unchanged. «по текущим» needs it to drop the `execution kind` gap, and the «по текущим» row of task 4.11 will reuse it.
  - Next to `_SLOTS`, add `price(slots: Mapping[str, str]) -> Decimal`. It returns `Decimal(slots["price"].replace(",", "."))`, so the slot's pattern and its conversion live in one module. Every row that reads ⟨price⟩ uses it.

- [ ] **Create the take rows** (depends on *Add the gap-removal and price helpers*)
  Files: `src/analyst/profiles/traders_team/rows/takes.py` (new)
  - Follow the shape of `rows/pendings.py`:
    - Build functions take `slots: Mapping[str, str]` and return `Elements`.
    - Effect functions take `(Elements, slots)` and return `Elements`.
    - The rows go in one tuple, `TAKE_ROWS`, in the order of the docs Takes table. That order is the last tie-break, and a comment says so, as in `pendings.py`.
  - Every wording is byte-exact with the docs table, including the difference between «ещё» and «еще».
  - **Shared builder:** `_partial_take(share: Fraction | None, base: ShareBase)` builds:
    - `action_class="partial take"` and `execution_kind="not stated"`
    - `levels=(Level(role="take", price=None, share=share, share_base=base),)` when `share` is not `None`, else `levels=()`
    - `size=None` and `stop=None`
    - `gaps=(Uncertainty("execution kind", EXECUTION_KIND_NOT_STATED),)`, with the constant imported from `..gaps`, never written as a literal
  - **Action rows** (all `role="action"`, `reference="tag"`, no `requires_pin`):
    - «закрыл ⟨N⟩/⟨M⟩ позы», «закрыл ⟨N⟩/⟨M⟩» and «закрыл еще ⟨N⟩/⟨M⟩» build `Fraction(int(N), int(M))` on `position`. When `int(M) == 0` they pass `share=None`, which gives no take level.
    - «закрыл ⟨P⟩% позы» and «по этой покупке на ⟨N⟩ СП закрываю ⟨P⟩% позы» build `Fraction(int(P), 100)` on `position`. Use this form, never `P / 100`, so 25% stays exactly 1/4. In the second row, ⟨N⟩ states nothing: no size. Its longer wording beats the «на ⟨N⟩ СП» qualifier through the existing overlap tie-break.
    - «закрыл треть», «закрыл еще треть» and «зафиксировал треть» build `Fraction(1, 3)` on `position` (O2).
    - «закрыл половину» builds `Fraction(1, 2)` on `position`.
    - «закрыл половину остатка» and «закрыл ещё половину остатка» build `Fraction(1, 2)` on `remainder`. These longer wordings beat «закрыл половину».
    - «первый тейк закрыл вручную» builds a `partial take` with `execution_kind="market"`, `levels=()` and `gaps=()` (O9).
  - **Qualifier rows** (`role="qualifier"`, `reference="none"`, like «Кроме товарки»):
    - «по ⟨price⟩»: when `elements.action_class == "partial take"`, set the price of each take level to `price(slots)` using `dataclasses.replace`. Otherwise return `elements` unchanged. A take closed by hand has no levels, so this changes nothing on it.
    - «по текущим»: when the class is `partial take`, set `execution_kind="market"` and call `without_gap(elements, "execution kind")`. Otherwise change nothing.

- [ ] **Register the take rows in the reader** (depends on *Create the take rows*)
  Files: `src/analyst/profiles/traders_team/reading.py`
  - Import `TAKE_ROWS` and set `_ROWS = (*ANNOUNCEMENT_ROWS, *PENDING_ROWS, *TAKE_ROWS, *REMARK_ROWS)`. This follows the docs order, with the listed remarks last.
  - No change to the reading logic: the existing line, qualifier, merge and overlap rules cover these rows.

### Tests

- [ ] **Read-layer take tests** (depends on *Register the take rows in the reader*)
  Files: `tests/test_profile_takes.py` (new)
  - Mirror `tests/test_profile_pendings.py`: the `sample` and `cases` fixtures, `hand_built`, and `assert_matches` from `profile_oracle`.
  - Call `read(observation)`, never `interpret`.
  - For each case message, filter the facts to `action_class == "partial take"` and compare them through `assert_matches` with that message's case. Then assert by hand.
  - Each test cites its ruling in a comment: `### O2 — Shares`, `### O9 — «первый тейк закрыл вручную»` or `### O14 — exit percent 2.4 in message 8936 (2026-11-30)`.
  - Every hand-built message carries a deal tag, because the take rows have reference `"tag"` and give nothing without one.
  - The cases:
    - **8702:** one take level with price `Decimal(97000)`, share `Fraction(2, 3)` on `position`, `execution_kind == "not stated"`, and `gaps == (Uncertainty("execution kind", EXECUTION_KIND_NOT_STATED),)` (O14).
    - **9111** and **8936:** shares 2/3 and 4/5 on `position`. For 8936, assert by hand that `size is None` and that the take level has no price (O14).
    - **9227** and **9087:** share 1/3 on `position` (O2).
    - **8948:** share 1/2 on `remainder` (O2).
    - **8776:** a `partial take` with `execution_kind == "market"`, `levels == ()` and `gaps == ()` (O9).
    - **Hand-built «#x_l_1 - закрыл 25% позы»:** share `Fraction(1, 4)` on `position` (O14).
    - **Hand-built «#x_l_1 - закрыл половину остатка»:** base `remainder`, while a hand-built «#x_l_1 - закрыл половину» reads base `position` (O2).
    - **Hand-built «#x_l_1 - закрыл половину по 0,45$»:** the take level's price is `Decimal("0.45")`, and `read` does not raise.

- [ ] **Registry literals and the cited check** (depends on *Register the take rows in the reader*)
  Files: `tests/profile_expectations.py`, `tests/test_profile_cited.py`
  - Add `at: tuple[tuple[int, ExpectedFact], ...] = ()` to `Expectation`. It gives the literal for an export id where the row's slot or qualifier states a different value. Document it in the class docstring.
  - In `test_cited_message_holds_the_expected_fact`, compare against `dict(expectation.at).get(message_id, expectation.fact)`.
  - Add these literals, written by hand from the docs table and the message texts. All are `partial take` with no size and no stop. Where the kind is `not stated`, the gaps are `("execution kind",)`.

    | Row | Literal | Overrides in `at` |
    |-----|---------|-------------------|
    | «закрыл ⟨N⟩/⟨M⟩» | 2/3 on `position`, no price, kind `not stated` | 9207: 1/3 |
    | «закрыл еще ⟨N⟩/⟨M⟩» | 1/3 on `position`, kind `not stated` | none |
    | «закрыл ⟨P⟩% позы» | 3/4 on `position`, kind `not stated` | 9068: 4/5 |
    | «закрыл еще треть» | 1/3 on `position`, kind `not stated` | none |
    | «закрыл половину» | 1/2 on `position`, no price, kind `not stated` | 8832: price `Decimal("4540")` |
    | «закрыл половину остатка» | 1/2 on `remainder`, kind `not stated` | none |
    | «по текущим» | 1/3 on `position`, kind `market`, no gaps (9010) | 9233: 1/2 on `remainder`, kind `market`, no gaps |

  - No `no_fact_at` entries are needed: every cited export message holds its row.

- [ ] **Run the gates** (depends on all above)
  - Run `uv run pyright`, `uv run ruff check .` and `uv run pytest`.
  - The existing tests must stay green. In particular, `test_profile_outcomes.py` (9015, 9118, 9165 hold no take wording) and the entry and pending tests must still pass.
  - Fix any strict-typing issues in the new rows, for example the `ShareBase` literal on the builder parameter.