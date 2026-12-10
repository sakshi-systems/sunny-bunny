# The live smoke of Phase 7 — «Mozart Analyst Test»

The smoke runs `analyst run --live` against the test channel and sets what it produced for three probes
beside the export path's results for the same messages. This file holds its evidence — observations and
results, never a token.

## Status: not performed against the live channel

Checked on 2026-12-10, by the implementing run:

- The run's environment carries no `ANALYST_TELEGRAM_BOT_TOKEN`.
- The metadata route `GET /api/agents/me/secrets` refused the run's credential with `403 — Agent secret
  access requires a run-bound agent token`: the shell carries the agent's own key, not a run-bound token.
- The company's secret catalog (`GET /api/companies/{companyId}/secrets/catalog` — names and status, never
  values) holds six secrets and none is the bot token, and none of the agent's environment bindings is
  `ANALYST_TELEGRAM_BOT_TOKEN`.

With no token the bot's rights in the test channel could not be read either (`getChatMember` needs it).

**The one human action that unblocks it:** enter the token of `@mozart_analyst_2_bot` as a company secret
(New secret on the company's Settings → Secrets page) and bind it to Angmar's environment as
`ANALYST_TELEGRAM_BOT_TOKEN`. The smoke then follows
[the procedure in the README](../README.md#the-smoke-procedure-for-the-test-channel): the run waits with
`analyst run --live` while the owner forwards 8704, 8713 and 8920 from the real channel into the test
channel, and its evidence is appended below — observation lines, result lines, the summary's `live` block
and the export comparison.

## What the smoke will show: the rehearsal

The same three probes delivered to the live path through a scripted client in place of the real one — the
Bot API's own message shape, the export's own bytes for text and photos, no network — with charts on, the
default. `uv run pytest tests/test_cli_live.py tests/test_live_composition.py -q` runs the same script.

The observations as the live loop read them (here the test channel's id and the export's photo paths stand
in for the real channel's id and the Bot API's file ids):

```json
{"source":"telegram","id":8704,"kind":"message","sent_at":"2026-01-14T18:55:03Z","observed_at":"2026-01-14T18:55:03Z","reply_to":null,"text":"📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1","media":[{"kind":"photo","path":"photos/photo_5761@15-01-2026_00-55-03.jpg"}],"forwarded":true,…}
{"source":"telegram","id":8713,"kind":"message","sent_at":"2026-01-19T09:54:18Z","observed_at":"2026-01-19T09:54:18Z","reply_to":8707,"text":"#xmr_l_2 - закрыл 75% позы\n\nСтоп в БУ","media":[{"kind":"photo","path":"photos/photo_5767@19-01-2026_15-54-18.jpg"}],"forwarded":true,…}
{"source":"telegram","id":8920,"kind":"message","sent_at":"2026-04-16T19:38:12Z","observed_at":"2026-04-16T19:38:12Z","reply_to":8915,"text":"извиняюсь, это #vet_l_5, а не #neo_l_3","media":[],"forwarded":true,…}
```

Each forward is unpacked to its origin: the id and the time are the original's, not the forward's (O28).

The results — four lines from the live path, four from the export path for the same three messages read
alone (`--id 8704 --id 8713 --id 8920 --no-context`), the same records line for line, the source named
`telegram` on one side and `export` on the other:

| Message | What the session made of it | Record |
|---|---|---|
| 8704 | announce-market, read off its chart | `entry_market` — `zen_l_1`, entry 12.16 · take 16.38 · stop 7.93, origin `chart` |
| 8713 | a take and a stop under a deal the session never heard announced | `unborn_deal` ×2 — `xmr_l_2` (`TAKE`, `STOP_SET`), marker `context_before_window` |
| 8920 | a correction of a fact the session never saw | `unhandled` — `vet_l_5`, markers `ignored_extra_text`, `message_not_processed` |

How to read the last two rows: the three probes belong to three different deals and only one announce is
among them. A session that receives them alone leads only `zen_l_1`; the take and the retraction are
logged, not acted on (O32, LEDGER-8 — a start leads no deal whose announce it did not receive). In the
saved export, where the engine saw every announce, the same two messages are a `take` at 712.3 for 75 %
and a `stop_set` (8713), and a `retraction` (8920); a live session that has seen those announces produces
the same — over the whole export the live source and the export reader give the same 793 results, line for
line (`test_a_fake_live_source_yields_the_same_results_as_the_export_reader_for_equivalent_observations`).

The summary of the rehearsal's session:

```json
{"observations":3,"context_observations":0,"results":4,"signals":{"total":1,"by_action":{"entry_market":1}},"no_signals":{"total":3,"by_reason":{"unhandled":1,"unborn_deal":2}},"deletes":0,"charts":{"images":2,"seconds":1.245,"per_image_seconds":0.6223},"live":{"channel":-1001234567890,"stopped_by":"SIGINT","ignored_updates":0,"duplicate_updates":0}}
```

Two photos were fetched through the client and read (8704's and 8713's); no deletion is reported on this
path and none is simulated.

## The live run's evidence

_Appended when the smoke has run._
