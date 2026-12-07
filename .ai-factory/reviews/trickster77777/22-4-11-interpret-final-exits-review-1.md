## Code Review Summary

**Files Reviewed:** 5 (`rows/exits.py` is new, `rows/takes.py` and `reading.py` are modified, `tests/test_profile_exits.py` is new, `tests/profile_expectations.py` is modified). The orchestrator artifacts under `.ai-factory/` are not code.
**Risk Level:** 🟢 Low

I ran the checks in separate worktrees, so the run's HEAD did not move:
- **Gates on `c8ec393`:** `uv run pyright` reports 0 errors, `uv run ruff check .` passes, and `uv run pytest` passes 357 tests.
- **Whole export, base vs iteration:** I ran `TradersTeamProfile().interpret` on every message of the sample export at both commits. 33 messages changed outcome. Each new fact matches its row in the docs table:
  - **Cited case messages:** all eleven (8741, 8766, 8794, 8807, 8863, 8967, 9014, 9020, 9045, 9103, 9104) now yield one `final exit` of share 1, on the base their row gives. 8794 has price 2375 on `position`, and 8741 has price 87900 on `remainder`, both of kind `market`.
  - **Export messages:**
    - 8960–8966 «закрыл все в остаточный профит»
    - 8994, 9117 «закрыл остаток в текущий профит»
    - 9011, 9018 «закрыл в оставшийся профит»
    - 9019 «закрыл последний тейк»
    - 9022 «закрыл остаток»
    - 9049, 9062, 9072, 9073 «прошил финальный тейк»
    - 9116 «закрыл в микро-профит»
    - 9151, 9240, 9259, 9260 «закрыл финальный тейк»

    Each yields one `final exit` of kind `not stated`, with the `execution kind` gap and the base its row states.
  - **No regressions:** none of the 33 changes hits a message whose fact came from another family. 9010 and 9233 still read as a `partial take` with kind `market`, because «по текущим» still acts on the take.
  - **Still not processed:** 8747, 9013, 9076, 9139, 9159, 9199, 9235, 9238, 9265, 9268 and 9296 each carry a clause outside the vocabulary. Examples are «сняли +30% роста от ТВХ», «у финального тейка», «не буду пересиживать» and «уже спорно выглядит». The table's own rules leave these out, and the plan and spec scope them to the `read` layer.

### Context Gates
- **Architecture: OK.** The new row module follows the per-family row modules of `profiles/traders_team/rows/`. Its only imports are the domain and the profile's own `gaps` and `table`, which respects the profile import boundary in ARCHITECTURE.md.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The work matches contract line 4.11 in `.ai-factory/roadmaps/trickster77777.md` and its spec `0028-interpret-final-exits.md`:
  - **Rows:** every row of the spec's After section is present, with the base and kind the spec gives.
  - **Remarks:** the «Сделка закрыта» forms stay listed remarks, as the spec's Contact section requires.
  - **Out of scope:** the listed-tag and bulk exits are left for 4.12.
  - **Tests:** `tests/test_profile_exits.py` covers every case the spec names, and each test cites O9, O15 or O21.
- **Governing spec: OK.** The rows match the Exits table of `docs/workloads/telegram-signals.md` in order and in fact. The «по ⟨price⟩» and «по текущим» rows of the Takes table name a `final exit`, and `rows/takes.py` now implements that.

### Critical Issues
None.

### Findings

**[nit] `src/analyst/profiles/traders_team/rows/exits.py` — `_at_current_price_of_exit` repeats the body of `_market_on_final_exit`.**
The new function copies the class guard (`if elements.action_class != "final exit": return elements`) and the expression `without_gap(replace(elements, execution_kind="market"), "execution kind")` from `_market_on_final_exit` a few lines above. The two qualifiers are meant to share their `market` meaning, since the docs table gives «по текущей цене (~⟨price⟩)» the same `market` as «около ноля» and adds a price. Two copies can drift apart: if a later change to one of them, say the guard, misses the other, «по текущей цене» would quietly stop matching «около ноля», and no test would fail. Composing the two removes the copy:

```python
def _at_current_price_of_exit(elements: Elements, slots: Mapping[str, str]) -> Elements:
    if elements.action_class != "final exit":
        return elements
    stated = price(slots)
    market = _market_on_final_exit(elements, slots)
    return replace(
        market,
        levels=tuple(
            replace(level, price=stated) if level.role == "exit" else level
            for level in market.levels
        ),
    )
```

### Positive Notes
- **Shared qualifier:** `_PRICED_LEVEL_ROLE` in `rows/takes.py` keys «по ⟨price⟩» on the fact's class. A take line and an exit line each get only their own level's price, which is the hazard the spec's Contact section names. Adding a third priced class later means adding one dict entry.
- **Longest-wording rule:** the code relies on the reader's existing longest-span rule (`_accept`) rather than adding special cases. The export run confirms this. 9103's line 2 reads as a qualifier line that reaches line 1, 8807 «здесь вышел в ноль на отскоке» beats «здесь вышел», and «закрыл остаток по текущим» yields exactly one fact.
- **Test literals:** the `_exit` helper in `tests/profile_expectations.py` builds facts from the docs table rather than from the rows, so `test_profile_cited.py` checks the rows against the table independently.
- **Gap consistency:** «по текущей цене» removes the `execution kind` gap, as «около ноля» and «по текущим» do. The plan's reasoning is right: a fact cannot state `market` and keep a gap on the same element.