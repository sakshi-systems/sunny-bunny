## Plan review: 6.5 — Record the hole a missed message leaves

**Verdict:** The plan is sound but should not pass yet. Two of the resolution rules it pins have no test.

### What I checked against the code

- **`Deal`** (`src/analyst/domain/channel/deals.py`) is `@dataclass(slots=True)` and not frozen, and its last field is `breakeven_suppressed: bool = False`. Adding `hole: bool = False` after it is valid. `DealLedger.open` and `create_unknown` build `Deal` with keywords, so the new default needs no change there. Nothing in `src` or `tests` uses `Deal` equality, `asdict` or `astuple`, so the extra field breaks no comparison.
- **`MissedMessage(outcome, references: tuple[TagReference | ReplyReference, ...])`** exists in `facts.py` and is exported from `analyst.domain.channel`. The import line the plan names in `engine.py` is correct.
- **`_route`** works as the plan describes: the open tag's deal, else `ledger.latest_open(reference.ticker, reference.direction)`, else the closed deal (the redundant-close path). The plan copies this order, and checks direction as well as ticker, as `_route` does.
- **`_route_reply`** resolves through `ledger.concerned(...)` when exactly one deal is found. The plan's "whatever its state" follows the task spec's After section, not `_route_reply`'s narrower closed-deal rule, and that is correct here.
- **Outcome fields:** `Outcome.deals: tuple[str, ...] = ()` exists, `"outside the vocabulary"` is a valid `ReasonCategory`, and `replace` is already imported in `engine.py`.
- **`DealLedger.record`** skips an empty sequence and removes duplicates by serial. So recording the missed message's id is what lets a later reply to it resolve, which test 8 checks.
- **Not calling `_close_message` / `_refresh_taken_before`** is safe. `step` refreshes `_taken_before` on entry and closes each message at its boundary, and `step_missed` touches neither `first_take_made` nor the stop.
- **Test helpers:** `open_deal(..., message_id=)`, `close_deal`, `held`, `reply_fact`, `step_one`, `TIME`, `_ids`, `TAG_A`/`TAG_B` and `PEPE` all exist in `tests/test_deal_engine_binding.py` with the signatures the plan uses.
- **Callers:** no production caller steps the engine over the export. `MissedMessage` is only unwrapped in the profile oracle. So no wiring step is missing, which matches the spec's note that only the outcome's `deals` changes.

### Context Gates
- **Architecture:** the change stays inside `domain/channel`, and the ledger remains the single home of deal state. OK.
- **Rules:** `RULES.md` sets no project-specific rules. OK.
- **Roadmap:** the plan matches contract line 6.5 in `.ai-factory/roadmaps/trickster77777.md` and its task spec 0047. It also matches the governing spec `docs/workloads/telegram-signals.md`, § "Deal meaning" (A hole in a deal's chain) and § "Interpreted facts" (A message the profile does not process). OK.

### Critical Issues

1. **Two pinned resolution rules have no test** (Tests task, `tests/test_deal_engine_binding.py`).
   - **The rules:** the plan's Context lists the rule "a closed tag with no open deal of its ticker and direction resolves to the closed deal itself". The `ReplyReference` branch resolves to the one concerned deal "whatever its state".
   - **Why they need tests:** both differ from what the fact routes do. `_route` gives an unresolved outcome for a closed tag whose fact is not a closing action. `_route_reply` does the same for a reply to a closed deal whose fact is not a closing action.
   - **Failure scenario:** someone copies `_route_reply`'s `deal.state == "open"` guard, or `_route`'s final `return self._unresolved(...)`, into `_resolve_missed`. A missed message on a closed deal then silently names `()` and leaves no hole. Task 6.6 marks results by reading this flag, so its marks would silently go missing too. None of cases 1–8 would catch it: case 2 only covers a closed tag that *has* an open replacement, and case 3 only covers a reply to an *open* deal.
   - **Fix:** add two cases:
     - (a) Open `TAG_A`, close it, open no replacement. `missed(TagReference(TAG_A, PEPE, "long"))` names `(TAG_A,)`, and `held(engine, TAG_A).hole is True` while its `state` stays `"closed"`.
     - (b) Open `TAG_A` with `message_id=1` and close it. `missed(ReplyReference(1))` names `(TAG_A,)` and sets its hole.

### Positive Notes
- Keeping `_resolve_missed` read-only (no `create_unknown`, no `_open`) enforces "never creates a deal" by construction, and test 5 also checks it.
- Removing duplicates by `serial` within one `step_missed` call and leaning on `record`'s own duplicate check keeps "each deal once" in one rule.
- The hole is set only through `Deal.record_hole()`, like the other `Deal` transitions, and stays idempotent.
- Test 8 checks the ledger-record side effect end to end, which is the part most likely to be dropped quietly.