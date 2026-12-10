# The live smoke of Phase 7 — «Mozart Analyst Test»

The smoke runs `analyst run --live` against the test channel and sets what it produced for the probes beside the
export path's results for the same messages. This file holds its evidence — observations and results, never a
token.

## Status: performed against the live channel on 2026-12-10

Run on 2026-12-10 against «Mozart Analyst Test» (`-1005690537237`), read through `@mozart_analyst_2_bot`, at `784ffa9` —
the head of `paperclip/build` that holds the item-7 fix of the MUSA-15 review — on a clean tree. What Telegram
really delivers became the observation the export reader produces, and the same results followed: eight
observations read, five photos fetched and read, the deal `inj_l_5` led from its announce to its final take, the
two warnings for a deal the session never heard announced, and the edit's warning. No defect was found in the
code, and nothing of it was changed for the smoke.

It took four sessions. The first and the last carry the evidence; the two between them are why the edit probe has
the shape it has — two facts of the Bot API that the README's procedure and the task's brief did not hold:

- **The Bot API refuses to edit a forwarded post.** `editMessageText` of the forward of 9053 answered
  `BadRequest: Message can't be edited` (session A). An edit probe needs a post that is not a forward.
- **A bot is delivered neither its own posts nor its own edits.** The eight copies the bot itself posted produced
  no update in 287 seconds (session B). The bot's `editMessageText` of the board's plain copy of 9053 was accepted
  — the text changed — and produced no update either (session C). So the message that is edited is posted **and
  edited from the owner's account**; the bot reads it.

| Session | Started–stopped (UTC) | How the probes came | What it shows |
|---|---|---|---|
| A | 12:07:59–12:08:08 | the board's second posting: eight forwards, queued before the run | the eight as forwards — ten results, the export path's records line for line |
| B | 12:10:40–12:15:27 | the bot's own copies (test-channel messages 31–38), posted while the run listened | nothing was delivered to the bot: zero observations |
| C | 12:18:30–12:26:14 | the third posting: seven forwards and the board's plain copy of 9053 (message 43), read as they came; then the bot's edit of 43 | the eight read in their order; the bot's edit accepted, no update delivered |
| D | 12:27:16–12:49:54 | the fourth posting, as the third's; then the board's own edit of the plain copy | the complete procedure: the eight, the edit's warning |

### Rights (step 1)

Read before the first session, the token never shown — `getMe`, `getChat`, `getChatMember`, `getWebhookInfo`;
`getUpdates` was never called by hand:

```json
{"checked_at": "2026-12-10T12:07:39+00:00", "getMe": {"is_bot": true, "username": "mozart_analyst_2_bot", "first_name": "mozart_analyst_2_bot"}, "getChat": {"id": -1005690537237, "type": "channel", "title": "Mozart Analyst Test", "username": null}, "getChatMember": {"status": "administrator", "can_post_messages": true, "can_edit_messages": true, "can_delete_messages": true}, "getWebhookInfo": {"url": null, "pending_update_count": 8, "has_custom_certificate": false, "last_error_date": null}}
```

The bot is an administrator with the right to post and to edit; no webhook is set; the queue held the eight
forwards of the second posting.

### Session D — the complete procedure, at `784ffa9`

The commands, from the repository root, on a clean tree:

```sh
analyst run --live --observations --out live.jsonl --summary        # started first, and left listening
analyst run --export reference/telegram-signals/ChatExport_2026-11-02_sample --id 8704 --id 8713 --id 8920 \
    --id 9034 --id 9053 --id 9066 --id 9067 --id 9072 --no-context   # the export path, after the session
```

The run was started at 2026-12-10T12:27:16 UTC and listened while the board, from the owner's account, posted the
fourth posting; it was stopped with one SIGINT to its process group once the edit was processed. The eight came
21½ minutes into the session and were read in their posting order, the plain copy between 9034 and 9066; the
edit came at 12:49:49 UTC and its record was out five seconds later, when the session was stopped: 70 seconds
from the first probe to the stop. All the rest of the session's 1358 s was the wait for the posting — past the brief's
«within 15 minutes», a bound written for probes already queued: nothing was read while the session waited.

The board's answer to the card, its own words:

> Posted and edited by the board from the owner's account, 2026-12-10: forwards of 8704, 8713, 8920, 9034 at 12:48:45–12:48:58 UTC (test-channel 47–50); the plain message «#inj_l_5 - закрыл треть по 3.89$» / empty line / «Без БУ пока что» at 12:49:02 (51); forwards of 9066, 9067, 9072 at 12:49:06–12:49:15 (52–54). Message 51 edited from the same account at 12:49:49 UTC to «#inj_l_5 - закрыл половину по 3.89$» / empty line / «Без БУ пока что».

The log of the session:

```text
2026-12-10 12:27:16.780 started pid 370393: analyst run --live --observations --out live.jsonl --summary
2026-12-10 12:49:35.923 the eight processed after 1339.1 s: [(8704, 'message', True, '2026-01-14T18:55:03Z'), (8713, 'message', True, '2026-01-19T09:54:18Z'), (8920, 'message', True, '2026-04-16T19:38:12Z'), (9034, 'message', True, '2026-05-01T19:01:43Z'), (51, 'message', False, '2026-12-10T12:49:02Z'), (9066, 'message', True, '2026-05-08T10:14:23Z'), (9067, 'message', True, '2026-05-08T11:04:34Z'), (9072, 'message', True, '2026-05-09T07:09:21Z')]
2026-12-10 12:49:35.923 the plain copy of 9053: [(51, '2026-12-10T12:49:02Z')]
2026-12-10 12:49:49.444 the edit arrived: id 51, observed at 2026-12-10T12:49:49Z, text '#inj_l_5 - закрыл половину по 3.89$\n\nБез БУ пока что'
2026-12-10 12:49:54.460 the edit's results: [('telegram:51#0', 'retraction', 'important')]
2026-12-10 12:49:54.676 stopped by SIGINT after 1357.9 s of wall time; exit code 0
2026-12-10 12:49:54.677 results in live.jsonl: 11; observations: 9; stderr lines: 2
```

Exit code 0. The stop was taken where the loop waits; the edit in flight was finished and printed.

**The observations as the loop read them** — nine lines: seven forwards, each unpacked to its origin (O28: the
real channel's message id and date), the plain copy of 9053 under its own test-channel id and date, and the
edit of that copy, observed at the edit's time:

```json
{"source":"telegram","id":8704,"kind":"message","sent_at":"2026-01-14T18:55:03Z","observed_at":"2026-01-14T18:55:03Z","reply_to":null,"text":"📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1","media":[{"kind":"photo","path":"AgACAgIAAyEFAAMBUy61FQADD2saON2wJIQMHKnRnggk4kmiHASYAAKmC2sbIWhAS87HFyrQgcohAQADAgADeQADPQQ"}],"forwarded":true,"voice":false,"edited":false,"edited_at":null,"joined":false,"context_only":false,"markers":[]}
{"source":"telegram","id":8713,"kind":"message","sent_at":"2026-01-19T09:54:18Z","observed_at":"2026-01-19T09:54:18Z","reply_to":null,"text":"#xmr_l_2 - закрыл 75% позы\n\nСтоп в БУ","media":[{"kind":"photo","path":"AgACAgIAAyEFAAMBUy61FQADEGsaOOHoRC2QEdw0R3RbEuxw0--PAAKJDmsbvKFxS69LxHKC97CiAQADAgADeAADPQQ"}],"forwarded":true,"voice":false,"edited":false,"edited_at":null,"joined":false,"context_only":false,"markers":[]}
{"source":"telegram","id":8920,"kind":"message","sent_at":"2026-04-16T19:38:12Z","observed_at":"2026-04-16T19:38:12Z","reply_to":null,"text":"извиняюсь, это #vet_l_5, а не #neo_l_3","media":[],"forwarded":true,"voice":false,"edited":false,"edited_at":null,"joined":false,"context_only":false,"markers":[]}
{"source":"telegram","id":9034,"kind":"message","sent_at":"2026-05-01T19:01:43Z","observed_at":"2026-05-01T19:01:43Z","reply_to":null,"text":"📌 INJ / USDT - 4H\n\nС текущих\n\n#inj_l_5","media":[{"kind":"photo","path":"AgACAgIAAyEFAAMBUy61FQADEmsaOOqvMobXk22edRW9rkm8OHBwAALBGmsbpvupSykqhh9lzn69AQADAgADeQADPQQ"}],"forwarded":true,"voice":false,"edited":false,"edited_at":null,"joined":false,"context_only":false,"markers":[]}
{"source":"telegram","id":51,"kind":"message","sent_at":"2026-12-10T12:49:02Z","observed_at":"2026-12-10T12:49:02Z","reply_to":null,"text":"#inj_l_5 - закрыл треть по 3.89$\n\nБез БУ пока что","media":[],"forwarded":false,"voice":false,"edited":false,"edited_at":null,"joined":false,"context_only":false,"markers":[]}
{"source":"telegram","id":9066,"kind":"message","sent_at":"2026-05-08T10:14:23Z","observed_at":"2026-05-08T10:14:23Z","reply_to":null,"text":"#inj_l_5 - стоп перевел в БУ","media":[],"forwarded":true,"voice":false,"edited":false,"edited_at":null,"joined":false,"context_only":false,"markers":[]}
{"source":"telegram","id":9067,"kind":"message","sent_at":"2026-05-08T11:04:34Z","observed_at":"2026-05-08T11:04:34Z","reply_to":null,"text":"#inj_l_5 - закрыл еще 17% позы, на руках осталась половина","media":[{"kind":"photo","path":"AgACAgIAAyEFAAMBUy61FQADFWsaOPazCicuMlJnU7Vr-O0m53i7AAJWFGsbn-XxS_VWJ7_XmTYeAQADAgADeAADPQQ"}],"forwarded":true,"voice":false,"edited":false,"edited_at":null,"joined":false,"context_only":false,"markers":[]}
{"source":"telegram","id":9072,"kind":"message","sent_at":"2026-05-09T07:09:21Z","observed_at":"2026-05-09T07:09:21Z","reply_to":null,"text":"#inj_l_5 - прошил финальный тейк\n\nСделка закрыта ✔️","media":[{"kind":"photo","path":"AgACAgIAAyEFAAMBUy61FQADFmsaOPqC2G9f_KGbj6I6bBYuvkg7AALbE2sbn-X5S7LVbsQXKeXYAQADAgADeQADPQQ"}],"forwarded":true,"voice":false,"edited":false,"edited_at":null,"joined":false,"context_only":false,"markers":[]}
{"source":"telegram","id":51,"kind":"edit","sent_at":"2026-12-10T12:49:02Z","observed_at":"2026-12-10T12:49:49Z","reply_to":null,"text":"#inj_l_5 - закрыл половину по 3.89$\n\nБез БУ пока что","media":[],"forwarded":false,"voice":false,"edited":true,"edited_at":"2026-12-10T12:49:49Z","joined":false,"context_only":false,"markers":[]}
```


**The result lines** — eleven: the eight's, then the edit's `retraction` record:

```json
{"event_id":"telegram:8704#0","action":"entry_market","message_id":8704,"source":"telegram","sent_at":"2026-01-14T18:55:03Z","observed_at":"2026-01-14T18:55:03Z","reply_to":null,"deal":"zen_l_1","levels":[{"role":"entry","price":12.16,"share":1.0,"origin":"chart","color":"purple"},{"role":"take","price":16.38,"share":1.0,"origin":"chart","color":"green"},{"role":"stop","price":7.93,"share":null,"origin":"chart","color":"red"}],"markers":[],"divergences":[],"uncertainties":[],"notes":[],"extends_deal":null,"side":"long","symbol":"ZEN","quote":"USDT","timeframe":"1D","size_sp":1.0,"position_size_sp":1.0,"flags":[],"commodity":false,"take_deferred":false,"representative_price":12.16,"reference_price":null,"execution":"market","share":{"basis":"original","of_original":null,"of_free_remaining":null},"closes_deal":false,"stop":{"kind":"candle_close","basis":null,"price":7.93,"timeframe":"1D","origin":"chart"},"support":"unsupported","wire_notes":["candle_close_stop_not_carryable"],"ledger_state":"open","scope":null}
{"event_id":"telegram:8713#0","action":"unborn_deal","message_id":8713,"source":"telegram","sent_at":"2026-01-19T09:54:18Z","observed_at":"2026-01-19T09:54:18Z","reply_to":null,"deal":"xmr_l_2","levels":[],"markers":["context_before_window"],"divergences":[],"uncertainties":[],"notes":["The TAKE under xmr_l_2 is not processed as a position result: the engine never observed this deal's announce — its first message — so the ledger holds no position under the tag (LEDGER-8, O32)."],"importance":"important","ledger_state":"unknown"}
{"event_id":"telegram:8713#1","action":"unborn_deal","message_id":8713,"source":"telegram","sent_at":"2026-01-19T09:54:18Z","observed_at":"2026-01-19T09:54:18Z","reply_to":null,"deal":"xmr_l_2","levels":[],"markers":["context_before_window"],"divergences":[],"uncertainties":[],"notes":["The STOP_SET under xmr_l_2 is not processed as a position result: the engine never observed this deal's announce — its first message — so the ledger holds no position under the tag (LEDGER-8, O32)."],"importance":"important","ledger_state":"unknown"}
{"event_id":"telegram:8920#0","action":"unhandled","message_id":8920,"source":"telegram","sent_at":"2026-04-16T19:38:12Z","observed_at":"2026-04-16T19:38:12Z","reply_to":null,"deal":"vet_l_5","levels":[],"markers":["ignored_extra_text","message_not_processed"],"divergences":[],"uncertainties":[],"notes":["a correction the ledger cannot back: no fact of the replied-to message under the tag it withdraws; not processed (O4)","извиняюсь, это #vet_l_5, а не #neo_l_3","message not processed"],"ledger_state":null}
{"event_id":"telegram:9034#0","action":"entry_market","message_id":9034,"source":"telegram","sent_at":"2026-05-01T19:01:43Z","observed_at":"2026-05-01T19:01:43Z","reply_to":null,"deal":"inj_l_5","levels":[{"role":"entry","price":3.604,"share":1.0,"origin":"chart","color":"purple"},{"role":"take","price":4.329,"share":1.0,"origin":"chart","color":"green"},{"role":"stop","price":2.858,"share":null,"origin":"chart","color":"red"}],"markers":[],"divergences":[],"uncertainties":[],"notes":[],"extends_deal":null,"side":"long","symbol":"INJ","quote":"USDT","timeframe":"4H","size_sp":1.0,"position_size_sp":1.0,"flags":[],"commodity":false,"take_deferred":false,"representative_price":3.604,"reference_price":null,"execution":"market","share":{"basis":"original","of_original":null,"of_free_remaining":null},"closes_deal":false,"stop":{"kind":"candle_close","basis":null,"price":2.858,"timeframe":"4H","origin":"chart"},"support":"unsupported","wire_notes":["candle_close_stop_not_carryable"],"ledger_state":"open","scope":null}
{"event_id":"telegram:51#0","action":"take","message_id":51,"source":"telegram","sent_at":"2026-12-10T12:49:02Z","observed_at":"2026-12-10T12:49:02Z","reply_to":null,"deal":"inj_l_5","levels":[{"role":"take","price":3.89,"share":0.333333,"origin":"text"}],"markers":[],"divergences":[],"uncertainties":[],"notes":[],"extends_deal":null,"side":"long","symbol":"INJ","quote":"USDT","timeframe":"4H","size_sp":1.0,"position_size_sp":0.666667,"flags":[],"commodity":false,"take_deferred":false,"representative_price":3.89,"reference_price":null,"execution":"limit","share":{"basis":"original","of_original":0.333333,"of_free_remaining":0.333333},"closes_deal":false,"stop":{"kind":"candle_close","basis":null,"price":2.858,"timeframe":"4H","origin":"chart"},"support":"supported","wire_notes":[],"ledger_state":"open","scope":null}
{"event_id":"telegram:51#1","action":"stop_suppress","message_id":51,"source":"telegram","sent_at":"2026-12-10T12:49:02Z","observed_at":"2026-12-10T12:49:02Z","reply_to":null,"deal":"inj_l_5","levels":[],"markers":["auto_bu_suppressed"],"divergences":[{"marker":"auto_bu_will_be_applied_by_broker","prediction":"The broker moves the stop to breakeven after the first take although the channel asked not to."}],"uncertainties":[],"notes":[],"extends_deal":null,"side":"long","symbol":"INJ","quote":"USDT","timeframe":"4H","size_sp":1.0,"position_size_sp":0.666667,"flags":[],"commodity":false,"take_deferred":false,"representative_price":null,"reference_price":null,"execution":null,"share":{"basis":"original","of_original":null,"of_free_remaining":null},"closes_deal":false,"stop":{"kind":"candle_close","basis":null,"price":2.858,"timeframe":"4H","origin":"chart"},"support":"unsupported","wire_notes":["auto_bu_suppression_not_carryable"],"ledger_state":"open","scope":null}
{"event_id":"telegram:9066#0","action":"stop_set","message_id":9066,"source":"telegram","sent_at":"2026-05-08T10:14:23Z","observed_at":"2026-05-08T10:14:23Z","reply_to":null,"deal":"inj_l_5","levels":[],"markers":[],"divergences":[],"uncertainties":[],"notes":[],"extends_deal":null,"side":"long","symbol":"INJ","quote":"USDT","timeframe":"4H","size_sp":1.0,"position_size_sp":0.666667,"flags":[],"commodity":false,"take_deferred":false,"representative_price":null,"reference_price":null,"execution":null,"share":{"basis":"original","of_original":null,"of_free_remaining":null},"closes_deal":false,"stop":{"kind":"fixed","basis":"breakeven","price":3.604,"timeframe":null,"origin":"chart"},"support":"supported","wire_notes":[],"ledger_state":"open","scope":null}
{"event_id":"telegram:9067#0","action":"take","message_id":9067,"source":"telegram","sent_at":"2026-05-08T11:04:34Z","observed_at":"2026-05-08T11:04:34Z","reply_to":null,"deal":"inj_l_5","levels":[{"role":"take","price":4.042,"share":0.17,"origin":"chart"}],"markers":["reconciliation_note"],"divergences":[],"uncertainties":[],"notes":[],"extends_deal":null,"side":"long","symbol":"INJ","quote":"USDT","timeframe":"4H","size_sp":1.0,"position_size_sp":0.496667,"flags":[],"commodity":false,"take_deferred":false,"representative_price":4.042,"reference_price":null,"execution":"market","share":{"basis":"original","of_original":0.17,"of_free_remaining":0.255},"closes_deal":false,"stop":{"kind":"fixed","basis":"breakeven","price":3.604,"timeframe":null,"origin":"chart"},"support":"supported","wire_notes":[],"ledger_state":"open","scope":null}
{"event_id":"telegram:9072#0","action":"take","message_id":9072,"source":"telegram","sent_at":"2026-05-09T07:09:21Z","observed_at":"2026-05-09T07:09:21Z","reply_to":null,"deal":"inj_l_5","levels":[{"role":"take","price":4.254,"share":0.496667,"origin":"chart"}],"markers":[],"divergences":[],"uncertainties":[],"notes":["praise or completion remark beside the action; commentary, never a second close (O16): «Сделка закрыта ✔️»"],"extends_deal":null,"side":"long","symbol":"INJ","quote":"USDT","timeframe":"4H","size_sp":1.0,"position_size_sp":0.0,"flags":[],"commodity":false,"take_deferred":false,"representative_price":4.254,"reference_price":null,"execution":"market","share":{"basis":"original","of_original":0.496667,"of_free_remaining":1.0},"closes_deal":true,"stop":{"kind":"fixed","basis":"breakeven","price":3.604,"timeframe":null,"origin":"chart"},"support":"supported","wire_notes":[],"ledger_state":"open","scope":null}
{"event_id":"telegram:51#0","action":"retraction","message_id":51,"source":"telegram","sent_at":"2026-12-10T12:49:02Z","observed_at":"2026-12-10T12:49:49Z","reply_to":null,"deal":"inj_l_5","levels":[],"markers":[],"divergences":[],"uncertainties":[],"notes":["The edited message's earlier revision is withdrawn and its corrected text replays in its place (O39): the ledger's end state equals acting once on the corrected text; the results the earlier revision already emitted stand in the stream (RES-10)."],"importance":"important","extends_deal":null,"side":"long","symbol":"INJ","quote":"USDT","timeframe":"4H","size_sp":1.0,"position_size_sp":null,"flags":[],"commodity":false,"take_deferred":false,"representative_price":null,"reference_price":null,"execution":null,"share":null,"closes_deal":false,"stop":null,"support":"informational","wire_notes":[],"ledger_state":"unknown","scope":null,"retraction":{"withdraws_message_id":51,"withdraws_deal":"inj_l_5","replacement_results":[{"event_id":"telegram:51#0.1","action":"take","message_id":51,"source":"telegram","sent_at":"2026-12-10T12:49:02Z","observed_at":"2026-12-10T12:49:49Z","reply_to":null,"deal":"inj_l_5","levels":[{"role":"take","price":3.89,"share":0.5,"origin":"text"}],"markers":[],"divergences":[],"uncertainties":[],"notes":[],"extends_deal":null,"side":"long","symbol":"INJ","quote":"USDT","timeframe":"4H","size_sp":1.0,"position_size_sp":0.5,"flags":[],"commodity":false,"take_deferred":false,"representative_price":3.89,"reference_price":null,"execution":"limit","share":{"basis":"original","of_original":0.5,"of_free_remaining":0.5},"closes_deal":false,"stop":{"kind":"candle_close","basis":null,"price":2.858,"timeframe":"4H","origin":"chart"},"support":"supported","wire_notes":[],"ledger_state":"open","scope":null},{"event_id":"telegram:51#0.2","action":"stop_suppress","message_id":51,"source":"telegram","sent_at":"2026-12-10T12:49:02Z","observed_at":"2026-12-10T12:49:49Z","reply_to":null,"deal":"inj_l_5","levels":[],"markers":["auto_bu_suppressed"],"divergences":[{"marker":"auto_bu_will_be_applied_by_broker","prediction":"The broker moves the stop to breakeven after the first take although the channel asked not to."}],"uncertainties":[],"notes":[],"extends_deal":null,"side":"long","symbol":"INJ","quote":"USDT","timeframe":"4H","size_sp":1.0,"position_size_sp":0.5,"flags":[],"commodity":false,"take_deferred":false,"representative_price":null,"reference_price":null,"execution":null,"share":{"basis":"original","of_original":null,"of_free_remaining":null},"closes_deal":false,"stop":{"kind":"candle_close","basis":null,"price":2.858,"timeframe":"4H","origin":"chart"},"support":"unsupported","wire_notes":["auto_bu_suppression_not_carryable"],"ledger_state":"open","scope":null}]}}
```


`live.jsonl` is not committed (the acceptance report's rule); its SHA-256 is
`bca4e385df79507d28dddbf82212d31df8d9ddbcf7a2df204e2bb1abbb5cce9d`, 11 lines.

**What the session made of each message:**

| Message | What the session made of it | Record |
|---|---|---|
| 8704 (forward) | announce from the market, read off its chart | `entry_market` — `zen_l_1`, entry 12.16 · take 16.38 · stop 7.93, all origin `chart` |
| 8713 (forward) | a take and a stop under a deal the session never heard announced | `unborn_deal` ×2 — `xmr_l_2` (`TAKE`, `STOP_SET`), marker `context_before_window`, both `importance: important` — the warning log (O44) |
| 8920 (forward) | a correction of a fact the session never saw | `unhandled` — `vet_l_5`, markers `ignored_extra_text`, `message_not_processed` |
| 9034 (forward) | the announce of `inj_l_5`, read off its chart | `entry_market` — entry 3.604 · take 4.329 · stop 2.858, origin `chart` |
| 51 — the plain copy of 9053 | a take with its price in the text, and «Без БУ пока что» | `take` — a third (0.333333) at 3.89, origin `text`, `limit`; `stop_suppress` — marker `auto_bu_suppressed` |
| 9066 (forward) | the stop moved to БУ | `stop_set` — fixed, basis `breakeven`, 3.604 |
| 9067 (forward) | an unpriced take, with its chart | `take` — 0.17 of the position at market, at the chart's current price 4.042 (O37), marker `reconciliation_note` |
| 9072 (forward) | the final take; «Сделка закрыта ✔️» | `take` — the remainder (0.496667) at market at 4.254; `closes_deal`; the remark is commentary, never a second close (O16) |
| 51, edited by the board | «закрыл половину по 3.89$» | `retraction` — withdraws its own message, `importance: important` — the warning log (O39); its replacement results: `take` — a half (0.5) at 3.89, `stop_suppress` |

The deal `inj_l_5` is led whole: its announce, a take with its price in the text, the suppression of БУ, the stop
moved to БУ, an unpriced take at the chart's current price, the final take that closes it; the first take is then
revised by the edit and the rest replays on top of the corrected text. `xmr_l_2` was never announced in front
of the session, so its two facts are logged as important and nothing is done under it (O32, LEDGER-8, O44); the
correction 8920 withdraws a fact the session never saw and is not processed.

**The edit's warning.** The session's log on stderr, one line per message whose result is logged as important:

```text
important: message 8713 (2026-01-19T09:54:18Z): a result of this message is logged as important — the warning log
important: message 51 (2026-12-10T12:49:02Z): a result of this message is logged as important — the warning log
```


The first revision's results (the take of a third and the suppression) stand in the stream (RES-10); the
revision's record takes their event id and is told apart by its own observed time (RES-1). The ledger's end
state is the one the corrected text alone produces — compared below with the scripted path.

**The summary of the session**, printed with `--out` on stdout:

```json
{"observations":9,"context_observations":0,"results":11,"signals":{"total":8,"by_action":{"entry_market":2,"take":3,"stop_set":1,"stop_suppress":1,"retraction":1}},"no_signals":{"total":3,"by_reason":{"unhandled":1,"unborn_deal":2}},"important":3,"unhandled_messages":1,"support":{"supported":4,"unsupported":3,"informational":1},"uncertainty":{},"anomaly_markers":{"ledger_redundant_close":0,"share_above_free_remaining":0,"never_announced_deal":0,"context_before_window":2,"ledger_no_open_position":0,"no_stop_in_channel":0},"markers":{"context_before_window":2,"auto_bu_suppressed":1,"message_not_processed":1,"ignored_extra_text":1,"reconciliation_note":1},"divergences":{"auto_bu_will_be_applied_by_broker":1},"deals":{"open":1,"closed":1},"deletes":0,"charts":{"images":5,"seconds":3.184,"per_image_seconds":0.6367},"seconds":1357.305,"live":{"channel":-1005690537237,"stopped_by":"SIGINT","ignored_updates":0,"duplicate_updates":0,"charts_unread":[]}}
```


The `live` block: channel `-1005690537237`, stopped by `SIGINT`, `ignored_updates` 0,
`duplicate_updates` 0, `charts_unread` empty. Five photos were fetched through the Bot API and read
(3.184 s, 0.6367 s each); the session ran 1357.3 s in all, nearly all of it
the wait for the channel.

**Compared with the export path** on the same eight messages, read alone (`--no-context`):

- The seven forwarded, unedited probes give the export path's records line for line — 8 records,
  22 differing fields, every one by design: the event id's source name (`telegram:` against `export:`) and
  `reply_to`, null on the live side because a forward carries no reply link (the export has 8713 → 8707, 8920 →
  8915, 9066 → 9053, 9067 → 9053, 9072 → 9067).
- The plain copy of 9053 gives the export path's two records by content: 2 records, 12 differing fields — the same
  two by design, and the message id and the two times, which are the test channel's (`51` and 2026-12-10 against
  `9053` and 2026-05-07).
- In all: 10 records, 34 differing fields, none beyond those named. The whole of it, checked field by field by script.

**Compared with the scripted path** — the suite's fake client (`FakeTelegramClient`) fed the very observations
the loop read, in the same order, through the same composed pipeline with charts on:

```text
observations 9; scripted result lines 11; the live run's 11; equal line for line: True
warning log on stderr (2 lines):
  important: message 8713 (2026-01-19T09:54:18Z): a result of this message is logged as important — the warning log
  important: message 51 (2026-12-10T12:49:02Z): a result of this message is logged as important — the warning log
the edit's ledger equals the control's (the corrected text alone): True
the scripted retraction record(s): 1
{"event_id":"telegram:51#0","action":"retraction","message_id":51,"source":"telegram","sent_at":"2026-12-10T12:49:02Z","observed_at":"2026-12-10T12:49:49Z","reply_to":null,"deal":"inj_l_5","levels":[],"markers":[],"divergences":[],"uncertainties":[],"notes":["The edited message's earlier revision is withdrawn and its corrected text replays in its place (O39): the ledger's end state equals acting once on the corrected text; the results the earlier revision already emitted stand in the stream (RES-10)."],"importance":"important","extends_deal":null,"side":"long","symbol":"INJ","quote":"USDT","timeframe":"4H","size_sp":1.0,"position_size_sp":null,"flags":[],"commodity":false,"take_deferred":false,"representative_price":null,"reference_price":null,"execution":null,"share":null,"closes_deal":false,"stop":null,"support":"informational","wire_notes":[],"ledger_state":"unknown","scope":null,"retraction":{"withdraws_message_id":51,"withdraws_deal":"inj_l_5","replacement_results":[{"event_id":"telegram:51#0.1","action":"take","message_id":51,"source":"telegram","sent_at":"2026-12-10T12:49:02Z","observed_at":"2026-12-10T12:49:49Z","reply_to":null,"deal":"inj_l_5","levels":[{"role":"take","price":3.89,"share":0.5,"origin":"text"}],"markers":[],"divergences":[],"uncertainties":[],"notes":[],"extends_deal":null,"side":"long","symbol":"INJ","quote":"USDT","timeframe":"4H","size_sp":1.0,"position_size_sp":0.5,"flags":[],"commodity":false,"take_deferred":false,"representative_price":3.89,"reference_price":null,"execution":"limit","share":{"basis":"original","of_original":0.5,"of_free_remaining":0.5},"closes_deal":false,"stop":{"kind":"candle_close","basis":null,"price":2.858,"timeframe":"4H","origin":"chart"},"support":"supported","wire_notes":[],"ledger_state":"open","scope":null},{"event_id":"telegram:51#0.2","action":"stop_suppress","message_id":51,"source":"telegram","sent_at":"2026-12-10T12:49:02Z","observed_at":"2026-12-10T12:49:49Z","reply_to":null,"deal":"inj_l_5","levels":[],"markers":["auto_bu_suppressed"],"divergences":[{"marker":"auto_bu_will_be_applied_by_broker","prediction":"The broker moves the stop to breakeven after the first take although the channel asked not to."}],"uncertainties":[],"notes":[],"extends_deal":null,"side":"long","symbol":"INJ","quote":"USDT","timeframe":"4H","size_sp":1.0,"position_size_sp":0.5,"flags":[],"commodity":false,"take_deferred":false,"representative_price":null,"reference_price":null,"execution":null,"share":{"basis":"original","of_original":null,"of_free_remaining":null},"closes_deal":false,"stop":{"kind":"candle_close","basis":null,"price":2.858,"timeframe":"4H","origin":"chart"},"support":"unsupported","wire_notes":["auto_bu_suppression_not_carryable"],"ledger_state":"open","scope":null}]}}
```


### Session A — the second posting: eight forwards, queued before the run

The same head and the same command, started at 2026-12-10 12:07:59 UTC, 21 minutes after the board forwarded the
eight (11:46:20–11:46:49 UTC, test-channel messages 23–30). The bot keeps what it has not confirmed for a day, so
the queue delivered all eight to the first poll, in their forward order:

```text
2026-12-10 12:07:59.998 started pid 365613: analyst run --live --observations --out live.jsonl --summary
2026-12-10 12:08:07.272 the eight probes processed after 7.3 s: 10 results, messages [8704, 8713, 8920, 9034, 9053, 9066, 9067, 9072]
2026-12-10 12:08:07.598 editMessageText of test-channel message 27: {"action": "edit", "ok": false, "error": "BadRequest: Message can't be edited"}
2026-12-10 12:08:07.840 sendMessage, the copy: {"action": "copy", "ok": false, "error": "AttributeError: 'NoneType' object has no attribute 'read_text'"}
2026-12-10 12:08:07.840 the copy could not be posted either: stopping
```


Eight observations in the original's order — 8704, 8713, 8920, 9034, 9053, 9066, 9067, 9072 — ten results, the
session stopped 7.5 s after it began; the five photos read in 3.668 s; `ignored_updates` 0, `duplicate_updates` 0. The observations are
session D's forwards with 9053's forward in place of the plain copy:

```json
{"source":"telegram","id":9053,"kind":"message","sent_at":"2026-05-07T05:25:54Z","observed_at":"2026-05-07T05:25:54Z","reply_to":null,"text":"#inj_l_5 - закрыл треть по 3.89$\n\nБез БУ пока что","media":[],"forwarded":true,"voice":false,"edited":false,"edited_at":null,"joined":false,"context_only":false,"markers":[]}
```


Against the export path on the same eight ids:

- 10 records, 28 differing fields, every one by design — the source name and `reply_to`; none beyond.
- Against session D: the eight records of the seven forwarded probes are identical, field for field; 9053's two
  differ in the message id and the two times alone (10 records, 8 fields).
- Against the scripted path fed these eight observations: the same ten lines, line for line.

The session was then stopped: the edit probe could not be made on a forward. `editMessageText` of test-channel
message 27, the forward of 9053, at 12:08:07.598 UTC answered `BadRequest: Message can't be edited`. `live.jsonl`
(`5a14d8affb2f09432a79c0c4a1839d6fa255915ccd986ae550976a7986a6f0c9`) is not committed; the summary's `live` block: `stopped_by` `SIGINT`, `ignored_updates` 0, `duplicate_updates` 0, `charts_unread` `[]`. One line on stderr — the
warning log for 8713, as in session D.

### Session B — the bot's own copies: nothing is delivered

The brief's first fallback for a re-run was to post the probes again through the bot itself. The bot posted the
eight at 12:10:43–12:11:06 UTC, as test-channel messages 31–38 — each text the export's own, the five photos the
export's own files — while a session was listening:

```json
{"probe":8704,"how":"sendPhoto, photo_5761@15-01-2026_00-55-03.jpg","message_id":31,"date":"2026-12-10T12:10:43+00:00","text_is_the_export_s":true}
{"probe":8713,"how":"sendPhoto, photo_5767@19-01-2026_15-54-18.jpg","message_id":32,"date":"2026-12-10T12:10:46+00:00","text_is_the_export_s":true}
{"probe":8920,"how":"sendMessage","message_id":33,"date":"2026-12-10T12:10:49+00:00","text_is_the_export_s":true}
{"probe":9034,"how":"sendPhoto, photo_6022@02-05-2026_01-01-43.jpg","message_id":34,"date":"2026-12-10T12:10:53+00:00","text_is_the_export_s":true}
{"probe":9053,"how":"sendMessage","message_id":35,"date":"2026-12-10T12:10:56+00:00","text_is_the_export_s":true}
{"probe":9066,"how":"sendMessage","message_id":36,"date":"2026-12-10T12:10:59+00:00","text_is_the_export_s":true}
{"probe":9067,"how":"sendPhoto, photo_6045@08-05-2026_17-04-34.jpg","message_id":37,"date":"2026-12-10T12:11:02+00:00","text_is_the_export_s":true}
{"probe":9072,"how":"sendPhoto, photo_6050@09-05-2026_13-09-21.jpg","message_id":38,"date":"2026-12-10T12:11:06+00:00","text_is_the_export_s":true}
```


The session read nothing: `observations` 0, `results` 0, 287 s of wall time, and `getWebhookInfo`
reported an empty queue (0 pending at 12:13:36 UTC, two and a half minutes after the last post). The Bot API
delivered the bot no update for its own posts. The session was stopped by SIGINT at 12:15:27 UTC, exit 0.

### Session C — the board's plain copy; the bot's edit: accepted, nothing delivered

The third posting (12:23:51–12:24:20 UTC, four seconds apart) came from the owner's account, as asked: forwards
of 8704, 8713, 8920 and 9034 (test-channel messages 39–42), the plain message «#inj_l_5 - закрыл треть по 3.89$» /
an empty line / «Без БУ пока что» (message 43, not a forward), then forwards of 9066, 9067 and 9072 (44–46). A
session was listening from 12:18:30 UTC, so each post came in its own poll and the eight were read in the
posting order — the plain copy between 9034 and 9066:

```text
2026-12-10 12:18:30.986 started pid 366790: analyst run --live --observations --out live.jsonl --summary
2026-12-10 12:24:41.052 the eight processed after 370.1 s: [(8704, True, '2026-01-14T18:55:03Z'), (8713, True, '2026-01-19T09:54:18Z'), (8920, True, '2026-04-16T19:38:12Z'), (9034, True, '2026-05-01T19:01:43Z'), (43, False, '2026-12-10T12:24:07Z'), (9066, True, '2026-05-08T10:14:23Z'), (9067, True, '2026-05-08T11:04:34Z'), (9072, True, '2026-05-09T07:09:21Z')]
2026-12-10 12:24:41.438 editMessageText of the plain copy of 9053, test-channel message 43: {"action": "edit_message_text", "ok": true, "message": {"message_id": 43, "date": "2026-12-10T12:24:07+00:00", "edit_date": "2026-12-10T12:24:41+00:00", "text": "#inj_l_5 - закрыл половину по 3.89$\n\nБез БУ пока что", "has_photo": false, "forward_origin": null}} 
2026-12-10 12:26:14.447 the edit's results after the request: 0 — []
2026-12-10 12:26:14.661 stopped by SIGINT after 463.7 s of wall time; exit code 0
2026-12-10 12:26:14.662 results in live.jsonl: 10; observations: 8; stderr lines: 1
```

Ten results, `ignored_updates` 0, `duplicate_updates` 0, five photos read in 3.175 s; against the export path the same picture as
session D's: the eight records of the forwarded probes line for line, the copy's two by content; against the scripted path the same ten lines.
The bot's `editMessageText` of message 43 was then **accepted**:

```json
{"action": "edit_message_text", "ok": true, "message": {"message_id": 43, "date": "2026-12-10T12:24:07+00:00", "edit_date": "2026-12-10T12:24:41+00:00", "text": "#inj_l_5 - закрыл половину по 3.89$\n\nБез БУ пока что", "has_photo": false, "forward_origin": null}}
```


and the session was delivered no `edited_channel_post`: 90 seconds of long polling, no ninth observation, the
queue empty at 12:26:49 UTC. A bot is not delivered its own edits. Stopped by SIGINT at 12:26:14 UTC.

## What the smoke shows: the rehearsal

The same three probes delivered to the live path through a scripted client in place of the real one — the
Bot API's own message shape, the export's own bytes for text and photos, no network — with charts on, the
default. `uv run pytest tests/test_cli_live.py tests/test_live_composition.py -q` runs the same script.
Re-rendered on 2026-12-10 at `784ffa9`.

The observations as the live loop read them (here the test channel's id and the export's photo paths stand
in for the real channel's id and the Bot API's file ids):

```json
{"source":"telegram","id":8704,"kind":"message","sent_at":"2026-01-14T18:55:03Z","observed_at":"2026-01-14T18:55:03Z","reply_to":null,"text":"📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1","media":[{"kind":"photo","path":"photos/photo_5761@15-01-2026_00-55-03.jpg"}],"forwarded":true,…
{"source":"telegram","id":8713,"kind":"message","sent_at":"2026-01-19T09:54:18Z","observed_at":"2026-01-19T09:54:18Z","reply_to":8707,"text":"#xmr_l_2 - закрыл 75% позы\n\nСтоп в БУ","media":[{"kind":"photo","path":"photos/photo_5767@19-01-2026_15-54-18.jpg"}],"forwarded":true,…
{"source":"telegram","id":8920,"kind":"message","sent_at":"2026-04-16T19:38:12Z","observed_at":"2026-04-16T19:38:12Z","reply_to":8915,"text":"извиняюсь, это #vet_l_5, а не #neo_l_3","media":[],"forwarded":true,…
```


Each forward is unpacked to its origin: the id and the time are the original's, not the forward's (O28).

The results — four lines from the live path, four from the export path for the same three messages read
alone (`--id 8704 --id 8713 --id 8920 --no-context`), the same records line for line, the source named
`telegram` on one side and `export` on the other:

| Message | What the session made of it | Record |
|---|---|---|
| 8704 | announce-market, read off its chart | `entry_market` — `zen_l_1`, entry 12.16 · take 16.38 · stop 7.93, origin `chart` |
| 8713 | a take and a stop under a deal the session never heard announced | `unborn_deal` ×2 — `xmr_l_2` (`TAKE`, `STOP_SET`), marker `context_before_window`, both `importance: important` — the warning log (O44) |
| 8920 | a correction of a fact the session never saw | `unhandled` — `vet_l_5`, markers `ignored_extra_text`, `message_not_processed` |

How to read the last two rows: the three probes belong to three different deals and only one announce is
among them. A session that receives them alone leads only `zen_l_1`; the take and the retraction are
logged, not acted on (O32, LEDGER-8 — a start leads no deal whose announce it did not receive), and logged
as important: the warning log (O44). In the saved export, where the engine saw every announce, the same two
messages are a `take` at market — at the current price 646.46 of its chart — for 75 % (O37) and a `stop_set`
(8713), and a `retraction` (8920); a live session that has seen those announces produces the same — over
the whole export the live source and the export reader give the same results, line for line: 792 with charts
on and 793 with them off (`test_a_fake_live_source_yields_the_same_results_as_the_export_reader_for_equivalent_observations`).
The live smoke of 2026-12-10 (above) shows the same of the real channel.

The summary of the rehearsal's session:

```json
{"observations":3,"context_observations":0,"results":4,"signals":{"total":1,"by_action":{"entry_market":1}},"no_signals":{"total":3,"by_reason":{"unhandled":1,"unborn_deal":2}},"important":2,"unhandled_messages":1,"support":{"unsupported":1},"uncertainty":{},"anomaly_markers":{"ledger_redundant_close":0,"share_above_free_remaining":0,"never_announced_deal":0,"context_before_window":2,"ledger_no_open_position":0,"no_stop_in_channel":0},"markers":{"context_before_window":2,"message_not_processed":1,"ignored_extra_text":1},"divergences":{},"deals":{"open":1},"deletes":0,"charts":{"images":2,"seconds":1.424,"per_image_seconds":0.7119},"seconds":1.427,"live":{"channel":-1001234567890,"stopped_by":"SIGINT","ignored_updates":0,"duplicate_updates":0,"charts_unread":[]}}
```


Two photos were fetched through the client and read (8704's and 8713's); no deletion is reported on this
path and none is simulated. The session logged one line on stderr, as its results were printed —
`important: message 8713 (2026-01-19T09:54:18Z): a result of this message is logged as important — the warning log` — once for the message, the two unborn records being the warning log (O44, RES-8).
The rehearsal was first run under the rulings O37–O44 (MUSA-15): the same four records, the two unborn
ones carrying `importance: important`; at `784ffa9` the records are unchanged and the chart reads take
1.424 s (0.7119 s each).

