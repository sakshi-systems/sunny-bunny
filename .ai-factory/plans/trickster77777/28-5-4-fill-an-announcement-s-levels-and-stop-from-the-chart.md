# Plan: Fill an announcement's levels and stop from the chart

## Context
Give `deferred entry`, `market entry` and `entry` facts their entry levels, take levels and triggered stop from chart evidence. A new `profiles/traders_team/chart.py` holds `fill`, and `read` applies it after the qualifiers. A fact keeps every chart gap unless the groups it reads are settled. The rules come from the task spec (`0035`), the **Fill rules** under **Shared pins** in `0034`, and the docs [First channel chart grammar](docs/workloads/telegram-signals.md#first-channel-chart-grammar) (Class and role, Levels from the chart, The stop, Several charts).

Assumptions:
- A tag counts toward a settled group only when `confirmed` is true and `parse_price(text)` is not `None`. The pin says `confirmed` implies the text parses. Hand-built evidence can still mark an unparseable tag as confirmed, and the spec's case "a purple group that holds a tag whose text does not parse leaves both gaps" must hold either way.
- Entry and take levels are ordered by price, as the pin states. `y` is not used.

## Settings
- Testing: yes (the task spec requires `tests/test_profile_chart_entries.py`)
- Logging: none
- Docs: no

## Tasks

### Fill module

- [ ] **Create `chart.py` with `fill` for the entry classes**
  Files: `src/analyst/profiles/traders_team/chart.py`
  Add `fill(elements: Elements, direction: Direction, evidence: ChartEvidence | None) -> Elements`. The module docstring says what the fill does, in present tense, with no plan or spec references (follow the style of `palette.py` and `reading.py`). Imports: `Elements`, `without_gap` from `.table`; `colour_class`, `ColourClass` from `.palette`; `ChartEvidence`, `PriceTag`, `parse_price`, `Direction`, `Level`, `ENTRY_CLASSES` from `analyst.domain.signals`; `FactStop` from `analyst.domain.channel`. Behaviour:
  - **Return `elements` unchanged when:**
    - `elements.action_class not in ENTRY_CLASSES`; or
    - `evidence is None`, or `evidence.tags` is empty, or the tags hold more than one distinct `axis` (`len({tag.axis for tag in evidence.tags}) > 1`); or
    - the fact lists no gap with `element == "levels"`.

    Do not fill the stop on its own in any of these cases.
  - **Groups.** Group tags by `colour_class(tag.colour)` and ignore tags whose class is `None`. Cyan and yellow groups are not read in this task (the colour qualifiers land in 0036). Write a private helper (e.g. `_settled_prices(tags) -> tuple[Decimal, ...] | None`). It returns `None` when the group is empty or any tag in it is unconfirmed or has unparseable text. Otherwise it returns the parsed prices. One unconfirmed tag makes the whole group unsettled, whatever the other tags.
  - **Levels.** If either the purple or the green group is unsettled, return `elements` unchanged, so both gaps stay. Otherwise, build `levels` as the entry levels followed by the take levels, each `Level(role, price, None, None)`:
    - Entry levels (`"entry"`, from purple) sort from the current price outward: descending for a `long`, ascending for a `short`.
    - Take levels (`"take"`, from green) sort from the entry outward: ascending for a `long`, descending for a `short`.

    Set `levels` with `dataclasses.replace`, then remove the `levels` gap with `without_gap`. The other gaps (`action class`, `execution kind`) keep their order. Never touch `execution_kind`, `size` or `timeframe`.
  - **Stop.** Fill it only after the levels above, and only if the fact lists a `stop` gap. The red group must hold exactly one tag, and that tag must be confirmed with a parseable price. The price must lie on the loss side: for a `long`, strictly below the lowest entry price; for a `short`, strictly above the highest. If so, set `stop=FactStop("triggered", price)` and remove the `stop` gap. In every other case (two red tags, an unconfirmed tag, the wrong side, no red tag), leave the `stop` gap and `stop` as they are, with the levels still filled.
  - Keep the group reader a single helper that later tasks (5.5–5.7) can reuse. The spec warns that "a rule that reads the tags apart from `fill` forks the group rule".

### Wiring

- [ ] **Apply `fill` in `read` after the qualifiers** (depends on Create `chart.py`)
  Files: `src/analyst/profiles/traders_team/reading.py`
  In `read`, after the loop that applies each `qualifier.row.effect` and before the `Fact` is built, call `elements = fill(elements, reference.direction, evidence)` when `reference` (from `key`) is a `TagReference`. A `ReplyReference` or `BulkReference` is left alone. Import `fill` from `.chart`. Each fact gets the same evidence. Update the docstrings of the module and of `read` so they say chart evidence fills the chart elements. `profile.py` already passes `evidence` through, so it needs no change, and `accounted` is untouched.

### Tests

- [ ] **Add `tests/test_profile_chart_entries.py`** (depends on Apply `fill`)
  Files: `tests/test_profile_chart_entries.py`
  Follow the fixtures and style of `tests/test_profile_entries.py` and `tests/test_profile_palette.py`:
  - a module-scoped `sample` fixture over `SavedExportReader(SAMPLE)`;
  - `PROFILE = TradersTeamProfile()`;
  - an `only_fact` helper;
  - `hand_built`/`pinned` helpers for hand-built messages, with `Content(text, None)`.

  Build evidence with small helpers, e.g. `tag(rgb, text, confirmed=True, axis=0, y=…)` using the class centres from the palette tests: purple (242, 2, 251), green (13, 252, 4), red (251, 18, 3), salmon (223, 102, 101), muted green (105, 168, 79), and an unmapped colour such as white. Each test opens with a comment citing its ruling, `# O8 — Prices` or `# O18 — the blue zone of message 8779`. Gap expectations use `Uncertainty(..., CHART_NOT_SETTLED)` and the other gap constants from `gaps.py`. Cases, as the spec lists them:
  - **8700 (long `deferred entry`):** purple 0.006244, green 0.008815 and red 0.003720 give `levels == (Level("entry", 0.006244, None, None), Level("take", 0.008815, None, None))` and `stop == FactStop("triggered", Decimal("0.003720"))`. Both gaps are removed and `execution_kind == "limit"` is unchanged. The same message with the red tag at 0.007 keeps the `stop` gap with `stop is None`, and the levels are filled.
  - **8808 (hedge-short `entry`, short):** purple 26.420, green 21.170 and 16.611, red 36.210 give the entry 26.420, then the takes 21.170 and 16.611, and the stop 36.210. The gaps on `action class` and `execution kind` stay, with their reasons.
  - **8720 (`market entry`):** fills like 8700.
  - **Ordering:**
    - For a long, two purple tags make the entry levels descend and two green tags make the takes ascend.
    - For a short (a hand-built `pinned(..., tag="#vet_s_5")` with the «Отложка» wording or a hedge-short), two purple tags make the entries ascend and two green tags make the takes descend.
  - **Stop failures:** two red tags, or one unconfirmed red tag, leave the `stop` gap. The same chart with the green group unsettled (empty, or holding an unconfirmed tag) leaves both gaps.
  - **Unsettled groups:** a green group holding one unconfirmed tag beside confirmed ones leaves both gaps. So does a purple group holding a tag whose text does not parse (e.g. «8.2a»).
  - **Ignored colours:** adding a salmon tag, a muted green tag or a no-class tag to a chart changes nothing. Check both that the fill is unchanged and that such a tag alone does not settle a group.
  - **No usable evidence:** evidence on two axes, `ChartEvidence(())` and `None` each leave every gap. Also, `PROFILE.interpret(obs, evidence) == PROFILE.interpret(obs)` for a sample message with facts (e.g. 8700) when no group settles.

  Run `uv run pytest`, `uv run pyright` and `uv run ruff check .`. The existing tests (`test_profile_entries.py`, `test_profile_palette.py`, `test_profile_vocabulary.py`) must stay green. They call `interpret(observation)` with no evidence, so the fill does not act on them.