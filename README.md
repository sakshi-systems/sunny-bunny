# sunny-bunny

![A glowing bunny leaping across a sunlit wall](assets/sunny-bunny.png)

> The root of sunny bunnies: the clean assignment of a Telegram signal engine.

*Sunny bunny* is the English of the Russian «солнечный зайчик», the spot of light a mirror throws on a wall. This repository is the root of the sunny bunnies: everything that grows from it is one. The metaphor belongs to the root alone; a branch that carries a build is named for the system that built it, never "bunny".

## What it is

The clean assignment: the Telegram signal engine of one channel, with nothing around it but what the product needs. It holds the product's governing docs, its architecture, the product roadmap, the reference of the channel (a saved export and the owner's answers) and the starting scaffold, a typed Python package with environment configuration and runnable gates. On `main` the signal engine is not built; the scaffold is its starting state.

## How it grows

`main` is the reference spec every agent system builds against, and it never receives a build. Each agent system builds on a branch of its own from `main`, named for the system that built it, and the branch stays as a living example of what that system made of the assignment.

From this root a tree of tests grows. Its nodes are later assignments, a time driver for the engine for example, and each node can be given to every system to develop in turn.

## Repository setup

The repository's `origin` is [sakshi-systems/sunny-bunny](https://github.com/sakshi-systems/sunny-bunny.git).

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

These commands check strict typing, lint and import ordering, and the test suite. Their configuration and dependency declarations live in [pyproject.toml](pyproject.toml).

The install exposes two commands, each reading the channel's saved export without network or credentials — [Reading the saved export](#reading-the-saved-export) and [Running the engine](#running-the-engine) document them:

```sh
uv run analyst observations --export reference/telegram-signals/ChatExport_2026-11-02_sample --summary
uv run analyst run --export reference/telegram-signals/ChatExport_2026-11-02_sample --summary
```

The installed `analyst` package exposes `AnalystSettings` through `analyst.config`. Each construction reads the process environment: `ANALYST_SOURCE_MODE` selects `export` (the default) or `telegram`, `ANALYST_CHANNEL_ID` supplies an optional signed integer, `ANALYST_EXPORT_PATH` supplies an optional path to a saved export directory, kept as given (not made absolute), `ANALYST_CHARTS` selects `on` (the default: the prices the text leaves to the chart are read off it) or `off` (the text alone), and `ANALYST_PROFILE` names the channel profile the composition selects — `mozart`, the first channel's. Telegram requires a channel ID; export does not; the export path is optional in both modes, and an empty value counts as unset. Invalid values fail validation. Constructing settings requires no credentials, network access or database; the chart reading needs no network either — the OCR models ship inside the wheel and run on the CPU.

The channel's saved export is [reference/telegram-signals/ChatExport_2026-11-02_sample/](reference/telegram-signals/ChatExport_2026-11-02_sample/), and the owner's answers to the questions an earlier run put to him are in [reference/telegram-signals/owner-answers.md](reference/telegram-signals/owner-answers.md); they are not a complete set of expected results.

## Reading the saved export

The `analyst` console script reads a saved Telegram Desktop HTML export through the engine's intake port and prints its source observations — the channel-independent records of [the contract](docs/workloads/telegram-signals-contract.md#1-source-observations-channel-independent), section 1: message id, send time in UTC, reply link, text with its line breaks, photo references, and the forwarded, voice and edited markers. It holds no engine logic and is no second store: every run reads the export again.

```sh
uv run analyst observations --export reference/telegram-signals/ChatExport_2026-11-02_sample --summary
# {"messages":576,"photos":470,"replies":330,"edits":0,"deletes":0,"voice":2,"window":576,"context":0}
uv run analyst observations --export reference/telegram-signals/ChatExport_2026-11-02_sample --id 8700 --id 8701
```

Without `--export` the command reads `ANALYST_EXPORT_PATH`. Every observation is one JSON object per line (UTF-8, fixed key order, times as RFC 3339 UTC). `--since`/`--until` select the window `[since, until)` and first supply every earlier observation flagged `context_only` (`--no-context` omits it); `--limit` truncates the output. A missing or invalid export, or a usage error, exits with code 2 and a message on stderr. The command needs no network and no credentials.

What the export cannot show is marked, not guessed: an edit it only marks is carried as `edited` with the edit time unset and the marker `edit_time_unknown`; a photo whose file the export does not hold keeps its reference with the marker `photo_file_missing`; the export carries no deletes.

## Running the engine

`analyst run` reads the same export through the composed engine — the first channel's profile over the chart extractor, the temporal deal engine — and prints the results: one JSON object per line, a signal or a no-signal, in the observations' original order. With charts on (the default) every price the text leaves to the chart is read off the message's screenshot in process (RapidOCR on the CPU, models in the wheel, no network); with `--charts off` the levels stay unresolved with their marker, as the text alone read them.

```sh
uv run analyst run --export reference/telegram-signals/ChatExport_2026-11-02_sample --out results.jsonl --summary
uv run analyst run --export reference/telegram-signals/ChatExport_2026-11-02_sample --id 8702 --id 8703 --id 8741
uv run analyst run --export reference/telegram-signals/ChatExport_2026-11-02_sample --since 2026-04-17 --until 2026-04-18 --charts off --summary
```

Without `--export` the command reads `ANALYST_EXPORT_PATH`; `--charts` stands over `ANALYST_CHARTS`. `--since`/`--until` select the window `[since, until)` and first carry every earlier observation through the engine as context (`--no-context` omits it): the ledger the window's messages meet is the one a full run builds, and no result is emitted for the carried observations — the stream holds the window's results alone. `--id` selects messages by id the same way: the selected messages' results are printed, every other observation up to the last selected id is carried. `--out FILE` writes the JSON lines to a file. `--summary` prints one JSON object of tallies over the run — the results by action class, the no-signals by reason, the records logged as important on their own line, the unhandled messages, the support marks, the uncertainty kinds and the markers carried, the anomaly markers, the divergences, the deals announced / open / closed / withdrawn at the end, and the time with the chart reads and their per-image cost — on stderr when the results go to stdout, on stdout with `--out`. The whole export with charts takes about four and a half minutes on one CPU machine (415 chart reads at about 0.6 s each); with charts off, about a second. A usage error — a missing export, a window whose `--since` is not before `--until`, an `--id` the export does not hold, an `--out` whose directory does not exist, a settings value the environment got wrong — exits with code 2 and one message on stderr, before anything is read when the arguments alone tell. The command needs no network and no credentials.

Every result carries the contract's meaning unnarrowed — the levels, the shares, the stop as the channel stated or drew it, the markers — and the output adapter adds what today's broker wire can carry: a `representative_price` for the one price slot, an `execution` type, a `support` mark and the `wire_notes` naming each limit met ([contract readiness](docs/workloads/telegram-signals.md#contract-readiness)). Nothing is clamped or reinterpreted to fit the wire; the adapter to the broker is a later one, outside this product. `uv run pytest tests/test_acceptance.py` runs the composed pipeline over the export against the accepted corpus, [reference/telegram-signals/expectations/](reference/telegram-signals/expectations/README.md), case by case.

Start with [CLAUDE.md](CLAUDE.md) for the project context and documentation index.
