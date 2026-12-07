# Plan: 4.3 — Project the case set and the table's citations into checks

## Context
Add two test-side helper modules and one test file:
- `tests/profile_oracle.py` reads every case file under `reference/telegram-signals/cases/` into typed messages, compares profile facts with case results by the gap-aware rule, and reads the `Messages` column of the first-channel text-grammar table in `docs/workloads/telegram-signals.md`.
- `tests/profile_expectations.py` holds the registry of literal expectations, keyed by wording.
- `tests/test_profile_oracle.py` pins the rules.

The task spec is `.ai-factory/specs/trickster77777/0020-project-the-case-set-and-the-tables-citations-into-checks.md`. The comparison rule it extends is in spec 0019, under *Checks of the profile*. No product code under `src/` changes.

Grounding, verified against the current files:
- **Case files.** 39 files hold 60 messages, and no message id appears twice. Every case id exists in the export.
  - Each message's `expected` has `outcome` (`signal` / `no signal` / `not processed`), plus `reason_category` or `results`, and sometimes `unchecked`.
  - A result has `action_class` and `deal`; `deal` is missing on the bulk results of 9001, 9025, 9046 and 9277.
  - A result may also have `levels[]` (`role`, plus optional `price`, `share`, `share_base`), `execution_kind`, `stop` (`kind`, `timeframe`, `level`), `size` and `marks.uncertainty[].element`. 15 results have no `levels`.
  - Every value is a string.
- **The docs table.** It has 86 quoted rows across the six sections. Every case id and export id they cite exists in the export, and at each cited message some line matches `compile_wording(wording).search(line)`.
  - The `Messages` cells take three forms: `8700, 8719`, `export 8767, 8723` and `9087; export 9113, 9161`.
  - The voice row of *Outcomes without a fact* is not quoted, so the reader skips it.
  - The grammar section has other bold lines that are not sections: `**Reading the table.**`, `**Accounting.**`, `**Repeating wordings with no row.**`, `**Aliases.**`.
- **Existing test setup.**
  - Tests read the export with `SavedExportReader(SAMPLE)`, where `SAMPLE = Path(__file__).parents[1] / "reference/telegram-signals/ChatExport_2026-11-02_sample"`.
  - There is no `conftest.py` and no `tests/__init__.py`.
  - A sibling import `from profile_oracle import …` resolves under pytest and under Pyright strict, with no config change.
  - Ruff groups `profile_oracle` with the third-party imports: `pytest` / `profile_oracle`, a blank line, then `analyst…`.
- **Fact types.** `Fact.gaps` is `tuple[Uncertainty, ...]`, so "the gaps list element X" means `any(g.element == X for g in fact.gaps)`. `TagReference.tag` has no `#`, so it compares directly with a case's `deal`.
- **Assumptions:**
  - `EXPECTED` ships empty in this task. Specs 0021–0029 each add their rows' literals, and `tests/test_profile_cited.py` arrives with 4.4. A helper that compares a fact with an `ExpectedFact` is also left to those tasks.
  - A case result with no fact partner is not a failure. Only a fact with no partner fails, so a reading-layer test can pass a subset of a message's facts.
  - An empty tuple of facts is never a subset. The oracle treats it as a disagreement of kind against every case.

## Settings
- Testing: yes (the task itself is `tests/test_profile_oracle.py`)
- Logging: none
- Docs: no

## Tasks

### Oracle and registry

- [ ] **Case reader in `tests/profile_oracle.py`**
  Files: `tests/profile_oracle.py`
  - Add the `CASES` and `DOCS` path constants, built from `Path(__file__).parents[1]` the way `SAMPLE` is built in `tests/test_profile_outcomes.py`.
  - Define frozen, slotted dataclasses:
    - `CaseResult`: `action_class: ActionClass`, `deal: str | None`, `levels: tuple[Level, ...]`, `execution_kind: ExecutionKind | None`, `stop: Stop | None`, `size: Decimal | None`, `uncertainty: tuple[UncertaintyElement, ...]`.
    - `CaseMessage`: `case: str`, `message_id: int`, `outcome: Literal["signal", "no signal", "not processed"]`, `reason: ReasonCategory | None`, `results: tuple[CaseResult, ...]`.
    - Reuse `Level` and `Stop` from `analyst.domain.signals` for levels and stops.
  - Add `read_cases() -> dict[int, CaseMessage]`. It reads every `*.json` in sorted order and keys the messages by id.
  - It raises `ValueError`, naming the file and the message id, when:
    - a value is outside its closed set (check with `typing.get_args` on `ActionClass`, `LevelRole`, `ShareBase`, `ExecutionKind`, `StopKind`, `UncertaintyElement`, `ReasonCategory`);
    - a signal message has no results;
    - a `no signal` or `not processed` message has no `reason_category`;
    - a message id appears twice.
  - Build the values from the file's text:
    - Prices, stop levels and sizes become `Decimal(text)`, and shares become `Fraction(text)`.
    - A missing `levels` or `marks.uncertainty` becomes `()`.
    - A missing scalar becomes `None`. The scalars are `deal`, `price`, `share`, `share_base`, `execution_kind`, `stop`, `stop.level`, `stop.timeframe` and `size`.
  - Leave these fields unread:
    - The explaining fields: the case name beyond its id, `origin`, `action_classes` and `authority`.
    - `wire_support` and `unchecked`. The case-set doc lists both as compared fields. If the code comments on them, it says only: "not read: a fact carries no wire support, and `unchecked` marks the message, not a fact."
  - Write a small typed narrowing helper so strict Pyright accepts the `json.load` values.

- [ ] **Pairing and gap-aware comparison** (depends on Case reader)
  Files: `tests/profile_oracle.py`
  - Add `mismatches(observation: MessageObservation, interpreted: tuple[Fact, ...] | Outcome, case: CaseMessage) -> tuple[str, ...]`. It returns one readable line per disagreement.
  - Add `assert_matches(...)`, which asserts that `mismatches` returns nothing.
  - **Identity.**
    - If `observation.message_id != case.message_id`, report one mismatch and stop.
    - If a fact's `message_id` differs from the observation's, report one mismatch for that fact.
  - **Outcome vs signal.**
    - An `Outcome` against a `no signal` or `not processed` case compares `kind` and `reason`. It also compares `source`, `message_id` and `time` with the observation.
    - A disagreement of kind is a single mismatch, and nothing further is compared. The disagreements of kind are:
      - an `Outcome` against a `signal` case;
      - a non-empty tuple of facts against a `no signal` or `not processed` case;
      - an empty tuple `()` against any case, reported as "no fact where the case has a signal" or "no outcome where the case has one".
  - **Pairing.** The k-th fact of an action class pairs with the k-th result of that class. A fact with no partner is a mismatch. An extra result is not.
  - **Per pair:**
    - The action class is equal.
    - Reference:
      - a `TagReference`'s `tag` equals `result.deal`;
      - a `ReplyReference`'s `message_id` equals `observation.reply_to`, and the result's deal is not compared;
      - a `BulkReference` is not compared.
    - Execution kind: `fact.execution_kind == result.execution_kind`, a missing value being `None`. Skip it when the fact's gaps list `"execution kind"`.
    - Size is compared only when `fact.size is not None`.
    - Levels:
      - Drop the result levels with role `cancelled entry` or `cancelled take` before pairing.
      - For each role, the fact's levels of that role pair in order with the result's levels of the same role.
      - A fact level with no result level left to pair with is a mismatch.
      - Compare `price` only when the fact level's price is not `None`.
      - Compare `share` and `share_base` only when the fact level's share is not `None`.
    - Stop: compare only when `fact.stop is not None` and the fact's gaps do not list `"stop"`.
      - A result with no stop is a mismatch.
      - Otherwise the kind is equal, and the level is equal when the fact's level is not `None`.
  - Values compare by number through `Decimal` and `Fraction` equality, so `Decimal("706.70") == Decimal("706.7")`.
  - Put a one-line comment above each rule saying which rule it is. Comments make no reference to plan or roadmap artifacts.

- [ ] **Docs table reader** (depends on Case reader)
  Files: `tests/profile_oracle.py`
  - Add the frozen dataclass `TableRow(section: str, wording: str, case_ids: tuple[int, ...], export_ids: tuple[int, ...])`.
  - Add `read_table(path: Path = DOCS) -> tuple[TableRow, ...]`. It scans only between `## First channel text grammar` and the next `## ` heading.
  - **Sections.** Take a section name only from a bold line naming one of the six sections: Announcements, Add-ons and pendings, Takes, Stops, Exits, and Outcomes without a fact. Ignore every other bold line.
  - **Rows.**
    - Take a table line only when its first cell is a quoted wording `«…»`.
    - Strip the guillemets and keep the inner wording byte for byte, slots included (`⟨N⟩`, `⟨price⟩`, …).
  - **Messages cell.**
    - The `Messages` cell is the last cell.
    - Split it on the word `export`: the ids before it are the case ids, and the ids after it are the export ids.
    - A `;` is only a separator.
  - Raise `ValueError` when:
    - a quoted row comes before any of the six section headers;
    - any of the six sections yields no row;
    - a quoted row has no ids.

- [ ] **Expectation registry** (independent of the oracle)
  Files: `tests/profile_expectations.py`
  - Define frozen, slotted dataclasses:
    - `ExpectedLevel`: `role: LevelRole`, `price: Decimal | None`, `share: Fraction | None`, `share_base: ShareBase | None`.
    - `ExpectedStop`: `kind: StopKind`, `level: Decimal | None`.
    - `ExpectedFact`: `action_class: ActionClass`, `execution_kind: ExecutionKind | None`, `size: Decimal | None`, `levels: tuple[ExpectedLevel, ...]`, `stop: ExpectedStop | None`, `gaps: tuple[UncertaintyElement, ...]`.
    - `Expectation`: `fact: ExpectedFact`, `no_fact_at: tuple[int, ...] = ()`.
  - Declare `EXPECTED: dict[str, Expectation] = {}`. The family tasks fill it.
  - Add a module docstring saying the literals are written from the docs table and never read from the profile's rows.
  - Import only the literal types of `analyst.domain.signals` and the standard library. Nothing from `analyst.profiles`.

### Tests

- [ ] **`tests/test_profile_oracle.py`** (depends on all of the above)
  Files: `tests/test_profile_oracle.py`
  - **Setup.**
    - Use a module-scoped fixture holding the export read through `SavedExportReader(SAMPLE)`, keyed by id, as `tests/test_profile_outcomes.py` does.
    - Import from `profile_oracle`, in Ruff's import order.
    - Build the facts by hand with `Fact`, `TagReference`, `ReplyReference`, `FactStop`, `Level` and `Uncertainty`, taking `source`, `message_id` and `time` from the observation.
  - **Conventions.**
    - Each test names the rule it pins in a comment, citing `### O18` and `### O24` from owner-answers where a level or gap case rests on them.
    - Each comparison rule gets a passing and a failing variant, asserted on whether `mismatches(...)` is empty.
  - **Cases:**
    1. **Table citations.**
       - Every case id and export id that `read_table()` returns exists in the export.
       - Each cited message has a line matching `compile_wording(row.wording)`.
       - The reader returns rows from all six sections.
    2. **Case messages.**
       - Every case message id exists in the export, and `read_cases()` succeeds, which validates the closed values.
       - Spot-check the 8779 `add-on`: its first entry level is `Decimal("706.7")` with `Fraction(1, 2)` on `size`, and its size is `Decimal(2)`.
    3. **Price.** Use the 8702 `partial take` (`btc_l_22`: take 97000, 2/3 on `position`, `not stated` with an execution-kind gap).
       - A fact stating a wrong price fails.
       - The same fact with a gap on `levels` and no price passes.
    4. **Execution kind.** Use the 9014 `final exit` (`rsr_l_7`: `market`, exit share 1 on `position`).
       - A fact with `not stated` and a gap on `execution kind` passes.
       - The same fact without the gap fails.
    5. **Size.** Use the 8742 `deferred entry` (`btc_l_23`, size 3).
       - A fact with `size=None` passes.
       - A fact with `size=Decimal(2)` fails.
    6. **Fact with no partner.** On 8702, a second `partial take` fact fails, and so does a fact of a class the message lacks.
    7. **Empty facts.**
       - `()` against 8702 fails.
       - The real 8702 `partial take` fact passes.
    8. **Stop.** Use the 8703 `stop set` (`btc_l_22`: breakeven at 86230).
       - `assert obs.reply_to is not None` before building `ReplyReference(obs.reply_to)`.
       - A fact stating `FactStop("breakeven", Decimal("86000"))` fails.
       - The same fact with `Decimal("86230")` passes.
       - A `stop move to breakeven` fact on 8702 with `stop=None` passes against the result's stop.
    9. **Outcome cases.** Use 8787 and 9280.
       - A matching `Outcome` passes.
       - An `Outcome` with a wrong reason fails.
    10. **Wrong case.** The 8702 observation checked against the case message of 8703 fails on identity.
  - Run `uv run pytest`, `uv run pyright` and `uv run ruff check .`.