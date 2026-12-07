I've declared `ChannelProfileProtocol` and added `TradersTeamProfile`. `interpret` now returns an `Outcome` for every message. `uv run pyright`, `uv run ruff check .` and `uv run pytest` all pass (171 tests).

- **Port:** `ports/profile.py` holds the Protocol, with `interpret` typed on `MessageObservation`. `ports/__init__.py` re-exports it ahead of the `.source` line.
- **Row and compiler:** `profiles/traders_team/table.py` holds `Row` and `compile_wording` as the plan describes. Rows compile when the module imports, so a typo in a slot name fails at load.
- **Rows and profile:**
  - `rows/outcomes.py` holds the three outcome rows, copied from the docs.
  - `profile.py` returns `no signal` / `voice message` for a voice message. Any other text-less message is `not processed` / `outside the vocabulary`.
  - For text, the first outcome row that matches a line gives its reason. Otherwise the message is `not processed` / `outside the vocabulary`.
- **Tests:** `tests/test_profile_outcomes.py` covers each case the plan lists, and each test cites its ruling (O4, O5, O10 or O11).

DEVIATION: plan said the test fixture follows `read_sample` / `SAMPLE` in `tests/test_saved_export_reader.py`; file showed `tests/` is not an importable package, so `from tests... import SAMPLE` fails; done: the new test file defines its own `SAMPLE` path and reads the export through `SavedExportReader`.

DEVIATION: plan said `reason` takes no default; I gave `Row.reason` the default `None` so non-outcome rows in later tasks don't have to pass it. `pattern` is still the `init=False` field set in `__post_init__`.

A separator run at the very start or end of a wording needs at least one separator in the text, following the plan's "one or more" literally. No current row has one, so it never fires today.