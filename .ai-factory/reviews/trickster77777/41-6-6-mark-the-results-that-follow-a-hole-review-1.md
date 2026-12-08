## Code Review Summary

**Files Reviewed:** 2 code files: `src/analyst/domain/channel/engine.py` and the new `tests/test_deal_engine_holes.py`. The other files in the diff are orchestrator artifacts: plan, plan-reviews, sidecar and implementer log.
**Risk Level:** 🟢 Low

The change is correct, and I found nothing to fix. I ran all three gates on the iteration commit in a separate worktree: `uv run pytest` passed 650 tests, `uv run pyright` reported 0 errors, and `uv run ruff check .` passed.

### Context Gates
- **Architecture — OK.** The change stays inside the domain engine (`analyst.domain.channel`). It adds no new imports or dependencies, and the new constants are not re-exported from the package.
- **Rules — OK.** `RULES.md` sets no project-specific rules. No code comment cites the plan layer: the one docstring on `_mark_hole` describes behavior only.
- **Roadmap — OK.** Task 6.6 in `.ai-factory/roadmaps/trickster77777.md` links to the task spec `0048-mark-the-results-that-follow-a-hole.md`. I read both against the governing spec, `docs/workloads/telegram-signals.md` § Deal meaning, "A hole in a deal's chain".
  - The contract line says to merge the marks "in `step`". The code does it in `_step_one`, which `step` calls once per fact. The effect is the same.
  - The plan changes which deals the check reads. The task spec reads every deal recorded for the message (`ledger.concerned(message_id)`). The plan reads only the deals this fact acted on. This matches the governing spec ("every later result of *that* deal") and the task spec's own intent ("the deals the fact acted on"). `test_the_mark_is_per_fact_within_one_message` pins it, so it is a correct deviation, not a defect.

### Critical Issues
None.

I checked these points against the code:
- **Which deals are checked.** The `concerned` tuple each route returns is the deal the fact actually acted on. In particular:
  - When a closed tag joins an open deal, it is the joined deal.
  - When an entry reopens a tag, it is the new deal.
  - For a tag the engine has not seen, it is the newly created unknown deal.
  - So a hole on an old deal does not carry over to a new deal under the same tag, which matches "the hole belongs to the deal, not to its tag". `Deal.close()` does not clear `hole`, so redundant closes and stop-outs of a holed deal are still marked.
- **The `stop` rule.** It only marks a stop the engine took from the deal:
  - A stop the fact states is never marked, including one of kind `none`, because `fact.stop` is then not `None`.
  - A pending change on an unknown deal with no known stop reports `stop=None`, so it is correctly not marked.
  - A stop-out on such a deal already carries "the deal holds no known stop". `_merge_uncertainty` keeps that existing reason, because existing items come first and it uses `setdefault`.
- **The `levels` rule.** It does not filter by share, as the governing spec requires ("whatever its share"). That also covers the cancelled take and take pair that `_take` builds from a ledger take stated against the remainder.
- **Outcomes.** A repeated announcement or an unresolved deal returns unchanged. `step_missed` does not go through `_step_one`, so its outcome is never marked.
- **Bulk results.**
  - Neither bulk handler produces levels or a stop.
  - A bulk exit carries `redundant_close` only when its selector found no deal, so it never has a holed deal to mark.
  - The rule therefore cannot mark a bulk result today. The test pins the visible behavior: the result is returned, lists both deals, and carries no hole mark.

### Positive Notes
- One call at the single point where every route meets (`_step_one`) covers tag, reply, redundant-close and bulk results without separate code for each route.
- Reusing `_merge_uncertainty` keeps the "an existing reason wins" behavior in one place.
- Each test checks the full `uncertainty` tuple, including its order, so a wrong order or an extra mark would fail.
- The per-fact test guards against a real risk: a clean deal named in the same message as a holed deal being marked too.

REVIEW_PASS