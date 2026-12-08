## Plan Review Summary

**Plan:** 6.8 — Print a result with its wire support
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture:** OK. ARCHITECTURE's module outline already lists `adapters/output/` as the shared result serializer with support marks. Its dependency rules let an adapter import the domain. They also say nothing in `adapters/` imports a profile. The plan imports only the standard library and `analyst.domain.signals`, so it fits these rules. Its `Docs: no` setting is correct because the module is already described.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap:** OK. The task is line 6.8 of the named roadmap `.ai-factory/roadmaps/trickster77777.md`, at the seam right after 6.7 `[x]`. Its `Spec:` tag points to `specs/trickster77777/0051-…`, which the plan follows exactly.
- **Governing spec:** OK. In `docs/workloads/telegram-signals.md`, the "Deriving the wire-support marks" paragraph (§ Contract readiness) and the "Printed form" paragraph (§ Result contract) match the plan's rules and line shape. The doc says the "single price slot" rule applies to "a limit pending". The task spec turns that into "the limit-orders rule met". The plan follows the task spec and says so openly. The task spec's measurement (all 82 case results reproduced, with entry and placed entry counted) supports this reading.

### Verification against the code
- `src/analyst/domain/signals/results.py` matches every fact the plan relies on:
  - `Outcome.reason` holds the reason category.
  - `Result.size` is `Decimal | None`, `execution_kind` is `ExecutionKind | None` and `stop` is `Stop | None`.
  - `Level`, `Stop` and `Uncertainty` have the field names the plan uses.
  - `StopKind` is `triggered | breakeven | none`, and `LevelRole` includes `placed entry`.
- `analyst.domain.signals.__init__` exports `Result`, `Outcome`, `Level`, `Stop` and `Uncertainty`, so the adapter can import everything from the package.
- `adapters/ocr/__init__.py` uses the `from .x import y as y` re-export style, as the plan says.
- `assert_never` from `typing` is already used in `app/flow.py`. The project targets Python 3.12+ (py312), so the import is available.
- `tests/test_observation_flow.py` defines `TIME` with a `+06:00` offset. The offset check in the test plan can reuse it.
- Ruff selects only `E4, E7, E9, F, I`. Nothing in the plan conflicts with that.
- Value behavior:
  - `format(Decimal("1E+1"), "f")` gives `"10"`.
  - `format(Decimal("0.13070"), "f")` keeps the trailing zero.
  - `str(Fraction(1))` gives `"1"`.

  All of these match the exact values the plan's tests assert.
- In the case files under `reference/telegram-signals/cases/`, prices, shares and sizes are strings, and wire-support labels use the same spelling as the plan (`"candle-close stop"`, …). So the printed values match the expected vocabulary.

### Critical Issues
None.

### Positive Notes
- The limit-orders condition is computed once in a shared helper. This keeps rules 4 and 6 from drifting apart, a mismatch that would otherwise go unnoticed.
- The tests check each rule on both sides of its boundary: size 1 versus 1.5, one versus two entries, a placed entry counted, a `market` result with two entries, and a pending cancel with no execution kind. These are the silent-failure cases the task spec lists.
- One test uses `parse_float` to confirm that no binary float is printed, which enforces the governing spec's "no float" guarantee directly.
- `Result` and `Outcome` stay unchanged, as the contract line requires.

## Deferred observations
- Affects: 6.11 / `.ai-factory/specs/trickster77777/0054-apply-the-case-set-to-each-case-through-the-composition.md`: The case files nest `uncertainty` and `wire_support` under a `marks` object and carry an `authority` list. Task 0051 prints both marks as top-level keys and has no `redundant_close` counterpart in the case files. Task 6.8 is correct to follow its own spec's flat key layout. The comparator in `tests/printed_oracle.py` (6.11) must map the nested `marks.*` fields to the flat printed keys and ignore `authority`, or the acceptance will report mismatches that are only differences in layout.

PLAN_REVIEW_PASS