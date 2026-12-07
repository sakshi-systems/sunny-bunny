I've read the spec, the profile code and the cited messages, and I'm writing the plan now.

# Plan: 4.11 — Interpret final exits

## Context
A trader's exit wording yields no fact: all eleven case messages (8741, 8766, 8794, 8807, 8863, 8967, 9014, 9020, 9045, 9103, 9104) currently come back `not processed` / `outside the vocabulary`. This task adds `rows/exits.py` with the `final exit` action rows and their qualifiers. It also extends the shared «по ⟨price⟩» qualifier, so each of those messages yields one `final exit` with one exit level of share 1 on the base its row states. Governed by the spec `.ai-factory/specs/trickster77777/0028-interpret-final-exits.md`. The rows come from the docs table in `docs/workloads/telegram-signals.md` § First channel text grammar (Exits). The rulings cited are O9, O15 and O21 in `reference/telegram-signals/owner-answers.md`.

Assumptions, checked against the code:
- The docs table row «по текущим» says it puts execution kind `market` on a `partial take` **or a `final exit`**. `_at_current_price` in `rows/takes.py` currently returns early for anything but a `partial take`, so the code and the governing spec disagree. This task extends that guard the same way it extends «по ⟨price⟩». No cited message changes: «закрыл остаток по текущим» is its own, longer row.
- The task spec says «по текущей цене (~⟨price⟩)» "gives `market`". Like «по текущим» and «около ноля», it also removes the `execution kind` gap. A fact that states `market` while listing a gap on that element would be self-contradictory, and case 8741 expects kind `market` with no uncertainty.
- Messages whose leftover clauses are outside the vocabulary are only checked at the `read` layer. These are 9139 «С учетом верхней фиксации…», 9013 «Суммарно в мини-профит», 8747 «сняли +30%…» and 9159/9238 «у … тейка». The spec's Contact section says this for «закрыл его руками».

## Settings
- Testing: yes (the spec names the tests)
- Logging: minimal
- Docs: no

## Tasks

### Rows

- [ ] **Add `rows/exits.py` with the final-exit action rows and qualifiers**
  Files: `src/analyst/profiles/traders_team/rows/exits.py` (new)
  Follow the shape of `rows/stops.py` and `rows/takes.py`: builders take `(slots: Mapping[str, str]) -> Elements`, effects take `(elements, slots) -> Elements`, and `EXIT_ROWS: tuple[Row, ...]` is listed in docs-table order, with the same comment "The order is the docs table's order, the final tie-break between two wordings."
  - One private helper `_final_exit(base: ShareBase, kind: Literal["market", "not stated"]) -> Elements`:
    - `action_class="final exit"`, `levels=(Level(role="exit", price=None, share=Fraction(1), share_base=base),)`, `size=None`, `stop=None`.
    - With `market`: `gaps=()`.
    - With `not stated`: `gaps=(Uncertainty("execution kind", EXECUTION_KIND_NOT_STATED),)`, the constant from `..gaps`.
  - Four builders on top of it: position/market, position/not stated, remainder/not stated, remainder/market.
  - Action rows, all with `role="action"` and `reference="tag"`:
    - Position, `market`: «вышел в ноль», «вышел около ноля», «откупился, но вышел около ноля», «здесь вышел в ноль на отскоке», «закрыл около ноля».
    - Position, `not stated`: «здесь вышел», «аналогично, закрылся в микро-профит», «закрыл в микро-профит».
    - Remainder, `not stated`: «остаток закрыл в небольшой минус», «закрыл оставшуюся ⟨N⟩/⟨M⟩ лонга от ⟨price⟩», «закрыл остаток», «закрыл остаток в текущий профит», «закрыл в оставшийся профит», «закрыл все в остаточный профит», «закрыл финальный тейк», «закрыл последний тейк», «прошил финальный тейк». The builder ignores the ⟨N⟩/⟨M⟩/⟨price⟩ slots of the «оставшуюся» row, because they state nothing about the exit.
    - Remainder, `market`: «вторую половину закрыл в ноль», «закрыл остаток по текущим», «закрыл его руками».
  - Qualifier rows, all with `role="qualifier"` and `reference="none"`:
    - «около ноля», «считаю что в ноль» and «Учитывая профит сверху в общем закрыл около ноля» share one effect, `_market_on_final_exit`. If `elements.action_class != "final exit"`, it returns the elements unchanged. Otherwise it returns `without_gap(replace(elements, execution_kind="market"), "execution kind")`.
    - «по текущей цене (~⟨price⟩)» has its own effect. It does the same as `_market_on_final_exit`, and also sets `price=price(slots)` on every level with `role == "exit"`.
    - «этого лонга» has an identity effect that returns the elements unchanged. It accounts for the clause and changes no element of a `partial take` or a `final exit`.
  - Do not add rows for «Сделка закрыта» and its forms. They are already listed remarks in `rows/remarks.py`.
  - The «longer wording applies» rule needs no extra code, because `_accept` in `reading.py` already prefers the longest span:
    - «закрыл около ноля» and «вышел около ноля» beat the «около ноля» qualifier.
    - «закрыл остаток по текущим» and «закрыл остаток в текущий профит» beat «закрыл остаток».
    - In 9103, «Учитывая профит сверху в общем закрыл около ноля» beats the action «закрыл около ноля». That leaves line 2 as qualifiers alone, so it reaches the line-1 fact.
    - In 8807, «здесь вышел в ноль на отскоке» beats «вышел в ноль».

- [ ] **Extend «по ⟨price⟩» and «по текущим» to a final exit** (depends on the exits module)
  Files: `src/analyst/profiles/traders_team/rows/takes.py`
  - `_at_price`: target levels by the fact's class. For a `partial take`, set the price on `role == "take"` levels, as it does now. For a `final exit`, set it on `role == "exit"` levels. Any other class is returned unchanged. The effect runs per fact, so a take and an exit on different lines each get only their own level (spec, Contact).
  - `_at_current_price`: accept `final exit` as well as `partial take`, with the same `market` plus gap removal (docs table row «по текущим»).
  - Keep both rows where they are. They are shared qualifiers listed in the take part of the table.

- [ ] **Register the exit rows with the reader** (depends on the exits module)
  Files: `src/analyst/profiles/traders_team/reading.py`
  - Import `EXIT_ROWS` from `.rows.exits`.
  - Insert `*EXIT_ROWS` into `_ROWS` after `*STOP_ROWS` and before `*REMARK_ROWS`, which matches docs-table order: Stops, then Exits.
  - No other reader change is needed. Remainder and position rows use reference `"tag"`, which resolves through the existing carried-tag logic.

### Tests

- [ ] **Add `tests/test_profile_exits.py`** (depends on registering the rows)
  Files: `tests/test_profile_exits.py` (new)
  - Mirror `tests/test_profile_stops.py`: the `SAMPLE` path, the `sample` and `cases` module fixtures, and the `hand_built`, `interpreted_facts` and `of_class` helpers. Use `assert_matches` from `profile_oracle` against each case.
  - Each test starts with a comment citing its ruling: O21 for «вышел» and «закрыл» at the market, O15 for the «в ноль» reading, O9 for «руками».
  - Cases through `TradersTeamProfile().interpret`:
    - 9014 and 9020, then 8967, 8766, 8807 and 8863 (parametrized): exactly one `final exit`, kind `market`, no gaps, and one level `exit` with price `None`, share `Fraction(1)` and base `position`.
    - 8794: exit price `Decimal(2375)`, kind `market`, and no `execution kind` gap («по ⟨price⟩» plus «около ноля»).
    - 9104: kind `market` through «считаю что в ноль».
    - 8741: exit price `Decimal(87900)`, share 1 on `remainder`, kind `market` («по текущей цене (~⟨price⟩)»).
    - 9045: one `final exit` with kind `market` on `remainder`.
    - 9103: one `final exit` with share 1 on `remainder` and kind `market`, reached by the qualifier-only second line.
  - Hand-built messages:
    - `"#x_l_1 - здесь вышел"`: kind `not stated`, gap on `execution kind`, share 1 on `position`.
    - `"#x_l_1 - закрыл остаток"`: kind `not stated`, gap on `execution kind`, share 1 on `remainder`.
    - `"#x_l_1 - закрыл остаток по текущим"`: exactly one `final exit`, kind `market`, no gap, share 1 on `remainder`.

- [ ] **Add exit literals to `tests/profile_expectations.py`** (depends on registering the rows)
  Files: `tests/profile_expectations.py`
  - Add a helper `_exit(base: ShareBase, *, price: Decimal | None = None, kind: ExecutionKind = "not stated") -> ExpectedFact`. It mirrors `_take`: `action_class="final exit"`, one `ExpectedLevel(role="exit", price=price, share=Fraction(1), share_base=base)`, `size=None`, `stop=None`, and gaps `("execution kind",)` only when the kind is `not stated`. Write the literals from the docs table, never from the rows.
  - Add these entries to `EXPECTED`:
    - «закрыл в микро-профит»: `_exit("position")`.
    - «этого лонга»: `Expectation(_exit("remainder"), at=((9199, _take(Fraction(1, 2), "position")),))`. At 9139 the line is «закрыл остаток этого лонга»; at 9199 it is «закрыл половину этого лонга».
    - «закрыл остаток», «закрыл остаток в текущий профит», «закрыл в оставшийся профит», «закрыл все в остаточный профит», «закрыл финальный тейк», «закрыл последний тейк», «прошил финальный тейк»: each `_exit("remainder")`.
    - «закрыл остаток по текущим» and «закрыл его руками»: each `_exit("remainder", kind="market")`.
  - `tests/test_profile_cited.py` already parametrizes over every `EXPECTED` key against the table's cited case and export ids at the `read` layer, so it needs no change. Confirm that each new key is found by `table_row` exactly as the table quotes it.

### Verification

- [ ] **Run the gates** (depends on all tasks above)
  - Run `uv run pyright`, `uv run ruff check .` and `uv run pytest` from the repository root, and fix anything they report.
  - Check in particular that the existing take and stop tests still pass:
    - `tests/test_profile_takes.py`: `_at_price` still sets only take levels on a `partial take`.
    - `tests/test_profile_stops.py`: the stop-out rows still win over the new exit rows on 9090 and 9274.
    - `tests/test_profile_oracle.py`: its hand-built 9014 checks still pass.