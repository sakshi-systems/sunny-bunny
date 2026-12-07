Writer: `a6c60a8d2f03019a1`, relieved 2026-12-07.

# Editor hand snapshot — Phase 5 decomposition (REPORT-ONLY round: `roadmap-decompose` run as an analysis)

Repo `/Users/Shared/sakshi-lab/testlab-sakshi`, branch `product/signal-engine`, HEAD f3255b5. Nothing was written in the repository and nothing committed, except this file. Predecessor snapshots: `13-phase-5-docs.md` (docs step, stale count, the three gap cases), `12-ocr-spike.md` (the spike: thresholds and figures), `11-phase-5-deepening.md`. The architect's decisions letter is `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/builder-01-phase-5-decisions.md` (items 1 to 11).

The coordinator took the decomposition ("your decomposition stands, with the reconciliation I'll hand to the writer"). A fresh hand writes the specs from this file. Everything the writer needs is below; the report is carried whole.

## Where things stand

- The decomposition is ten tasks, 5.1 to 5.10, under `### Phase 5` of `.ai-factory/roadmaps/trickster77777.md`. `---STOP---` now sits above the Phase 5 header and moves below 5.10, above the Phase 6 header. Specs are numbered 0032 to 0041 (0031 is the highest today) in `.ai-factory/specs/trickster77777/`. Task lines are appended to the roadmap with the `Spec:` tag; the orchestrator appends `[time]` after landing.
- No skeleton pass (reason below).
- Not resolved by inference, left to the coordinator: whether the take-green/current-price merge in the palette-free detector gets a split step or is stated as a limit in the docs (my recommendation: a stated limit, plus the 5.8 note); whether `opencv-python-headless` is declared directly; slow test selected by default or deselected (I chose included by default).
- What slips first: the figures of the spike (session scratchpad), the per-image counts I quote, the choice of median over mean colour.

## Style the specs follow (0019, 0020)

`# Title`, `## Now`, `## After` (with run-in **Shared pins**, **Tests**, **Rulings**), `## Contact`. A spec states what is true now, what must be true after and what breaks on contact; no check that the instruction was carried out; no position in a file; no fence around a neighbour; no number measuring the tree (counts rule); a decided number is written. Interface names: no Protocol is declared in Phase 5; dataclasses take plain names. Comments never cite the plan layer.

## Contract lines as drafted (all inside the 400–1000 range; counted with the engine's command: 5.1 684, 5.2 758, 5.3 812, 5.4 808, 5.5 717, 5.6 684, 5.7 731, 5.8 751, 5.9 732, 5.10 649)

- [ ] **5.1 — Cap Python and add the OCR dependencies** — `pyproject.toml` declares `requires-python = ">=3.12"` and no OCR library, no `.python-version` exists and `.venv` runs Python 3.15, outside the new cap. Set `requires-python = ">=3.12,<3.15"`, add `.python-version` holding `3.12`, declare `rapidocr`, `onnxruntime`, `Pillow` and `numpy` (`opencv-python-headless` comes with `rapidocr`), let `uv.lock` move and state the range in the README's setup line. Guards: no provider import in `src` yet. Gates `uv sync`, `uv run pyright`, `uv run ruff check .` and `uv run pytest` pass on 3.12. Spec: `.ai-factory/specs/trickster77777/0032-cap-python-and-add-the-ocr-dependencies.md`.

- [ ] **5.2 — Give an unsettled chart element one reason** — `profiles/traders_team/gaps.py` holds four reasons for a levels or stop gap (`LEVELS_ON_CHART`, `ENTRY_LEVELS_ON_CHART`, `COLOUR_LINES_ON_CHART`, `STOP_ON_CHART`), while Interpreted facts gives every such gap the one reason that the chart does not settle it. Replace them with one constant `CHART_NOT_SETTLED`, used by every row in `rows/` that lists a levels or stop gap; `_without_take` and `_by_colour` stop rewriting a reason and keep their other effect. The gap elements each row lists stay. Tests: `test_profile_entries.py`, `test_profile_takes.py` and `test_profile_pendings.py` read the constant. Spec: `.ai-factory/specs/trickster77777/0033-give-an-unsettled-chart-element-one-reason.md`.

- [ ] **5.3 — Declare the chart evidence and map its colours** — No evidence type exists and `interpret` takes the observation alone. Add frozen slotted `Colour`, `PriceTag` (`colour`, `text`, `y`, `axis`, `confirmed`), `ChartEvidence` (`status` read or failed, `tags`) and `parse_price` in `domain/signals/evidence.py`; give `ChannelProfileProtocol.interpret`, `TradersTeamProfile.interpret` and `read` a second parameter `evidence: ChartEvidence | None = None`, unused so far; add `colour_class` in `profiles/traders_team/palette.py`: purple, green, red, cyan or yellow by hue, saturation and value, else `None`. Guards: stdlib only; the call without evidence is unchanged. Tests: `tests/test_profile_palette.py`. Spec: `.ai-factory/specs/trickster77777/0034-declare-the-chart-evidence-and-map-its-colours.md`.

- [ ] **5.4 — Fill an announcement's levels and stop from the chart** — `market entry`, `deferred entry` and `entry` facts keep their levels and stop gaps whatever the evidence holds. In `profiles/traders_team/chart.py`, applied by `read` after the qualifiers: purple tags become entry levels ordered from the current price outward, green tags takes ordered from the entry outward, and the one red tag a triggered stop on the loss side of the entry levels. The levels gap clears only when both groups are settled, and the stop only with it. A doubtful tag of a class it reads, several axes, a failed read or no evidence leave every gap. Tests: `tests/test_profile_chart_entries.py` on hand-built evidence. Spec: `.ai-factory/specs/trickster77777/0035-fill-an-announcements-levels-and-stop-from-the-chart.md`.

- [ ] **5.5 — Read the colour a text names** — «по голубым линиям», «по желтым линиям» and «без тейка» change nothing about which tags the chart supplies: the fill reads purple whatever the text names. Give `Elements` an `entry_colour` (purple, cyan or yellow) set by the two colour rows and an `entry_only` flag set by «без тейка», read by `chart.py`: the named colour's tags are the entry levels and the purple tags are not read; with `entry_only` the green tags are not read and the levels gap clears on the entry levels. An `add-on` fills its entry levels the same way, and gains no stop. Tests: `tests/test_profile_chart_colours.py`. Spec: `.ai-factory/specs/trickster77777/0036-read-the-colour-a-text-names.md`.

- [ ] **5.6 — Fill a pending change and a breakeven suppression** — A `pending change` keeps its levels gap and states no stop; a `breakeven suppression` states no stop. In `chart.py`, a pending change takes entry levels of role `entry` and take levels by the announcement rule of 5.4, and a triggered stop by the loss-side rule once its levels are settled; a breakeven suppression takes the one confirmed red tag as a triggered stop with no side test. A red tag that fails leaves `stop` as `None` and lists no gap. Tests: `tests/test_profile_chart_changes.py` on hand-built evidence. Spec: `.ai-factory/specs/trickster77777/0037-fill-a-pending-change-and-a-breakeven-suppression.md`.

- [ ] **5.7 — Fill a take-level change from the chart** — A `take-level change` built from «разделил тейк пополам», «это разделил на 2 тейка», «выставил 2 равных тейка», «На остаток поднял тейк повыше» or «Последний ТП поднял повыше» keeps its levels gap. Give `Elements` a `last_take` flag set by the two «повыше» rows. In `chart.py`: a row of ⟨n⟩ levels fills only when the green class holds exactly ⟨n⟩ confirmed tags, priced in the order from the entry outward onto its levels; a `last_take` row takes the farthest green tag from the entry, whatever their number. Stated shares and bases stay. Tests: `tests/test_profile_chart_takes.py`. Spec: `.ai-factory/specs/trickster77777/0038-fill-a-take-level-change-from-the-chart.md`.

- [ ] **5.8 — Find the price tags of a chart image** — No extraction code exists. Add `adapters/ocr/tags.py`: from an RGB array, flat filled boxes found by shape alone (median blur, Sobel flatness, hole fill, size, aspect, fill ratio, contrasting text, not the background), each with the median colour of its fill pixels, and `read_tag_text`: the box's first OCR line by `RapidOCR`, built once, over a fill-distance crop at retried scales. Guards: no colour list in the module; a box whose text does not parse is kept with its text; the engine's output is narrowed once with a `cast`, no `type: ignore`. Tests: `tests/test_ocr_tags.py` on images drawn with Pillow. Spec: `.ai-factory/specs/trickster77777/0039-find-the-price-tags-of-a-chart-image.md`.

- [ ] **5.9 — Confirm tags on the price axis and read a photo** — Boxes are not yet evidence. Add `adapters/ocr/axis.py` (columns of aligned box edges, the tick strip's OCR, the consensus fit of price against position, the 4 px check with a stack's neighbour heights added) and `RapidOcrChartReader(root)` with `read(photo: Photo) -> ChartEvidence` in `adapters/ocr/reader.py`. A column is a price axis only when its strip reads at least three ticks; its boxes become `PriceTag`s, the rest are dropped; no fit confirms nothing. An unreadable image is `failed`; a missing file raises. Tests: `tests/test_ocr_reader.py` on drawn charts. Spec: `.ai-factory/specs/trickster77777/0040-confirm-tags-on-the-price-axis-and-read-a-photo.md`.

- [ ] **5.10 — Check the chart fill on the case images** — The oracle compares only what a fact states, so a fill that is missing or short passes. Extend `tests/profile_oracle.py` with a fill check: levels counted per role and a pending change's `entry` paired with the case's `placed entry`. Add `tests/test_chart_cases.py`, marked `slow` (registered in `pyproject.toml`, `--strict-markers`, selected by default): the real reader and `TradersTeamProfile` over every case image citing a chart reading, every fact filled except 8763, 8768, 8774, 8833 and 8936. Spec: `.ai-factory/specs/trickster77777/0041-check-the-chart-fill-on-the-case-images.md`.

## Why this cut, and the gate calls

- Order: 5.1 the dependencies and the Python range; 5.2 the gap-reason refactor (independent, kept apart so the four-file test change reverts alone); 5.3 the evidence types plus the colour mapping (testable apart, the profile's reading of colour is a silent-failure surface); 5.4 to 5.7 the fill rules, one behaviour slice each, all on hand-built evidence; 5.8 and 5.9 the adapter in two halves (find and read boxes; axis, fit, confirmation and the public `read`); 5.10 the real-image check. The profile tasks and the adapter tasks meet only through the 5.3 types, so the adapter could land before the fill tasks; the profile-first order was chosen so the oracle and the gate move with behaviour.
- 5.6 merges a pending change and a breakeven suppression. Strictly the atomicity gate would split them (the first half deploys without the second); I merged them because the suppression part is a few lines and has one case (9227) behind it. A razor cut or split is open.
- 5.2 split out of the fill work, 5.3 split from 5.4: either pair could merge; flagged as a judgment call.
- 5.8's tests are on drawn images, so OCR-dependent tests exist before the real images; 5.9 likewise on drawn charts. The real-image check is 5.10 only.
- **No skeleton.** The hazard test: lifecycle hazard together with async I/O or a stateful buffer. None. The one stateful object is the `RapidOCR` engine, built once and read-only at inference; the spike found its output byte-identical across runs (two full runs, same sha256). The shared type surface is three dataclasses and one function, pinned in 5.3. The silent-failure surfaces (palette, fill rules, detection merges) carry tests inside their own tasks.

## Governing doc sections per task (all in `docs/workloads/telegram-signals.md` unless stated)

- 5.1: Product boundary; README "Repository setup".
- 5.2: Interpreted facts (the gap paragraph); Result contract (Marks, Uncertainty); the table rows' Fact cells.
- 5.3: First channel chart grammar (Chart evidence, Colour classes); Interpreted facts; Observations (Media).
- 5.4: Chart grammar (Class and role, Levels from the chart, The stop, Several charts, Confirming a tag, Chart evidence); Interpreted facts.
- 5.5: Chart grammar (Class and role); text-grammar rows «по голубым линиям», «по желтым линиям», «без тейка»; Deal meaning (Entries and pendings).
- 5.6: Chart grammar (The stop, Levels from the chart); Deal meaning (Changes and cancels, Stops); rows «поменял отложку» and «Без БУ».
- 5.7: Chart grammar (Levels from the chart, The last take); Deal meaning (Takes); Interpreted facts (take-level change).
- 5.8: Product boundary; Chart grammar (Chart evidence, Colour classes); ARCHITECTURE Dependency Rules, Layer/Module Communication.
- 5.9: Chart grammar (Confirming a tag, Several charts, Chart evidence); Observations (Media); ARCHITECTURE What varies (Chart evidence).
- 5.10: the whole chart grammar; `docs/workloads/telegram-signals-case-set.md` ("What a case records", the curator chart reading flag); `docs/experiments.md` (reference inputs and expectations).
- Owner rulings by spec: O8 (prices on the chart), O18 (screenshot outranks text for the line count; 2 or 1 СП default), O17 (execution kind of a pending), O13a (a divided take), O24 (cancelling text outweighs the picture), N1 (OCR in Python inside the service).

## Spec outlines, with every pin

### 5.1 — Cap Python and add the OCR dependencies

- Now: `requires-python = ">=3.12"`; pyright `pythonVersion = "3.12"` and ruff `target-version = "py312"` are already 3.12; no `.python-version`; `.venv` is Python 3.15.2 (`pyvenv.cfg`); README setup says "Install Python 3.12+"; `uv.lock` header `requires-python = ">=3.12"`.
- After: `requires-python = ">=3.12,<3.15"`; `.python-version` holding `3.12`; dependencies in the existing major-capped style: `rapidocr>=3.10,<4`, `onnxruntime>=1.32,<2`, `Pillow>=13,<14`, `numpy>=2.5,<3` (the spike used rapidocr 3.10.0, onnxruntime 1.32.0, Pillow 13.0.0, numpy 2.5.5, opencv-python-headless 5.1.0.95); `uv.lock` moves; the README setup line names 3.12 to 3.14.
- Contact: `uv sync` rebuilds the 3.15 venv on 3.12 (3.12.16 is at `/opt/homebrew/bin/python3.12`). `rapidocr` 3.10.0 requires opencv-python-headless, numpy, Pillow, pyclipper, shapely, PyYAML, omegaconf and others, but not onnxruntime (declared separately); its models (PP-OCRv6 det and rec small, cls mobile) are inside the wheel, so nothing is downloaded at run time. If 5.8 imports `cv2`, that dependency is transitive; `Pillow` and `numpy` are also `rapidocr` requirements yet declared directly, so declaring `opencv-python-headless>=4.5` the same way is the consistent reading (the constraint says it "comes with rapidocr"; the call is the coordinator's). A hand's sandbox may lack network, so the first `uv sync` needs network. The wheel claim that `onnxruntime` tops out at Python 3.14 is from snapshot 11 and not verified by me; the contract line says only "outside the new cap".
- Verification: the gates pass on 3.12. The environment note: `uv python list` has 3.12.16 (homebrew), 3.14.10 (uv-managed) and 3.15.2 (homebrew).

### 5.2 — Give an unsettled chart element one reason

- Now: `gaps.py` holds `LEVELS_ON_CHART` ("the levels are on the chart"), `ENTRY_LEVELS_ON_CHART`, `COLOUR_LINES_ON_CHART`, `STOP_ON_CHART`, plus `ACTION_CLASS_NOT_STATED`, `EXECUTION_KIND_NOT_STATED`, `DEAL_NOT_NAMED`. Users: `rows/announcements.py` (`_deferred_entry`, `_market_entry`, `_hedge_short`, `_without_take`, `_by_colour`), `rows/pendings.py` (`_add_on`, `_pending_change`), `rows/takes.py` (`_remainder_take_on_chart`, `_divided_take_halves`, `_position_halves`); tests assert them in `tests/test_profile_entries.py`, `tests/test_profile_takes.py`, `tests/test_profile_pendings.py`; `tests/test_profile_oracle.py:286` writes the literal "the level is on the chart" (a test string, not a constant).
- After: one constant `CHART_NOT_SETTLED` (text: that the chart does not settle it), used by every row listing a levels or stop gap. The colour qualifier keeps its execution-kind effect on an add-on; `_by_colour` on an entry class and `_without_take` stop rewriting a reason (so `_without_take` is an identity effect until 5.5). The gap elements each row lists stay (levels, stop, action class, execution kind, deal).
- Contact: the engine merges gap reasons into the result's uncertainty (`_merge_uncertainty`), the oracle compares elements only, so no engine or oracle behaviour moves. The docs say one reason; the decisions letter item 8 says the same.

### 5.3 — Declare the chart evidence and map its colours

Shared pins for 5.4 to 5.7 live here.

- Now: `ports/profile.py` holds `ChannelProfileProtocol.interpret(self, observation: MessageObservation) -> tuple[Fact, ...] | Outcome`; `TradersTeamProfile.interpret` calls `read(observation)` and `accounted(observation)`; `domain/signals/__init__.py` re-exports with `X as X`; `domain/signals` cannot import `domain/channel` (facts.py imports signals), and `Photo` lives in `domain/channel/observations.py`.
- Evidence types in `domain/signals/evidence.py`, re-exported `X as X`, frozen and slotted:
  - `Colour(red: int, green: int, blue: int)`: ints 0 to 255, the median RGB of the tag's fill pixels.
  - `PriceTag(colour: Colour, text: str, y: float, axis: int, confirmed: bool)`:
    - `text`: the tag's first OCR line, as read ("77,690.0").
    - `y`: the pixel row of the tag's centre from the image top.
    - `axis`: the zero-based axis index from the left; the number of distinct values among the tags is the axis count, so there is no `axes` field (several charts means more than one distinct `axis`).
    - `confirmed`: true only when the text parses and the axis fit confirms the tag by the 4 px rule with the stack tolerance.
  - `ChartEvidence(status: Literal["read","failed"], tags: tuple[PriceTag, ...])`: `failed` carries no tags; tags ordered by `(axis, y)`; `read` can carry no tag.
  - `parse_price(text: str) -> Decimal | None`: remove commas (thousands separators on these charts), accept digits with at most one dot or a leading dot (the spike's regex `^\d[\d,]*\.?\d*$|^\.\d+$`), reject anything with a space, colon or letter, return `None` otherwise. One home: the adapter uses it for the fit and the profile for the price; there is no `price` field. A comma used as a decimal point reads wrongly ("1,2" is 12); the charts use commas as thousands separators, so this is a stated limit.
  - Not in the evidence: box size, confidence, photo identity, colour class, provider names, deal. All tags found on an axis are returned, including the two current-price classes and unmapped colours; the profile ignores them. `PriceTag.y` has no profile consumer; it is there because the docs list position (a razor cut).
  - Absence: `evidence=None` means none obtained (including a message with no photo); `failed` and `None` read alike in the profile.
- Signature: `interpret(self, observation, evidence: ChartEvidence | None = None)` on the Protocol and on `TradersTeamProfile`; `read(observation, evidence=None)`; `accounted(observation)` unchanged. `ChartEvidence` is imported in `ports/profile.py` from `analyst.domain.signals`.
- Palette in `profiles/traders_team/palette.py`, function `colour_class(colour: Colour) -> Literal["purple","green","red","cyan","yellow"] | None`, stdlib `colorsys.rgb_to_hsv` on rgb/255, hue in degrees, saturation and value 0 to 1:

| Class | Hue | Saturation | Value |
|---|---|---|---|
| purple | 285 to 330 | at least .8 | at least .85 |
| green | 90 to 150 | at least .8 | at least .85 |
| red | at most 12 or at least 350 | at least .8 | at least .85 |
| cyan | 175 to 205 | at least .8 | at least .5 |
| yellow | 50 to 65 | at least .6 | at least .9 |

  - Everything else is `None`: the two current-price classes (salmon, saturation .53 to .67; muted green, .48 to .56), the pale green outliers (about 132–175, 254, 128; saturation about .5), white and black. These ranges are the spike's per-pixel masks (`tags.class_masks`); the docs say only "saturation and value", not the numbers, so this spec is their one home.
  - Measured on the whole export with the free detector's mean colours: 1762 tag boxes agreed with the colour pass class (green 525, current-salmon 180, purple 447, red 317, current-green 269, cyan 20, yellow 4); the only disagreements were 7 merged boxes (green read as current-green). Applying the spike's `classify` (stricter: green needs saturation .9 and value .9) instead made 138 take greens read "other"; the mask thresholds above are the right ones.
- Tests (`tests/test_profile_palette.py`): `colour_class` on the spike's measured class centres: purple (242,2,251), lime (13,252,4), red (251,18,3), cyan (3,187,211), yellow (253,235,62) map to their class; salmon (223,102,101), muted green (105,168,79), pale green (150,254,130), white and black map to `None`; boundaries. `parse_price` on "77,690.0", ".5", "0.5644", "2,045.00", "40 000", "12:34", "" and "1.2.3". `interpret(obs, evidence)` equals `interpret(obs)` for the same message.
- Rulings: `### O8 — Prices`.
- Contact: the Protocol default must match the implementation's; an unused parameter is fine under the project's ruff rules (E4, E7, E9, F, I) and pyright strict; the 449 tests call `interpret(obs)` and `read(obs)` and stay valid.

### 5.4 — Fill an announcement's levels and stop from the chart

- Now: the announcement rows list gaps `levels` and `stop` (hedge-short also `action class`, `execution kind`); nothing reads evidence.
- Where: `profiles/traders_team/chart.py` takes the final `Elements`, the reference direction and the evidence and returns `Elements`; `read` applies it per fact after the qualifiers, where the fact is built (reading.py builds each `Fact` from `elements` at the end of `read`). It changes only `levels`, `stop` and `gaps`. It acts only on a `TagReference` fact (long/short from `TagReference.direction`) and only where the fact lists the gap.
- Level shapes: `Level("entry", price, None, None)` and `Level("take", price, None, None)` (shares stay unstated; the engine splits them: `_split_entries`, `_split_takes`); stop `FactStop("triggered", price)`. Entry levels are listed first, then takes.
- Ordering: entries from the current price outward, a long's descending and a short's ascending; takes from the entry outward, a long's ascending and a short's descending.
- Class and group: a tag's class is `colour_class(tag.colour)`; `None` is ignored. A group (entry = purple, take = green, stop = red) is settled when at least one tag of its class exists and every tag of the class is confirmed and parses. A class holding a tag that is not confirmed (including text that does not parse) is unsettled, even if other tags of it are confirmed.
- All or nothing: the `levels` gap clears only when the entry group and the take group are both settled; otherwise the fact keeps its gap and states no chart level. The stop clears only with the levels. (Docs: "the stop stays unsettled while their levels do".) Measured cost: of 172 announcements (spike colour pass, stack-aware status), 162 have a clean entry, take and one red; 4 have confirmed entry but a take class holding a doubtful tag with no confirmed take; 2 have no purple tag but a take; 1 has several charts; 1 has no confirmed tag of any class and every class doubtful; 2 are «без тейка» with no take (one with a red, one without; those fill by 5.5).
- Stop: the red group holds exactly one tag, confirmed; the price lies below the lowest entry level for a long, above the highest for a short. Else `stop` stays a gap.
- The whole chart stays a gap when the evidence is `None`, `failed`, has no tags, or has more than one distinct `axis`.
- Tests (`tests/test_profile_chart_entries.py`, hand-built evidence): a long and a short (8808's numbers: purple 26.420, greens 21.170 and 16.611, red 36.210 above), each of the three stop outcomes (loss side, wrong side, two reds), a doubtful class, an unmapped colour and a current-price colour ignored, two axes, `failed`, `None`, empty tags, the order rule for a short's entries (no case has a short with two entry levels).
- Rulings: O8, O18.
- Contact: the engine opens a deal from these levels; an `entry` fact with stated entry levels and takes gets shares from the engine. The profile never fills the execution kind. Any later row using the same machinery calls this module.

### 5.5 — Read the colour a text names

- Now: `_by_colour` (the rows «по голубым линиям» and «по желтым линиям») records no colour on `Elements`; after 5.2 it has no gap effect on an entry class and sets execution kind `limit` on an add-on; `_without_take` has no effect; the add-on gaps are `levels` only.
- After: `Elements.entry_colour: Literal["purple","cyan","yellow"] = "purple"` set by the two colour rows on any fact of their line whose class carries entry levels (entry classes, add-on, pending change); `Elements.entry_only: bool = False` set by «без тейка». The fill reads the named colour's tags as the entry group and does not read the purple tags; under `entry_only` the take group is not asked, the green tags are not read, and the levels gap clears on the entry group alone. An `add-on` fills entry levels only and gains no stop (an add-on's stop is not a chart element; 8779's red 715.10 is not read).
- Tests: the 8742 pattern (cyan, «без тейка», no red tag: levels filled, stop stays a gap), the 8779 pattern (cyan add-on beside a stale purple and a stale red: only the two cyans), the 8804 pattern (yellow add-on, stale cyans not read), 8769 («без тейка», one purple and a red), a message naming no colour on a chart holding only cyan (the gap stays).
- Rulings: O18, O17.
- Contact: the column fields default so every row built earlier is unchanged; `with_gap`/`without_gap` and `replace` keep working with the added defaults.

### 5.6 — Fill a pending change and a breakeven suppression

- Now: `_pending_change` lists the levels gap, no stop, execution kind `limit`; `_breakeven_suppression` states no stop and no gap; the engine's `_change` takes `entry`/`placed entry` and `take` fact levels and replaces the held stop when the fact states one; `_suppress_breakeven` sets the deal's stop from a stated fact stop.
- After: a pending change asks the entry group (named colour by 5.5, else purple) and the take group (green), settled and all-or-nothing as in 5.4; the stop by the loss-side rule once its levels are settled; the facts state role `entry` (the engine reads `entry` and `placed entry` alike, the oracle alias is in 5.10). A breakeven suppression takes the one confirmed red tag as `FactStop("triggered", price)` with no entry levels and no side test; two red tags, an unconfirmed red or none leave `stop` as `None`. A red tag that fails leaves `stop=None` and lists no gap (neither fact carries a stop gap).
- Tests: the 8701 pattern (new purple, green, red), a pending change whose green class is doubtful (gap stays, no stop), a short's loss side, a suppression with one red, two reds and none (9227 numbers: red 715.10).
- Rulings: O8, O24.
- Contact: the suppression fill reaches the engine: `_suppress_breakeven` replaces the deal's held stop with the chart's red when the fact states one; designed, but it reaches Phase 6's end to end. Measured in the export (spike colour pass, 35 suppression facts with a photo): 34 charts hold no red tag, one holds one, so only 9227 exercises the rule. Pending changes: 97 facts with a photo, 92 with one confirmed purple, green and red each, 2 with a doubtful green, 2 with no purple, 1 doubtful throughout; the fills beyond the cases (94 of the 97) are unmeasured against truth.

### 5.7 — Fill a take-level change from the chart

- Now: the five rows build `take-level change` with price-less take levels and a levels gap: «На остаток поднял тейк повыше (см. скрин)» and «Последний ТП поднял повыше (см. скрин)» one level, share 1 on `remainder`; «разделил тейк пополам» two halves on `divided take`; «это разделил на 2 тейка» and «выставил 2 равных тейка» two halves on `position`. «На остаток тейк на ⟨price⟩» and «На остаток ставлю тейк - ⟨price⟩» state their price and list no gap.
- After: `Elements.last_take: bool = False`, set by the two «повыше» rows. The fill acts only where the fact lists a levels gap. A row of n levels fills only when the green class holds exactly n tags, all confirmed and parsing, and no unconfirmed green exists; prices are set in order onto the fact's levels, a long ascending and a short descending; shares and bases stay as the row stated. A `last_take` row takes the maximum green price for a long and the minimum for a short whatever their number, still with no unconfirmed green (8948 keeps a crossed 0.4385 beside the live 0.4834 and picks 0.4834). A count that does not match, none, or a doubtful green leaves the gap.
- Tests: 8757 (two greens 36.685, 39.590 onto the halves), 8792 (1.7880, 1.9930), 8793 (121.49, 140.30), 8948, 9111 (single green 0.5644), a count mismatch, a doubtful green, a short.
- Rulings: O8, O13a.
- Contact: a take-level change whose fact states its price (8936) is untouched; the oracle skips an element listed as a gap. The count rule keeps a take-level change from stating part of a deal's live takes.

### 5.8 — Find the price tags of a chart image

Shared pins for 5.8 and 5.9.

- Now: `adapters/` holds `telegram/` only; no OCR code; no provider import in `src`.
- Package: `src/analyst/adapters/ocr/` (`__init__.py`, `tags.py`, then `axis.py`, `reader.py` in 5.9). Concrete classes only; no Protocol (Phase 6 declares `ChartEvidenceProtocol`). The adapter imports `analyst.domain` and third-party libraries; nothing in `domain/`, `ports/` or `profiles/` imports it.
- Detector (palette-free; from the spike's `free.py`; no colour list in the module): 
  1. `cv2.medianBlur` 5 over the RGB image.
  2. Per channel Sobel 3×3 in x and y (float32), magnitude, maximum over the three channels; a pixel is flat where the magnitude is under 200.
  3. 4-connected components of the flat mask; pre-filter: width at least 20 (min width − 8), height at least 7 (min height − 4), width at most 0.2 W, height at most 0.4 H (the spike's `0.2*H*2`).
  4. Per component: fill holes through external contours, open with a 3×3 rectangle, take 4-connected components again.
  5. Keep a box when: width at least 28 and height at least 11; 1.0 ≤ width/height ≤ 9; width at most 0.2 W; component area / box area at least 0.85; flat fill pixels at least 0.4 of the box area; not the background (the modal 32-level colour of the image, bins `rgb // 32`, centre `bin*32 + 16`; reject when the maximum channel difference of the mean fill from it is under 40); text present: the share of box pixels more than 120 RGB-distance from the mean fill colour is between 0.03 and 0.6.
  6. Measured colour: the median RGB of the flat fill pixels (rounded to ints) — not the spike's mean. On a drawn lime box (13,252,4) the mean read (12, 232, 4) and the median is exact; the class thresholds came from medians (snapshot 12 table of medians).
- Provenance, which the spec states and does not point to: shape priors in pixels; none names a colour or a channel; set in the spike by sampling the 26 case images' right-axis strips, then checked on all 1778 tags of 466 images, all self-labelled; gradient threshold 200 was chosen after 40, 120 and a raw (unblurred) image failed on JPEG chroma noise; the sizes are bound to the export's screenshot scale (425 to 1280 px wide), no other channel's charts were tried. The spike's tuned/fixed values: 4 px tolerance fixed once on case deviations (max 3.15), not tuned on the whole export.
- OCR of a box (`read_tag_text`): the distance of every pixel from the box's median fill colour, normalised by its maximum, ×1.6, clipped to 1, inverted to dark text on white; upscaled with cubic interpolation, padded 12 px white; `RapidOCR` default detection and recognition, engine built once (`RapidOCR(params={"Global.log_level": "error"})`), scales tried in order 3, 4, 2, 5 until the first line parses as a number (`parse_price`); the text is the first line; a box whose text does not parse is kept with its text (it will be unconfirmed). A two-line box (price and timer) reads its first line.
- Typing: `RapidOCR.__call__` returns a union, some members of which have no `txts`; under strict pyright that is the one error class (probe in the scratchpad `pyr/snip.py`: 5 errors, all at the `txts` access; the cv2, numpy and Pillow calls pass strict). Narrow once with a `cast` to the output type rapidocr documents (`RapidOCROutput`), no `# type: ignore`, no pyright config relaxation. rapidocr has `py.typed`; cv2 ships `__init__.pyi`; numpy and Pillow are typed.
- Tests (`tests/test_ocr_tags.py`, images drawn with Pillow in the test): 70×21 boxes, `ImageFont.load_default(size=16)`, dark background (19,23,34); purple (242,2,251) with white text "0.5644", lime (13,252,4) with black "117.70", red (251,18,3) with white "82.60", muted green (105,168,79) with white; abutting lime over muted green with no gap (the detector separates them on a clean drawn image; JPEG noise merges them in real images, so this case is not reproducible synthetically). On a drawn image the spike's detector and OCR read all of these exactly.
- Contact: **the known limit** — on the whole export the free detector finds 1762 of 1778 colour-pass tags by overlap; 7 free boxes each hold two colour-pass tags (always a take green abutting a current-price muted green): 7 take tags lost into a current-price-coloured box, with no signal; plus 16 colour-pass tags missed (10 green, 4 muted green, 2 salmon; sizes about 40×15, 110×35, 40×20, 90×60, 110×60) and 47 extras that are not tags (45 unmapped colours, one red 74×70 box in image 5944 at x 575, one purple 46×18 box in image 6199, which OCRs to 8.230). So effective recall is about 1755 of 1778. None of the 26 case images has a merge; in the cases the one miss is a 41×13 green tag in the third panel of 8833 (several charts, gap). The docs' figures (1778 tags, 513, 172, 6, the digit rejection) are colour-pass figures; where this limit is stated, and whether a split step is added, is the coordinator's decision (my recommendation: state it as a limit; a row-colour split is an unmeasured algorithm).
- The spike's `y = top + 0.27·height` rule for two-line current-price boxes is not carried: it only mattered for confirming current-price tags, which the profile ignores. `y` is the box centre.

### 5.9 — Confirm tags on the price axis and read a photo

- Now: 5.8's boxes with colour and text; no axis, fit or evidence.
- Columns: cluster boxes sorted by left edge; a box joins the first cluster whose first member's left edge is within 8 px and whose first member's right edge is within 40 px of the box's right edge (the spike's `clusters`); a cluster's `x0` and `x1` are the min left and max right of its members; axis index is left to right.
- Axis rule: for every cluster, the tick strip is x from `x0 − 6` to `x1 + 4`; every detected box overlapping the strip's x-range is blanked to black, rows ±2 px; the strip is upscaled ×2 (cubic) and one OCR pass reads it; each text that parses to a positive number is a tick with `y` = the mean y of its text polygon divided by 2. **A cluster is a price axis only when its strip reads at least 3 such ticks; the boxes of any other cluster are dropped.** Order of work: cluster, read the strip, decide the axis, then OCR the tag texts of axis clusters only.
  - Measured (scripts below): palette-free boxes give 29 of 466 images with more clusters than the colour pass has axes (39 stray clusters; only 3 extras sit in a true axis column); none of the 39 strays reads 3 ticks (37 read 0; the two others, both in the image of 9265, read 2 and 1); 462 of the 464 true axes read 3 or more ticks and the other two read 2. 8948's near-white 62×45 box at (275,245) is one of the strays. Not measured: ticks of the true axes with the free detector's boxes blanked (I blanked the free boxes only on the stray clusters).
  - 11 of the 47 extra boxes OCR to a number (e.g. '1', '8.230', '91,476.1', '72.9090' with a timer), so a numeric text alone does not exclude a stray; the tick strip does.
- Fit: price against `y`, linear or natural log, per axis.
  - For every pair of ticks the line through them; inliers are ticks within 2.0 px of it; the best inlier set wins; it needs at least 3 inliers and more than half of the ticks read (`inliers*2 > ticks`).
  - Least-squares refit on the inliers; while the maximum residual exceeds 2.5 px and more than 3 inliers remain, drop the worst inlier and refit; accept the candidate only when the maximum residual is at most 2.5.
  - Of linear and log, the better by (inlier count, lower rms). No fit means the axis exists and confirms nothing.
  - Measured in the spike: 460 of 464 axes fit; the greedy drop-worst fit failed on 25 axes with a misread tick such as `140000` for 30.000, which pairwise consensus fixed (24 of 25); tick texts with a space are rejected.
- Confirmation: a tag is confirmed when `parse_price(text)` is positive and `|y_fit(price) − y| ≤ 4.0` px. A stack is the boxes of one column whose vertical gap to the previous box is at most 3 px; a stacked tag's tolerance gains the heights of the other boxes in its stack. A text that does not parse, a price of zero or less (log), or an axis with no fit: not confirmed. The docs' limit (a wrong last digit passes in about seven cases of eight) stays.
- Output: `PriceTag(colour, text, y, axis, confirmed)` per box of an axis cluster, ordered by `(axis, y)`.
- Reader in `reader.py`: `RapidOcrChartReader(root: Path)` builds the engine once; `read(photo: Photo) -> ChartEvidence` resolves `root / photo.path`. A missing file raises `FileNotFoundError` (a composition fact); a file that cannot be decoded gives `ChartEvidence("failed", ())`; no blanket `except` (a closed list: decode failure). The spike read 466 images without an error. Deterministic: byte-identical across two full runs, so no recorded output.
- Time: mean 1.45 s per image, 26 case images 39.8 s with the tick OCR, 466 images about 11 minutes.
- Tests (`tests/test_ocr_reader.py`, drawn charts, 16 px default font): a chart with one axis, linear ticks and tags (confirmed, unconfirmed by a displaced text), a stray numbered box outside the axis (no second axis), two axes, a stacked pair (tolerance gains the neighbour's height), no fit (confirms nothing), a missing file (raises), a file of random bytes (`failed`).
- Rulings: N1.
- Contact: Phase 6 declares `ChartEvidenceProtocol` over `read` (the Phase 6 note names "one method" and no name). A tag the fit does not confirm is doubtful and never becomes a price.

### 5.10 — Check the chart fill on the case images

- Now: `tests/profile_oracle.py` compares only what a fact states: a stated level pairs in order with the case's level of the same role, a missing level is not noticed (spec 0020 says an omission passes by design and is held by literals), cancelled roles are not compared, a stop is compared where stated and not listed as a gap.
- Fill check in `tests/profile_oracle.py`:
  - Pair `interpret(obs)` (text only) with `interpret(obs, evidence)` fact by fact; they may differ only in `levels`, `stop` and `gaps`.
  - An element is filled where the text-only fact lists the gap and the evidence fact does not.
  - A filled `levels` must carry, per role (`entry`, `take`), the same count as the case result's non-cancelled levels of that role, with prices equal in order (the existing pairing).
  - A pending change's `entry` pairs with the case's `placed entry` (case 8701: `cancelled entry` 0.006244, `placed entry` 0.005999, `take` 0.008570; the engine reads `entry` and `placed entry` alike; docs line "a pending change [carries] entry and take levels").
  - A filled `stop` must be `triggered` with the case's level.
  - An element still listed as a gap is skipped (existing rule).
- Selection from the cases, not a list: every case message whose authority has a `ref` starting `photos/` with `flag` `curator chart reading` and an element `levels` or `stop`. That is 26 messages and 26 images: 8700, 8701, 8719, 8720, 8722, 8742, 8748, 8749, 8753, 8757, 8763, 8768, 8769, 8774, 8779, 8790, 8792, 8793, 8804, 8808, 8833, 8884, 8936, 8948, 9111, 9227. 45 authority entries cite them.
- Anti-vacuity: each such message must fill its cited element except a declared `CHART_GAPS` mapping of message id to the rule that leaves it unfilled; an id in the mapping that fills fails.
  - 8763: no usable fit (its axis has 3 ticks read and one is garbage).
  - 8768 and 8774: the text names no colour, so the fact reads purple, and the chart holds cyan tags only (the case's levels are the two cyan lines); the coordinator ruled no rule change.
  - 8833: several charts (three axes, one panel per hedge-short).
  - 8936: the text states the take and the stop, and the fill drawn on the chart that settles the execution kind has no grammar rule (the docs clause "untouched").
  - Replay result with the spike's tags (colour pass, stack-aware status): the other 21 messages fill and pass the oracle once the pending-change alias exists; 8701 fails without it ("pending change #1, entry level #1: no level of the case pairs with this one").
- Slow marker in `pyproject.toml`:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "--strict-markers"
markers = ["slow: runs the real OCR reader over images"]
```

  `tests/test_chart_cases.py` sets `pytestmark = pytest.mark.slow`; a module-scoped fixture builds the reader once with the root `reference/telegram-signals/ChatExport_2026-11-02_sample` and caches the evidence per photo path. The default `uv run pytest` includes it; `-m "not slow"` is the quick loop. Reason: the orchestrator's gate is `uv run pytest`, and a deselected test never runs in the loop. Cost about 40 s for 26 images plus model load. Alternative, if a fast gate is wanted: `addopts = "--strict-markers -m 'not slow'"` and an explicit `-m slow` run at phase closure. 5.8 and 5.9 tests are on drawn images and unmarked.
- Rulings: O8, O18, O24.
- Contact: the engine tests and the profile tests that call `interpret(obs)` do not move. The ascending half of the entry-level order for a short has no case behind it (5.4's hand-built tests hold it). The 5.10 reference for a chart value is the case file (an independent oracle); no recorded output.

## Where an implementer would still guess, and the pin

1. Evidence fields: the 5.3 pins. `text` plus `parse_price`, not a `price` field.
2. Axis versus stray box under palette-free detection: the 5.9 tick-strip rule (at least 3 numeric ticks), measured as above.
3. Mean or median colour: median of the flat fill pixels (5.8).
4. A chart that settles only part of a row's levels: all or nothing; the stop depends on the levels (5.4).
5. What a row asks of the chart: no row records it today; `entry_colour`, `entry_only` (5.5) and `last_take` (5.7) on `Elements` carry it. Nothing infers it from reason text.
6. A pending change's level role: the profile states `entry`; the oracle aliases it to `placed entry` (5.10).
7. Reader API: class `RapidOcrChartReader(root)`, method `read(photo)`.
8. Missing file versus failed read: missing raises, undecodable gives `failed`.
9. rapidocr typing: one `cast`.
10. Slow-test selection: included by default, marker registered, strict markers.
11. Drawn-test fonts: `ImageFont.load_default(size=16)` and 70×21 boxes.
12. One reason constant: `CHART_NOT_SETTLED`.
13. The colour rows name the colour on any entry-level fact of their line (entry classes, add-on, pending change).
14. A class holding an unconfirmed tag is unsettled even if other tags of it are confirmed (this reads "doubtful class leaves the elements unsettled" of the docs).
15. A `last_take` row still requires no unconfirmed green.

## Contradictions found

- The decisions letter item 9 says purple and green follow the count rule; the docs (Levels from the chart) take every confirmed tag for announcements, add-ons and pending changes and use the count rule for take-level changes only. The docs govern; the letter is stale.
- Docs one gap reason against the code's four constants (5.2).
- The oracle's `entry` pairing against the case roles of a pending change (5.10); an omission passes the oracle (5.10).
- Snapshot 12 section 5 and the decisions letter say palette-free detection finds the same tags (110 of 111 on the case images). Whole export: 1762 matches with 7 merges, 16 misses and 47 extras, 29 images with a spurious axis without the axis rule; the letter's "its extras are white and black boxes" holds for most but 11 of 47 OCR to numbers and 2 map to a level class. The figures in the docs are colour-pass figures.
- The governing spec states the palette as a principle only (saturation and value); the numbers live in snapshot 12; 5.3's spec becomes their home. The principle also needs hue to split purple, green, red, cyan and yellow.
- The phase intro in the roadmap carries a `Phase note:` and no `Governing spec:` line (neither do the other phases); the decompose skill reads the inline link instead.
- The Phase 6 note declares `ChartEvidenceProtocol` over one method and names none; 5.9 fixes `read`.
- The stale-line measure (6 of 172) is announcements only; the pending-change fills (97 export messages with a photo) and suppression fills (35, of which 34 hold no red tag) are unmeasured beyond the cases.
- The README says "Install Python 3.12+" and the note calls `.python-version` a change; the file does not exist, so 5.1 creates it.

## Judgment calls the round did not pin

- 5.6 merges two classes (the gate would split); 5.2 and 5.3 kept separate.
- Dropped the spike's 0.27 two-line y rule and the strict `status`.
- `PriceTag.y` kept for the docs' "position" though no consumer reads it.
- Median over mean; all or nothing; axis rule at 3 ticks; slow included by default; `read` as the method name; `opencv-python-headless` left to the coordinator.
- I read "a class that holds a doubtful tag leaves the elements it would fill unsettled" as above (an unconfirmed tag of the class, whether or not it is a level).

## Measurements and how to rerun them (the scratchpad is session-bound)

Paths: scratchpad `S=/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad`. Inputs that still exist: `$S/ocr/all2.jsonl` (the spike's per-image output for all 466 images: `img`, `messages`, `size`, `tags` (class, text, rgb, x, top, y, w, h, `status`, `status_stackaware`), `axes` (ticks, fit), `free` (palette-free boxes with mean `rgb`)), `$S/ocr/free.py`, `chartread.py`, `tags.py`, `ocrtag.py`, the venv `$S/ocr/venv` (Python 3.12), `$S/ed13/msgs.json` (the 576 observations with the profile's facts: `id`, `photo`, `text`, `kind`, `facts[cls, ref, gaps, levels]`), and `$S/pyr/` (`pyrightconfig.json`, `snip.py`, the typed probe; run `cd $S/pyr && /Users/Shared/sakshi-lab/testlab-sakshi/.venv/bin/pyright`, strict, venv pointed at the spike venv; result 5 errors, all `txts` on the rapidocr union). The replay and the measurements below were run as inline heredocs, so they exist nowhere as files; the code is reproduced here.

Run the inline Python from the project venv with `-I` and `sys.path.insert(0,'src')` (needs `analyst`, no third-party) for the replay, and from `$S/ocr` with `venv/bin/python -I` for the rest.

### A. Replay of the grammar over the 26 case messages (project venv, cwd = repo root)

It reads the export through `SavedExportReader`, takes the real profile facts, fills them with the grammar from the spike's tags (colour pass, stack-aware status) and runs the oracle's `mismatches`. Expected output: every message of the 26 prints; only `MISMATCH message 8701, pending change #1, entry level #1: no level of the case pairs with this one`; filled: 8700, 8701, 8719, 8720, 8722, 8742 (levels), 8748, 8749, 8753, 8757, 8769, 8779, 8790, 8792, 8793, 8804, 8808, 8884, 8948, 9111, 9227 (stop); gaps stay for 8763, 8768, 8774, 8833; nothing to fill in 8936.

```python
import sys,json
sys.path.insert(0,'src'); sys.path.insert(0,'tests')
from pathlib import Path
from decimal import Decimal
from dataclasses import replace
from analyst.adapters.telegram.saved_export import SavedExportReader
from analyst.profiles.traders_team import TradersTeamProfile
from analyst.domain.channel import Photo, FactStop
from analyst.domain.signals import Level, ENTRY_CLASSES
import profile_oracle as O
EXP=Path('reference/telegram-signals/ChatExport_2026-11-02_sample')
obs={o.message_id:o for o in SavedExportReader(EXP).observations()}
S='/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad'
IMG={json.loads(l)['img']:json.loads(l) for l in open(S+'/ocr/all2.jsonl')}
cases=O.read_cases(); P=TradersTeamProfile()
def dec(t): return Decimal(t['text'].replace(',',''))
def fill(o,f,r,SK='status_stackaware'):
    text=o.content.text
    if len(r['axes'])>1: return f,'several charts'
    tags=r['tags']; cls=lambda c:[t for t in tags if t['cls']==c]
    def conf(c):
        ts=cls(c)
        if any(t.get(SK)!='confirmed' for t in ts): return None
        return sorted([dec(t) for t in ts])
    d=f.reference.direction; low=text.lower()
    col='cyan' if 'голуб' in low else 'yellow' if 'желт' in low else 'purple'
    lv=list(f.levels); gaps=list(f.gaps); stop=f.stop; notes=[]
    order_entries=lambda v: sorted(v,reverse=(d=='long'))
    order_takes=lambda v: sorted(v,reverse=(d=='short'))
    ac=f.action_class
    if ac in ENTRY_CLASSES or ac in ('add-on','pending change'):
        e=conf(col)
        takes_asked= ac in ENTRY_CLASSES or ac=='pending change'
        if 'без тейка' in low: takes_asked=False
        g=conf('green') if takes_asked else []
        if e and g is not None and (g or not takes_asked):
            lv=[Level('entry',p,None,None) for p in order_entries(e)]+[Level('take',p,None,None) for p in order_takes(g)]
            gaps=[x for x in gaps if x.element!='levels']
        else: notes.append(('levels unsettled',e,g))
        if ac in ENTRY_CLASSES or ac=='pending change':
            rd=cls('red')
            if len(rd)==1 and rd[0].get(SK)=='confirmed' and e:
                p=dec(rd[0]); ok= p<min(e) if d=='long' else p>max(e)
                if ok: stop=FactStop('triggered',p); gaps=[x for x in gaps if x.element!='stop']
                else: notes.append(('red fails side',p))
            else: notes.append(('red',len(rd)))
    elif ac=='take-level change':
        n=len(f.levels); g=conf('green')
        last = n==1 and f.levels[0].price is None and ('повыше' in low)
        if g:
            if last:
                p=max(g) if d=='long' else min(g); lv=[replace(f.levels[0],price=p)]; gaps=[x for x in gaps if x.element!='levels']
            elif len(g)==n:
                lv=[replace(l,price=p) for l,p in zip(f.levels,order_takes(g))]; gaps=[x for x in gaps if x.element!='levels']
            else: notes.append(('count',len(g),n))
    elif ac=='breakeven suppression':
        rd=cls('red')
        if len(rd)==1 and rd[0].get(SK)=='confirmed': stop=FactStop('triggered',dec(rd[0]))
    return replace(f,levels=tuple(lv),gaps=tuple(gaps),stop=stop),notes
CASE=[8700,8701,8719,8720,8722,8742,8748,8749,8753,8757,8763,8768,8769,8774,8779,8790,8792,8793,8804,8808,8833,8884,8936,8948,9111,9227]
for i,c in sorted(cases.items()):
    o=obs[i]
    if i not in CASE or not isinstance(o.content.media,Photo): continue
    r=IMG.get(o.content.media.path); res=P.interpret(o)
    if r is None or not isinstance(res,tuple): continue
    out=[fill(o,f,r)[0] for f in res]
    for m in O.mismatches(o,tuple(out),c): print('MISMATCH',m)
```

### B. Axis and stray measurement (from `$S/ocr`, `venv/bin/python -I`)

Group the free boxes with the spike's `clusters` (left edge within 8 px and right edge within 40 px of the first member), compare with the colour pass's clusters, and for the stray clusters (no colour-pass cluster matches) read the tick strip with `chartread.read_ticks(eng, im, cluster, freeboxes)` (`eng = RapidOCR(params={"Global.log_level":"error"})`, image from the export folder, boxes given as dicts with `x`, `y`, `top`, `w`, `h`) and count the numeric ticks. Expected: 39 stray clusters, none with 3 or more ticks (almost all 0; 9265 reads 2 and 1); `len(a['ticks'])` over the colour-pass `axes` of all 466 rows: 464 axes, 2 below 3 (both 2). About 2 minutes for the OCR part.

### C. Merges, misses, classes (`$S/ocr`, pure Python on `all2.jsonl`)

- Merged boxes: count free boxes with at least two colour-pass tags overlapping more than half of their own area (overlap = intersection / the smaller area). Expected 7, tags inside 14 of 1778, always one `green` and one `current-green`, none in a case image.
- Class agreement: apply the thresholds of the 5.3 table (via `colorsys`) to each overlapping free box's mean `rgb` and compare with the tag's `cls`: expected 1762 agree, 7 `('green','current-green')` disagree, 2 extra boxes map to a level class (red 74×70 at (575,403) in the image of 8938; purple 46×18 at (353,206) in 6199, which OCRs to 8.230). Replacing the mean by the median recovered the drawn-box colour exactly (run `free.free_boxes` with `med=np.median(sub[fillpx],axis=0)` added to its output).
- Stray OCR: `chartread.read_tag(eng, crop, rgb)` on the 47 free-only boxes: 11 parse as a number.

### D. Announcement chart census (pure Python, `ed13/msgs.json` + `all2.jsonl`)

For every message with `kind == 'facts'`, a photo and at least one fact of class market entry, deferred entry or entry (172), count confirmed (stack-aware) and unconfirmed tags of the colour the text names (purple default) and of green and red, and the axis count: 162 clean (entry at least 1, take at least 1, one red), 4 entry with take class holding only a doubtful, 2 no entry with takes, 1 several charts, 1 «без тейка» with no red, 1 «без тейка» with one red, 1 all doubtful with no red. For the pending changes (97) and suppressions (35) the same census gave 92 clean, 2 doubtful green, 2 no purple and 1 doubtful throughout; 34 of 35 suppression charts hold no red tag, one holds one.

### E. Drawn tags (spike venv)

A 400×300 image on (19,23,34) with 70×21 boxes and `ImageFont.load_default(size=16)`: purple (242,2,251) with white "0.5644", lime (13,252,4) with black "117.70", red (251,18,3) with white "82.60", lime "0.02345" directly over muted green (105,168,79) with white "0.02200". `free.free_boxes` and `chartread.read_tag` return all five exactly, with the mean colours (243,22,251), (12,232,4), (251,37,23), (11,222,4), (127,181,105). The lime and muted green boxes separate on a clean drawn image.

### F. Pyright probe

`$S/pyr/snip.py` calls `cv2.medianBlur`, `cv2.Sobel`, `cv2.connectedComponentsWithStats`, `cv2.findContours`, `cv2.drawContours`, `cv2.morphologyEx`, Pillow `Image.open(...).convert("RGB")`, `numpy.asarray` and `RapidOCR(...)(img).txts` under `typeCheckingMode: strict`, Python 3.12: only the `txts` access errors (`Unknown | Tuple[str] | None`, "Cannot access attribute txts for class TextDetOutput / TextClsOutput").

## What lies in no file

- The coordinator's words: tasks as drafted stand; the writer gets a reconciliation (not seen by me); the specs are written from this file.
- The reasoning for the cut and the method of every figure are above; the replay and measurement code is reproduced in A to F because it was run inline.
- Not done by me: running `uv sync`, any gate, any test, the real adapter (the spike scripts only); the unmeasured items named above (tick reads of true axes under the free detector, the merge fix, fills beyond the 26 images).
