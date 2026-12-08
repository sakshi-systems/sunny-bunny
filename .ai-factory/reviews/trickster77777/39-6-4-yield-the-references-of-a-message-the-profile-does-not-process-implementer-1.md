6.4 is in: a message outside the profile's vocabulary now comes back as `MissedMessage(outcome, references)` whenever it names a reference. `uv run pyright`, `uv run ruff check .` and `uv run pytest` all pass (627 tests).

**Source**
- `MissedMessage` is a frozen dataclass in the channel domain `facts.py`, exported from the package. The port's `interpret` return type is now the three-way union.
- `reading.py` has a new public `references(observation)`. It reads the opening tag of each non-pin line and every tag of each lone-tag line, each tag once in line order. Only when no tag was read does it return `ReplyReference(reply_to)`. I pulled the pin lookup out of `_analyse` into a shared `_pin_index` helper, so both functions find the pin the same way.
- `TradersTeamProfile.interpret` now ends its three "outside the vocabulary" paths through `_not_processed`. It wraps the outcome only when there are references. Voice, commentary and companion-label outcomes stay bare.

**Tests**
- The oracle takes the three-way union. `mismatches` compares a `MissedMessage` by its outcome, and `fill_mismatches` reports an outcome reading whenever either reading is not a tuple.
- Existing helpers and checks narrow with `assert isinstance(result, tuple)`. The not-processed checks for tagged or replying messages unwrap the `MissedMessage` first. No kind or reason assert was weakened.
- `test_profile_outcomes.py` has the new silent-failure tests, and `hand_built` takes an optional `reply_to`. They cover every case in the plan.

**DEVIATION:** the plan said the `pinned(...)` vetoes carrying `#vet_l_5` needed unwrapping. The file showed that only the `test_profile_entries.py` checks that assert on a `PROFILE.interpret` outcome needed it (8723, 8712, 9202, the pinned veto, and the outcome-wording-beside-a-row check). I unwrapped all five with one pattern.

**DEVIATION:** the plan said to add `MissedMessage` imports where needed. In `test_chart_cases.py`, `Outcome` became unused after the narrowing change, so I removed that import instead.