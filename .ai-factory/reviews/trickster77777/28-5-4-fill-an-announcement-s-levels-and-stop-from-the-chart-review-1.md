## Code Review Summary

**Files Reviewed:** 3 (`src/analyst/profiles/traders_team/chart.py`, `src/analyst/profiles/traders_team/reading.py`, `tests/test_profile_chart_entries.py`), plus the four run artifacts under `.ai-factory/`
**Risk Level:** 🟢 Low

I checked the code against the task spec `0035`, the **Fill rules** under **Shared pins** in `0034`, and [First channel chart grammar](docs/workloads/telegram-signals.md#first-channel-chart-grammar) (Class and role, Confirming a tag, Levels from the chart, The stop, Several charts). I ran the gates in a temporary worktree of `b718d38b`: `uv run pytest` passed all 515 tests, and `uv run pyright` and `uv run ruff check .` are clean.

### Context Gates

- **Architecture — OK.** `chart.py` imports only `analyst.domain.*` and its own package (`.palette`, `.table`). That matches the rule that a profile imports only the domain, ports and the standard library. `read` still owns fact construction, and the fill is applied there, as the pin requires.
- **Rules — OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap — OK.** The task matches line **5.4** of `.ai-factory/roadmaps/trickster77777.md`, and its `Spec:` tag points to `.ai-factory/specs/trickster77777/0035-…`.
- **WARN — the implementer's DEVIATION is wrong about the facts.** It says `0034` and `0035` "don't exist in this repo". Both are in `.ai-factory/specs/trickster77777/`, the directory the implementer saw but didn't open, and the contract line's `Spec:` tag names that path. The deviation didn't hurt the result, because the plan followed the spec closely. I checked every rule in `0035` § After and the `0034` Fill rules against `chart.py`, and the code meets them:
  - only `levels`, `stop` and `gaps` change, and only on a fact with a tag reference;
  - a group settles only when it is non-empty and every tag in it is confirmed;
  - entries are ordered from the current price outward and takes from the entry outward;
  - the stop is filled only after this fill clears the `levels` gap, from exactly one red tag on the loss side;
  - `None`, an empty chart, or more than one axis settles nothing.

  Still, the next run should open the spec its contract line names before claiming the spec is missing.

### Critical Issues

None.

### Minor Issues

1. **The test named "settles no group" uses evidence that settles two groups.** The test is `test_evidence_that_settles_no_group_leaves_the_reading_as_it_is` in `tests/test_profile_chart_entries.py`.
   - **What the spec asks:** `0035` asks that `interpret(observation, evidence)` equal `interpret(observation)` "when no group settles".
   - **What the test uses:** `chart(tag(PURPLE, "0.006244"), tag(RED, "0.003720"))`. Its purple group (one confirmed tag) and red group are both settled. Only the green group is missing.
   - **Why it matters:** the assertion passes, but it checks a different case: one read group unsettled while the others settle. That case is already covered by `test_an_unsettled_green_group_leaves_both_gaps`. The spec's own case is not tested through `interpret` equality, and the test's name misdescribes its fixture. A reader who trusts the name will believe the spec's case is covered.
   - **Fix:** use evidence in which none of the groups settles, for example:
     ```python
     evidence = chart(
         tag(PURPLE, "0.006244", confirmed=False),
         tag(GREEN, "0.008815", confirmed=False),
         tag(RED, "0.003720", confirmed=False),
     )
     ```
     Or keep the current fixture, rename the test, and add a separate equality test on such evidence.

### Positive Notes

- **One group reader.** `settled_prices(tags, colour)` is public and is the only place that reads a group. The stop reuses it (`_triggered_stop` calls `settled_prices(tags, "red")`), so the later fill tasks (5.5–5.7) can add rules without copying the group logic. This is what the spec's last Contact bullet warns about.
- **Unparseable text is handled even when a tag is marked confirmed.** A tag whose text doesn't parse makes its group unsettled, as the plan assumed. Hand-built evidence that breaks the "`confirmed` implies the text parses" pin can't put a `None` price into a `Level`, and a test pins this with «8.2a».
- **The stop depends on the levels by construction.** `fill` returns early unless both levels groups settle, so a stop can never be filled while the levels gap stays. This matches the grammar: "the stop stays unsettled while their levels do".
- **The direction comes from the tag.** `reference.direction` is the tag's direction, which matches O5 (`_l_` is long, `_s_` is short). The hedge-short 8808 (`_s_`) correctly fills downward with the stop above.
- **Edge cases are covered well.** The loss side is tested against the lowest and the highest of several entries, the two-axes case is tested, and the ignored-colour cases check both that the fill is unchanged and that such a tag can't settle a group.
- **Docstrings follow the house style.** They are in the present tense and cite no plan, spec or roadmap. `profile.py` and `accounted` are untouched, as planned.