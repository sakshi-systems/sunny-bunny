## Plan Review Summary

**Plan:** 5.4 — Fill an announcement's levels and stop from the chart
**Files checked:** `profiles/traders_team/{reading.py, table.py, palette.py, gaps.py, profile.py, rows/announcements.py}`, `domain/signals/{__init__.py, evidence.py, results.py}`, `domain/channel/facts.py`, `tests/test_profile_entries.py`, `tests/test_profile_palette.py`, `pyproject.toml`, the specs 0034–0038, and the docs § First channel chart grammar
**Risk Level:** 🟢 Low

I found no problems in the plan. The baseline suite passes (490 tests).

### Context Gates
- **Roadmap:** the plan's title matches task 5.4 in the `trickster77777` roadmap, which is the next open task after 5.3. Its `Spec:` tag (0035) and the **Fill rules** pins in 0034 both match the plan.
- **Architecture:** the profile imports only the domain and the standard library, which fits `ARCHITECTURE.md` § Dependency rules. No adapter or port changes.
- **Rules:** `RULES.md` sets no project rules. Nothing to break.
- **Governing spec:** the docs sections Class and role, Confirming a tag, Levels from the chart, The stop and Several charts match the plan's rules:
  - all-or-nothing settling of the purple and green groups;
  - a stop only together with the levels, with a strict loss-side test against the lowest or highest entry;
  - several axes settle nothing;
  - tags with no colour class are ignored, so an unconfirmed salmon tag blocks nothing.

### Codebase assumptions checked
- `Elements` and `without_gap` live in `.table`. `without_gap` keeps the order of the remaining gaps, so the hedge-short's `action class` and `execution kind` gaps stay in place.
- `colour_class` and `ColourClass` live in `.palette`. `ChartEvidence`, `PriceTag`, `parse_price`, `Direction`, `Level` and `ENTRY_CLASSES` are re-exported from `analyst.domain.signals`. `FactStop(kind, level)` is in `analyst.domain.channel`.
- `Level` has four fields (`role`, `price`, `share`, `share_base`), so `Level(role, price, None, None)` is correct.
- `read(observation, evidence=None)` already takes the parameter and ignores it. `profile.py` already passes `evidence` to it. `accounted` keeps its single parameter.
- In `read`, facts are built in the final loop, after `qualifier.row.effect`, with `reference, _ = key`. Inserting `fill` there when the reference is a `TagReference` matches the pin "acts only on a fact whose reference is a tag reference".
- Facts built from a hedge-short list (`reference="listed tags"`) carry `TagReference`s. Each one gets the same evidence, as the spec's Contact section requires.
- The sample messages exist with the expected shapes:
  - 8700 is `1000pepe_l_25`, a long deferred entry;
  - 8720 is `h_l_1`, a market entry;
  - 8808 is `hype_s_1`, a short hedge-short with `HEDGE_GAPS`.
- The helpers `hand_built`, `pinned(body, tag=…)` and `only_fact`, and the `SAMPLE` fixture, exist in `test_profile_entries.py` as described.
- The «Отложка» row reads its direction from the tag, so a short deferred entry can be built by hand with `pinned(..., tag="#vet_s_5")`.
- Ruff selects `E4, E7, E9, F, I`, so an unused import (F401) or a misordered one would fail the lint. Strict pyright catches type mismatches.

### Critical Issues
None.

### Positive Notes
- The plan states an explicit assumption that a tag counts only when it is confirmed *and* `parse_price` returns a value. This keeps the spec's "unparseable purple tag" case correct even with hand-built evidence that breaks the "confirmed implies parseable" pin.
- One `_settled_prices` helper, with the class grouping done once in `fill`, matches the spec's warning that reading tags outside `fill` would fork the group rule. Tasks 0036–0038 depend on that one rule.
- The guard order is right:
  1. entry class;
  2. usable evidence;
  3. a `levels` gap;
  4. both groups settled;
  5. the stop last.

  This puts the "stop only with levels" rule into the structure of the code.
- The test list covers every case in the spec, including the equality check `interpret(obs, evidence) == interpret(obs)`, and keeps the existing evidence-free tests unaffected.
- When writing the tests, express the expected level prices as `Decimal("…")`, as the plan already does for the stop. A `Decimal` never equals a float, and pyright flags a float there.

PLAN_REVIEW_PASS