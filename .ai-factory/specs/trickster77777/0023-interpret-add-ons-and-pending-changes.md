# Interpret add-ons and pending changes

## Now

*Interpret market entries and hedge-shorts* has landed ([0022](0022-interpret-market-entries-and-hedge-shorts.md)) on top of [0021](0021-interpret-deferred-entries.md) (**Shared pins**) and the entry rows. `rows/pendings.py` does not exist. The qualifiers «на ⟨N⟩ СП», «без тейка», «по голубым линиям» and «по желтым линиям» act on the entry classes, and the colour rows give an add-on the kind `limit`. The engine's `_change` reports the held stop ([0018](0018-report-the-held-stop-and-drop-the-hedging-remark.md)).

[Add-ons and pendings](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) in First channel text grammar states the rows; [Changes and cancels](../../../docs/workloads/telegram-signals.md#deal-meaning) in Deal meaning states what a change does and the stop it reports.

## After

**Rows.** `rows/pendings.py` holds action rows with reference `"tag"`:

- «добавлюсь еще» and «доберу ⟨TICKER⟩ еще» build `add-on` with no levels, no size and a gap on `levels` (`LEVELS_ON_CHART`); the ⟨TICKER⟩ slot states nothing, the tag naming the deal;
- «поменял отложку» and «снова поменял отложку» build `pending change`, execution kind `limit`, no stop, and a gap on `levels` (`LEVELS_ON_CHART`);
- «поменял параметры добора и увеличил объем добора до ⟨N⟩ СП» builds the same `pending change` with size `Decimal(N)`.

«на ⟨N⟩ СП» sets the size of an add-on and of a pending change. The colour rows give an add-on execution kind `limit`.

**Tests.** `tests/test_profile_pendings.py`, each citing the ruling it pins. The cases:

- 8779 yields one `add-on` with kind `limit` and size 2, asserted by hand, and 8804 one `add-on` with kind `limit` and size 3 and its remarks ignored;
- 8701 and 8768 yield one `pending change` each, with kind `limit`, no stop and the `levels` gap, and 8774 one with size 3, asserted by hand;
- a hand-built «доберу ETH еще» under a tag of another ticker yields the add-on of the tag.

`tests/profile_expectations.py` gains the literal of the row «снова поменял отложку», and `tests/test_profile_cited.py` checks it at the export messages the table cites.

**Rulings.**

- `### O17 — entry resends and execution_type (2026-11-30, point 5)`
- `### O18 — the blue zone of message 8779 (2026-11-30, point 6)`
- `### O24 — how far the chart arbitrates level counts (2026-11-30, Q17)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- A pending change with no placed level and a levels gap cancels the deal's live pendings in the engine and places none.
- A change states no stop, so the result carries the held stop; a fact whose `stop` were set would replace it.
- An add-on's kind `limit` comes from the colour qualifier alone; without it the fact's kind is `None`.
