## Plan review summary

**Plan:** Hole the deals of an edited or deleted message (roadmap task 7.1, `.ai-factory/roadmaps/trickster77777.md`)
**Risk level:** 🟢 Low

### Context gates
- **Architecture: OK.** The new observation kinds go in `domain/channel/observations.py`, the routing goes in the flow in `app/flow.py`, and the engine entry goes in `domain/channel/engine.py`. The flow still depends only on the domain and `ports`, and no profile or adapter is touched. This matches the `ARCHITECTURE.md` boundary rules ("The observation flow depends on the domain and `ports` only").
- **Rules: OK.** `RULES.md` has no project-specific rules.
- **Roadmap: OK.** The plan's heading matches contract line 7.1 in the named roadmap `trickster77777.md`. That line's `Spec:` tag resolves to `specs/trickster77777/0057-…md`. The plan follows the spec's Now, After and Tests sections item for item.
- **Governing spec: OK.** `docs/workloads/telegram-signals.md` says the following, and the plan follows each point:
  - § Observations, Kinds: an edit names the revised message by the id Telegram keeps and carries its own time and content. A delete names one message.
  - § Deal meaning, A hole in a deal's chain: the hole goes on each deal the record holds for the message, and the outcome names those deals.
  - § Edits and deletes: one engine entry serves both kinds, the flow builds the outcome, and the replacement content is never read into facts.

### Checks against the code
- `Observation = MessageObservation` is the current alias in `observations.py`. The `__post_init__` naive-time check and its `ValueError` text are as the plan describes, so copying the pattern per class is accurate.
- `ObservationFlow.step` has one `case MessageObservation():` followed by `case _: assert_never(observation)`. Adding the two cases before the fallback keeps the `match` exhaustive. The only other uses of `Observation` are `ports/source.py`, which takes `Iterable[Observation]`, and the test `StubSource`. Both still accept the wider union. The saved-export reader's `tuple[MessageObservation, ...]` is still a valid subtype, and `ChannelProfileProtocol.interpret` keeps `MessageObservation`. So widening the union breaks no other caller.
- The current ending of `DealEngine.step_missed` (hole each deal, `ledger.record(...)`, `replace(outcome, deals=...)`) is what the plan moves into `_hole`. `step_missed` keeps its resolution and deduplication, so its behaviour stays the same.
- `DealLedger.record` returns early on an empty sequence and deduplicates by serial. `concerned` returns `()` for an id it never recorded. The plan's claims for unrecorded ids and for re-recording are therefore correct.
- `ReasonCategory` already includes `"edit"` and `"delete"`. `Outcome.deals` defaults to `()`, so building the outcome needs no `deals` argument.
- `HOLE_REASON` is a module constant in `engine.py`. `_mark_hole` adds `Uncertainty("levels", HOLE_REASON)` for any level with a `remainder` share base when a concerned deal is holed, so the plan's test for the next partial take checks a real behaviour.
- The helpers the plan cites all exist in the named test files: `make_fact`, `TIME`, the bulk helpers, `RecordingProfile`, `RecordingReader`, `StubSource` and `build(engine=...)`.
- The plan is right that the union and the two `match` cases must land together under strict Pyright. It keeps them as ordered steps of one task, with the gates run once at the end.

### Critical issues
None.

### Positive notes
- One private ending shared by `step_missed` and `step_revised` gives the hole a single home. `step_revised` never reads `kind` or `reason`, so one entry serves both kinds, as the spec requires.
- The tests cover the cases that would fail silently: closed deals, a bulk message concerning several deals, ids never recorded, the later `levels` uncertainty, and an edit whose content holds a photo still reaching neither the profile nor the reader.
- The existing test `test_missed_message_marks_the_deal_hole` already gives the observation the same id as the fact (`message_id=5`). The new flow test can follow that pattern for "its edit" and "its delete", because the ledger keys by `fact.message_id`.

PLAN_REVIEW_PASS