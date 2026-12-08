## Plan review: 6.11.1, reading a missed message's references through its rows

**Verdict:** the plan is ready to implement. I found nothing to fix.

### How I checked it
- **Task chain.** The contract line in `.ai-factory/roadmaps/trickster77777.md` points to its task spec, `specs/trickster77777/0056-…`. That spec points to the governing spec, "A message the profile does not process" in `docs/workloads/telegram-signals.md`. The plan's three fallbacks match both specs: references from the facts, else the message's own deal tag by the tag reference rule, else the reply. Both specs also say a tag list is read one way for a fact and for a missed message alike.
- **The code it changes.** I read `reading.py`, `profile.py::_not_processed`, `tests/test_profile_outcomes.py` and the two tests in other files the plan names. The plan's facts about them are right:
  - The current body of `references` is as described.
  - `_analyse` computes the pin's ending tag the way the plan says, so moving that into a `_pin_tag` helper changes nothing.
  - Neither of the two outside tests the plan names (`test_message_of_listed_tags_and_no_row_yields_no_fact` and `test_multi_tag_layout_is_outside_the_vocabulary`) cares whether the result is a `MissedMessage` or a bare `Outcome`.
  - `addopts` is only `--strict-markers`, so a plain `uv run pytest` includes the slow tests.
- **Probe on the sample export at HEAD 320d865.** I wrote the planned reading as a stand-in and ran it on every message the plan names. Each one gives exactly the result the plan expects:

  | Message | Result |
  |---|---|
  | 8712, 9173, 8957, 8811 | bare `Outcome` |
  | 8734 | zen/dash/h/at, in that order |
  | 8978 | three tags |
  | 8984 | `flow_l_3` |
  | 9171 | `ReplyReference(9164)` |
  | 8920, 9202, 8918, 9077 | unchanged from today |

  Message 9077 confirms the frozen-dataclass de-duplication works.
- **Full suite.** I applied the stand-in in a throwaway git worktree (now removed) and ran the whole suite, slow tests included: 746 passed, 11 skipped, 1 failed. The one failure is `test_lone_tag_line_adds_its_tags_after_the_opening_one`, which the plan already rewrites. Nothing else depends on the old reading, including `test_case_acceptance.py`.

### Context gates
- **Architecture: pass.** The change stays inside `profiles/traders_team/reading.py` plus tests, and needs no new imports. It fits the profile boundary in `ARCHITECTURE.md`.
- **Rules: pass.** `RULES.md` sets no project-specific rules.
- **Roadmap: pass.** 6.11.1 is the first open task, and the plan carries out its contract line and task spec. The plan also tests 8811, which only the task spec names; it is not in the contract line.

### Critical Issues
None.

### Positive Notes
- Moving the pin's ending-tag rule into one helper used by both `_analyse` and `references` keeps that rule in one place.
- Skipping `BulkReference` and keeping both `TagReference` and `ReplyReference` follows the task spec exactly. The signature stays the same, so `profile.py` and the engine don't change.
- The test list covers the whole task spec, including 8811's tags on one line separated by «|». The plan updates the one existing test whose expectation becomes wrong and names the tests that must stay as they are.
- The plan lists the files it may touch and treats any edit outside them as a sign the plan has gone wrong. That matches the spec's "Boundary".

PLAN_REVIEW_PASS