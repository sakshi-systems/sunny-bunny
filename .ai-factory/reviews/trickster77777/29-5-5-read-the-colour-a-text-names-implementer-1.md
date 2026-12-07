The chart fill now reads the colour a text names, skips takes for entry-only deals, and fills add-ons. `uv run pytest` passes with 522 tests, including the existing profile tests unchanged. `uv run pyright` and `uv run ruff check .` are clean.

- **`table.py`:** `Elements` has two new defaulted fields, `entry_colour` (`purple` unless the text names one) and `entry_only`. `EntryColour` sits next to `RowRole`.
- **`rows/announcements.py`:**
  - The «по голубым линиям» and «по желтым линиям» rows set `entry_colour` on entry classes, add-ons and pending changes. An add-on still gets `execution_kind="limit"`.
  - «без тейка» sets `entry_only` on entry classes only.
  - Row order and wording are unchanged.
- **`chart.py`:** `fill` reads the entry group from `entry_colour`, so purple tags next to a named colour are ignored, even unconfirmed ones. Entry-only facts and add-ons never read the green tags. An add-on is returned before any stop logic, so it never reads a red tag. Entry classes keep the same stop rule. The module and `fill` docstrings are updated.
- **`tests/test_profile_chart_colours.py` (new):** seven tests cover the six planned cases. Case 2 is split in two: the base 8779 case, and one with an extra unconfirmed purple tag that blocks nothing.

An add-on is always filled as entry-only, whether or not it carries «без тейка». The plan stated this assumption, and I followed it. Pending changes get `entry_colour` but are not filled.

I didn't run `ruff format --check`, because it isn't one of the listed gates. It reports 34 files that would be reformatted, which I didn't look into.

No `DEVIATION` lines: the files matched the plan.