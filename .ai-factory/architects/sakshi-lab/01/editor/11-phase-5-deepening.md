Writer: `a37f3f808536956fb`, relieved 2026-12-07.

# Editor hand snapshot — Phase 5 deepening (REPORT-ONLY round, `roadmap-outline-deep` run as analysis)

Repo `/Users/Shared/sakshi-lab/testlab-sakshi`, branch `product/signal-engine`, HEAD 776a3ee. The round wrote no file. The work was the pass of `skills/src/skills/roadmap-outline-deep/SKILL.md` over Phase 5, "Extract the first channel's chart evidence", of `.ai-factory/roadmaps/trickster77777.md`. The findings below are what the architect and the peer heads (razor, navigator, architect) need to decide Phase 5. They are not yet worked into the Phase 5 note, `.ai-factory/specs/trickster77777/05-extract-the-first-channels-chart-evidence.md`. Nothing was committed.

Read for the round: the skill, note 05, the roadmap's phase intros, `.ai-factory/ARCHITECTURE.md`, `docs/workloads/telegram-signals.md` (whole), `docs/workloads/telegram-signals-case-set.md`, `docs/experiments.md`, `reference/telegram-signals/owner-answers.md` (O8, O10, O14, O18, O19, O20, O24, O25, O26, N1 to N3, the unanswered count reading), all 39 case files, and the code under `src/analyst/`, down to `profiles/traders_team/`, the engine and the saved-export reader. I also read the notes for Phases 4 and 6 and looked at 29 export images (every case image with a chart citation except 8700 and 8742's repeats, and the images of 8776, 8948, 9111, 9227).

## Caveats first

- The spawn gave no buffer path and no definition path, so I read no buffer. The path was named only afterwards, with the relief order.
- Side effect: `uv pip compile` downloaded cpython 3.14.10 into uv's own cache. No project file changed.
- I installed no package and ran no OCR. OCR accuracy on these images is unmeasured.
- The scratchpad `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/` holds my scripts and downloads: `count.py` and `chart.json` (case counts), `crop9111b.jpg` (the 9111 tag), and `wheels_dl/` (the two downloaded wheels, listed with `unzip -l` and never executed). The scratchpad also holds many earlier files from other rounds. They are not mine.

## 1. What diverges now between the docs and the code

### 1.1 Missing code

- No extraction code, port, adapter, evidence type or OCR dependency exists.
- `src/analyst/ports/` holds `profile.py` and `source.py` only.
- `src/analyst/adapters/` holds `telegram/saved_export.py` only. `adapters/ocr/`, `adapters/llm/` and `app/` exist in ARCHITECTURE "Folder Structure" and not on disk.
- `ChannelProfileProtocol.interpret(observation: MessageObservation) -> tuple[Fact, ...] | Outcome` is text-only.
- None of the four docs-step questions in note 05 is answered in the docs. The word "evidence" does not appear in `telegram-signals.md`. "Observations" says only that a photo is the path of the full image relative to the export root, that two messages can share a path, and that the reader does not open media files.

### 1.2 Image-sourced gaps (constants in `src/analyst/profiles/traders_team/gaps.py`) and what the docs say the chart supplies

Docs home: `telegram-signals.md`, "Interpreted facts" (the closed list), "First channel chart grammar", "Deal meaning" (Takes), "Result contract" (Marks).

| Constant | Reason text | Emitted by | What the docs say the chart supplies |
|---|---|---|---|
| `LEVELS_ON_CHART` | "the levels are on the chart" | `rows/announcements.py`: deferred entry, market entry, hedge-short. `rows/pendings.py`: add-on, pending change. `rows/takes.py`: «поднял повыше» (both rows), «разделил тейк пополам», «это разделил на 2 тейка» | Prices of entry levels (purple) and take levels (green), per O8. For a take-level change, the new live take prices ("Deal meaning", Takes: the screenshot supplies the new price). |
| `ENTRY_LEVELS_ON_CHART` | "the entry levels are on the chart" | `_without_take` in `rows/announcements.py`: entry classes with «без тейка» | Entry levels only. The «без тейка» table row says the levels gap covers the entry levels only. |
| `COLOUR_LINES_ON_CHART` | "the number and the prices of the coloured lines are on the chart" | `_by_colour` in `rows/announcements.py`: entry classes with «по голубым линиям» or «по желтым линиям» | The number and prices of the lines of that colour. The screenshot outranks the text for the count (O18), and the size splits equally. |
| `STOP_ON_CHART` | "the level of the stop is on the chart" | deferred entry, market entry, hedge-short | The red stop level. |
| `EXECUTION_KIND_NOT_STATED` | "the message does not state the execution kind" | `rows/exits.py` and `rows/takes.py`: partial take, final exit. Also hedge-short. | Only a fill drawn on the chart, only for a close, in 8936 ("Interpreted facts", last image-sourced item). The reason text names the message, not the chart. |
| not image-sourced | `ACTION_CLASS_NOT_STATED`, `DEAL_NOT_NAMED` | hedge-short; «Кроме товарки» | none |

Method for the counts: a script of mine (`-I` mode, `sys.path` pointing at `src/`) read the export with `SavedExportReader`, ran `TradersTeamProfile().interpret` over all 576 observations and tallied `fact.gaps` by (element, reason) and by action class.

Results:

- 470 messages carry a photo. 466 distinct full-size paths: four paths are shared by two messages.
- 372 photo messages yield facts and 98 yield outcomes: 97 are `outside the vocabulary` and 1 is `commentary`. The 106 text-only messages are 35 with facts and 71 outcomes.
- Gap tallies, as occurrences (facts) and messages:
  - `levels` / LEVELS_ON_CHART: 279 facts, 277 messages.
  - `stop` / STOP_ON_CHART: 174 facts, 172 messages.
  - `execution kind`: 121 facts, 108 messages.
  - `levels` / COLOUR_LINES_ON_CHART: 1.
  - `levels` / ENTRY_LEVELS_ON_CHART: 1.
  - `action class`: 5 facts, 3 messages.
  - `deal`: 1.
- 279 messages carry any chart gap. All 279 are photo messages. No chart gap sits on a text-only message.
- Eager extraction would read 191 photos (470 minus 279) that the profile never uses.
- Facts with a chart gap, by class:

| Class | `levels` | `stop` |
|---|---|---|
| market entry | 93 | 93 |
| deferred entry | 76 | 76 |
| entry | 5 | 5 |
| pending change | 97 | none |
| take-level change | 8 | none |
| add-on | 2 | none |

- Only 8833 has more than one chart-gap fact: 3 facts.

### 1.3 Contradictions among the docs, the cases and the code

1. **A chart stop on non-entry facts.** "Interpreted facts" lists the image-sourced elements and says "and no others". Two case results read a stop from the chart on facts that carry no stop slot:
   - 8701, a pending change: case stop is triggered, 1D, 0.003475, from the changed screenshot, flagged `curator chart reading`. The docs row «поменял отложку» says "gap: levels; no stop stated".
   - 9227, a breakeven suppression: case stop is triggered, 715.10, with a `stop` uncertainty, from the chart. The fact built by `_breakeven_suppression` in `rows/stops.py` has `stop=None` and `gaps=()`.
   
   `DealEngine._suppress_breakeven` and `DealEngine._change` in `src/analyst/domain/channel/engine.py` already accept a stated `FactStop`. Either the docs list widens or the cases change.
2. **Level-creation wording.** "A gap is never filled with a stand-in: a level exists in a fact only where the message states its price or its share" becomes false in letter once chart prices create levels. Today text-only entry and take facts carry `levels=()`.
3. **Case 9111 contradicts its image.** `reference/telegram-signals/cases/tia_l_4.json` expects take 0.6077, basis "the single green line 0.6077". The image is `photos/photo_6086@13-05-2026_16-23-37.jpg`, 439 px wide. Method: `sips -c 70 140 --cropOffset 30 300`, then `sips -z 280 560`, written to `crop9111b.jpg` in the scratchpad, then viewed. The green tag reads 0.5644. The axis labels 0.5800 and 0.5600 bracket it, and 0.6077 would lie above the top tick. The arrow points at the tag. I checked the other cited images by eye (listed in 4) and found no other mismatch. This is my visual read, not a pixel check.
4. **Case 8948 against the docs.** The case picks 0.4834 among two green tags (0.4834 and 0.4385). Its basis: arrow-marked, and 0.4385 is already crossed and ticked. "Result contract" (Marks) says candidates stay unpicked unless a ruling settles them. A "last take = farthest green" rule would make the pick grammar, and no doc states it.
5. **Colour is lost in the rows.** The cyan and yellow rows both use `_by_colour`, which ignores which colour the text named. An add-on under such a row gets `execution_kind="limit"` and only the generic `LEVELS_ON_CHART` (8779 cyan, 8804 yellow). Facts carry no colour, so the profile must re-read the colour from the text at fill time. 8804's chart also holds stale cyan lines that must be ignored.
6. **Gap reasons turn false.** After a chart attempt that fails, "the levels are on the chart" misleads. The profile needs its own failed-extraction reason constants.
7. **The oracle cannot check a fill.** `tests/profile_oracle.py` compares a level's price only where the fact states one. It compares no level counts, and it skips an element on which the fact lists a gap. It needs extending for chart fills.
8. **Phase ordering.** The note leans to "the flow obtains the evidence and hands it to a pure profile". The flow is Phase 6's work: `06-complete-the-local-message-to-result-path.md` says the flow is a per-observation step built there, and `app/` does not exist. Phase 5 therefore either tests the hand-off with evidence passed in and leaves the fetching flow to Phase 6, or lands a minimal flow.

## 2. Shape the code needs, and where it lacks it

Ports:
- Declare them in `ports/` beside `profile.py` and `source.py`, re-exported with the `X as X` pattern of `ports/__init__.py`. Names carry the Protocol marker: `ImageTextProtocol`, `SignalExtractionProtocol` (named in ARCHITECTURE "What varies"). Any new port gets the suffix too.
- Evidence value types must not name `Fact`. `domain/channel/facts.py` imports `domain/signals`, so the types sit in `domain/signals/`. ARCHITECTURE lists that package as holding "extraction interpretation".
- Provider code goes in `adapters/ocr/`. The Dependency Rules let a profile import only the domain, `ports` and stdlib, so pixel work and OCR are adapter work. Colour-to-role mapping (purple entry, green take, red stop) belongs to the profile, since the grammar is the profile's.
- Docs are silent on port contents. A plain-text OCR port cannot separate purple from cyan, so the first port needs tag, colour and position output.
- `SignalExtractionProtocol` has no Phase 5 consumer. The note leaves it open.

How the profile receives evidence and fills its own gaps:
- Option 1: the note's lean. Change `interpret` to take evidence. Cost: 41 `interpret(` call sites across 7 test files (entries 16, outcomes 9, pendings 9, vocabulary 3, takes 2, exits 1, stops 1), and `TradersTeamProfile.interpret` has no other callers in `src`. A default of `None` removes the test churn.
- Option 2: leave `interpret` untouched. Add a second step, `complete(observation, facts, evidence)`. It also keeps the fetch lazy. I did not test this.
- Option 3: the profile holds a port and fetches lazily. This bends the pure-profile lean.
- Eager fetching needs 191 wasted reads (1.2). The flow may not read gap reasons and facts carry no chart marker, so lazy fetching needs a profile-side "needs chart" answer or Option 2 or 3.
- Evidence must tell "no photo" and "read failed" apart from "read, nothing found".
- The merge must be gap-driven, not colour-driven. In 8936 the chart carries the green 77,690 already stated in the text. The partial take has no `levels` gap and must not take it.
- 8833 has three facts and three hand-numbered panels in one image. Docs are silent on mapping panels to facts.
- Take order: every case is nearest-to-entry first. A long ascends and a short descends (8808 short: 21.170, then 16.611). It is derivable from the fact's `TagReference.direction`. No doc states it.

What in `interpret`'s signature or the Protocol must change: only the parameter in `ports/profile.py` and `profiles/traders_team/profile.py` under Option 1. Nothing under Option 2 beyond one added method. The engine needs no change for the case set.

Take-level change, Options A and B (note 05, last Contracts bullet):
- A cannot work with a stateless profile, because it does not know which held take a message changes.
- B alone does not fix a deal with two held takes and three greens, because the profile still cannot pick the two halves.
- A count-match-or-gap rule makes the silent-wrong path unreachable: a mismatch between the fact's level count and the chart's keeps the gap.
- That rule leaves 8948 a gap, so it needs the farthest-green pick for the «Последний ТП поднял повыше» and «На остаток поднял тейк повыше» rows.
- The engine's `_split_takes` and `_move_takes` give unstated shares `1/len(levels)` on `position`, which is the silent wrong output the note describes.

## 3. The provider question

What the environment has:
- `pyproject.toml` dependencies: `pydantic` and `pydantic-settings`. Dev: pyright, pytest, ruff. `uv.lock` holds no OCR or imaging package. PIL and numpy are absent from `.venv`.
- `src/analyst/config/settings.py`: `AnalystSettings` has `source_mode` and `channel_id` only, with no key field. No `.env` file exists. A grep of the shell environment for `api_key|anthropic|openai|google|gemini|vision` found nothing.
- `tesseract`, `ocrmypdf`, `easyocr`, `paddleocr`, `magick` and `ollama` are not installed. `sips`, `swift`, `xcrun` and `brew` exist. Homebrew has no tesseract.
- `.venv` runs Python 3.15.2 against `requires-python >=3.12`. Only 3.15.2 is installed locally. uv can download 3.14.10.

Checks, with methods:
- PyPI JSON metadata, by `curl` of `pypi.org/pypi/<pkg>/json`:
  - `onnxruntime` 1.32.0 publishes wheels for cp311, cp312, cp313, cp314 only (macOS arm64 wheel is macosx_14_0). No cp315.
  - `numpy` 2.5.5, `pillow` 13.0.0 and `shapely` 2.2.0 have cp315 wheels.
  - `pyclipper` 1.4.0 has no cp315 wheel and no sdist.
  - `rapidocr-onnxruntime` 1.4.4 needs Python `<3.13,>=3.6`.
  - `rapidocr` 3.10.0 needs `<4,>=3.8`. Its dependencies do not list `onnxruntime`.
- `uv pip install --dry-run --python .venv/bin/python rapidocr onnxruntime` fails with "no wheels with a matching Python ABI tag (e.g., `cp315`)".
- A `uv pip compile` for 3.14 failed only because the default macOS target (13) has no onnxruntime 1.32 wheel (it needs macOS 14 or later). That tells nothing for this Mac, so a 3.14 resolution was not completed.
- Downloaded wheels listed with `unzip -l`:
  - `rapidocr-3.10.0` (27.3 MB) bundles `rapidocr/models/PP-OCRv6_det_small.onnx` (about 9.9 MB), `PP-OCRv6_rec_small.onnx` (about 21.2 MB), `ch_ppocr_mobile_v2.0_cls_mobile.onnx`, and a `utils/download_models.py`.
  - `rapidocr_onnxruntime-1.4.4` bundles the PP-OCRv4 det/rec and cls ONNX models, about 16 MB in total.

Providers:
- **`rapidocr` plus `onnxruntime`, Pillow, numpy.** It runs locally and offline, with the model inside the wheel, and fits `### N1`. It needs Python at most 3.14, so a `requires-python` cap or a pin is a prerequisite.
- **`pytesseract`.** It needs the system binary, which is absent, and is not fully Python.
- **`easyocr`.** It needs torch. I believe it downloads weights on first use. I did not verify this.
- **A hosted vision model.** It needs network and a key, and it conflicts with N1 for OCR. It could sit behind `SignalExtractionProtocol` only by team decision.
- **macOS Vision.** It is platform-bound, and `pyobjc` is not installed.

Does genuine OCR force network or a model dependency? It forces a recognition model, bundled as ONNX and so needing no network. Chart reading is mostly not OCR: the price tags are filled boxes on the right axis (magenta, red, lime, cyan, yellow), so tag detection and colour are Pillow and numpy pixel work. OCR only reads the digits inside the boxes, which I did not test on the small tags.

Deterministic tests, in three layers:
1. Profile-merge tests with hand-built evidence.
2. A replay fake of the port, reading provider output recorded per case image under `reference/telegram-signals/`. "Corpus preparation" makes extraction configuration a versioned reference input, and `docs/experiments.md` ("Isolated execution and provenance") already declines to claim identical OCR output. Recordings are provider output, never hand-edited, so the case set stays the oracle.
3. A drift test running the real provider on the 34 case images against the recordings.

## 4. The images

Method: `count.py` in the scratchpad read the export with `SavedExportReader` and the 39 case files, flagging authority entries with `flag` "curator chart reading" or a `photos/` ref. The images were then viewed one by one.

- The export has 576 messages and 470 photo messages. 936 files sit in `photos/`, 470 of them `_thumb`. 466 distinct full-size images.
- 60 case messages (60 distinct ids) in 39 case files. 34 carry a photo: 8700, 8701, 8719, 8720, 8722, 8742, 8748, 8749, 8753, 8757, 8763, 8768, 8769, 8774, 8776, 8779, 8790, 8792, 8793, 8804, 8807, 8808, 8833, 8863, 8884, 8936, 8941, 8948, 9087, 9090, 9111, 9118, 9227, 9274.
- Case results: 78 in total, 42 of them on photo messages, 30 with a chart citation.
- Authority entries citing a chart reading: 45. 28 on `levels`, 17 on `stop`. They sit in 26 messages, with 26 distinct images (one image per message), in 16 case files.
- By class (counts of authority entries): deferred entry 7 levels and 6 stop; market entry 4 and 4; entry 4 and 4; take-level change 7 levels; pending change 3 levels and 1 stop; add-on 2 levels; partial take 1 levels; stop move to breakeven 1 stop; breakeven suppression 1 stop.
- Messages citing a chart reading: 8700, 8701, 8719, 8720, 8722, 8742, 8748, 8749, 8753, 8757, 8763, 8768, 8769, 8774, 8779, 8790, 8792, 8793, 8804, 8808, 8833, 8884, 8936, 8948, 9111, 9227. Entries per message: 8833 has 6; 8936 has 3; most others have 2; 8742, 8757, 8763, 8768, 8774, 8779, 8792, 8793, 8804, 8948, 9111 and 9227 have 1.
- Case photo messages with no chart citation: 8776, 8807, 8863, 8941, 9087, 9090, 9118, 9274.
- Only 26 of the 279 chart-gap messages have an independent chart expectation.
- Image files for the cited messages: 8700 `photo_5759@05-01-2026_20-21-32.jpg`, 8701 `photo_5760@08-01-2026_13-04-23.jpg`, 8719 `photo_5772@19-01-2026_16-11-10.jpg`, 8720 `photo_5773@19-01-2026_17-27-42.jpg`, 8722 `photo_5775@20-01-2026_02-06-12.jpg`, 8742 `photo_5793@25-01-2026_23-57-56.jpg`, 8748 `photo_5797@28-01-2026_16-54-20.jpg`, 8749 `photo_5798@28-01-2026_17-00-05.jpg`, 8753 `photo_5802@28-01-2026_17-59-14.jpg`, 8757 `photo_5806@29-01-2026_00-46-25.jpg`, 8763 `photo_5811@29-01-2026_16-42-22.jpg`, 8768 `photo_5814@29-01-2026_22-17-07.jpg`, 8769 `photo_5815@29-01-2026_22-20-46.jpg`, 8774 `photo_5820@30-01-2026_22-25-50.jpg`, 8779 `photo_5825@31-01-2026_23-06-07.jpg`, 8790 `photo_5829@02-02-2026_22-17-30.jpg`, 8792 `photo_5831@02-02-2026_22-21-25.jpg`, 8793 `photo_5832@02-02-2026_22-22-47.jpg`, 8804 `photo_5841@05-02-2026_23-32-05.jpg`, 8808 `photo_5843@24-02-2026_17-33-27.jpg`, 8833 `photo_5850@27-03-2026_01-03-38.jpg`, 8884 `photo_5894@14-04-2026_16-40-08.jpg`, 8936 `photo_5942@17-04-2026_18-43-25.jpg`, 8948 `photo_5953@17-04-2026_22-46-09.jpg`, 9111 `photo_6086@13-05-2026_16-23-37.jpg`, 9227 `photo_6183@21-09-2026_22-28-00.jpg`. Also viewed: 8776 `photo_5822@31-01-2026_22-54-31.jpg`.
- What the images show:
  - TradingView screenshots with coloured price tags on the right axis: purple entry, bright lime green take, red stop, cyan and yellow zones.
  - A current-price tag in its own colour with a timer: salmon, or a muted green (8776, 8763, 8792, 8793, 8749). It sits next to or overlapping the purple tag in 8720 and 8722. Visually the muted green is not the take's lime, though note 05 says "the same green". I did not sample pixels.
  - Hand-drawn white arrows, boxes and ticks (8779, 8936, 8948, 8776, 9227, 9111).
  - Stale lines of earlier deals: cyan 81,770 and 69,240 in 8804; cyan 69,240 and yellow 64,330 in 8936; cyan 706.70 in 9227; purple 950.80 and red 715.10 in 8779.
  - Lines that stay drawn after a cancel: 8776, and 0.4385 in 8948.
  - A three-panel image with hand-drawn "1 2 3" (8833).
  - Axis tick numbers are plain text with no coloured box. Thousands carry commas in some images ("77,690.0").
- Case values checked by eye against the images: all match except 9111 (1.3, item 3).
- 8936 detail: the case's partial take carries no price and execution kind `market`, authority `### O14` for the kind. The chart-reading basis is "the dotted green line 75640.0 at the current price marks where the market close filled". The image shows a bright-green tag at 75,640.0 and a muted tag at 75,629.9 with a timer.

## 5. Questions the docs leave open, and whether owner-answers settles them

| Question | Settled in `owner-answers.md`? |
|---|---|
| OCR provider locality | Yes for OCR: `### N1` ("ocr - должен полностью на питоне работать внутри сервиса"). It is a standing constraint, not an O ruling, and the docs cite it nowhere. |
| An extraction model behind `SignalExtractionProtocol` | No. The team decides and writes it into the docs. |
| Port contents and the evidence shape (colour, box, panel, timer flag) | No. |
| How evidence reaches the profile; eager versus lazy; Phase 5 against Phase 6 for the flow | No. |
| Who holds the export root a `Photo` path is relative to; what a live photo's reference is | No. |
| Noise rules: current-price tag, timer text, hand marks, stale lines, crossed lines | No. `### O24` breaks off at "Если мы можем этот шум поймать -". Hermes's measurements in it are not rulings. |
| Count arbitration beyond «по … линиям» | Partly. `### O18` settles the coloured-lines family. `### O24` settles that text outweighs the picture for cancels. Take counts are open. |
| Which colour a pending change or add-on reads when the text names none (8701 purple; 8768 and 8774 cyan) | No. The grammar says cyan and yellow mark zones "the message points at". |
| A chart stop on a pending change (8701) or a breakeven suppression (9227) | No. `### O8` is general. `### O19` concerns surfacing the stop, not reading it. |
| Absent red line: gap or settled absence | Partly. The engine's `none` plus uncertainty (`### O19`) gives the same result either way. |
| Level order | No. All cases are nearest first. |
| Multi-panel image against listed tags (8833) | No. |
| Fill evidence for execution kind (what drawn mark counts; whether the fill price becomes a level price) | Only for 8936, by `### O14`. 8948's crossed and ticked 0.4385 is kept unstated by its case. Case 8936 omits the price, while the docs row for 8741 states an exit price. |
| Reasons for a failed or doubtful chart | No. `### O20`'s count reading went unanswered, and the docs carry per-result uncertainty. |
| Take-level-change Option A or B | No. See 2. |
| Case 9111's reading (0.6077 against 0.5644 on the image) | A reference defect, to be corrected as a different reference under `docs/experiments.md` "Reference inputs and expectations". |
| Whether the pick rule for «Последний ТП» and «На остаток» rows (farthest green) is grammar | No. |

## Where things stand and what slips first

- The architect holds this report as its own, and the peer heads decide Phase 5 from it.
- The note still needs these findings worked in. The `Phase note:` pointer in the roadmap intro stays byte-identical. No second note and no `docs/` write.
- Slips first: the Python cap and pin, case 9111's value, and the stop-on-non-entry contradiction. The last one decides whether 8701 and 9227 can be checked.
- Not resolved by inference: the provider choice, the evidence flow, and the take-level-change option. Those are team decisions for the docs step.
- A different editor can pick up from the next round alone. Everything above names its file, heading or script.
