# Plan: 6.6 — Mark the results that follow a hole

## Context
After a message the profile does not process, the deal it reached has its `hole` flag set (task 6.5). Every later `Result` of that deal must carry the uncertainty «an earlier message of this deal was not processed», but only on the elements the engine took from its ledger. Those are remainder-based `levels`, a ledger-reported `stop` on a stop-out or pending change, and the `redundant close` mark on `deal`. This is what makes cases 8948 and 9090 carry `levels`. The rules are set by the governing spec in `docs/workloads/telegram-signals.md` § Deal meaning, "A hole in a deal's chain". The mechanics come from the task spec `.ai-factory/specs/trickster77777/0048-mark-the-results-that-follow-a-hole.md`.

Assumptions:
- **Which deals the check reads.** The task spec reads the holed deals from `self.ledger.concerned(fact.message_id)`. That set builds up across all facts of one message. So when one message names a holed deal and a clean deal by tag, the clean deal's result would be marked too. The task spec says it wants "the deals the fact acted on", and the governing doc says "every later result of *that* deal". So the plan checks the `concerned` tuple that `_step_one` already computes for this fact and passes to `ledger.record`. A dedicated test pins this.
- **Bulk results.** Today a bulk exit or bulk pending cancel always has `levels=()` and `stop=None`. It carries `redundant_close` only when its selector found no deal, which means no holed deal. So none of the three rules can mark a bulk result today. The rule still reaches bulk results through the same generic check, with no bulk-specific code. The test only pins what can be seen: the result is returned, lists its deals, and carries no hole mark. The plan-review's deferred observation already hands the governing-spec sentence on bulk results to its owner.

## Settings
- Testing: yes (the task names `tests/test_deal_engine_holes.py`)
- Logging: minimal
- Docs: no

## Tasks

### Engine

- [ ] **Add the hole reason and `_mark_hole`**
  Files: `src/analyst/domain/channel/engine.py`
  - Add these module constants beside `PENDING_CLASSES` and the other class tuples. They are not re-exported from the package `__init__`.
    - `HOLE_REASON = "an earlier message of this deal was not processed"`
    - `HOLE_STOP_CLASSES = ("stop-out", "pending change")`
  - Add the private method `DealEngine._mark_hole(self, fact: Fact, routed: Result | Outcome, concerned: Sequence[Deal]) -> Result | Outcome`:
    - Return `routed` unchanged if it is an `Outcome`, or if no deal in `concerned` has `hole`.
    - Otherwise build a list of marks, in this order:
      1. `Uncertainty("deal", HOLE_REASON)` if `routed.redundant_close`.
      2. `Uncertainty("stop", HOLE_REASON)` if all of these hold: `routed.stop is not None`, `fact.stop is None`, and `routed.action_class in HOLE_STOP_CLASSES`.
      3. `Uncertainty("levels", HOLE_REASON)` if any `level.share_base == "remainder"` in `routed.levels`. Do not filter by `share`.
    - If there are no marks, return `routed` unchanged.
    - Otherwise return `replace(routed, uncertainty=_merge_uncertainty(routed.uncertainty, marks))`. Existing items come first, so an element that already has a reason keeps it.
  - Write no comment that cites the plan layer.

- [ ] **Apply the mark in the step path** (depends on Add the hole reason and `_mark_hole`)
  Files: `src/analyst/domain/channel/engine.py`
  - In `_step_one`, after `self.ledger.record(fact.message_id, concerned)`, return `self._mark_hole(fact, routed, concerned)` instead of `routed`.
  - This one call covers every route: tag (after the `deal=reference.tag` rewrite), reply, the redundant closes of `_route` and `_route_reply`, and bulk. The `Outcome`s for a repeated announcement and an unresolved deal come back unchanged.
  - `step` and `step_missed` are unchanged. `step_missed` never calls `_step_one`, so its outcome is never marked.
  - `Deal.close()` keeps `hole`, so a stop-out that closes a holed deal is still marked.

### Tests

- [ ] **Pin the three rules and their guards** (depends on Apply the mark in the step path)
  Files: `tests/test_deal_engine_holes.py` (new)

  **Setup.**
  - Add local helpers at the top of the file, modelled on `tests/test_deal_engine_binding.py`: `make_fact`, `tag_fact`, `bulk_fact`, `step_one`, `open_deal`, `open_pending_deal`, `close_deal`, `missed`.
  - Add a helper `hole(engine, tag, ticker, direction)` that calls `engine.step_missed(missed(TagReference(tag, ticker, direction)))`.
  - Import only from `analyst.domain.channel` and `analyst.domain.signals`.
  - Define a test-local literal `HOLE = "an earlier message of this deal was not processed"`. Do not import the engine's constant; the other `test_deal_engine_*` files write reasons as literals.
  - Every test asserts the **full** `uncertainty` tuple. The order is: the handler's own items first, then the hole marks in the order `deal`, `stop`, `levels`.

  **Expected behavior, one test each.**

  1. **Remainder partial take.** Setup: open `TAG_A`, give it a hole, then a `partial take` with `Level("take", Decimal("120"), Fraction(1, 2), "remainder")`. Expected uncertainty: `(Uncertainty("levels", HOLE),)`.
  2. **Stop-out with no stated stop.** Setup: open `TAG_A` (its stop is triggered at 90 with timeframe "1D", so the handler adds nothing), give it a hole, then a `stop-out` with `Level("exit", Decimal("90"), Fraction(1), "remainder")` and `stop=None`. Expected: `(Uncertainty("stop", HOLE), Uncertainty("levels", HOLE))`.
  3. **Stop-out stating its stop.** Setup: as test 2, but the stop-out states `FactStop("breakeven", None)`. Expected: `(Uncertainty("levels", HOLE),)`.
  4. **Remainder take-level change.** Setup: open `TAG_A`, give it a hole, then a `take-level change` with `Level("take", Decimal("130"), Fraction(1), "remainder")`. Expected: `(Uncertainty("levels", HOLE),)`.
  5. **Pending change with no stated stop.** Setup: `open_pending_deal(TAG_A)`, give it a hole, then a `pending change` with `levels=(Level("placed entry", Decimal("95"), None, None),)` and `stop=None`. Expected: `(Uncertainty("stop", HOLE),)`.
  6. **Pending change stating a stop.** Setup: as test 5, but the change states `FactStop("triggered", Decimal("85"))`. Expected: `()`.
  7. **Redundant close.** Setup:
     - open `TAG_A`, then `close_deal(TAG_A)`;
     - give `TAG_A` a hole (nothing else is open for PEPE long, so the closed deal is marked);
     - send a `final exit` on `TAG_A` with `Level("exit", Decimal("105"), Fraction(1), "remainder")` and `execution_kind="market"`.

     Expected: `result.redundant_close is True`, and the uncertainty is `(Uncertainty("deal", HOLE), Uncertainty("levels", HOLE))`.
  8. **Position-based partial take.** Setup: open `TAG_A`, give it a hole, then a `partial take` with `Level("take", Decimal("120"), Fraction(1, 2), "position")`. Expected: `()`.
  9. **Deal with no hole.** Setup: as test 1, without the hole. Expected: `()`.
  10. **Bulk exit.** Setup: open `TAG_A` (PEPE) and `BTC_L` (BTC), give only `TAG_A` a hole, then `bulk_fact("bulk exit", "named tickers", (PEPE, BTC))`. Expected: one `Result` is returned, `result.deals == (TAG_A, BTC_L)`, and `result.uncertainty == ()`.
  11. **An existing reason is kept.** Setup:
      - create a `prior_unknown` deal with stop `None` through a `take-level change` under an unseen `TAG_A`, with `Level("take", Decimal("130"), None, None)` and no stop;
      - give it a hole;
      - send a `stop-out` with `Level("exit", Decimal("90"), Fraction(1), "remainder")` and `stop=None`.

      Expected: `(Uncertainty("stop", "the deal holds no known stop"), Uncertainty("levels", HOLE))`.
  12. **The mark is per fact.** Setup:
      - open `TAG_A` (PEPE) and `BTC_L` (BTC), and give only `TAG_A` a hole;
      - call `engine.step([...])` with two `partial take` facts that share one `message_id`: first `TAG_A`, then `BTC_L` (ticker `BTC`). Each has `Level("take", Decimal("120"), Fraction(1, 2), "remainder")`.
      - Unpack both results directly; `step_one` expects exactly one.

      Expected: the `TAG_A` result is `(Uncertainty("levels", HOLE),)` and the `BTC_L` result is `()`.
  13. **An outcome is never marked.** Setup: open `TAG_A`, give it a hole, then a `market entry` fact on `TAG_A` with a given `message_id`. Expected: the returned value equals `Outcome(kind="not processed", reason="repeated announcement", source="channel", message_id=<that id>, time=TIME, deals=(TAG_A,))`.

  **Verify.** Run `uv run pytest`, `uv run pyright` and `uv run ruff check .`. All must pass. The existing `test_deal_engine_*.py` and `test_profile_*.py` suites must stay green.