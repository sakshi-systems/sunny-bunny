## Plan Review Summary

**Plan:** 3.1 — Open deals from entry facts
**Risk Level:** 🟢 Low. The plan is ready to implement.

### Context Gates

- **Architecture: OK.** Results and closed values go in `domain/signals/`. Facts, the ledger and the engine go in `domain/channel/`. That matches the module outline in `.ai-factory/ARCHITECTURE.md`. The domain uses only the standard library, `signals` imports nothing from `channel`, and the engine has no branch on a channel name, as § "Dependency Rules" requires.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The plan's heading matches line 3.1 in `.ai-factory/roadmaps/trickster77777.md`. Its `Spec:` tag resolves to `0009-open-deals-from-entry-facts.md`. The plan follows that spec's "Shared pins", "Opening", "Tests" and "Contact" sections.
- **Governing spec: OK.** Every literal in the plan matches `docs/workloads/telegram-signals.md` § "Result contract" (Closed values and Marks) word for word:
  - 14 action classes, 6 level roles, 3 stop kinds, 4 share bases and 3 execution kinds;
  - 8 reason categories and 6 uncertainty elements.

  The plan's behavior rules agree with the doc's sections on stop kinds, "Entries and pendings" and "Takes". All the rulings the plan cites exist as headings in `reference/telegram-signals/owner-answers.md`: O3, O12, O13, O17, O18, O19, O20, O22, O25 and O26.
- **Baseline:** `uv run ruff check .`, `uv run pyright` (strict) and `uv run pytest` (39 passed) all pass at `b89e680`, so the plan's closing gate can be met.

### Previous review (plan-review-1)

All four of its critical issues are fixed in this plan:
1. **`Deal` field order:** the fields without defaults now come before the three list fields. The plan also explains the `TypeError` this avoids.
2. **Explicit `FactStop(kind="none")`:** it now resolves exactly like a missing stop, and test 6 covers it.
3. **Levels with other roles:** they now raise `NotImplementedError` and are never dropped.
4. **Zero entry levels:** this case gives no entry levels, the share is computed only when n > 0, and test 1 covers it.

Its three minor notes are fixed as well: the Ruff import order, the 3-argument `Stop("none", None, None)` and a note on the timeframe fallback at opening.

### Critical Issues

None.

### Positive Notes

- **Choices the spec left open are written down.** The plan pins entry shares as always `Fraction(1, n)`, a `breakeven` stop as having no timeframe, and an entry under a tag the ledger already holds as raising `NotImplementedError`. The implementer has nothing to guess.
- **The import-cycle risk is named.** The plan explains why `signals` must stay free of `channel`.
- **Exact arithmetic is enforced.** The plan uses `Decimal` and `Fraction` built from text or ints, and the tests check exact equality: `sum(shares) == 1` and `706.70 == 706.7`.
- **Both edges of the uncertainty rule are tested** (O20): a fact gap on a different element, and a fact gap on the same element.
- **The ledger owns the opening transition.** `open` stays narrow, so the later transitions in tasks 3.2–3.7 can be added without reshaping the engine.
- **The change only adds code.** The one existing file it touches is the re-export list in `domain/channel/__init__.py`, which keeps the Phase 2 observation code intact.

PLAN_REVIEW_PASS