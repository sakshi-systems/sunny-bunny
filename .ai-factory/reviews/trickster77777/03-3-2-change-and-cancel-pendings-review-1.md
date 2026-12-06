## Code Review Summary

**Files Reviewed:** 3 (`src/analyst/domain/channel/deals.py`, `src/analyst/domain/channel/engine.py`, `tests/test_deal_engine_pendings.py`)
**Risk Level:** 🟡 Medium

I ran the iteration in a separate worktree: `uv run pytest` passed all 66 tests.

### Context Gates
- **Architecture: OK.** The deal transitions are on `Deal`/`DealLedger` and the dispatch is in `DealEngine`, as 0009's Transitions pin requires. No channel- or provider-name branches enter the engine.
- **Rules: OK.** `.ai-factory/RULES.md` sets no counter-default rules.
- **Roadmap: OK.** The work matches the 3.2 line in `.ai-factory/roadmaps/trickster77777.md`, whose `Spec:` tag points to `0010-change-and-cancel-pendings.md`. That line says a deal closes when its pendings are cancelled "before any position". The finding below fails that wording.

### Critical Issues

**1. A cancel closes a deal that holds a position from a market entry or plain entry with no levels (`Deal.close_if_spent` in `deals.py`).**

`close_if_spent` closes a known deal when `pendings` and `entries` are both empty. That check does not tell whether the deal had an entry step. A `market entry` or `entry` fact with no entry levels opens a deal with `position == 1` and `entries == []`. The entries test pins this: `test_size_stated_and_default` asserts `deal.entries == []`. «С текущих» is exactly this kind of announcement: the deal is entered at the current price, with no price given.

I reproduced it on the iteration commit: `market entry` (no levels), then `pending change` at 5, then `pending cancel` (names nothing). The deal ends with `state == "closed"`, `position == 1`, `entries == []`.

Three documents say this deal must stay open:
- The governing doc ([Changes and cancels](docs/workloads/telegram-signals.md#deal-meaning)): "A deal whose pendings are all cancelled **before any entry** holds no position and is not open (O22)."
- Spec 0010, Closing by cancel: "A deal with an `entries` step stays open when its `pendings` are cancelled."
- The roadmap line: "before any position".

This fails silently. The deal shows as closed, and later tasks that select open deals (stop-out, takes, bulk selectors) will skip a deal the channel still holds.

The implementer's DEVIATION handles this by changing the test, not the code. Test case 5's second deal now opens with a priced `market entry`, so the failing path is no longer tested. The fix does not need a decision from outside this task, because the behavior is already settled above. 0009's Deal pin says "Each later task names the fields it adds", so this task can add the state it needs inside its own files. For example:

```python
# deals.py
@dataclass(slots=True)
class Deal:
    ...
    entered: bool = False  # an entry step (market entry / entry) has happened

    def close_if_spent(self) -> None:
        if not self.prior_unknown and not self.entered and not self.pendings:
            self.state = "closed"
```

`DealLedger.open` (or `_open`) would set `entered=True` for `market entry` and `entry`, with or without levels. 3.4's add-on would later set it as well.

Add a test to `tests/test_deal_engine_pendings.py`: a level-less `market entry`, then `pending change`, then `pending cancel` naming no level leaves the deal `"open"`. Keep the priced-market-entry case too.

### Positive Notes
- The helpers `_split_takes`, `_resolve_stop` and `_merge_uncertainty` were moved out of `_open` without changing entry behavior. `tests/test_deal_engine_entries.py` passes unchanged.
- `cancel_pendings` matches prices by `Decimal` value and keeps ledger order. A pending with no price never matches, which covers O24's `706.7 == 706.70`.
- `_cancel` builds `prices` from the priced levels only and marks `levels` when a named level has no price. So a cancel whose named levels are all unpriced cancels nothing; it does not fall through to cancelling everything. The extra test covers this.
- A change never closes a deal, and a cancel only calls `close_if_spent` after it removed something. Both match the plan.
- Each test builds its state only through `DealEngine.step`, and every test docstring cites its ruling.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0010-change-and-cancel-pendings.md` / the governing doc's Tags with no open deal — On a `prior_unknown` deal, a `pending change` followed by a cancel of all pendings leaves `pendings` empty. A later change or cancel on that deal is then marked uncertain on `levels`, and a later change lists an unpriced `cancelled entry`. Yet the earlier change already cancelled every pending from before the export, so the engine knows nothing is live. The code follows 0010's wording ("prior_unknown is true and pendings are empty"). The governing doc's wording ("a cancel or a change with no known pendings") may mean something narrower. Whether to mark only until the first change is for the spec owner to settle.