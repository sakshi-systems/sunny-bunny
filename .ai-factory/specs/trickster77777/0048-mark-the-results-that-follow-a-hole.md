# Mark the results that follow a hole

## Now

`DealEngine.step` returns each result as its handlers built it; a deal's `hole` flag (previous task) changes nothing. The case set's later results of a deal with a missed message carry an uncertainty the engine does not yet give: 8948 expects `levels` on both results and 9090 expects `levels`, with message 8918 and 9077 in their case.

[A hole in a deal's chain](../../../docs/workloads/telegram-signals.md#deal-meaning) states which elements are marked, with the reason «an earlier message of this deal was not processed», and nothing else: `levels`: every level whose share base is the remainder, whatever its share, the whole remainder included; `stop`: the stop that a stop-out, or a pending change that states no stop, reports from the deal; `deal`: the `redundant close` mark. An element the fact states is not marked; a bulk result is marked when any deal it acts on has a hole; no result is withheld.

## After

In `step`, after `_step_one` returns a `Result` and before it joins the returned results, a private `_mark_hole(fact, result)` merges these `Uncertainty` items (via `_merge_uncertainty`, so an element already listed keeps its reason) when some deal of `ledger.concerned(fact.message_id)` has `hole`: `Uncertainty("deal", REASON)` if `result.redundant_close`; `Uncertainty("stop", REASON)` if `result.stop is not None`, `fact.stop is None` and `result.action_class in ("stop-out", "pending change")`; `Uncertainty("levels", REASON)` if any `level.share_base == "remainder"` in `result.levels`. `REASON = "an earlier message of this deal was not processed"`, a module constant. An `Outcome` is never marked. The ledger's `concerned` for the message is read after `record`, so the check sees the deals the fact acted on.

**Tests.** `tests/test_deal_engine_binding.py` or a new `tests/test_deal_engine_holes.py`: after `step_missed` on a deal, a partial take of share 1/2 of the remainder, a stop-out (share 1 of the remainder) and a take-level change of share 1 of the remainder each carry `levels`; a stop-out stating no stop carries `stop`, one stating `FactStop("breakeven", None)` does not; a pending change stating no stop carries `stop`, one stating a stop does not; a redundant close carries `deal`; a partial take of a position share carries nothing; a bulk exit over a holed and a clean deal carries what its holed deal earns; a deal with no hole earns nothing.

## Contact

- The three rules read one flag and the result's own fields; measured at ca3741e by a scratch subclass of the landed engine on the landed reader's evidence, the saved export holds 13 results marked under this rule, 8948's two and 9090's among them, and with the case set's context messages 8948 and 9090 pass in both acceptance modes.
- `stop`'s class list is the rule's own: an add-on's stop `none` is the channel's, not the ledger's, and a stop move to breakeven states its kind; neither is marked. A rule that marked the remainder only below 1 (measured at ca3741e, 48 of the 55 compared messages pass) is not the docs'.
- Task 6.1 makes the common stop-out state its stop, so its `stop` mark falls only on stop-outs whose fact states none.
