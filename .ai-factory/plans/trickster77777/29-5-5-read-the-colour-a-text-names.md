# Plan: 5.5 — Read the colour a text names

## Context
Right now the chart fill always reads the purple tags as entry levels and always asks the green tags for takes, and it never fills an add-on. This task makes the fill follow the text. «по голубым линиям» and «по желтым линиям» choose which colour's tags are the entry levels. «без тейка» means the deal has entry levels only. An `add-on` gets its entry levels the same way, never gets a stop and never reads a red tag. Ground truth: `profiles/traders_team/chart.py`, `table.py` and `rows/announcements.py` at 48add3d. The governing spec is `docs/workloads/telegram-signals.md` § "Class and role" and the text-grammar rows «без тейка», «по голубым линиям» and «по желтым линиям». The task spec is `.ai-factory/specs/trickster77777/0036-read-the-colour-a-text-names.md`. Rulings: O17 and O18 in `reference/telegram-signals/owner-answers.md`.

Assumption, where the task spec is silent: an `add-on` is always filled as entry-only, whether or not it carries «без тейка». The «без тейка» row sets `entry_only` only on facts of an entry class. Pending changes get `entry_colour` from the colour rows, but filling them belongs to 5.6, so this task does not fill them.

## Settings
- Testing: yes (the task names `tests/test_profile_chart_colours.py`)
- Logging: none
- Docs: no

## Tasks

### Elements and rows

- [ ] **Give `Elements` an entry colour and an entry-only flag**
  Files: `src/analyst/profiles/traders_team/table.py`
  - Add a type alias `EntryColour = Literal["purple", "cyan", "yellow"]` next to `RowRole` and `RowReference`. Keep it in `table.py` because `chart.py` imports `table`, not the other way round.
  - Append two fields to the `Elements` dataclass after `timeframe`, with defaults so existing constructors are untouched:
    - `entry_colour: EntryColour = "purple"`
    - `entry_only: bool = False`
  - Add a short comment on each field: the colour whose tags are the entry levels, and that the deal states entry levels only.
  - `with_gap`, `without_gap` and `dataclasses.replace` need no change.

- [ ] **Make the colour rows and «без тейка» record their meaning** (depends on the `Elements` task)
  Files: `src/analyst/profiles/traders_team/rows/announcements.py`
  - Replace the single `_by_colour` with two effects, `_by_cyan` and `_by_yellow`, or one factory `_by_colour(colour: EntryColour)` that returns an effect. Use them on the «по голубым линиям» and «по желтым линиям» rows.
  - The effect sets `entry_colour` on a fact whose class is in `(*ENTRY_CLASSES, "add-on", "pending change")`. Mirror the class tuple `_size` already uses.
  - On an `add-on` it also keeps setting `execution_kind="limit"`. Any other class is returned unchanged.
  - `_without_take` sets `entry_only=True` when `action_class in ENTRY_CLASSES`; otherwise it returns the elements unchanged.
  - Keep the rows' order and wording exactly as they are.

### Fill

- [ ] **Read the named colour, skip takes when entry-only, and fill add-ons** (depends on both tasks above)
  Files: `src/analyst/profiles/traders_team/chart.py`
  Restructure `fill`:
  - Change the class guard: proceed when `action_class in ENTRY_CLASSES` or `action_class == "add-on"`.
  - Keep the existing early returns unchanged: no evidence, no tags, more than one axis, no `levels` gap.
  - Entry group: `entries = settled_prices(evidence.tags, elements.entry_colour)`.
    - `settled_prices` already filters by colour class.
    - So purple tags are ignored when the colour is cyan or yellow, and an unconfirmed purple tag next to them blocks nothing.
    - An unconfirmed tag of the named colour still leaves the group unsettled.
    - Return unchanged when `entries is None`.
  - Entry-only: `entry_only = elements.entry_only or elements.action_class == "add-on"`.
    - When entry-only, `takes = ()` and the green tags are never read.
    - Otherwise use `settled_prices(..., "green")` as today, returning unchanged when it is `None`.
  - Build the levels as today: entries sorted from the current price outward (descending for a long), then takes. Clear the `levels` gap.
  - For an `add-on`, return the filled elements before any stop logic, so a red tag is never read and no stop or stop gap is introduced.
  - For entry classes the stop rule is unchanged: it runs only when a `stop` gap is listed, and `_triggered_stop` uses the loss side of the entry prices.
  - Update the module docstring to say:
    - the entry group is read from the colour the text names, and purple when it names none;
    - an entry-only fact and an add-on do not read the green tags;
    - an add-on takes entry levels only and never a stop.
  - Update the docstring of `fill` to match.

### Tests

- [ ] **Pin the colour and entry-only fill** (depends on the fill task)
  Files: `tests/test_profile_chart_colours.py` (new)
  Follow the helpers and style of `tests/test_profile_chart_entries.py`:
  - the module-scoped `sample` fixture over `ChatExport_2026-11-02_sample`;
  - the `hand_built`, `pinned`, `only_fact`, `tag`, `chart`, `entry` and `take` helpers;
  - `LEVELS_GAP` and `STOP_GAP` built from `CHART_NOT_SETTLED`;
  - colour constants `PURPLE (242, 2, 251)`, `GREEN (13, 252, 4)` and `RED (251, 18, 3)`, plus `CYAN = (3, 187, 211)` and `YELLOW = (253, 235, 62)` from `tests/test_profile_palette.py`.

  Each test starts with a comment citing its ruling: `# O18 — the blue zone of message 8779` and/or `# O17 — entry resends and execution_type`. The cases:
  1. **8742** (`sample[8742]`, a long deferred entry with «по голубым линиям, без тейка»), evidence: confirmed cyan tags `84090.0` and `71560.0`, no red tag.
     - `levels == (entry("84090.0"), entry("71560.0"))`, no `take` level
     - `stop is None`
     - `gaps == (STOP_GAP,)`
  2. **8779** (`sample[8779]`, an add-on), evidence: confirmed cyan tags `706.70` and `510.80`, a stale purple tag `950.80` and a stale confirmed red tag `715.10`. Add an extra unconfirmed purple tag in the same or a second test, to pin that it blocks nothing.
     - `levels == (entry("706.70"), entry("510.80"))`
     - `stop is None`
     - `gaps == ()`
     - `execution_kind == "limit"`
  3. **8804** (`sample[8804]`, a yellow add-on), evidence: confirmed yellow tags `64330.0` and `50890.0` plus stale confirmed cyan tags.
     - `levels == (entry("64330.0"), entry("50890.0"))`
     - `gaps == ()`
  4. **8769** (`sample[8769]`, «без тейка» with no colour), evidence: a confirmed purple tag `106.80`, a confirmed red tag `72.80` and an unconfirmed green tag.
     - `levels == (entry("106.80"),)`
     - `stop == FactStop("triggered", Decimal("72.80"))`
     - `gaps == ()`
  5. **No colour named**: a hand-built `pinned("Отложка")` over a chart holding only confirmed cyan tags (plus green and red) keeps `LEVELS_GAP` and `STOP_GAP`.
  6. **Cyan named, group unsettled**: a hand-built `pinned("Отложка по голубым линиям, без тейка")` over a chart with one confirmed and one unconfirmed cyan tag (plus a confirmed purple tag) keeps `LEVELS_GAP` and has no levels.

  Run `uv run pytest`, `uv run pyright` and `uv run ruff check .`. Existing tests must still pass unchanged: `test_profile_entries.py`, `test_profile_pendings.py`, `test_profile_oracle.py` and `test_profile_chart_entries.py` all exercise 8742, 8769, 8779 and 8804 without evidence, so their output must not change.