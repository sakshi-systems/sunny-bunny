`fill` now fills a pending change and a breakeven suppression, and the new test file passes. `uv run pyright`, `uv run ruff check .` and `uv run pytest` are all clean (533 passed). `ruff format --check` would reformat 35 files, but I didn't run the formatter and the gates don't use it.

**`chart.py`**
- **Suppression:** it is handled before the levels-gap check. One confirmed red tag becomes `FactStop("triggered", price)` with no side test. Zero or two red tags, an unconfirmed red tag, or a red tag that doesn't parse leave the elements unchanged. It never adds or removes a gap.
- **Pending change:** it passes the class gate and follows the entry-class path. The entry group is `entry_colour`, the green group supplies the takes, and the `levels` gap is removed only when both settle.
- **Stop step:** it now runs for a pending change, or for an entry class that lists a `stop` gap. A pending change sets `stop` with `replace` and removes no gap. When no stop is found, it leaves `stop` as `None` and adds no gap.
- **Add-on and entry classes:** an add-on still returns before any stop is read, and entry-class behaviour is unchanged.
- **Docstrings:** I updated the module and `fill` docstrings in present tense.

**`reading.py`:** the module docstring now says "tag-referenced fact" in place of "announcement fact".

**`tests/test_profile_chart_changes.py`** is new and covers all six plan cases, each commented with the ruling it pins. The short-pending-change and suppression cases are parametrized.

There were no deviations from the plan.