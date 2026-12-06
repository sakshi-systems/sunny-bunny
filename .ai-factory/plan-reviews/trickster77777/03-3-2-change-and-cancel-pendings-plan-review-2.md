## Plan Review Summary

**Plan:** 3.2 — Change and cancel pendings (iteration 2)
**Files the plan touches:** `src/analyst/domain/channel/deals.py`, `src/analyst/domain/channel/engine.py`, `tests/test_deal_engine_pendings.py`
**Risk Level:** 🟢 Low

### Context Gates

- **Architecture: OK.** The new transitions go on `Deal` and `DealLedger` in `deals.py`, and the dispatch and result building go in `engine.py`. This follows 0009's **Modules** and **Transitions** pins. The plan adds no imports beyond the standard library and `signals`, so `.ai-factory/ARCHITECTURE.md`'s rule that the domain depends only on domain value types holds.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The plan matches contract line 3.2 in `.ai-factory/roadmaps/trickster77777.md` and its spec `0010-change-and-cancel-pendings.md`. I read that spec, 0009's Shared pins and Opening rules, and in `docs/workloads/telegram-signals.md` the Deal meaning section (Changes and cancels, Tags with no open deal) and the Result contract. I also read rulings O17, O18, O22, O23 and O24, and the **Now** sections of 0011 through 0015.
- **Prior review: all fixed.** Each finding from plan-review-1 is addressed:
  - `cancel_pendings` is now a pure removal, `close_if_spent` is a separate transition, and test 1 asserts the deal is still `"open"` after a change.
  - The closed-state check is gone.
  - A `prior_unknown` deal never closes by cancel, and test 7 checks it.
  - Prices are filtered to `Decimal`, and an unpriced named level gets a `levels` mark.
  - Test 5 builds its deals through `step` only.
  - `restate` is a single method, and the change-fact roles are stated in the Assumptions.

### Ground-truth checks

- **Code assumptions match the code.**
  - `Deal` is `@dataclass(slots=True)` and mutable, so methods can be added.
  - `DealLedger.open` is the pattern `create_unknown` can follow.
  - `_open` already raises on roles other than `entry` and `take`, and `step` returns one entry per fact in order.
  - The stop, take and uncertainty logic the plan moves into helpers is the code now inline in `_open`.
  - `Level.price` is `Decimal | None`, so building a `Decimal`-only `prices` list is needed for strict Pyright.
- **Result shapes match the reference cases** in `reference/telegram-signals/cases/`:
  - `1000pepe_l_25.json`: a priced `cancelled entry` with no share, then `placed entry` with share 1 on base `size`, then a take with share 1 on base `position`, and `limit`.
  - `btc_l_22__btc_l_23.json`: two cancelled entries in ledger order, then two placed entries at 1/2 each. A stated stop of kind `none` yields `Stop("none")` plus a `stop` mark, which is exactly what `_resolve_stop` returns.
  - `eth_l_19.json`: an unseen tag gives one unpriced `cancelled entry` and a `levels` mark. A change with no stop gives no stop field and no stop mark, which matches the plan's `stop=None` path.
  - `wlfi_l_1`, `dusk_l_4` and `link_l_11__zec_l_10__trx_l_9`: cancel results have no levels, stop or size and carry `limit`. The last one is a single message cancelling two deals, which yields two results.

### Critical Issues

None.

### Positive Notes

- Keeping the O22 close out of `cancel_pendings` makes "a change never closes" hold by construction instead of relying on call order. The close also fires only when a pending was actually removed.
- The rule that "names no level" applies only when `fact.levels` is empty keeps an unreadable price from turning into "cancel all". That makes the O24 and O23 boundary explicit.
- Restating the ledger's `takes` and `stop` only when the fact states them, while the result shows only what the message says, matches the spec's Contact points. The test plan checks both sides.
- Moving `_split_takes`, `_resolve_stop` and `_merge_uncertainty` into helpers, with `test_deal_engine_entries.py` as the unchanged regression gate, shares the 0009 rules without changing entry behavior.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0010-change-and-cancel-pendings.md` — The plan settles three points as Assumptions that neither 0010 nor `docs/workloads/telegram-signals.md` states:
  - a `prior_unknown` deal never closes by cancel, even after a change gave it pendings;
  - a named cancel level with no price adds the engine's own `levels` mark and cancels nothing;
  - a change fact may not carry `cancelled entry` levels.

  The first rests on the docs' "the engine never guesses" (Deal meaning, Tags with no open deal). But that section also says the engine marks "only these four" unknowns on a deal from before the export, and the second point adds an engine-derived `levels` mark outside that list. After 3.2 lands, these rules exist only in the code and its tests. They should be lifted into the spec, or into Deal meaning, so later tasks (3.7's bulk cancel reusing `close_if_spent`) conform to a written rule rather than to the code.
- Affects: `.ai-factory/specs/trickster77777/0013-close-deals.md` / `0014-join-a-reused-tag-to-its-open-deal.md` — 0013 says "a closed deal holds no live `pendings`". Yet the Now sections of 0013 and 0014 let non-closing classes act on a closed record. So a `pending change` on a deal closed by cancel leaves a closed deal with live pendings until 3.6's resolution replaces that path. 0015's "all remaining pendings" selector could also pick such a deal. The two specs should agree on this before 3.5 and 3.6 run.

PLAN_REVIEW_PASS