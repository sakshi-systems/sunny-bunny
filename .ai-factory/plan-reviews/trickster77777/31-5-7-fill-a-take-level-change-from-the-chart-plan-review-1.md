## Plan review: Fill a take-level change from the chart

The plan is sound. Every assumption it makes about the code holds, and it matches both the task spec (`0038-fill-a-take-level-change-from-the-chart.md`) and the governing chart grammar.

### Context gates
- **Architecture:** OK. The change stays inside the `traders_team` profile (`table.py`, `rows/takes.py`, `chart.py`) and adds no imports outside the domain and the standard library.
- **Rules:** OK. `RULES.md` sets no counter-default rules.
- **Roadmap:** OK. The plan matches line 5.7 of `.ai-factory/roadmaps/trickster77777.md` and its `Spec:` note 0038. The spec cites rulings O8 and O13a, and the plan's test comments cite the same two.
- **Governing spec:** OK. The plan follows the "Levels from the chart" and "The last take" sections of `docs/workloads/telegram-signals.md`, and the take rows' table. The docs already describe this behaviour, so "Docs: no" is correct.

### Assumptions checked against the code
- **`fill` returns early today.** For anything other than a breakeven suppression, `fill` returns before touching the levels unless the class is in `ENTRY_CLASSES` (`entry`, `market entry`, `deferred entry`), an `add-on` or a `pending change`. The new branch belongs after the breakeven-suppression branch and before that guard, as the plan says. The no-tags guard and the more-than-one-axis guard still run first.
- **The reader needs no change.** `read` calls `fill(elements, reference.direction, evidence)` for every fact referenced by a tag.
- **Neighbouring facts in shared messages are untouched.**
  - 8948 also yields a `partial take`.
  - 9111 also yields a `partial take` and a `stop move to breakeven` (not a breakeven suppression).
  - All three classes still return early.
- **The two «повыше» rows.** `_remainder_take_on_chart` is used only by these two rows, so flagging it is enough. `replace` is already imported in `rows/takes.py`.
- **`Elements` gains a defaulted field after `entry_only`.** This is safe for a frozen, slotted dataclass. No test compares a whole `Elements` built for these rows.
- **Existing tests stay green.** `test_profile_takes.py` calls `interpret` and `read` without evidence, so `fill` returns early and those rows keep `LEVELS_GAP` with price-less levels.
- **Sample messages:**
  - 8757 `#hype_l_8`, 8792 `#xrp_l_16`, 8793 `#sol_l_24`, 8948 `#aero_l_1` and 9111 `#tia_l_4` are all long.
  - The shares and bases match the plan's expected-results table.
  - The hand-built shorts `#xrp_s_16 - разделил тейк пополам` and `#tia_s_4 - Последний ТП поднял повыше (см. скрин)` each parse to one short `take-level change` with the levels gap.
- **Order of take levels.** `sorted(green, reverse=not long)` puts the take nearest the entry first, as "Levels from the chart" requires. The last element is the farthest, as "The last take" requires.
- **Test helpers.** In `test_profile_chart_changes.py`, `LEVELS_GAP` is a single `Uncertainty`, not a tuple. "`LEVELS_GAP` kept" therefore reads as `gaps == (LEVELS_GAP,)`, consistent with that module.

### Critical issues
None.

### Positive notes
- The per-row guard ("no `levels` gap → return") keeps the priced rows 8702 and 8936 out of the fill without special cases.
- Keeping each level's `role`, `share` and `share_base` with `replace(level, price=...)` follows the spec's "shares and bases stay".
- The tests cover what can fail silently:
  - a count mismatch in both directions;
  - an unconfirmed tag, for both kinds of row;
  - short ordering;
  - a `last_take` row with no green tag;
  - 8948's unread 0.4385 tag.

PLAN_REVIEW_PASS