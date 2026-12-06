# Plan: 3.5 — Close deals

## Context
This task extends `DealEngine.step` with `final exit` and `stop-out`. Both build their result and then close the deal through a new `Deal` transition. A `partial take`, `final exit` or `stop-out` under the tag of a deal the ledger saw close is still emitted, with `redundant_close=True`, and the deal stays closed.

Sources:
- The spec `.ai-factory/specs/trickster77777/0013-close-deals.md`.
- The **Shared pins** in `0009-open-deals-from-entry-facts.md`: **Transitions**, **Resolution**, **Result**, **Uncertainty** and **Stop resolution**.
- In `0012-move-and-hold-the-stop.md`, **Automatic move**: the move applies to a deal whose first take was made in the current step.
- In `docs/workloads/telegram-signals.md`, Deal meaning: Exits, Stops, and Tags with no open deal.
- In the same doc, Result contract: Marks (Uncertainty and `redundant close`).
- Rulings O15, O16, O21 and O22 in `reference/telegram-signals/owner-answers.md`.

Assumptions, for points the spec does not settle:
- **Level roles.** `final exit` and `stop-out` accept only levels with role `exit`. Any other role raises `NotImplementedError`, using the message shape of the existing handlers.
  - Levels are copied unchanged: price, share and share base stay as the fact states them.
  - There is no `_split_takes` and no remainder derived from the ledger. Base `remainder` stays `remainder` even on a deal with no earlier take.
- **Result fields.**
  - Both classes carry `execution_kind=fact.execution_kind` and `size=fact.size`.
  - Both carry `deal=deal.tag`, `deals=()`, and the fact's `source`, `message_id` and `time`.
  - A `final exit` carries `stop=None`.
- **Stop-out stop (O15).** The fact's own `stop` is ignored, and the result's stop is the ledger's stop.
  - **Same step as the first take.** If the deal's first take was made earlier in the current step, the ledger has not yet moved the stop, because 3.4 moves it at the end of the step. In that case the handler first calls `deal.move_after_first_take()`. A message like «оставшаяся треть вылетела в БУ» then reports `breakeven`, unless a suppression earlier in the step forbade the move.
  - **First take in an earlier step.** The stop is not touched. That earlier step already made the automatic move, and a stop set after it, such as a re-set `triggered` stop, is what the ledger holds and what the result reports.
  - **How the handler tells the two apart.** The engine keeps the `taken_before` set that `step` already computes as the instance attribute `self._taken_before`. It is initialised to an empty set in `__init__` and assigned at the start of each `step`. "First take made in this step" means `deal.first_take_made and deal.tag not in self._taken_before`. This is the same test the end-of-step loop uses.
  - **No known stop.** If `deal.stop is None`, which happens only for a deal created by `create_unknown` that never got a stop, the result carries `Stop("none", None, None)` and `Uncertainty("stop", "the deal holds no known stop")`.
  - **Known stop of kind `none`.** A known deal whose ledger stop is kind `none` reports that stop with no added uncertainty. The four unknowns of Tags with no open deal apply only to an unknown stop. The `none` stop's own uncertainty was already carried by the result that set it.
  - **Known `triggered` stop with no timeframe.** If the reported stop is `triggered` and its `timeframe` is `None`, the result adds `Uncertainty("stop", "no stop timeframe was announced")`, the same reason text `_resolve_stop` uses. The ledger keeps only the `Stop` and not the uncertainty that came with it, so the stop-out has to restate it. Without this, the stop-out would report an unresolved stop as settled (0009 **Stop resolution**; Deal meaning, Stops).
- **What "saw close" means.** The mark comes from `deal.state == "closed"`, read before the fact's handler runs. Every way the engine closes a deal counts, including the cancel of all pendings from 3.2, as the spec's **Open and closed** lists.
  - A deal created under an unseen tag is `open` until the engine closes it, so its first close is not marked (Tags with no open deal).
  - A `final exit` or `stop-out` under an unseen tag creates the deal with `create_unknown`, as the other non-entry classes do, and then closes it.
- **Redundant close handling.** On a closed deal, the three closing classes run their normal handler. The result is then rebuilt with `dataclasses.replace(result, redundant_close=True)`, and `close()` is not called again.
  - A redundant `partial take` still goes through `_take`. The ledger counts the take on the closed record, and `state` stays `"closed"`.
- **Out of scope.**
  - The other classes under a closed tag keep acting on the closed record without the mark. An entry under a held tag keeps raising `NotImplementedError`. 3.6 owns both.
  - Non-tag references keep raising `NotImplementedError`; 3.7 owns them.

## Settings
- Testing: yes (the task names `tests/test_deal_engine_exits.py`)
- Logging: minimal
- Docs: no

## Tasks

### Ledger

- [ ] **Give the deal its close transition**
  Files: `src/analyst/domain/channel/deals.py`
  - Add `Deal.close(self) -> None`, with a one-line docstring in the style of `make_take`. It sets `state = "closed"` and clears `pendings`, because a closed deal holds no live pendings.
  - Make `close_if_spent` call `self.close()` instead of assigning `state` itself, so every path closes through one transition.
  - Keep the domain stdlib-only.

### Engine

- [ ] **Keep the step's first-take snapshot on the engine** (depends on Give the deal its close transition)
  Files: `src/analyst/domain/channel/engine.py`
  - In `DealEngine.__init__`, add `self._taken_before: set[str] = set()`.
  - In `step`, assign the existing snapshot to `self._taken_before` instead of a local variable.
  - Make the end-of-step loop read `self._taken_before`. Its behavior is unchanged, and it still yields no result.
  - Add a private helper `_first_take_this_step(self, deal: Deal) -> bool`, which returns `deal.first_take_made and deal.tag not in self._taken_before`. The end-of-step loop uses it too, so the two checks cannot drift apart.

- [ ] **Handle `final exit` and `stop-out`** (depends on Keep the step's first-take snapshot on the engine)
  Files: `src/analyst/domain/channel/engine.py`
  - Add `EXIT_CLASSES = ("final exit", "stop-out")` beside the other class tuples.
  - In `_step_one`, include `EXIT_CLASSES` in the non-entry branch, which creates the unknown deal when the tag is unseen.
  - Add a helper `_exit_levels(fact)` that rejects any level whose role is not `exit` and returns `fact.levels` unchanged.
  - `_final_exit(fact, deal)`:
    - Build the `Result` from the levels, `execution_kind=fact.execution_kind`, `stop=None`, `size=fact.size` and `uncertainty=_merge_uncertainty(fact.gaps, ())`.
    - If `deal.state == "open"`, call `deal.close()`.
    - Return the result.
  - `_stop_out(fact, deal)`:
    - If `self._first_take_this_step(deal)` is true, call `deal.move_after_first_take()`. That method still checks for suppression and a `triggered` stop itself.
    - Set the stop and the handler's own uncertainties:
      - If `deal.stop is None`, the stop is `Stop("none", None, None)` and the own uncertainty is `Uncertainty("stop", "the deal holds no known stop")`.
      - Otherwise the stop is `deal.stop`. If `stop.kind == "triggered" and stop.timeframe is None`, the own uncertainty is `Uncertainty("stop", "no stop timeframe was announced")`.
    - Build the result as `_final_exit` does, with that stop and `uncertainty=_merge_uncertainty(fact.gaps, own)`, so the fact's gaps come first.
    - Close the deal as `_final_exit` does.
  - `_stop_out` never writes a stop from the fact to the ledger. Its only ledger write is the same-step automatic move that the end of the step would make anyway.
  - No comment cites the plan layer.

- [ ] **Mark redundant closes** (depends on Handle `final exit` and `stop-out`)
  Files: `src/analyst/domain/channel/engine.py`
  In `_step_one`, after the deal is resolved or created and before dispatch:
  - Compute `redundant = deal.state == "closed"`. A deal just created by `create_unknown` is `open`, so this is false for it.
  - When `fact.action_class in ("partial take", "final exit", "stop-out")` and `redundant` is true, return `replace(result, redundant_close=True)` built from that class's handler result.
  - All other classes return their result unchanged.

  Effects:
  - A closed deal stays closed.
  - A second close yields the mark, and the first does not.
  - Nothing is dropped: `step` still returns one entry per fact, in order (O16).

### Tests

- [ ] **Write `tests/test_deal_engine_exits.py`** (depends on Mark redundant closes)
  Files: `tests/test_deal_engine_exits.py`
  Follow the helper style of `tests/test_deal_engine_stops.py`:
  - Use `TIME`, `TAG`, `step_one` and `open_deal`, where `open_deal` takes `stop` and `timeframe`.
  - Use a `make_fact(...)` builder that takes `levels`, `execution_kind`, `stop`, `timeframe` and an optional `tag`, for unseen-tag cases.
  - Import from `analyst.domain.channel` and `analyst.domain.signals`.
  - Each test's docstring cites the `### O…` heading it pins.
  - Read the ledger through `engine.ledger.get(tag)`.

  The cases:
  1. **Final exit stating share and base** (O21, O16). A `final exit` with `Level("exit", price, Fraction(1), "remainder")` on a deal with no earlier take:
     - The result keeps that level exactly, with the fact's execution kind.
     - The ledger `state` is `"closed"`.
     - A second case does the same with base `"position"`.
  2. **Stop-out after a first take in an earlier step** (O15). Open a deal with a `triggered` stop, take in one step, then step a `stop-out`. The result's stop is `Stop("breakeven", None, None)`.
  3. **Stop-out in the same step as the first take** (O15). Step `[partial take, stop-out]` in one call on a deal with a `triggered` stop. The stop-out result reports `Stop("breakeven", None, None)`.
  4. **Stop re-set after the move** (O15). Run three steps on a deal with a `triggered` stop:
     - a take;
     - a `stop set` with `FactStop("triggered", Decimal("95"))`;
     - a `stop-out`.

     The result reports `Stop("triggered", "1D", Decimal("95"))`, not `breakeven`.
  5. **Stop-out before any take** (O15). The result's stop is the opening `Stop("triggered", "1D", Decimal("90"))`, with no `stop` uncertainty.
  6. **Stop-out on a triggered stop with no timeframe** (O15). Open the deal with `timeframe=None`, then step a `stop-out`. The result reports `Stop("triggered", None, Decimal("90"))`, and its `uncertainty` names `stop` exactly once.
  7. **Stop-out with a stop of its own** (O15). A `stop-out` whose fact states a different `FactStop` reports the ledger's stop.
  8. **Stop-out under an unseen tag** (O15; Tags with no open deal). The result's stop is `Stop("none", None, None)`, `uncertainty` has element `stop`, and `redundant_close` is false.
  9. **Stop-out after a stopless pending change** (O15, O26). Open a `deferred entry` with a `triggered` stop, then a `pending change` with `stop=None`, then a `stop-out`. The result reports the original `triggered` stop.
  10. **Second final exit** (O16). The second `final exit` on the deal is emitted with `redundant_close=True`. The first is not. The deal stays `"closed"`.
  11. **Partial take on a closed deal** (O16). A `partial take` after a `final exit` is emitted with `redundant_close=True`, and `state` stays `"closed"`.
  12. **Final exit under an unseen tag** (O16; Tags with no open deal). The first `final exit` is emitted without the mark. A second one under the same tag is emitted with it.
  13. **A closed deal holds no live pendings** (O22). After a `deferred entry`, a `final exit` leaves `pendings == []` and `state == "closed"`.

  Gates: `uv run pyright`, `uv run ruff check .` and `uv run pytest` all pass, including the existing entries, pendings, takes and stops test files.