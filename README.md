# Testlab

> Repeatable product experiments for Sakshi's planning skills and orchestrator.

Testlab compares planning from the same reference prompt, execution from the same prepared roadmap, and their combinations. Independent expected outcomes establish whether the resulting product works.

## Status

This repository contains a runnable typed Python product scaffold with environment configuration and development gates, the saved-export reader, the source-independent temporal deal engine over interpreted facts, the first channel's text profile and its chart reader (the channel's screenshots read into entry, take, stop and add-on levels behind the extraction port), the output adapter and `analyst run` CLI that compose saved-export input, profile, engine and output into one message-to-result path, and live Telegram receipt (`analyst live`) feeding the same path from the Bot API's long polling, alongside the workload documentation and roadmap. The experiment controller is not implemented; no benchmark has run, and the live path has not yet been run against the owner's test channel (that happens at acceptance).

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

These commands check strict typing, lint and import ordering, and the settings, observation, export-reader, live-source, Bot API client, composition, flow, live flow, CLI, output-adapter, deal-engine rule, representative-case, profile, chart-reader and case-harness tests (the 96 cases' facts, the channel grammar, the profile context, the price-axis locator on synthetic charts, the label parser, the real OCR engine over the axis crops of ten screenshots under `tests/fixtures/chart_axis/`, and the composed path over the fixture export). The test suite opens no socket: the live tests feed the source canned Bot API updates through a fake transport, and the Bot API client is exercised over a scripted opener. Their configuration and dependency declarations live in [pyproject.toml](pyproject.toml).

The installed `analyst` package exposes `AnalystSettings` through `analyst.config`. Each construction reads the process environment: `ANALYST_SOURCE_MODE` selects `export` (the default) or `telegram`, and `ANALYST_CHANNEL_ID` supplies an optional signed integer. Telegram requires a channel ID; export does not. `ANALYST_TELEGRAM_BOT_TOKEN` is the bot's Bot API token (a secret: required with `ANALYST_SOURCE_MODE=telegram`, optional otherwise, and never printed by the settings, the client or an error), and `ANALYST_TELEGRAM_API_BASE` is the Bot API's base URL (`https://api.telegram.org` by default; a mock server can stand in). `ANALYST_OCR_ENGINE` selects the chart reader's engine, `rapidocr` (the default) or `none` (no chart reading: chart-sourced prices stay unread with their flags), and `ANALYST_OCR_MODEL_PATH` optionally names an alternative recognition model (an `.onnx` file) for it. Invalid values fail validation. Constructing settings requires no credentials, network access or database.

### Chart reading

The chart reader (`src/analyst/adapters/ocr/`) runs fully in Python inside the service, offline on CPU, with no paid vision API and no network call at run time. It locates the right-hand price axis of a Bybit screenshot by colour segmentation (numpy), sets aside the two timer boxes (the current price and the candle timer, each with a `HH:MM:SS` countdown), and reads each remaining label with RapidOCR's recogniser: `rapidocr-onnxruntime` 1.4.4 (Apache-2.0) running PaddleOCR's PP-OCRv4 recognition model as ONNX on `onnxruntime` (MIT). The wheel ships its models — a 4.6 MB detector, a 0.6 MB direction classifier and the 11 MB recogniser the reader uses — so `uv sync` installs them with the package and the first run needs no network. The dependencies `uv sync` adds for it are `rapidocr-onnxruntime`, `onnxruntime`, `opencv-python` (pulled in by RapidOCR), `numpy` and `pillow`: about 120 MB of wheels and 190 MB installed, against the 20 MB of the text-only stack. The recogniser loads in under a second on the first photo and reads a screenshot in about a third of a second on two CPU cores. Image libraries stop at the adapter: the domain type the reader returns (`ChartReading`) depends on none. A photo that carries several charts side by side (a composite with one deal per panel, numbered `1) 2) 3)` in the message) has several label columns, and the reader returns it as `multi_panel` instead of reading whichever panel's axis it would otherwise pick: the profile then leaves every level, take and stop of each deal `null` with `U-CHART-UNREAD`, and no deal is priced from another's chart. The levels a single chart does read are listed by the profile in first-hit order for the deal's side (a long's entries from the highest and its takes from the lowest, a short's the reverse), which is the order a take's index follows.

The `analyst observations --export <dir>` console script reads a saved Telegram export through the source port and prints one JSON object per observation, in the export's order and original time zone; `--from`/`--to` restrict the message id range inclusively, `--limit N` caps the output and `--json` prints one array. It exits 2 on a usage error and 1 on an unreadable export. It reads a saved export only: with `ANALYST_SOURCE_MODE=telegram` in the environment it refuses (exit 1) and names `analyst live`.

The `analyst run --export <dir>` console script composes the saved export with the channel profile, the deal engine and the output adapter into the message-to-result path and prints every result exactly as the engine yields it (`to_dict()`): one JSON object per line, or one array with `--json`, each with its flags, its `wire` support mark with the contract's gap notes, and the deal's state after it. `--from`/`--to` bound the message ids whose results are printed, inclusively; every message is still applied to the engine, so the ledger behind a printed result is in the state the whole export left it. `--photos` reads each message's chart photo with the configured OCR engine (`ANALYST_OCR_ENGINE`); without it, chart-sourced prices stay `null` with their flags, exactly as the text profile leaves them. `--summary` appends the ledger summary as plain text after the results — open deals with remainder and accumulated size, announced pendings, closed count, withdrawn tally, and counts of the run's results by kind, flag and wire note — and `--quiet` prints no results (with `--summary`, the summary alone). Exit codes are as for `observations`: 2 for a usage or settings error, 1 for an unreadable export. Nothing is persisted and no transport exists; the `wire` mark is printed as the domain set it and never resolved into a broker or core shape.

### Live receipt

The `analyst live` console script receives the channel's posts over the Telegram Bot API — a bot, never a user account, with the Bot API's long polling and the standard library only — and runs them through the same channel profile, deal engine and output adapter as a saved export, so a post yields the same results live as in the export. It needs the live settings in the environment: `ANALYST_SOURCE_MODE=telegram`, `ANALYST_CHANNEL_ID` (the channel's id as the Bot API names it, `-100…` for a channel) and `ANALYST_TELEGRAM_BOT_TOKEN`; `ANALYST_TELEGRAM_API_BASE` can point at another Bot API endpoint. The bot is added to the channel as an administrator with no rights beyond receiving posts, so each post arrives as a `channel_post`; or the owner (or an auto-relay) forwards the channel's posts to the bot's private chat or a test channel it is in, in which case the post arrives as a forwarded `message` and is unpacked to its original — the channel's message id and the original date (O28), so a yesterday's signal forwarded today is read as yesterday's and the same post forwarded twice is one message to the engine. Everything else the bot sees (other chats, its own correspondence, service messages) is skipped silently.

```sh
ANALYST_SOURCE_MODE=telegram ANALYST_CHANNEL_ID=-1001234567890 ANALYST_TELEGRAM_BOT_TOKEN=… analyst live [--limit N] [--json] [--summary] [--quiet]
```

Each post's results are printed as they arrive, one JSON object per line (flushed, for a pipe), or as one array at exit with `--json`; a post's photo is downloaded and read by the configured OCR engine as the photo arrives. `--limit N` stops after N Bot API updates were processed (a post of another chat counts as one); `--summary` prints the ledger summary on exit; `--quiet` prints no results; Ctrl-C ends the run cleanly, summary included. Exit codes: 0 on a clean end (the limit or an interrupt), 2 for a wrong command line, a rejected environment or an environment that is not the live one, 1 when the Bot API refused the call or could not be reached after the client's bounded retries (the status and Telegram's description are printed; the token never is). An edited post is applied as an amendment of that message's earlier facts: the ledger is replayed and one `correction` result naming the message goes out, never a second entry or exit. A deleted message never arrives over long polling — the Bot API has no such update — so a deletion is not an exit and nothing is retracted; a relay that reports deletions can feed them through the same transport, and the result is then a `no_signal` whose reason says the message was deleted. The ledger lives for the process only and nothing is persisted: a restart finds earlier deals as never announced (`U-NEVER-ANNOUNCED`), an edit of a message the process never saw is applied as a first sighting, and a reply to a message from before the restart is marked unresolved rather than guessed at.

The representative cases are checked against this composed path by a lab-owned harness under `reference/`, which the product code never imports:

```sh
uv run python reference/telegram-signals/expectations/check.py [--photos] [--only CASE_ID ...]
```

It runs the whole export once (about a third of a second per photo with `--photos`, well under a minute without), compares each case's expected results with the product's results for the case's messages as a subset match (every listed field equal, lists in order, `null` equal to `null`, unlisted fields free), prints one `PASS` or `FAIL` line per case — a failure names the differing field path and both values — then a count, and exits 0 only when every checked case passes. Without `--photos` a case that rests on a chart-read level fails on that field; with `--photos` a case whose chart level was left `null` by hand fails where the reader reads a price. The cases are the task setter's; the harness reports a disagreement and amends nothing.

The passing scaffold supplies the future reusable code starting state. A frozen baseline commit and accepted benchmark result remain unrecorded; [baseline preparation](.ai-factory/ROADMAP.md#phase-3--freeze-portable-starting-state-and-contracts) governs freezing that state. The canonical corpus and the owner's answers are recorded under [reference/telegram-signals/](reference/telegram-signals/).

Start with [CLAUDE.md](CLAUDE.md) for the project context and documentation index, and [.ai-factory/ROADMAP.md](.ai-factory/ROADMAP.md) for the planning sequence.
