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

The install exposes two commands. `analyst observations` and `analyst run` read the channel's saved export without network or credentials — [Reading the saved export](#reading-the-saved-export) and [Running the engine](#running-the-engine) document them — and `analyst run --live` reads the channel itself as it posts ([Running live](#running-live)):

```sh
uv run analyst observations --export reference/telegram-signals/ChatExport_2026-11-02_sample --summary
uv run analyst run --export reference/telegram-signals/ChatExport_2026-11-02_sample --summary
uv run analyst run --live --summary   # needs the two settings of Running live
```

The installed `analyst` package exposes `AnalystSettings` through `analyst.config`. Each construction reads the process environment: `ANALYST_SOURCE_MODE` selects `export` (the default) or `telegram`, `ANALYST_CHANNEL_ID` supplies an optional signed integer or `@username`, `ANALYST_TELEGRAM_BOT_TOKEN` supplies an optional Bot API token, `ANALYST_EXPORT_PATH` supplies an optional path to a saved export directory, kept as given (not made absolute), `ANALYST_CHARTS` selects `on` (the default: the prices the text leaves to the chart are read off it) or `off` (the text alone), and `ANALYST_PROFILE` names the channel profile the composition selects — `mozart`, the first channel's. Telegram requires a channel ID and a token; export requires neither; the export path is optional in both modes, and an empty value counts as unset. Invalid values fail validation. Constructing settings requires no network access or database, and export requires no credentials either; the chart reading needs no network — the OCR models ship inside the wheel and run on the CPU. The token is masked wherever the settings are shown.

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

Without `--export` the command reads `ANALYST_EXPORT_PATH`; `--charts` stands over `ANALYST_CHARTS`. `--since`/`--until` select the window `[since, until)` and first carry every earlier observation through the engine as context (`--no-context` omits it): the ledger the window's messages meet is the one a full run builds, and no result is emitted for the carried observations — the stream holds the window's results alone. `--id` selects messages by id the same way: the selected messages' results are printed, every other observation up to the last selected id is carried. `--out FILE` writes the JSON lines to a file. `--summary` prints one JSON object of tallies over the run — the results by action class (`signals.total` counts the one `retraction` record beside the signals: a retraction is a signal-class record that withdraws and replaces earlier results), the no-signals by reason, the records logged as important on their own line, the unhandled messages, the support marks, the uncertainty kinds and the markers carried, the anomaly markers, the divergences, the deals announced / open / closed / withdrawn at the end, and the time with the chart reads and their per-image cost — on stderr when the results go to stdout, on stdout with `--out`. The whole export with charts takes about four and a half minutes on one CPU machine (415 chart reads at about 0.6 s each); with charts off, about a second. A usage error — a missing export, a window whose `--since` is not before `--until`, an `--id` the export does not hold, an `--out` whose directory does not exist, a settings value the environment got wrong — exits with code 2 and one message on stderr, before anything is read when the arguments alone tell. The command needs no network and no credentials.

Every result carries the contract's meaning unnarrowed — the levels, the shares, the stop as the channel stated or drew it, the markers — and the output adapter adds what today's broker wire can carry: a `representative_price` for the one price slot, an `execution` type, a `support` mark and the `wire_notes` naming each limit met ([contract readiness](docs/workloads/telegram-signals.md#contract-readiness)). Nothing is clamped or reinterpreted to fit the wire; the adapter to the broker is a later one, outside this product. `uv run pytest tests/test_acceptance.py` runs the composed pipeline over the export against the accepted corpus, [reference/telegram-signals/expectations/](reference/telegram-signals/expectations/README.md), case by case.

## Running live

`analyst run --live` reads the channel as it posts and prints the same result lines as the export, each as it comes. It is the same composed engine — the first channel's profile over the chart extractor, the temporal deal engine — fed by another source: the live adapter does nothing but turn what Telegram delivers into the observations the export reader produces. The path is the Telegram **Bot API** through the bot that administers the channel (the owner's decision N4; for the smoke, `@mozart_analyst_2_bot` in «Mozart Analyst Test»), read through the library `python-telegram-bot`, which is loaded when a live run starts and at no other time.

```sh
# ANALYST_TELEGRAM_BOT_TOKEN and ANALYST_CHANNEL_ID come from the environment (the token is a Paperclip
# secret bound to it) — never from a command line
uv run analyst run --live --observations --summary
```

**The two settings.** `ANALYST_TELEGRAM_BOT_TOKEN` is the Bot API token of the bot and `ANALYST_CHANNEL_ID` the channel to read — its numeric id or its `@username`; both are required in telegram mode and validation fails without them. Updates from any other chat are ignored. `--live` stands over `ANALYST_SOURCE_MODE`; with `ANALYST_SOURCE_MODE=telegram` set, `analyst run` without `--live` refuses and says which of the two was meant.

**Where the token comes from.** A Paperclip secret, bound to the run's environment — never the repository, never a file in it, never a command line, and never a comment. The settings mask it wherever they are shown, the session's log never carries it, and an error names a refused token with it redacted.

**What the Bot API gives, and what it withholds.** It gives channel posts and their edits (with the time of the edit), replies, photos, and the forward origin of a forwarded post — the origin channel, its message id and the original date. An edit of a message the session already acted on is a revision: the engine acts on the corrected text alone — what the first revision did is withdrawn and the corrected facts are replayed in their place — and the revision goes to the warning log (O39). An edit the session meets without the original is the message itself, neither withdrawn from anything nor logged, and an edit into a correction of a wrong tag is that correction (OBS-2, FACT-8). It does not report deletions. Nor is a bot told what it does itself: its own posts and its own edits reach it as no update, and a forwarded post cannot be edited at all — an edit the engine is to act on is posted and edited by another account (the smoke procedure below). The delete rules (O29, O40) are therefore exercised through the export and synthetic observation path and the corpus's delete cases, never through this path, and nothing here simulates a delete. A forwarded post is unpacked to its origin, so the observation carries the origin channel's message id and original date (O28: a time-honest engine must not treat yesterday's signal as today's); a post whose origin is hidden keeps the forward's own time and carries the marker `forward_origin_hidden`.

**A start leads only what it hears.** The update offset is kept in memory only: a restart sees only what Telegram still delivers. A start — first or after a restart — therefore leads no deal whose announce it did not receive (O32, [LEDGER-8](docs/workloads/telegram-signals-contract.md#3-the-temporal-ledger-rules-channel-independent)): the channel's later messages about such a deal are logged, not acted on — an action under it is the `unborn_deal` record, logged as important: the warning log (O44). If the announce itself arrives later — a forward of it — the deal is led from that arrival on. A deal's whole history is the export's to read.

**While it runs.** Nothing of the channel is persisted: the engine's context is in memory for the session and the original observations stay the source of truth. A post is processed when it arrives, at its own time; posts delivered together are read in their original order, and nothing already logged is reordered. Each price the text leaves to the chart is read off the photo as it arrives; a photo the Bot API has no file to give, or that the network fails to deliver after the client's three retries, leaves its chart unread — the message is still read from its text (a deal is born from its announce's words) and the levels stay unresolved, with their marker, as with charts off — and its id goes under `charts_unread` in the summary's `live` block. Every record the engine logs as important — the warning log (RES-8): an unread chart, a deal that began outside the session (O44), an edit's revision (O39), an entry change without its chart (O41), a chart of an unknown grammar (O43), a bulk instruction whose targets stay unclear (O33), a close the engine cannot size (O46) — is logged once its message: one line on stderr as its results are printed. The same update delivered twice — a reconnect — yields one observation, recognized by channel, message id and observed time. Ctrl-C or SIGTERM ends the loop where it waits, the result in flight is finished and printed, and the session closes; the exit code is 0. A network failure that outlasts the client's three retries (14 s in all) ends the session with one line and exit 2: a restart resumes on what Telegram still delivers, and leads no deal whose announce it did not receive in that session.

**The options.** `--observations` prints each observation as it is read, in the form of `analyst observations`, before its results. `--out FILE` and `--summary` behave as in export mode; the summary ends with a `live` block — the channel, what stopped the loop, the updates ignored as other chats' and the duplicates, and the messages whose chart could not be read (`charts_unread`). The export's selections — `--export`, `--id`, `--since`, `--until`, `--no-context` — are refused with `--live`, as is `--observations` without it.

**The smoke procedure for the test channel.** [docs/live-smoke.md](docs/live-smoke.md) holds the evidence of the smoke as it was run on 2026-12-10 and its status; this is the procedure as that run left it.

1. **Rights.** The bot administers «Mozart Analyst Test» (N4); `getChatMember` shows an administrator with the right to post and to edit.
2. **The probes.** Eight messages of the real channel — 8704 (announce-market), 8713 (take), 8920 (retraction), and one whole deal, `inj_l_5`: 9034, 9053, 9066, 9067, 9072 — which the owner forwards into the test channel, a few seconds apart, in that order. Either start the run before anything is forwarded, so that it receives every probe as it comes, or forward first and start within a day: the bot keeps what it has not confirmed for a day, and a run that starts after the forwards still receives them, in their forward order. `analyst run --live --observations --out live.jsonl --summary`. A forward keeps the original message id and date (O28). The second option holds for forwards in their originals' chronological order only: a delivered batch is sorted by the originals' dates, so a plain copy — dated as it is posted — is read after every forward of an older message.
3. **The edit probe (O39).** Once the eight are processed, one message is edited — «закрыл треть по 3.89$» → «закрыл половину по 3.89$» — and the run receives `edited_channel_post`, acts on the corrected text only and logs the revision in the warning log. The message edited is a **plain copy of 9053, posted by the owner among the forwards — after 9034, before 9066 — and edited from the owner's own account**. The Bot API refuses to edit a forwarded post («Message can't be edited»), and a bot is delivered neither its own posts nor its own edits: it can neither post the copy nor make the edit and be told of it. (Its edit of the owner's post is accepted; no update comes of it to the bot.) A copy carries the test channel's message id and date. An edit probe therefore needs the run listening while the probes are posted, so that the copy is read between the forwards that bracket it — as session D did.
4. **Stop.** SIGINT once the edit is processed; in any case within 15 minutes. The exit code is 0.
5. **The export path** on the same eight messages, alone as the live session saw them: `analyst run --export reference/telegram-signals/ChatExport_2026-11-02_sample --id 8704 --id 8713 --id 8920 --id 9034 --id 9053 --id 9066 --id 9067 --id 9072 --no-context`.
6. **Compare.** The forwarded, unedited probes give the same records line for line, with two differences that are by design: the event id's source name (`telegram:` against `export:`), and `reply_to`, null on the live side because a forward carries no reply link. The plain copy is compared by content — its message id and date are the test channel's. The edited message is compared with the scripted path: what the suite's fake live source gives for the same two revisions.

[docs/live-smoke.md](docs/live-smoke.md) holds the evidence of the smoke and its status.

## Acceptance

[docs/acceptance.md](docs/acceptance.md) is the acceptance report of the composed product (roadmap Phase 8): the results by action class beside the accepted corpus, the declared differences, the uncertain and the unsupported outcomes with their messages, the anomaly markers, the lifecycles of the deals the task names, the corpus's provenance and the rulings that bind it. Its tables are rendered from an actual run and held to the build by tests, so the report cannot drift from the engine unnoticed:

```sh
uv run analyst run --export reference/telegram-signals/ChatExport_2026-11-02_sample --summary --out results.jsonl   # about 4 min 30 s, charts on
uv run python tests/acceptance_report.py results.jsonl                      # print the report's tables for that run
uv run python tests/acceptance_report.py results.jsonl --in-place docs/acceptance.md   # write them back between the report's markers
```

The same input gives an identical output: two runs of the command write byte-identical files, the acceptance harness's replay of the recorded OCR readings equals the real run record for record, and `uv run pytest tests/test_acceptance.py` asserts both the corpus agreement and that the report's tables and summary are the composed run's own.

Start with [CLAUDE.md](CLAUDE.md) for the project context and documentation index.
