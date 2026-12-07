# Plan: Declare the chart evidence and map its colours

## Context
This adds the chart evidence types, meaning the colours and price tags read from a chart, plus `parse_price`, to `domain/signals`. It gives the profile's `interpret` and `read` an optional evidence parameter that nothing uses yet, and adds the traders_team palette that maps a colour to one of five level classes. The task spec `.ai-factory/specs/trickster77777/0034-declare-the-chart-evidence-and-map-its-colours.md` (§ "After") is the only source for every value below: fields, regex shape and HSV bounds. A call without evidence must behave exactly as it does today.

## Settings
- Testing: yes (the task names `tests/test_profile_palette.py`)
- Logging: none
- Docs: no

## Tasks

### Evidence types

- [ ] **Add `domain/signals/evidence.py`**
  Files: `src/analyst/domain/signals/evidence.py`, `src/analyst/domain/signals/__init__.py`
  - Import only from the standard library (`dataclasses`, `decimal`, `re`).
    - It must not import `domain/channel`, because `facts.py` there imports `domain/signals`.
    - Use the `@dataclass(frozen=True, slots=True)` style already used in `results.py`.
  - `Colour(red: int, green: int, blue: int)`: each channel is 0–255 (the median RGB of the tag's fill pixels).
  - `PriceTag(colour: Colour, text: str, y: float, axis: int, confirmed: bool)`. It has no price field and no class field.
  - `ChartEvidence(tags: tuple[PriceTag, ...])`. The tags are ordered by `(axis, y)`. A read that finds no tags is `ChartEvidence(())`.
  - `parse_price(text: str) -> Decimal | None` uses `re.fullmatch(r"\d[\d,]*(?:\.\d+)?|\.\d+", text)`.
    - On a match it removes the commas and returns the `Decimal`.
    - Anything else returns `None`. That covers the empty string, spaces, colons, letters and a second dot.
    - Commas are thousands separators, so «1,2» → 12.
  - Spec tension: the spec's prose says "at most one dot and digits", which could also accept «5.». Its test cases never use that form.
    - Require digits after the dot.
    - Write a code comment that describes this behaviour without citing the plan.
  - Docstrings describe what the code does and never cite the plan layer.
  - In `__init__.py`, re-export `Colour`, `PriceTag`, `ChartEvidence` and `parse_price` using the existing `from .evidence import X as X` style. Keep isort order, which puts `parse_price` after the classes.

### Signature

- [ ] **Thread the optional evidence parameter** (depends on Add `domain/signals/evidence.py`)
  Files: `src/analyst/ports/profile.py`, `src/analyst/profiles/traders_team/profile.py`, `src/analyst/profiles/traders_team/reading.py`
  - **Port:** change the signature to `ChannelProfileProtocol.interpret(self, observation: MessageObservation, evidence: ChartEvidence | None = None) -> tuple[Fact, ...] | Outcome`.
    - Extend the existing import to `from analyst.domain.signals import ChartEvidence, Outcome`.
  - **Profile:** give `TradersTeamProfile.interpret` the same signature with the same `= None` default. The Protocol's default and the class's default must be identical.
    - Import `ChartEvidence` in `profile.py` too.
    - Forward the parameter as `read(observation, evidence)`, and leave everything else unchanged.
  - **Reading:** the new signature is `read(observation: MessageObservation, evidence: ChartEvidence | None = None) -> tuple[Fact, ...]`.
    - Change the existing line `from analyst.domain.signals import ENTRY_CLASSES` to `from analyst.domain.signals import ENTRY_CLASSES, ChartEvidence`, in the order ruff's isort settles on.
    - The body does not use `evidence` yet.
    - `accounted(observation)` keeps its parameter.
  - **Existing callers stay valid as they are:**
    - `read(sample[...])` in `tests/test_profile_carried_tag.py` and `tests/test_profile_stops.py`;
    - `.interpret(obs)` in `tests/test_profile_vocabulary.py`, `tests/test_profile_stops.py` and `tests/test_profile_outcomes.py`.
  - The ruff selection (`E4, E7, E9, F, I`) doesn't flag unused arguments, and strict pyright doesn't report unused parameters, so no `del` or suppression is needed.

### Palette

- [ ] **Add `profiles/traders_team/palette.py`** (depends on Add `domain/signals/evidence.py`)
  Files: `src/analyst/profiles/traders_team/palette.py`
  - Define `ColourClass = Literal["purple", "green", "red", "cyan", "yellow"]` and `colour_class(colour: Colour) -> ColourClass | None`. Import `Colour` from `analyst.domain.signals`.
  - Compute `colorsys.rgb_to_hsv(red/255, green/255, blue/255)` and take the hue in degrees (`h * 360`).
  - Check the spec's palette table. Every bound is inclusive:

    | Class | Hue | Saturation | Value |
    |---|---|---|---|
    | purple | 285–330 | ≥ 0.8 | ≥ 0.85 |
    | green | 90–150 | ≥ 0.8 | ≥ 0.85 |
    | red | ≤ 12 or ≥ 350 | ≥ 0.8 | ≥ 0.85 |
    | cyan | 175–205 | ≥ 0.8 | ≥ 0.5 |
    | yellow | 50–65 | ≥ 0.6 | ≥ 0.9 |

  - Return the first class that matches, or `None` if none does. The hue ranges don't overlap.
  - Keep every bound in one module-level table so each number has a single place in the code.
    - Each row holds the class, its hue interval or intervals, the minimum saturation and the minimum value.
    - Red has two hue intervals: 0–12 and 350–360.

### Tests

- [ ] **Write `tests/test_profile_palette.py`** (depends on all above)
  Files: `tests/test_profile_palette.py`
  Each test cites the ruling it pins in the existing comment style (`# O8 — Prices: …` for `parse_price`, from owner-answers). Comments must not reference the plan layer or `.ai-factory/` paths.
  - **Class centres:** (242,2,251) → purple, (13,252,4) → green, (251,18,3) → red, (3,187,211) → cyan, (253,235,62) → yellow.
  - **No class:** salmon (223,102,101), muted green (105,168,79), pale green (150,254,130), white (255,255,255) and black (0,0,0) all → `None`.
  - **Bounds:** for every bound of every range, test two colours. These are the bounds from the table, not class centres:
    - hue: purple 285 and 330, green 90 and 150, red 12 and 350, cyan 175 and 205, yellow 50 and 65;
    - each class's minimum saturation;
    - each class's minimum value.

    For each bound:
    - "On the bound" means the nearest integer colour whose computed value is on or inside the bound. That colour maps to the class.
    - "Just beyond" means the nearest integer colour whose computed value falls outside the bound. That colour maps to `None`.
    - Change only the coordinate under test, and keep the other two well inside their ranges.

    Float rounding makes exact-looking hits fragile. `(255, 51, 0)` is hue 12 in exact arithmetic but computes to `11.999999999999996`. To guard against this:
    - In each case, assert the colour's computed `colorsys` HSV coordinate is on the intended side of the bound, then assert the class.
    - Parametrize the cases.

    Worked examples:
    - red's upper hue bound: `(255, 51, 0)` → hue ≈ 11.999…, `"red"`; `(255, 52, 0)` → `None`;
    - value 0.85, for purple, green and red: max channel 217 is inside and 216 is outside;
    - value 0.9, for yellow: 230 is inside and 229 is outside;
    - saturation 0.8: max 255 with min 51 gives exactly 0.8, inside; min 52 is outside.
  - **`parse_price`:**
    - «77,690.0» → `Decimal("77690.0")`, «.5» → `Decimal("0.5")`, «0.5644» → `Decimal("0.5644")`, «2,045.00» → `Decimal("2045.00")`.
    - «40 000», «12:34», «», «1.2.3» and «8.2a» → `None`.
  - **Unchanged without evidence:**
    - Load the sample export with the same `SAMPLE` path and `SavedExportReader(SAMPLE)` module fixture as `tests/test_profile_outcomes.py`.
    - For message 8700 (which yields facts) and message 8806 (which yields an outcome), assert that `interpret(obs, ChartEvidence(()))`, `interpret(obs, None)` and `interpret(obs)` are all equal.
    - Also assert that 8700 gives a non-empty tuple and 8806 gives an `Outcome`, so the test can't pass vacuously.
    - Make one call through a variable typed `ChannelProfileProtocol`, so the Protocol's signature is exercised too.
  - Run `uv run pyright`, `uv run ruff check .` and `uv run pytest`; all must pass.