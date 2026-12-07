# Plan: Fill a take-level change from the chart

## Context
A `take-level change` built from the five chart rows («разделил тейк пополам», «это разделил на 2 тейка», «выставил 2 равных тейка», «На остаток поднял тейк повыше (см. скрин)», «Последний ТП поднял повыше (см. скрин)») currently keeps its gap on `levels`. That is because `fill` in `src/analyst/profiles/traders_team/chart.py` returns early for any class that is not an entry class, an add-on or a pending change. This task makes `fill` price these facts from the green tags. The rules are in the spec (`.ai-factory/specs/trickster77777/0038-fill-a-take-level-change-from-the-chart.md`) and in the governing [chart grammar](docs/workloads/telegram-signals.md#first-channel-chart-grammar), under "Levels from the chart" and "The last take":
- **Count rule:** a row of ⟨n⟩ levels fills only when the green group is settled and holds exactly ⟨n⟩ tags.
- **`last_take`:** the row takes the farthest green tag from the entry, however many green tags there are.

Shares and bases stay as the rows set them.

Checked against the code:
- `read` in `reading.py` already calls `fill(elements, reference.direction, evidence)` for every tag-referenced fact. No change is needed in the reader.
- The partial-take and stop facts that share messages 8948 and 9111 are untouched, because `fill` returns early for their classes.
- The take-level changes in 8702 and 8936 list no gap, so the existing "no `levels` gap → return" guard leaves them alone.

## Settings
- Testing: yes (the task names `tests/test_profile_chart_takes.py`)
- Logging: minimal
- Docs: no

## Tasks

### Flag the last take

- [ ] **Add `last_take` to `Elements`**
  Files: `src/analyst/profiles/traders_team/table.py`
  Add `last_take: bool = False` to the frozen `Elements` dataclass, after `entry_only` (the last defaulted field). Give it a one-line comment in the style of its neighbours, e.g. "The wording names the deal's last take, so the farthest green tag is read whatever their number."

- [ ] **Set `last_take` on the two «повыше» rows** (depends on Add `last_take`)
  Files: `src/analyst/profiles/traders_team/rows/takes.py`
  Today «На остаток поднял тейк повыше (см. скрин)» and «Последний ТП поднял повыше (см. скрин)» both build with `_remainder_take_on_chart`, which nothing else uses.
  - Make that builder return `replace(_take_level_change((level,), (Uncertainty("levels", CHART_NOT_SETTLED),)), last_take=True)`, or add a `last_take` keyword parameter to `_take_level_change` with a default of `False`.
  - Leave `_divided_take_halves`, `_position_halves` and `_remainder_take_at_price` unflagged.
  - Keep the level itself unchanged: price `None`, share 1, base `remainder`.

### Fill the take-level change

- [ ] **Add the take-level change branch to `fill`** (depends on Set `last_take`)
  Files: `src/analyst/profiles/traders_team/chart.py`
  In `fill`, put a branch for `elements.action_class == "take-level change"` after the breakeven-suppression branch and before the entry-class guard. Keep the existing early returns ahead of it: no evidence or no tags, and more than one axis.
  1. If the fact lists no gap on `levels`, return the elements unchanged. This keeps 8702 and 8936 untouched.
  2. Read `green = settled_prices(evidence.tags, "green")`. If it is `None` (no green tag, or any green tag unconfirmed or unparseable), return the elements unchanged. Their levels stay price-less and the gap stays. This applies to `last_take` rows too.
  3. Sort the green prices from the entry outward with `sorted(green, reverse=not long)`, the same idiom the existing take ordering uses: ascending for a long, descending for a short.
  4. Pick the prices:
     - **`last_take` row:** the farthest tag, i.e. the last of the sorted list (highest for a long, lowest for a short). Set it as the price of the one level.
     - **Any other row:** if `len(green) != len(elements.levels)`, return the elements unchanged. Otherwise pair the sorted prices in order with `elements.levels`: `replace(level, price=price)` for each pair, so `role`, `share` and `share_base` stay.
  5. Return `without_gap(replace(elements, levels=...), "levels")`. Read no red tag and set no stop.

  Put the branch in a small private helper, e.g. `_take_change_levels(elements, green, long) -> Elements`, to keep `fill` readable. Update the `fill` docstring and the module docstring so they state, in present tense, that a take-level change:
  - takes its green tags in order from the entry outward onto its own levels when the counts match exactly;
  - takes the farthest green tag when the row names the last take;
  - keeps its shares and bases;
  - reads no other colour.

  Do not cite the plan layer in any comment.

### Tests

- [ ] **Write `tests/test_profile_chart_takes.py`** (depends on Add the take-level change branch)
  Files: `tests/test_profile_chart_takes.py`
  Reuse the helpers of `tests/test_profile_chart_changes.py` (`sample` fixture over `ChatExport_2026-11-02_sample`, `hand_built`, `tag`, `chart`, `GREEN`, `LEVELS_GAP`, `PROFILE`) by copying them locally, as each chart test module does. Messages 8948 and 9111 yield several facts, so select the `take-level change` fact by `action_class` instead of using `only_fact`.

  Each test opens with comments citing its ruling: `# O8 — Prices`, plus `# O13a — «разделил тейк пополам»` for the divided-take cases.

  Expected results, with levels built as `Level("take", Decimal(p), share, base)`:

  | Case | Evidence | Expected |
  |---|---|---|
  | 8757 | green 36.685, 39.590 | levels priced 36.685 then 39.590, each share `Fraction(1, 2)` on `divided take`; `gaps == ()` |
  | 8792 | green 1.7880, 1.9930 | same shape (O13a) |
  | 8793 | green 121.49, 140.30 | same shape, base `position` |
  | 8948 | green 0.4834, 0.4385 | the take-level change's one level is 0.4834, share 1, `remainder`; `gaps == ()` |
  | 9111 | one green 0.5644 | its one level is priced 0.5644 |
  | Count mismatch (8757 text) | three green tags; then one green tag | `LEVELS_GAP` kept, every level price `None` |
  | Unconfirmed tag | a green group with one `confirmed=False` tag, under 8757 and under 9111 (`last_take`) | gap kept in both |
  | Short, two levels | hand-built `#xrp_s_16 - разделил тейк пополам` with two green tags | prices in descending order |
  | Short, `last_take` | hand-built `#tia_s_4 - Последний ТП поднял повыше (см. скрин)` with several green tags | takes the lowest |
  | `last_take`, no green tag | 9111 with only a purple or red tag | gap kept |

  Run `uv run pytest`, `uv run pyright` and `uv run ruff check .`. The existing suite must stay green, notably `tests/test_profile_vocabulary.py`, `tests/test_profile_takes.py` and the other `test_profile_chart_*.py` files, since `Elements` gains a defaulted field only.