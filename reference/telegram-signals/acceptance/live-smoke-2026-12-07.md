# Live smoke — 2026-12-07, `paperclip/build` at `dab78c0` (product head `1249bf2`)

Run by the acceptor from the Sauron agent run with the live settings in the environment
(`ANALYST_SOURCE_MODE=telegram`, `ANALYST_CHANNEL_ID=-1005690537237`, `ANALYST_TELEGRAM_BOT_TOKEN`
from the host environment; the token appears in none of the outputs below — checked by searching the raw files).

## 1. Transport and identity

`getMe` → `ok`, `@mozart_analyst_2_bot`, `is_bot: true`. `getUpdates` (timeout 0, nothing confirmed) → one pending
update: a `channel_post` in the test channel (-1005690537237) carrying a `forward_origin` of the same channel
(message 7), text «📌 TEST2 / USDT - 1H / С текущих / #test_l_2», with a photo — the owner's own test post.

## 2. The live run

    ANALYST_SOURCE_MODE=telegram uv run analyst live --from-backlog --limit 1 --json --summary

Exit 0. stderr: `analyst: live: polling the Bot API for channel -1005690537237; Ctrl-C to stop`. The post arrived as message 9 of the test channel at 2026-12-07T11:29:10Z; its
photo was downloaded through `getFile` and read by the chart reader (entry 38.30, take 46.10, stop 30.30); the
profile read a market long `#test_l_2` (TEST2 / USDT, 1H); the engine yielded one result:

```json
[
 {
  "source": {
   "message_id": 9,
   "time": "2026-12-07T11:29:10+00:00",
   "reply_to": null,
   "photo": "9_AQADPCprG--xcEh-.jpg"
  },
  "kind": "entry",
  "deal": "test_l_2",
  "side": "long",
  "ticker": "TEST2",
  "timeframe": "1H",
  "asset_class": "crypto",
  "execution": "market",
  "levels": [
   {
    "price": "38.30",
    "source": "chart"
   }
  ],
  "size": "1",
  "takes": [
   {
    "price": "46.10",
    "share_of_original": "1",
    "source": "chart"
   }
  ],
  "risk_mark": false,
  "stop": {
   "kind": "candle_close",
   "price": "30.30",
   "source": "chart"
  },
  "flags": [
   "U-LEVEL-ON-CHART"
  ],
  "wire": {
   "support": "partial",
   "notes": [
    "W-CANDLE-CLOSE-STOP"
   ]
  },
  "after": {
   "status": "open",
   "remaining": "1",
   "accumulated_size": "1",
   "open_levels": [],
   "takes": [
    {
     "price": "46.10",
     "share_of_original": "1",
     "source": "chart"
    }
   ],
   "stop": {
    "kind": "candle_close",
    "price": "30.30",
    "source": "chart"
   }
  }
 }
]
```

Summary as printed:

```
open deals: 1
  test_l_2 long TEST2 remaining 1 of 1
announced pendings: 0
closed deals: 0
withdrawn: 0
results: 1
  by kind: entry 1
  by flag: U-LEVEL-ON-CHART 1
  by wire note: W-CANDLE-CLOSE-STOP 1
  by wire support: partial 1
```

## 3. Assessment

The live path is exercised against Telegram itself for the first time: authentication, long polling, the channel
filter, a channel post that carries a forward origin, photo download, chart reading, the text profile, the engine
and the output adapter all worked on a post the product had never seen; nothing was printed that carries the
token. A second acceptor run fetched the post's photo before the update was confirmed and checked the reading
against the picture (largest size, 800 × 556): magenta 38.30 is the entry, green 46.10 the take, red 30.30 the stop,
and the red current-price label with its candle countdown (40.18 / 15:42:57) was rightly not taken for a level.
The picture is not retained — a Bot API file is read once — so that check rests on that run's eyes. Not exercised: the order-based comparison
with the export's own posts — the owner has not yet copied 8700–8703 into the test channel.

## 4. The comparison that remains, and how it was prepared

The posts the owner copies into the test channel carry that channel's own ids (O28: he posts the scenario there;
the bot is an administrator), so the checker maps them to the export's messages by arrival order
(`--as-sequence 8700-8703`, added in the same commit as this record) and remaps `amends`. The loader reads the
array alone, so `--summary` may stay on the command. Verified on simulated input built from the export path's
own with-photos results for 8700–8703, re-keyed to ids 10–13 with today's times and a trailing summary: all four
cases (A01, B01, E02 by the remapped `amends`) PASS and 6 results compare equal field by field; one exit price
altered → `FAIL E01 … expected '97000', got '97100'`; one post dropped → the count check fails (4 posts named, 3 live).
The clarification 8703 («БУ на 86230 имеется ввиду») names no tag: it is read as a correction of the stop change
in the message it replies to, so the owner's copy of 8703 must be posted as a reply to his copy of 8702 — a plain
forward, which drops reply links, would read it as `unprocessed(target_not_in_window)`. 8701's reply to 8700 is
not needed (its `entry_resend` carries no `retargets`; the tag is in its text and the price on its chart).

After the run above the processed update (167212953) was confirmed with `getUpdates?offset=167212954`, and the
queue read empty (checked again at 13:00 UTC: 0 pending): the owner's four posts will arrive in a clean queue, and
`--from-backlog --limit 4` yields exactly them. The four texts, with the photo files and the reply each post needs,
are in `smoke-posts-8700-8703.md` beside this record.
