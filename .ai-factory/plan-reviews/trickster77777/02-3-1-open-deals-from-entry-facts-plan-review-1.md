## Plan Review Summary

**Plan:** 3.1 — Open deals from entry facts
**Risk Level:** 🟡 Medium. The design is sound, but the plan has one defect that stops `deals.py` from importing and three unhandled edge cases that would leave the implementer guessing.

### Context Gates

- **Architecture: OK.** `domain/signals/` holds the results and `domain/channel/` holds the facts, the ledger and the engine, as § "Folder Structure" requires. The domain uses only the standard library, as § "Dependency Rules" requires, and `signals` imports nothing from `channel`. Nothing in the engine branches on a channel name.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The plan's heading matches line 3.1 in `.ai-factory/roadmaps/trickster77777.md`. Its `Spec:` tag resolves to `0009-open-deals-from-entry-facts.md`, and the plan follows that spec's "Shared pins" and "Opening" sections and the phase note.
- **Governing spec: OK.** The plan's lists match the closed sets in `docs/workloads/telegram-signals.md` § "Result contract" word for word: 14 action classes, 6 level roles, 3 stop kinds, 4 share bases, 3 execution kinds, 8 reason categories and 6 uncertainty elements. Every O heading the tests cite (O3, O12, O13, O17–O20, O22, O25, O26) exists in `reference/telegram-signals/owner-answers.md`.

### Critical Issues

1. **The `Deal` field order raises `TypeError` when the class is defined** (task "Deal and DealLedger").
   - The plan lists `pendings`, `entries` and `takes` with `field(default_factory=list)`, then `stop: Stop | None` after them with no default.
   - Python rejects a field without a default after fields with defaults. A quick check with `@dataclass(slots=True)` raised `TypeError: non-default argument 'stop' follows default argument 'xs'`.
   - `deals.py` would fail to import, and so would `channel/__init__.py` once it re-exports `Deal`.
   - **Fix:** put `stop` before the three list fields, or give it `= None`. The spec fixes only the field set, not its order, so either keeps conformance.

2. **The plan does not say what an explicit `FactStop(kind="none")` does** (task "DealEngine.step", Stop).
   - `FactStop.kind` is a `StopKind`, so `"none"` is a valid value. The plan covers a missing stop, `triggered` and `breakeven`, but not this one.
   - The implementer would have to guess, and a fall-through could produce a silent wrong result.
   - **Fix:** say that a stated `"none"` resolves exactly like a missing stop: `Stop("none", None, None)` plus the engine's uncertainty on `"stop"`. This follows the spec: "An entry fact with no stop yields `Stop(kind="none")` and an uncertainty on `stop`" (O19, O26).

3. **Levels with other roles are dropped without any signal** (task "DealEngine.step", Level order).
   - The plan sorts only `"entry"` and `"take"` levels into the result and the ledger.
   - An entry fact that carries any other role (`exit`, `cancelled entry`, `placed entry`, `cancelled take`) would lose those levels, and nothing would report it.
   - **Fix:** have such a fact raise `NotImplementedError`, in line with the spec's rule that an unhandled case raises rather than produces an invented result.

4. **An entry fact with no entry level has no defined behaviour** (task "DealEngine.step", Entry levels).
   - A `market entry` often states no price, so the profile may send no `"entry"` level at all.
   - If the implementer computes `Fraction(1, n)` once, before the loop, n = 0 raises `ZeroDivisionError` on a valid fact.
   - **Fix:** say that zero entry levels give no entry levels in the result or the ledger, and compute the share only when n > 0. Tests 1, 4 and 5 can use such a fact, so this case would also be covered.

### Minor Notes

- **Import order in `channel/__init__.py`.** The plan says to add the new re-exports "next to the existing observation re-exports". Ruff's `I` rule sorts imports by module, so the order must be `.deals`, `.engine`, `.facts`, `.observations`. Ruff will flag anything else, but the plan could say so.
- **Test 6.** `Stop(kind="none")` cannot be built because `Stop` has three required fields. Compare against `Stop("none", None, None)` or check `.kind`.
- **Triggered-stop fallback at opening.** At opening the deal does not exist yet, so falling back to "the deal's timeframe" is always a no-op. The result is still correct; the plan could say the fallback only matters once later tasks set a stop on an existing deal.

### Positive Notes

- The plan keeps the shared types in `signals` and states why: importing `channel` from it would create a cycle.
- `Decimal` and `Fraction` are built from text or ints, and the tests check exact equality, including `sum(shares) == 1` and `706.70 == 706.7`.
- The uncertainty rule (fact gaps first, one entry per element, first reason kept) has tests for both of its edges.
- The ledger owns the deal transition, and every unhandled case raises `NotImplementedError` with no invented result, as the spec requires.
- The change only adds code. It does not touch the Phase 2 observation code beyond the `__init__.py` re-exports.