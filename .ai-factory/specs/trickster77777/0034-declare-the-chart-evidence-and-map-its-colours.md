# Declare the chart evidence and map its colours

## Now

*Give an unsettled chart element one reason* has landed ([0033](0033-give-an-unsettled-chart-element-one-reason.md)). `src/analyst/ports/profile.py` holds `ChannelProfileProtocol` with one method, `interpret(self, observation: MessageObservation) -> tuple[Fact, ...] | Outcome`, and `TradersTeamProfile.interpret` calls `read(observation)` and `accounted(observation)` of `reading.py`. `src/analyst/domain/signals/` holds `results.py` and re-exports its names as `X as X` from `__init__.py`; it cannot import `domain/channel`, whose `facts.py` imports it, and `Photo` lives in `domain/channel/observations.py`. No evidence type exists and no code maps a colour to a class.

[First channel chart grammar](../../../docs/workloads/telegram-signals.md#first-channel-chart-grammar) states what the evidence holds and how absence is spelled (Chart evidence), the colour classes (Colour classes), which class is which element (Class and role) and how the fill reads the tags (Levels from the chart, The last take, The stop, Several charts). [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) states the elements the chart supplies and the one gap reason, and [Observations](../../../docs/workloads/telegram-signals.md#observations) (Media) states the photo reference the adapter resolves.

## After

**Shared pins.** The specs of the later tasks of the phase link here for the evidence, the signature, the palette and the rules every fill shares.

- **Module.** `src/analyst/domain/signals/evidence.py` holds the evidence types and `parse_price`, importing the standard library only, and `domain/signals/__init__.py` re-exports `Colour`, `PriceTag`, `ChartEvidence` and `parse_price` as `X as X`. The types are frozen, slotted dataclasses.
- **Colour.** `Colour(red: int, green: int, blue: int)`, each channel 0 to 255: the median RGB of a tag's fill pixels.
- **Price tag.** `PriceTag(colour: Colour, text: str, y: float, axis: int, confirmed: bool)`.
  - `text` is the tag's first OCR line as read, as «77,690.0» is read.
  - `y` is the pixel row of the tag's centre, counted from the top of the image.
  - `axis` is the zero-based index of the price axis the tag stands on, counted from the left. The distinct values of `axis` among a chart's tags are its axes, so no field counts them: more than one distinct value is several charts.
  - `confirmed` is true only when `text` parses and the axis's fit confirms the tag by the rule of [0040](0040-confirm-tags-on-the-price-axis-and-read-a-photo.md).
  - A tag has no price field: its price is `parse_price(text)`, and no colour class is stored, because the class is the profile's reading.
- **Chart evidence.** `ChartEvidence(tags: tuple[PriceTag, ...])`, the tags of one read ordered by `(axis, y)`. A read that finds no tag is `ChartEvidence(())`. All the tags found on an axis are returned, the two current-price classes and the colours that map to no class among them; the profile ignores what it does not read.
- **Absence.** `None` is no evidence: none was obtained, a message with no photo and a photo that could not be read alike. The profile reads `None` and `ChartEvidence(())` as a chart that settles nothing.
- **Parsing.** `parse_price(text: str) -> Decimal | None` takes text that matches, from its first character to its last, a digit followed by digits and commas then at most one dot and digits, or a dot followed by digits; it removes the commas and returns the `Decimal`. Text with a space, a colon, a letter or a second dot, and the empty text, give `None`. The adapter uses it for the fit and the profile for the price. A comma written as a decimal point reads wrongly («1,2» is 12): the charts use commas as thousands separators.
- **Signature.** `ChannelProfileProtocol.interpret(self, observation: MessageObservation, evidence: ChartEvidence | None = None) -> tuple[Fact, ...] | Outcome`, the same signature on `TradersTeamProfile.interpret`, and `read(observation, evidence=None)` in `reading.py`; `ports/profile.py` imports `ChartEvidence` from `analyst.domain.signals`. `accounted(observation)` keeps its parameter. The parameter is unused until [0035](0035-fill-an-announcements-levels-and-stop-from-the-chart.md).
- **Palette.** `colour_class(colour: Colour) -> ColourClass | None` in `src/analyst/profiles/traders_team/palette.py`, with `ColourClass = Literal["purple", "green", "red", "cyan", "yellow"]`, built on `colorsys.rgb_to_hsv` over the channels divided by 255, the hue taken in degrees; each bound is inclusive.

  | Class | Hue | Saturation | Value |
  |---|---|---|---|
  | purple | 285 to 330 | at least 0.8 | at least 0.85 |
  | green | 90 to 150 | at least 0.8 | at least 0.85 |
  | red | at most 12, or at least 350 | at least 0.8 | at least 0.85 |
  | cyan | 175 to 205 | at least 0.8 | at least 0.5 |
  | yellow | 50 to 65 | at least 0.6 | at least 0.9 |

  - Every other colour maps to `None`: the two current-price classes, the salmon (saturation about 0.53 to 0.67) and the muted green (about 0.48 to 0.56), the pale greens near (150, 254, 130) at saturation about 0.5, white and black.
  - Provenance: the docs state the principle (saturation and value tell a level from a current-price tag) and no number, so these ranges have this spec as their one home. They are the per-pixel masks the spike over the saved export set on the median colours of its tags, hue added to tell the five level classes apart. Checked on the whole export against the mean colours the palette-free detector measures: 1762 tag boxes agree with the class of the colour pass (green 525, current-price salmon 180, purple 447, red 317, current-price green 269, cyan 20, yellow 4), and the only disagreements are 7 boxes in which a take green is fused with a current-price muted green. A stricter variant (take green at saturation and value 0.9) made 138 take greens read as no class, so the bounds above are the ones that hold.
- **Fill rules.** `src/analyst/profiles/traders_team/chart.py`, created by [0035](0035-fill-an-announcements-levels-and-stop-from-the-chart.md), holds `fill(elements: Elements, direction: Direction, evidence: ChartEvidence | None) -> Elements`, and `read` applies it to a fact's elements after its qualifiers, where the fact is built. The later fill tasks add their rules to it.
  - `fill` changes only `levels`, `stop` and `gaps`, acts only on a fact whose reference is a tag reference (its `direction` is the tag's), and fills an element only where the fact lists a gap on it.
  - A tag's class is `colour_class(tag.colour)`; a tag with no class is ignored.
  - A **group** is the tags of one class. It is **settled** when it holds at least one tag and every tag of it is confirmed; a group with one unconfirmed tag, whatever its other tags, is unsettled. A confirmed tag's price is `parse_price(text)`.
  - A level a fill creates is `Level(role, price, None, None)`: its shares stay unstated and the engine splits them. A fill states entry levels first and take levels after them.
  - Entry levels are ordered from the current price outward: a long's descend, a short's ascend. Take levels are ordered from the entry outward: a long's ascend, a short's descend.
  - Evidence that is `None`, holds no tag or holds more than one distinct `axis` settles no element, and every gap stays.
  - The stop is `FactStop("triggered", price)` and comes only from the red group: the group holds exactly one tag and it is confirmed. Its price must lie on the loss side of the fact's own entry levels where the rule asks for a side: below the lowest entry level for a long, above the highest for a short.

**Tests.** `tests/test_profile_palette.py`, each citing the ruling it pins. The cases:

- `colour_class` maps the measured class centres to their class: (242, 2, 251) purple, (13, 252, 4) green, (251, 18, 3) red, (3, 187, 211) cyan, (253, 235, 62) yellow;
- it maps the salmon (223, 102, 101), the muted green (105, 168, 79), the pale green (150, 254, 130), white and black to `None`;
- it maps a colour on each bound of each range to its class and a colour just beyond the bound to `None`;
- `parse_price` reads «77,690.0», «.5», «0.5644» and «2,045.00» as 77690.0, 0.5, 0.5644 and 2045.00, and gives `None` for «40 000», «12:34», «», «1.2.3» and «8.2a»;
- `interpret(observation, evidence)` equals `interpret(observation)` for 8700, which yields facts, and for 8806, which yields an outcome, with `ChartEvidence(())` and with `None`.

**Rulings.**

- `### O8 — Prices`

In [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- The Protocol's default must equal the implementation's, or a call through the Protocol type and a call on the class read the same message two ways.
- A call with the observation alone stays valid: every test and every caller of `interpret(observation)` and `read(observation)` keeps its signature.
- An unused parameter passes the project's ruff selection and strict pyright.
- `domain/signals` cannot know `Fact` or `Photo`, so the evidence holds no deal, no photo identity and no provider name, and nothing in it refers to a fact.
- `PriceTag.y` has no consumer in the profile; it is there because the docs list a tag's position among what the evidence holds.
- The class of a tag needs its hue besides its saturation and value: the docs name the two and this table is where the hue is stated.
