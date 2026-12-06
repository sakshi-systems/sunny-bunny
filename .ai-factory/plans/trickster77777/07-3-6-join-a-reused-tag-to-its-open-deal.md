# Plan: 3.6 — Join a reused tag to its open deal

## Context
`DealEngine.step` learns to resolve a fact under a closed tag. Such a fact joins the open deal of the same ticker and direction with the highest serial. If no such deal is open, the outcome depends on the action: an entry opens a new deal, a `partial take`, `final exit` or `stop-out` is a redundant close, and any other action is `not processed` with reason `unresolved deal`. The step also handles `add-on`, and an entry under the tag of an open deal is treated as an add-on, so the deal's position becomes the sum of its steps.

Governing sources are task spec `.ai-factory/specs/trickster77777/0014-join-a-reused-tag-to-its-open-deal.md` (including its **Deal identity** paragraph), the Shared pins in `0009-open-deals-from-entry-facts.md`, the Redundant close rule in `0013-close-deals.md`, and `docs/workloads/telegram-signals.md` § Deal meaning (Deal and position, Tags with no open deal). The rulings are O12, O14, O15, O16 and O18 in `reference/telegram-signals/owner-answers.md`.

Assumptions, where the spec leaves a point open:
- **Execution kind of an entry under an open tag.** A `deferred entry` counts as `limit`, consistent with O17 and the Opening rule of 0009. Its levels join `pendings` and its result carries `limit`. Every other entry-class fact and `add-on` uses the fact's own `execution_kind`.
- **Level roles.** An add-on accepts only `entry` levels. Any other level role raises `NotImplementedError`, following the role guards in `_open` and `_change`. The spec does not say what take levels on an add-on would do, and no case-set message has an add-on with take levels.
- **Action class in the result.** The result keeps the fact's own `action_class`; an `entry` stays `entry`.
- **Ledger stop on an add-on.** The spec covers only the stop-less add-on. That add-on's `Stop(kind="none")` belongs to the add-on's own message and does not touch the ledger stop. The spec does not say what happens when an add-on states a stop, so this plan chooses to follow the `_change` precedent, `deal.restate(None, stop)`: a stated stop replaces the ledger stop, and silence leaves it as it is. Otherwise a later `stop-out` would report a stop the channel had already replaced.
- **Which deals can be joined.** Any deal with `state == "open"` can be joined, including one created from an unseen tag.
- **Result tag versus resolved deal.** `Result.deal` names the fact's own tag. The deal the fact acted on is identified by its `serial`, which task 3.7 keys on, as 0014 states.

## Settings
- Testing: yes (the task names `tests/test_deal_engine_reused_tags.py`)
- Logging: none
- Docs: no

## Tasks

### Ledger

- [ ] **Give deals an opening serial and find the latest open deal of a ticker and direction**
  Files: `src/analyst/domain/channel/deals.py`
  - **Opening serial.** Add a field `serial: int` to `Deal`. `DealLedger` keeps a counter, `self._next_serial = 0`. Both `open` and `create_unknown` give the new deal the next serial and then increment the counter.
    - The serial is the deal's identity and its opening order (0014, Deal identity).
    - Do not use `id()`: a replaced record that is garbage-collected can hand its `id()` to the new deal.
    - Do not use dict order: `self._deals[tag] = deal` keeps the old key's position when it replaces a record.
    - Put `serial` before the defaulted fields so the slotted dataclass stays valid.
  - **Replacing a closed record.** When an entry reuses a closed tag, `open` replaces the closed `Deal` under that tag with a fresh deal (`state="open"`, `prior_unknown=False`, new serial). The closed record's "has closed" status goes away, so a later close of the new deal is not redundant.
  - **Lookup method.** Add `latest_open(ticker: str, direction: Direction) -> Deal | None`. It returns the open deal (`state == "open"`) with a matching ticker and direction and the highest `serial`, or `None`.
  - **Adding steps.** Add a transition to `Deal`, `add_steps(levels: Sequence[Level], size: Decimal, pending: bool)`.
    - It appends `levels` to `pendings` when `pending` is true. Otherwise it appends them to `entries` and sets `entered = True`.
    - It sets `position = position + size` when `position` is not `None`, and leaves `None` as `None`.
    - This follows the Shared pins rule that the deal owns its transitions.

### Engine

- [ ] **Key first-take tracking on deal serial** (depends on the ledger task)
  Files: `src/analyst/domain/channel/engine.py`
  - Change the declaration of `self._taken_before` in `__init__` to `set[int]`.
  - In `step`, build it as `{deal.serial for deal in self.ledger.deals() if deal.first_take_made}`.
  - Change `_first_take_this_step` to test `deal.serial not in self._taken_before`.
  - Both the end-of-step loop and `_stop_out` keep calling it unchanged.

- [ ] **Make `_dispatch` route every class to one handler** (depends on the ledger task)
  Files: `src/analyst/domain/channel/engine.py`
  - Add a first branch: `if fact.action_class in (*ENTRY_CLASSES, "add-on"): return self._add_on(fact, deal)`. Entry-class facts reach `_dispatch` only when they join a deal.
  - Make the last branch an explicit `if fact.action_class == "breakeven suppression": return self._suppress_breakeven(fact, deal)`.
  - Close `_dispatch` with `raise NotImplementedError(f"action class {fact.action_class!r} is not handled yet")`. A misrouted class then fails loudly instead of falling through to breakeven suppression.

- [ ] **Resolve tag references through closed tags** (depends on the `_dispatch` task)
  Files: `src/analyst/domain/channel/engine.py`
  Rewrite the start of `_step_one`, the part after the `TagReference` guard. Let `HANDLED = (*ENTRY_CLASSES, "add-on", *PENDING_CLASSES, *TAKE_CLASSES, *STOP_CLASSES, *EXIT_CLASSES)`.
  - A class outside `HANDLED` raises `NotImplementedError`. This check comes first.
  - Then follow the spec's closed resolution list, with `deal = self.ledger.get(reference.tag)`:
    1. **No deal under the tag.**
       - An entry-class fact goes to `_open`.
       - Any other handled class goes to `self.ledger.create_unknown(...)` and then `self._dispatch(fact, deal)`. This path includes `add-on`.
    2. **Open deal under the tag.** Call `self._dispatch(fact, deal)`.
    3. **Closed deal under the tag.** Call `joined = self.ledger.latest_open(reference.ticker, reference.direction)`.
       - **A deal is found.** Call `self._dispatch(fact, joined)`. The result is not marked redundant.
       - **No deal is found and the fact is an entry.** Call `_open`, which replaces the closed record.
       - **No deal is found and the fact is in `REDUNDANT_CLOSE_CLASSES`.** Call `self._dispatch(fact, deal)` on the closed record and return `replace(result, redundant_close=True)`.
       - **No deal is found and the fact is any other class.** Return `Outcome(kind="not processed", reason="unresolved deal", source=fact.source, message_id=fact.message_id, time=fact.time)`.
  - **Result tag.** Every `Result` from `_step_one` goes through `replace(result, deal=reference.tag)` when its `deal` differs. The result names the fact's own tag, while the ledger changes apply to the resolved deal.

- [ ] **Add the add-on handler** (depends on the `_dispatch` task)
  Files: `src/analyst/domain/channel/engine.py`
  Add `_add_on(fact, deal) -> Result`:
  - **Level guard.** Reject any level role other than `entry` with `NotImplementedError`, using the same message style as `_open`.
  - **Entry levels.** Split the entry levels equally with `Fraction(1, n)` on base `"size"`. Pull the split into a `_split_entries` helper that `_open` and `_add_on` both use.
  - **Execution kind and placement.** Use `"limit"` for a `deferred entry`, otherwise `fact.execution_kind`. The levels join `pendings` when the execution kind is `"limit"`, otherwise `entries`.
  - **Size.** Use `fact.size`, or `Decimal(1)` when it is `None`. Call `deal.add_steps(entries, size, pending)`.
  - **Stop.** Resolve the stop as follows:

    ```python
    stop, own = _resolve_stop(fact.stop, fact.timeframe or deal.timeframe)
    if fact.stop is not None:
        deal.restate(None, stop)
    ```

    A stop-less add-on gives `Stop("none")` plus an uncertainty on `stop` in its result, and the ledger stop stays as it was. A stated stop replaces the ledger stop, the same way `_change` does.
  - **Result.** Return:

    ```python
    Result(
        deal=deal.tag,
        deals=(),
        action_class=fact.action_class,
        source=fact.source,
        message_id=fact.message_id,
        time=fact.time,
        levels=entries,
        execution_kind=execution_kind,
        stop=stop,
        size=size,
        uncertainty=_merge_uncertainty(fact.gaps, own),
        redundant_close=False,
    )
    ```

    `_step_one` then rewrites `deal` to the fact's own tag.
  - **Add-on under an unseen tag.** It goes through `create_unknown` and then `_dispatch`. The deal's `position` stays `None`, its levels join `pendings` or `entries` by the same rule, and the result carries the fact's size, or `Decimal(1)` if none.
  - **Shares against the summed position.** The `partial take` path does not change. A share stated against `position` keeps its base, and the ledger's `position` now holds the sum.

### Tests

- [ ] **Write `tests/test_deal_engine_reused_tags.py`** (depends on the engine tasks)
  Files: `tests/test_deal_engine_reused_tags.py`
  - **Style.**
    - Use hand-built facts typed for strict pyright. Follow the `make_fact`, `step_one` and `open_deal` helpers of `tests/test_deal_engine_exits.py`. Give `make_fact` parameters for tag, ticker, direction, size, levels, stop and execution kind.
    - Each test's docstring cites its authority the way the existing engine tests do: an owner ruling (O12, O14, O15, O16, O18), or the governing doc's section, "Deal meaning (Deal and position)" or "Deal meaning (Tags with no open deal)".
    - No docstring or comment names a spec number, the roadmap, or an `.ai-factory/` path.
  - **Cases:**
    1. **The O14 sequence** (O14).
       - Open 3 СП under tag A and close it with `final exit`.
       - Open 3 СП under tag B with the same ticker and direction.
       - Post an `add-on` of 3 СП under the closed tag A. B's ledger `position` is 6.
       - A following `partial take` with share `Fraction(4, 5)` on base `position` keeps that share and base.
    2. **Add-on under an open tag** (O14). It joins that deal and grows its `position`.
    3. **Add-on under a closed tag, joined** (O14; Deal meaning, Deal and position). It joins the open deal of the same ticker and direction. The result's `deal` is the fact's own tag, and the ledger changes land on the open deal.
    4. **Direction must match** (Deal meaning, Tags with no open deal).
       - Close a `short` deal under tag S, and keep a `long` deal L of the same ticker open.
       - A `short` `add-on` under S returns `Outcome(kind="not processed", reason="unresolved deal")` with the fact's source, message id and time. L's `position` and `entries` are unchanged.
       - Second variant: also open a `short` deal T of the same ticker. The add-on joins T, and L stays untouched.
    5. **Entry under an open tag** (O12, O14). It adds its levels to `entries` and its size to `position`.
    6. **Entry under a closed tag, nothing to join** (Deal meaning, Tags with no open deal). It opens a new deal: `ledger.get(tag).state == "open"`, with a fresh position. A later `final exit` on it has `redundant_close` false.
    7. **First take on a replacing deal** (O15).
       - Deal A gets a triggered stop with a timeframe, makes its first take, and closes, all in earlier steps.
       - In one later `step`, an entry under A with a triggered stop opens a new deal, and a `partial take` under A follows.
       - After that step, the new deal's ledger stop is `breakeven`.
    8. **Stop set under a closed tag, nothing to join** (Deal meaning, Tags with no open deal). It returns an `Outcome` with kind `"not processed"`, reason `"unresolved deal"`, and the fact's source, message id and time.
    9. **Final exit under a closed tag, nothing to join** (O16). It is emitted with `redundant_close` true.
    10. **Add-on under an unseen tag** (Deal meaning, Tags with no open deal).
        - An add-on with an entry level creates a deal with that level in `entries`. With execution kind `limit`, the level goes to `pendings` instead.
        - The result's `size` is the fact's size, and the deal's `position` is `None`.
        - Second variant: an add-on with no levels under an unseen tag. Its result has action class `add-on` and the fact's size, and the new deal's `breakeven_suppressed` stays false.
    11. **Add-on with no stop** (O12, O18; Deal meaning, Tags with no open deal). It gives `Stop(kind="none")` and exactly one uncertainty element, `stop`.
    12. **Add-on stop and the ledger** (O15).
        - On a deal holding a triggered stop, a stop-less add-on leaves the ledger stop alone: a later `stop-out` reports the original triggered stop.
        - Second variant: an add-on that states a triggered stop at a new level replaces the ledger stop, and a later `stop-out` reports the new level.
    13. **Several open deals** (Deal meaning, Deal and position). With two open deals of the same ticker and direction, a fact under a closed tag joins the one opened later.
    14. **Entry under a closed tag, joined** (O14; Deal meaning, Deal and position).
        - Close tag A, and keep tag B of the same ticker and direction open.
        - An `entry` of 3 СП under A joins B: B's `position` grows by 3, and B gains the level in `entries`.
        - `ledger.get(A).state` stays `"closed"`, and the result's `deal` is A.
    15. **Latest opened by serial** (Deal meaning, Deal and position).
        - Open P and close it, open Q and close it, then reopen P with an entry while nothing is open to join.
        - Close a third tag C of the same ticker and direction, then post an `add-on` under C.
        - The add-on joins P, whose `serial` is above Q's. Q stays closed with its position unchanged.
  - **Verify.**
    - Run `uv run pytest`, `uv run pyright` and `uv run ruff check .`.
    - The existing tests in `tests/test_deal_engine_*.py` must still pass: the redundant-close tests in `test_deal_engine_exits.py`, and the first-take and breakeven tests in `test_deal_engine_stops.py` and `test_deal_engine_exits.py`.