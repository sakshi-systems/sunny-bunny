# Plan: 3.6 — Join a reused tag to its open deal

## Context
`DealEngine.step` learns to resolve a fact under a closed tag. Such a fact joins the most recently opened deal of the same ticker and direction. If no such deal is open, the outcome depends on the action: an entry opens a new deal, a `partial take`, `final exit` or `stop-out` is a redundant close, and any other action is `not processed` with reason `unresolved deal`. The step also handles `add-on`, and an entry under the tag of an open deal is treated as an add-on, so the deal's position becomes the sum of its steps.

Governing sources are task spec `.ai-factory/specs/trickster77777/0014-join-a-reused-tag-to-its-open-deal.md`, the Shared pins in `0009-open-deals-from-entry-facts.md`, the Redundant close rule in `0013-close-deals.md`, and `docs/workloads/telegram-signals.md` § Deal meaning (Deal and position, Tags with no open deal). The rulings are O12, O14, O16 and O18 in `reference/telegram-signals/owner-answers.md`.

Assumptions, where the spec leaves a point open:
- **Execution kind of an entry under an open tag.** A `deferred entry` counts as `limit`, consistent with O17 and the Opening rule of 0009. Its levels join `pendings` and its result carries `limit`. Every other entry-class fact and `add-on` uses the fact's own `execution_kind`.
- **Level roles.** An add-on accepts only `entry` levels. Any other level role raises `NotImplementedError`, following the role guards in `_open` and `_change`. The spec does not say what take levels on an add-on would do.
- **Action class in the result.** The result keeps the fact's own `action_class`; an `entry` stays `entry`.
- **Ledger stop.** A stop stated on an add-on appears only in the result. The ledger stop does not change, because the spec calls it "the stop of the add-on's own message, not the deal's ledger stop".
- **Which deals can be joined.** Any deal with `state == "open"` can be joined, including one created from an unseen tag.
- **Tag and deal are now separate.** After this task, one tag can name two different `Deal` objects over time: a closed record, then the new deal that replaces it. Any per-deal tracking inside the engine must therefore key on deal identity, not on the tag.
- **Result tag versus resolved deal.** `Result.deal` names the fact's own tag. The deal the fact actually acted on is not recorded in the result. Task 3.7, which binds replies, must key on the engine's own resolution (the deal's serial), not on `Result.deal`, as 0014 § Contact notes.

## Settings
- Testing: yes (the task names `tests/test_deal_engine_reused_tags.py`)
- Logging: none
- Docs: no

## Tasks

### Ledger

- [ ] **Give deals an opening serial and find the latest open deal of a ticker and direction**
  Files: `src/analyst/domain/channel/deals.py`
  - **Opening serial.** Add a field `serial: int` to `Deal`. `DealLedger` keeps a counter, `self._next_serial = 0`. Both `open` and `create_unknown` give the new deal the next serial and then increment the counter.
    - The serial is the deal's identity and its opening order.
    - Use a serial rather than `id()`: once a closed record is replaced and garbage-collected, its `id()` can be reused by the new deal.
    - Do not use dict order either: `self._deals[tag] = deal` keeps the old key's position when it replaces a record.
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
  - In `step`, build `self._taken_before` as `{deal.serial for deal in self.ledger.deals() if deal.first_take_made}`, typed `set[int]`.
  - Change `_first_take_this_step` to test `deal.serial not in self._taken_before`.
  - Both the end-of-step loop and `_stop_out` keep calling it unchanged.
  - Effect: a new deal that replaces a closed record whose first take was made in an earlier step still gets its own first take counted. The automatic move to breakeven then fires for it.

- [ ] **Make `_dispatch` route every class to one handler** (depends on the ledger task)
  Files: `src/analyst/domain/channel/engine.py`
  `_dispatch(fact, deal)` becomes the single routing point for any fact applied to an existing deal.
  - Add a first branch: `if fact.action_class in (*ENTRY_CLASSES, "add-on"): return self._add_on(fact, deal)`. Entry-class facts reach `_dispatch` only when they join a deal.
  - Make the last branch an explicit `if fact.action_class == "breakeven suppression": return self._suppress_breakeven(fact, deal)`.
  - Close `_dispatch` with `raise NotImplementedError(f"action class {fact.action_class!r} is not handled yet")`. Any misrouted class now fails loudly instead of falling through to breakeven suppression.

- [ ] **Resolve tag references through closed tags** (depends on the `_dispatch` task)
  Files: `src/analyst/domain/channel/engine.py`
  Rewrite the start of `_step_one`, the part after the `TagReference` guard. Let `HANDLED = (*ENTRY_CLASSES, "add-on", *PENDING_CLASSES, *TAKE_CLASSES, *STOP_CLASSES, *EXIT_CLASSES)`.
  - A class outside `HANDLED` raises `NotImplementedError`, as now. This check comes first.
  - Then follow the spec's closed resolution list, with `deal = self.ledger.get(reference.tag)`:
    1. **No deal under the tag.**
       - An entry-class fact goes to `_open`, as now.
       - Any other handled class goes to `self.ledger.create_unknown(...)` and then `self._dispatch(fact, deal)`. That path now includes `add-on`, which `_dispatch` routes to `_add_on`.
    2. **Open deal under the tag.** Call `self._dispatch(fact, deal)`. An entry-class fact or an `add-on` reaches `_add_on` through it.
    3. **Closed deal under the tag.** Call `joined = self.ledger.latest_open(reference.ticker, reference.direction)`.
       - **A deal is found.** Call `self._dispatch(fact, joined)` and do not mark the result redundant, because the deal is open.
       - **No deal is found and the fact is an entry.** Call `_open`, which replaces the closed record.
       - **No deal is found and the fact is a closing action** (in `REDUNDANT_CLOSE_CLASSES`). Call `self._dispatch(fact, deal)` on the closed record and return `replace(result, redundant_close=True)`, as 0013 does today.
       - **No deal is found and the fact is any other class.** This covers `PENDING_CLASSES`, `take-level change`, `STOP_CLASSES` and `add-on`. Return `Outcome(kind="not processed", reason="unresolved deal", source=fact.source, message_id=fact.message_id, time=fact.time)`.
  - **Result tag.** Every `Result` returned from `_step_one` goes through `replace(result, deal=reference.tag)` when its `deal` differs. The result names the fact's own tag, while the ledger changes apply to the resolved deal.

- [ ] **Add the add-on handler** (depends on the `_dispatch` task)
  Files: `src/analyst/domain/channel/engine.py`
  Add `_add_on(fact, deal) -> Result`:
  - **Level guard.** Reject any level role other than `entry` with `NotImplementedError`, using the same message style as `_open`.
  - **Entry levels.** Split the entry levels equally with `Fraction(1, n)` on base `"size"`, as `_open` does. Pull the split into a small `_split_entries` helper that `_open` and `_add_on` both use.
  - **Execution kind and placement.** Use `"limit"` for a `deferred entry`, otherwise `fact.execution_kind`. The levels join `pendings` when the execution kind is `"limit"`, otherwise `entries`.
  - **Size.** Use `fact.size`, or `Decimal(1)` when it is `None`. Call `deal.add_steps(entries, size, pending)`.
  - **Stop.** Call `stop, own = _resolve_stop(fact.stop, fact.timeframe or deal.timeframe)`. A fact with no stop gives `Stop("none")` plus an uncertainty on `stop`. The ledger stop does not change.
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
  - **Add-on under an unseen tag.** It reaches `_add_on` through `create_unknown` and then `_dispatch`. The deal's `position` stays `None`. The fact's levels join `pendings` or `entries` by the same rule, and the result carries the fact's size, or `Decimal(1)` if none.
  - **Shares against the summed position.** No change is needed in the `partial take` path. A share stated against `position` keeps its base, and the ledger's `position` now holds the sum it is taken from.

### Tests

- [ ] **Write `tests/test_deal_engine_reused_tags.py`** (depends on the engine tasks)
  Files: `tests/test_deal_engine_reused_tags.py`
  - **Style.** Use hand-built facts typed for strict pyright. Follow the `make_fact`, `step_one` and `open_deal` helpers of `tests/test_deal_engine_exits.py`. Give `make_fact` parameters for tag, ticker, direction, size, levels, stop and execution kind. Each test cites the ruling it pins (O12, O14, O16, O18, or the spec's resolution rule) in its docstring or name.
  - **Cases:**
    1. **The O14 sequence.**
       - Open 3 СП under tag A and close it with `final exit`.
       - Open 3 СП under tag B with the same ticker and direction.
       - Post an `add-on` of 3 СП under the closed tag A.
       - The ledger `position` of B is 6.
       - A following `partial take` with share `Fraction(4, 5)` on base `position` keeps that share and base.
    2. **Add-on under an open tag.** It joins that deal and grows its `position`.
    3. **Add-on under a closed tag, joined.** It joins the open deal of the same ticker and direction. The result's `deal` is the fact's own tag, and the ledger changes land on the open deal.
    4. **Direction must match.**
       - Close a `short` deal under tag S, and keep a `long` deal L of the same ticker open.
       - A `short` `add-on` under S returns `Outcome(kind="not processed", reason="unresolved deal")` with the fact's source, message id and time.
       - L's `position` and `entries` are unchanged.
       - Second variant: open a `short` deal T of the same ticker as well. The short add-on under S now joins T, and L stays untouched.
    5. **Entry under an open tag.** It adds its levels to `entries` and its size to `position`.
    6. **Entry under a closed tag, nothing to join.** With no open deal of its ticker and direction, it opens a new deal: `ledger.get(tag).state == "open"`, with a fresh position. A later `final exit` on it has `redundant_close` false.
    7. **First take on a replacing deal.**
       - Deal A gets a triggered stop with a timeframe, makes its first take, and closes, all in earlier steps.
       - In one later `step`, an entry under A with a triggered stop opens a new deal, then a `partial take` under A follows.
       - After that step, the new deal's ledger stop is `breakeven`.
    8. **Stop set under a closed tag, nothing to join.** Returns an `Outcome` with kind `"not processed"`, reason `"unresolved deal"`, and the fact's source, message id and time.
    9. **Final exit under a closed tag, nothing to join.** It is emitted with `redundant_close` true.
    10. **Add-on under an unseen tag.**
        - An add-on with an entry level creates a deal carrying that level in `entries`. With execution kind `limit`, the level goes to `pendings` instead.
        - The result's `size` is the fact's size, and the deal's `position` is `None`.
        - A second variant posts an add-on with no levels under an unseen tag. Its result has action class `add-on` and the fact's size, and the new deal's `breakeven_suppressed` stays false. This pins the routing through `_dispatch`.
    11. **Add-on with no stop.** It gives `Stop(kind="none")` and exactly one uncertainty element, `stop`.
    12. **Several open deals.** With two open deals of the same ticker and direction, a fact under a closed tag joins the one opened later.
    13. **Entry under a closed tag, joined.**
        - Close tag A, and keep tag B of the same ticker and direction open.
        - An `entry` of 3 СП under A joins B: B's `position` grows by 3 and B gains the level in `entries`.
        - `ledger.get(A).state` stays `"closed"`, and the result's `deal` is A.
    14. **Latest opened by serial.**
        - Open tag P and close it, open tag Q and close it, then reopen P by an entry with nothing open to join. P keeps its first place in the ledger's insertion order and takes the highest serial.
        - Close a third tag C of the same ticker and direction, then post an `add-on` under C.
        - The add-on joins P, whose `serial` is above Q's, and Q stays closed with its position unchanged.
  - **Verify.**
    - Run `uv run pytest`, `uv run pyright` and `uv run ruff check .`.
    - The existing test files `tests/test_deal_engine_*.py` must still pass.
    - In particular, 0013's redundant-close tests still pass because they have no other open deal to join.
    - The first-take and breakeven tests in `tests/test_deal_engine_stops.py` and `tests/test_deal_engine_exits.py` still pass with the serial-keyed tracking.