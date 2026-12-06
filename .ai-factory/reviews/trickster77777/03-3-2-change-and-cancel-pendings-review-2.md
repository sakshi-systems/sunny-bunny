## Code Review Summary

**Files Reviewed:** 3 (`src/analyst/domain/channel/deals.py`, `src/analyst/domain/channel/engine.py`, `tests/test_deal_engine_pendings.py`)
**Risk Level:** 🟢 Low

I ran the checks on `b45c26e6` in a separate worktree. `uv run pytest` passed 67 tests, `uv run pyright` reported 0 errors and `uv run ruff check .` found nothing.

### Previous findings: verdicts

**1. A cancel closed a deal that holds a position from a market entry or plain entry with no levels: Fixed.**

`deals.py` now has a field for whether the deal entered, and the close rule checks it instead of `entries`:

```python
    takes: list[Level] = field(default_factory=list[Level])
    entered: bool = False
...
    def close_if_spent(self) -> None:
        """Close a deal known from its start that never entered and holds no pending."""
        if not self.prior_unknown and not self.entered and not self.pendings:
            self.state = "closed"
```

`DealLedger.open` takes `entered: bool` and passes it to `Deal(..., entered=entered)`. `engine.py` `_open` sets it from the action class, whether or not the fact carries levels:

```python
            takes=takes,
            entered=fact.action_class != "deferred entry",
        )
```

- **Only caller.** `_open` is the only caller of `DealLedger.open`; `git grep` finds no other construction site. `create_unknown` gets the default `entered=False`, which is harmless because `prior_unknown=True` already blocks the close.
- **Reproduced fixed.** I ran last pass's reproduction again: a `market entry` with no levels, then `pending change` at 5, then `pending cancel` naming nothing. The deal now ends `open 1 []`: still open, with position 1 and no entries.
- **New test.** `test_levelless_market_entry_stays_open_after_cancel` covers both `market entry` and `entry` with no levels. Each is followed by a `pending change` and a `pending cancel` naming nothing, and the test asserts `deal.entries == []`, `deal.pendings == []` and `deal.state == "open"`.
- **Existing tests kept.** The deferred-entry close case and the priced-market-entry case in `test_cancel_all_closes_only_a_deal_without_entries` are still there.

The implementer's DEVIATION matches the governing doc's wording, "before any entry" (O22). Spec 0010's "a deal with an `entries` step" means an entry step, not a non-empty `entries` list. 0009's Deal pin allows a later task to add a field it names.

### Context Gates
- **Architecture: OK.** The new state and the close transition are on `Deal`/`DealLedger`; the engine only chooses the flag's value.
- **Rules: OK.** `.ai-factory/RULES.md` sets no counter-default rules.
- **Roadmap: OK.** The work matches the 3.2 line in `.ai-factory/roadmaps/trickster77777.md`: "A deal whose pendings are all cancelled before any position is closed". The fix now meets this.

### Critical Issues
None.

### Positive Notes
- The fix records the entry step itself. It no longer infers it from `entries`, which stays empty when an entry fact carries no levels, so later entry-like steps (for example 3.4's add-on) can set the same flag.
- `close_if_spent`'s docstring was updated to the new rule.
- The new test runs both entry classes in one loop, so both paths are covered without a second copy of the test.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0010-change-and-cancel-pendings.md` / the governing doc's Tags with no open deal — Take a `prior_unknown` deal that had a `pending change` and then a cancel of all pendings, so `pendings` is empty. A later change or cancel on that deal is still marked uncertain on `levels`, and a later change still lists a `cancelled entry` with no price. But the earlier change already cancelled every pending from before the export, so the engine knows nothing is live. The code follows 0010's wording ("prior_unknown is true and pendings are empty"). The governing doc says "a cancel or a change with no known pendings", which may mean something narrower. Whether the mark should stop after the first change is for the spec owner to settle.

REVIEW_PASS