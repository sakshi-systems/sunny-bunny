# Plan: 5.6 — Fill a pending change and a breakeven suppression

## Context
Right now `fill` in `src/analyst/profiles/traders_team/chart.py` returns `pending change` and `breakeven suppression` facts unchanged. This task makes it fill both by the rules in [The stop](docs/workloads/telegram-signals.md#first-channel-chart-grammar) and Levels from the chart, as task spec `.ai-factory/specs/trickster77777/0037-fill-a-pending-change-and-a-breakeven-suppression.md` defines:
- A pending change gets its entry and take levels the way an announcement does.
- Once those levels settle, a pending change also gets a triggered stop on the loss side of its entry levels.
- A breakeven suppression gets the one confirmed red tag as a triggered stop, with no side test.
- Neither class ever gains a `stop` gap.

These points are confirmed in the code:
- `read` in `reading.py` already calls `fill(elements, reference.direction, evidence)` for every tag-referenced fact.
- `_by_colour` in `rows/announcements.py` already sets `entry_colour` on a `pending change`.
- `entry_only` is set only on entry classes, so a pending change always reads the green group.
- `_pending_change` in `rows/pendings.py` lists only `Uncertainty("levels", CHART_NOT_SETTLED)`.
- `_breakeven_suppression` in `rows/stops.py` lists no gaps.

The logic change is in `chart.py` only. `reading.py` needs only a docstring correction.

## Settings
- Testing: yes (the task names `tests/test_profile_chart_changes.py`)
- Logging: minimal
- Docs: no

## Tasks

### Fill

- [ ] **Extend `fill` to a pending change and a breakeven suppression**
  Files: `src/analyst/profiles/traders_team/chart.py`, `src/analyst/profiles/traders_team/reading.py`

  **Breakeven suppression.** Handle `breakeven suppression` before the levels-gap check, because the fact lists no gap.
  - If evidence is `None`, has no tags, or spans more than one axis, return the elements unchanged (the same guard as now).
  - Otherwise call `settled_prices(evidence.tags, "red")`. If it returns exactly one price, return `replace(elements, stop=FactStop("triggered", price))`.
  - In every other case (no red tag, two red tags, an unconfirmed red tag, or a red tag that does not parse), return the elements unchanged.
  - Never add or remove a gap, and read no other colour.

  **Pending change.** Let `pending change` through the class gate beside `ENTRY_CLASSES` and `add-on`. It follows the entry-class path:
  - the entry group is `elements.entry_colour`;
  - the green group is read unless `entry_only` is set, which never happens for a pending change;
  - the levels are `Level("entry", …)` and `Level("take", …)`, in the existing order;
  - the `levels` gap is removed only when both groups settle.

  **Stop step.** The stop step now runs only when the filled elements list a `stop` gap. Change it to run in two cases: the fact is a pending change (which has no gap), or the fact is an entry class that lists a `stop` gap.
  - An add-on still never reads a stop.
  - For a pending change, when `_triggered_stop` returns a stop, set `stop` with `replace`. There is no gap to remove.
  - When `_triggered_stop` returns `None`, leave `stop` as `None` and add no gap.
  - Entry-class behaviour does not change.

  **Docstrings.**
  - Update the module docstring and the `fill` docstring in `chart.py`, in present tense: a pending change reads its entry and take groups like an announcement, and takes the loss-side stop once its levels settle, never listing a stop gap. A breakeven suppression takes only the one confirmed red tag, with no side test.
  - In `reading.py`, change only the module docstring. It currently says `read` fills "the chart elements of an announcement fact". Change that to "the chart elements of a tag-referenced fact".

### Tests

- [ ] **Add `tests/test_profile_chart_changes.py`** (depends on Extend `fill`)
  Files: `tests/test_profile_chart_changes.py`

  Copy these helpers from `tests/test_profile_chart_colours.py`:
  - the `sample` fixture over `ChatExport_2026-11-02_sample`;
  - `hand_built`, `pinned`, `tag`, `chart`, `only_fact`, `entry`;
  - the RGB constants and `LEVELS_GAP`.

  Add a `take(price)` helper that builds `Level("take", Decimal(price), None, None)`. Run `PROFILE.interpret(obs, evidence)` over hand-built `ChartEvidence`. Each test carries a comment citing the ruling it pins (`O8 — Prices` and/or `O24 — how far the chart arbitrates level counts`).

  The cases:

  1. **8701, levels and stop.** Use the sample text with confirmed purple `0.005999`, green `0.008570` and red `0.003475`. Expect:
     - `levels == (entry("0.005999"), take("0.008570"))`;
     - `stop == FactStop("triggered", Decimal("0.003475"))`;
     - `gaps == ()`.
  2. **8701, unconfirmed green.** Use the same tags with the green unconfirmed. Expect `gaps == (LEVELS_GAP,)`, `levels == ()` and `stop is None`.
  3. **Cyan pending change.** Use `hand_built(pinned("поменял отложку по голубым линиям"))` on long tag `#vet_l_5` with these tags, all confirmed:
     - cyan `1.20` and `1.10`;
     - a purple `1.50` from an earlier deal;
     - green `1.80` and `2.00`;
     - red `1.00`.

     Expect:
     - `levels == (entry("1.20"), entry("1.10"), take("1.80"), take("2.00"))` (cyan descending, green ascending, purple not read);
     - `stop == FactStop("triggered", Decimal("1.00"))` (below the cyan entries);
     - `gaps == ()`.
  4. **Short pending change.** Use `hand_built(pinned("поменял отложку", tag="#vet_s_5"))` with confirmed purple `1.10` and `1.20` and confirmed green `0.90` and `0.80`, so `levels == (entry("1.10"), entry("1.20"), take("0.90"), take("0.80"))` in both sub-cases:
     - red `1.30` (above the entries) gives `stop == FactStop("triggered", Decimal("1.30"))` and `gaps == ()`;
     - red `1.00` (below the entries) gives `stop is None`, no `stop` gap, the same full `levels` tuple and `gaps == ()`.
  5. **9227, the suppression stop.** Use the sample text and select the `breakeven suppression` fact.
     - One confirmed red `715.10` gives `stop == FactStop("triggered", Decimal("715.10"))`.
     - Two confirmed red tags give `stop is None`.
     - A chart with only a green tag gives `stop is None`.
     - In all three, the suppression lists no `stop` gap and no gaps at all.
     - With the one-red chart, the `partial take` fact of 9227 equals its evidence-free interpretation, which shows it is not filled.
  6. **8768 and 8774, no colour named.** Parametrize both, with sample text over a chart of confirmed cyan tags only. Each keeps `gaps == (LEVELS_GAP,)`, `levels == ()` and `stop is None`.

- [ ] **Run the gates** (depends on Add `tests/test_profile_chart_changes.py`)
  Files: none
  Run `uv run pyright`, `uv run ruff check .` and `uv run pytest`. The calls in `tests/test_profile_pendings.py` and `tests/test_profile_stops.py` pass no evidence, so `fill` returns early on `evidence is None` and those tests must still pass unchanged. The existing tests in `test_profile_chart_entries.py` and `test_profile_chart_colours.py` must also still pass.