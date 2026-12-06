## Code Review Summary

**Files Reviewed:** 3 (`src/analyst/domain/channel/deals.py`, `src/analyst/domain/channel/engine.py`, `tests/test_deal_engine_reused_tags.py`). The `.ai-factory/` changes are planning artifacts, and I read them only as context.
**Risk Level:** 🟡 Medium

I checked the iteration in a separate worktree, which I removed afterwards. All three gates pass there: `uv run pytest` (121 passed), `uv run pyright` (0 errors) and `uv run ruff check .`.

### Context Gates
- **Architecture:** PASS. The changes stay inside the channel domain. The ledger owns the deal transitions (`Deal.add_steps`, `DealLedger.latest_open`, serial assignment), and the engine only routes facts, as the Shared pins require.
- **Rules:** PASS. `RULES.md` sets no project-specific rules.
- **Roadmap:** PASS. Task 3.6 in `.ai-factory/roadmaps/trickster77777.md` names spec 0014 and `tests/test_deal_engine_reused_tags.py`, and both are what this iteration delivers. The 0014 spec changes in the commit (the Deal identity paragraph, two extra test cases) are the planning rescue that the plan cites. The code conforms to them.

### Critical Issues

**1. An add-on with a stop of kind `none` erases the deal's stored stop, and a later `stop-out` reports "no stop" without flagging it as uncertain.** (`src/analyst/domain/channel/engine.py`, `_add_on`, the `if fact.stop is not None: deal.restate(None, stop)` branch)

The engine reads `FactStop("none", None)` as the channel giving no stop, the same as `stop=None`:
- `_resolve_stop` maps both to `Stop("none")` with the uncertainty "the channel gave no stop".
- The existing `test_no_stop` in `tests/test_deal_engine_entries.py` loops over both forms and expects the same result.

The spec (0014, Add-on) says that for a fact with no stop, `Stop(kind="none")` "is the stop of the add-on's own message, not the deal's ledger stop". The plan's own assumption says "silence leaves it as it is".

`_add_on` only checks `fact.stop is not None`. So a `FactStop("none")` add-on goes through `restate` and replaces the stored triggered stop with `Stop("none")`. I reproduced it on the iteration commit:

```
open_deal(e)                                    # triggered stop at 90, 1D
add_on(..., stop=FactStop("none", None))
ledger stop -> Stop(kind='none', timeframe=None, level=None)
stop-out    -> Stop(kind='none', ...), uncertainty ()
```

This is a silent failure. The later `stop-out` reports a confident "no stop", although the channel only left the stop unsaid on one add-on. It also loses the automatic move to breakeven: `move_after_first_take` only acts on a `triggered` stop. `test_stopless_add_on_leaves_the_ledger_stop_for_a_later_stop_out` covers only `stop=None`, so this form is untested.

Suggested fix: decide from the resolved stop, which covers both forms of "no stop" in one place.

```python
stop, own = _resolve_stop(fact.stop, fact.timeframe or deal.timeframe)
if stop.kind != "none":
    deal.restate(None, stop)
```

Then extend the stop-less test to loop over `(None, FactStop("none", None))`, as `test_no_stop` already does.

### Positive Notes
- **Deal identity.** The serial removes both traps the plan named: an `id()` reused after garbage collection, and dict order kept when a tag is replaced. `test_latest_opened_deal_is_the_one_with_the_highest_serial` checks the dict-order case, and its setup makes insertion order and serial order disagree.
- **Breakeven tracking.** Keying `_taken_before` on the serial is correct. `test_first_take_on_a_replacing_deal_moves_its_stop_to_breakeven` would fail if tracking were still keyed on the tag, so it tests the change.
- **Routing.** `_route` follows the spec's closed resolution list one branch per rule, which makes it easy to review. Checking `HANDLED_CLASSES` first in `_step_one`, and ending `_dispatch` with an explicit `raise`, removes the old fall-through into breakeven suppression.
- **Result tag.** Rewriting the result to the fact's own tag in one place, `_step_one`, keeps every handler's `deal=deal.tag` unchanged.
- **Shared helper.** `_split_entries` removes the duplicate split code between `_open` and `_add_on`.
- **Test style.** Every test docstring cites a ruling or a Deal meaning section, and none names a spec, the roadmap or an `.ai-factory/` path.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0009-open-deals-from-entry-facts.md` (the task that owns `_change`) — `_change` uses the same `if fact.stop is not None: … deal.restate(…, stop)` pattern. A `pending change` with `FactStop("none")` therefore also replaces the stored stop with `Stop("none")`. That code predates this diff and sits outside task 3.6. The owner of the pending-change behavior should decide whether a `none` stop on a pending change counts as silence.