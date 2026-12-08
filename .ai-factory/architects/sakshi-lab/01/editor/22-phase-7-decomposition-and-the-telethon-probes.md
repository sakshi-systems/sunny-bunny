Writer: `a39f240e99a435c07`, relieved 2026-12-08.

# Editor hand snapshot — the Phase 7 decomposition and the Telethon probes

Repo `/Users/Shared/sakshi-lab/testlab-sakshi`, branch `product/signal-engine`, HEAD read as `5ed2f1b`. I (this editor) wrote nothing in the repo and committed nothing. Predecessor: `21-phase-7-docs-step.md`. My one round was a REPORT-ONLY run of `roadmap-decompose` over Phase 7, then this relief order.

## Where the work lies

- The full report (eight sections: the cut, 14 draft contract lines with gate answers and full draft specs 0057 to 0070, pinned values and sources, the guess register, the gaps, green-ness between tasks, tests that change expectation, flags) is `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/ed23/phase-7-decomposition.md`. It is the record; this snapshot does not restate it. The scratchpad may vanish; if it does, the report is lost and the decomposition is redone from the docs, note 07 and this method.
- Scratch also holds `ed23/lines.py` and `ed23/lines.json` (the 14 contract lines and their length count, 700 to 892 characters each, counted with the engine's command, `Spec:` tag included) and `ed23/probe/` (below).

## The cut and the reasoning behind it

- 14 tasks: 7.1 engine entry `step_revised`; 7.2 edit and delete types plus flow branches; 7.3 registry under the configured channel id; 7.4 `RelaySettings`; 7.5 Telethon dependency, pyright setting, message conversion; 7.6 edit conversion; 7.7 delete conversion; 7.8 whole-export conversion check (test-only); 7.9 relay for messages with port error and client facade; 7.10 relay for edits and deletions; 7.11 outer layer `run`, mode refusal, live branch, CLI, import test; 7.12 pure comparison and statement; 7.13 history fetch; 7.14 owner's step command.
- I applied the Atomicity Gate recursively, which cut finer than the architect's recorded expectation ("types + flow branches + entry in one task"). 7.1 stands alone because it takes an `Outcome` and needs no new type, as 6.5 did before the flow existed. 7.2 keeps union and branches together because `assert_never` fails pyright between them (probe e). 7.10 (edit and deletion together) and 7.11 (outer layer, telegram branch, CLI together, the largest task) are the two places where a strict reading of the gate could split further; I kept them and flagged both.
- The note's preparation "give the OCR reader's root a live meaning" needs no task: `RapidOcrChartReader(root)` already takes any root.

## Probe method (the Telethon 1.46.0 venv)

Directory `.../scratchpad/ed23/probe/` holds a Python 3.12 venv made with `uv venv` and `uv pip install telethon pyright` (Telethon 1.46.0, pyright 1.1.414, the same pyright as the repo's lock). Each probe ran under a `pyrightconfig.json` in that directory (strict, `venvPath` `.`, `venv` `.venv`, `include` one file; I rewrote the file per probe), run with the repo's `.venv/bin/pyright` so the version matched. The probe files are `probe_a.py` to `probe_f.py`:

- `probe_a.py`, Telethon used directly, default config: strict fails with `Stub file not found for "telethon"` and `"telethon.tl"` (`reportMissingTypeStubs`; the library has no `py.typed`), `message.date` is `datetime | None`, `event.message.id` is unknown, and `await client.is_user_authorized()` is reported as "None is not awaitable".
- `probe_b.py`, the same with `reportMissingTypeStubs` off: constructing `types.Message(...)` with `PeerChannel`, `MessageMediaPhoto`, `MessageReplyHeader` gives zero errors under strict and constructs at runtime.
- `probe_c.py`, client-side use with the setting off: nine strict errors (`event.message`, `event.deleted_ids`, `download_media`, `iter_messages`, `is_user_authorized`). The client side stays untyped even with the stub error silenced.
- `probe_d.py`, the same calls through local `Protocol`s and one `cast(Client, TelegramClient(...))`: zero errors beyond two unused imports I left in. This is the pin for the client facade in spec 0065.
- `probe_e.py`, no Telethon: a three-member union with a `match` of one case ends in `assert_never` and reports `Argument of type "E | D" ... "Never"`; with all three cases zero. This is the pin for spec 0058.
- `probe_f.py`, built Telethon objects (voice and video `MessageMediaDocument`, `Document`, `MessageMediaPoll` with `TextWithEntities`, `MessageMediaPhoto` with `PhotoSize`, an edited `Message` with `edit_date`, `MessageService`): zero strict errors with the setting off, and runs. This is the pin for the helper `tests/native_messages.py`.

Runtime facts read from the library in the venv: `Poll.question` and `PollAnswer.text` are `TextWithEntities` (`.text`); `TelegramClient.__init__` has `sequential_updates`, `auto_reconnect`, `connection_retries`; `client.disconnected` is a property returning a `Future` bound to the loop the client was built in (so the client is built inside the running loop); `events.NewMessage(chats=-100123).chats` read back as the int `-100123`; `iter_messages` has `min_id`, `max_id`, `reverse`; `start()` takes `phone`, `password`, `code_callback`; `MessageDeleted.Event.__init__` takes `deleted_ids`. One probe constructed a client and Telethon wrote `/tmp/x_probe_session.session`, which I deleted.

Repo-side probes (no files written): `AnalystSettings` ignores `ANALYST_TELEGRAM_*` variables (ran with the variables set); `.venv/bin/python -I -c "import analyst.app, analyst.adapters.telegram"` resolves the package and `telethon` is not in `sys.modules` (and `asyncio` already is, so the import test must name `telethon`, not `asyncio`).

## Judgment calls and what the user or the heads have not ruled

- I chose `reportMissingTypeStubs = false` in `[tool.pyright]` for the SDK. This relaxes a setting; Phase 5's spec 0039 pinned "no relaxation of the pyright settings" for its own libraries. The architect has not ruled. Alternatives are a local stub package or a per-file directive.
- The login and session creation are in no doc. I pinned interactive `start()` in the owner's step only, and an unauthorized session makes the relay raise. This is the likeliest silent hole.
- The docs-step snapshot left the setting names, the command name and the adapter's conditions to the specs; I invented `RelaySettings`, the four `ANALYST_TELEGRAM_*` variables, `TelegramRelay`, `SourceFailedError`, `run`, `SourceModeMismatchError`, `MissingRelaySettingsError`, `check_live` and `analyst-live-check`. All are marked guesses in the report. The coordinator may prefer a docs step that fixes the names first.
- Exit codes (2 refusal, 1 relay failure, 0 and 1 for the owner's step) are mine; the docs fix none.
- Where the owner's step lives (composition `check_live`, adapters for comparison and fetch, a second command in `adapters/cli`) is not in ARCHITECTURE; its `adapters/cli` line says "the one command" and Dependency Rules say `app` holds two modules. Flagged for architect 04.

## What will slip first

- The sandbox: `uv lock` and `uv sync` for the new dependency need network (spec 0061); a hand's sandbox may lack it.
- The loop idle between yields (the razor's single-thread drive, `run_until_complete` per yield) while OCR runs is unmeasured and only the owner's live run exercises it.
- The Telethon behaviours I could not verify offline (marked id in `chats`, the `download_media` suffix, deletion events with `chats`, `edit_date` on an edit event, `PhotoSize` pixel size against the export's image) are listed in the report's guess register.
- My own context at relief: moderate, no compact.
