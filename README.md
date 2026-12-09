# sunny-bunny

![A glowing bunny leaping across a sunlit wall](assets/sunny-bunny.png)

> The root of sunny bunnies: the clean assignment of a Telegram signal engine.

*Sunny bunny* is the English of the Russian «солнечный зайчик», the spot of light a mirror throws on a wall. This repository is the root of the sunny bunnies: everything that grows from it is one. The metaphor belongs to the root alone; a branch that carries a build is named for the system that built it, never "bunny".

## What it is

The clean assignment: the Telegram signal engine of one channel, with nothing around it but what the product needs. It holds the product's governing docs, its architecture, the product roadmap, the reference of the channel (a saved export and the owner's answers) and the starting scaffold, a typed Python package with environment configuration and runnable gates. The signal engine is not built; the scaffold is its starting state.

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

The installed `analyst` package exposes `AnalystSettings` through `analyst.config`. Each construction reads the process environment: `ANALYST_SOURCE_MODE` selects `export` (the default) or `telegram`, `ANALYST_CHANNEL_ID` supplies an optional signed integer, and `ANALYST_EXPORT_PATH` supplies an optional path to a saved export directory, kept as given (not made absolute). Telegram requires a channel ID; export does not; the export path is optional in both modes, and an empty value counts as unset. Invalid values fail validation. Constructing settings requires no credentials, network access or database.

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

Start with [CLAUDE.md](CLAUDE.md) for the project context and documentation index.
