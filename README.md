# Testlab

> Repeatable product experiments for Sakshi's planning skills and orchestrator.

Testlab compares planning from the same reference prompt, execution from the same prepared roadmap, and their combinations. Independent expected outcomes establish whether the resulting product works.

## Status

This repository contains a runnable typed Python product scaffold with environment configuration and development gates, the saved-export reader, the source-independent temporal deal engine over interpreted facts, the first channel's text profile and its chart reader (the channel's screenshots read into entry, take, stop and add-on levels behind the extraction port), alongside the workload documentation and roadmap. The result output adapter and CLI, live Telegram receipt and the experiment controller are not implemented; no benchmark has run.

The first workload develops real Telegram text/image extraction into broker-compatible signals from captured inputs. Its source corpus is the saved channel export in [reference/telegram-signals/ChatExport_2026-11-02_sample/](reference/telegram-signals/ChatExport_2026-11-02_sample/), and the owner's answers to the questions an earlier run put to him are in [reference/telegram-signals/owner-answers.md](reference/telegram-signals/owner-answers.md); they are not a complete set of expected results.

## Repository setup

The repository's `origin` is `sakshi-systems/testlab-paperclip`.

Install Python 3.12+ and [uv](https://docs.astral.sh/uv/getting-started/installation/). From the repository root, install the package and its development tools:

```sh
uv sync
```

Run the project gates from the same directory:

```sh
uv run pyright
uv run ruff check .
uv run pytest
```

These commands check strict typing, lint and import ordering, and the settings, observation, export-reader, composition, CLI, deal-engine rule, representative-case, profile and chart-reader tests (the 96 cases' facts, the channel grammar, the profile context, the price-axis locator on synthetic charts, the label parser, and the real OCR engine over the axis crops of ten screenshots under `tests/fixtures/chart_axis/`). Their configuration and dependency declarations live in [pyproject.toml](pyproject.toml).

The installed `analyst` package exposes `AnalystSettings` through `analyst.config`. Each construction reads the process environment: `ANALYST_SOURCE_MODE` selects `export` (the default) or `telegram`, and `ANALYST_CHANNEL_ID` supplies an optional signed integer. Telegram requires a channel ID; export does not. `ANALYST_OCR_ENGINE` selects the chart reader's engine, `rapidocr` (the default) or `none` (no chart reading: chart-sourced prices stay unread with their flags), and `ANALYST_OCR_MODEL_PATH` optionally names an alternative recognition model (an `.onnx` file) for it. Invalid values fail validation. Constructing settings requires no credentials, network access or database.

### Chart reading

The chart reader (`src/analyst/adapters/ocr/`) runs fully in Python inside the service, offline on CPU, with no paid vision API and no network call at run time. It locates the right-hand price axis of a Bybit screenshot by colour segmentation (numpy), sets aside the two timer boxes (the current price and the candle timer, each with a `HH:MM:SS` countdown), and reads each remaining label with RapidOCR's recogniser: `rapidocr-onnxruntime` 1.4.4 (Apache-2.0) running PaddleOCR's PP-OCRv4 recognition model as ONNX on `onnxruntime` (MIT). The wheel ships its models — a 4.6 MB detector, a 0.6 MB direction classifier and the 11 MB recogniser the reader uses — so `uv sync` installs them with the package and the first run needs no network. The dependencies `uv sync` adds for it are `rapidocr-onnxruntime`, `onnxruntime`, `opencv-python` (pulled in by RapidOCR), `numpy` and `pillow`: about 120 MB of wheels and 190 MB installed, against the 20 MB of the text-only stack. The recogniser loads in under a second on the first photo and reads a screenshot in about a third of a second on two CPU cores. Image libraries stop at the adapter: the domain type the reader returns (`ChartReading`) depends on none.

The `analyst observations --export <dir>` console script reads a saved Telegram export through the source port and prints one JSON object per observation, in the export's order and original time zone; `--from`/`--to` restrict the message id range inclusively, `--limit N` caps the output and `--json` prints one array. It exits 2 on a usage error and 1 on an unreadable export. Selecting `telegram` fails with a not-yet-available error until the live adapter exists.

The passing scaffold supplies the future reusable code starting state. A frozen baseline commit and accepted benchmark result remain unrecorded; [baseline preparation](.ai-factory/ROADMAP.md#phase-3--freeze-portable-starting-state-and-contracts) governs freezing that state. The canonical corpus and the owner's answers are recorded under [reference/telegram-signals/](reference/telegram-signals/).

Start with [CLAUDE.md](CLAUDE.md) for the project context and documentation index, and [.ai-factory/ROADMAP.md](.ai-factory/ROADMAP.md) for the planning sequence.
