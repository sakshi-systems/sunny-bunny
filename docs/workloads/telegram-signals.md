# Telegram signal extraction

## Product boundary

The workload is the Analyst's Telegram signal-producer face: captured message text and images pass through genuine OCR/extraction and product logic to an intelligible broker-shaped signal/result or no signal. The result covers the channel's entries, changes, cancellations, stops and takes by starting from current broker signal forms and extending fields or variants where needed. Input includes edits and deletes under the applicable broker behavior; [Contract readiness](#contract-readiness) governs the unresolved wire contact. Saved inputs carry original message times and message relationships.

This slice inherits the relevant frozen Python stack and ports-and-adapters conventions from the Analyst's [project context](../../../../tradeoxy/tradeoxy_analyst/CLAUDE.md#stack) and [architecture](../../../../tradeoxy/tradeoxy_analyst/.ai-factory/ARCHITECTURE.md). The lab controller's stack is independent. The first channel's [chart grammar](#first-channel-chart-grammar) is defined below; its chart reader is the colour-segmentation and RapidOCR provider under `src/analyst/adapters/ocr/`, selected by the composition root behind `ports/extraction.py`, and the canonical corpus is the saved export named under [Corpus preparation](#corpus-preparation).

The broker governs signal behavior and core owns the current wire definition. A thin local CLI reads the saved export through the engine and prints structured results for inspection and end-to-end checks. Live Telegram receipt uses the same engine and output boundary. The future Analyst transport is broker-hosted internal service-key gRPC `SignalIngressService.PushSignals`; core defines that proto and is not a live relay. Forming and validating local output needs no running core or broker and does not require every result to fit today's proto. Broker gRPC transport, live platform rollout, provisioning, backtest initiation and trading-history analysis remain separate work. A future Core window pull can reconstruct results from source observations; this slice builds no reader API or Core clock.

The owner's rulings on how this channel is read are recorded verbatim in [owner-answers.md](../../reference/telegram-signals/owner-answers.md) (`O1`–`O28`). Where this document restates a ruling it cites its number; the chat text stays the authority.

## First channel chart grammar

In this channel's profile, purple chart lines mark entry points. They may indicate the current price, pending levels, or both, according to the chart and accompanying message. When a trade has multiple entries, each receives an equal share of the allocated trade volume.

Green chart lines mark take-profit levels. By default, each closes an equal share of the original allocated position: one level closes all of it, and two levels close half each. An explicit share in the message overrides that default. The profile and output preserve those source shares when expressing them under the broker's [percentage-of-free-remaining convention](../../../../tradeoxy/tradeoxy_broker/docs/architecture/order-execution-model.md#signal-contract); equal shares of the original position are not repeated equal percentages of the remaining volume. This interpretation does not imply support from the current wire. Levels and takes are listed in first-hit order for the deal's side — a long's entries from the highest to the lowest and its takes from the lowest to the highest, a short's the reverse — and a take's index is its position in that order: «первый тейк» is the first take the price reaches (O9).

Red marks a stop. Most stops act when a candle closes on the applicable timeframe; a fixed stop is distinct and is used when the trade explicitly identifies one. If the timeframe needed for a candle-close stop is absent or unclear, the profile leaves it unresolved. Color identifies a candidate level, not its price or complete execution rule: OCR and chart interpretation must read the actual level and retain uncertainty when the image or message does not settle it.

Cyan (голубой) lines mark add-on zones (добор) and yellow lines mark further add-on levels; both are entry levels, not takes. The message says which color it means; a `добор` that names no colour means the deal's last-named add-on zones when the deal has named one, and otherwise the cyan zones. A red label that is not the current price on any of a deal's charts is that deal's stop while the ledger holds none; it is carried as a chart level and never overrides a stop the text states. Where the text refers to the lines in the plural («по голубым линиям»), every line of that color on the chart is an entry level and the stated size is split equally between them; where the text is singular and the chart shows several candidates, the level is unresolved and all candidates are carried in the uncertainty flags (O18). The chart arbitrates level counts only for this «по … линиям» family; cancelled lines stay drawn and timer text leaks into take candidates, so take, stop and other counts are never picked from the chart (O24) — a count the text states (`2 равных тейка`, a split) is priced only when exactly that many green labels are drawn. One photo may serve several deals: a hand-numbered multi-panel composite is read per panel when the message numbers its deals the same way, and otherwise prices none of them — every level stays `null` with `U-CHART-UNREAD` and a multi-panel reason rather than one panel's numbers asserted for every deal. When the text names what is cancelled or changed, the text has more weight than the picture (O24).

The screenshots are Bybit charts. Their price axis carries colored label boxes that OCR reads: magenta for entry, green for take, red for stop, cyan and yellow for add-on levels. A red label with a countdown is the current price, a light-green label with a countdown is the candle timer, and neither is a level; orange `R`/`S` pivot labels and moving-average curves are not levels. A level's number is read from the label text, never inferred from its pixel position.

## Channel vocabulary

The profile parses the channel's standard, recurring messages (O5). Abbreviations in use: `СП` — стандартная позиция, the standard position unit of size; `БУ` — безубыток, breakeven (the stop moved to the entry point, or the averaged entry when there were several); `ГП` — гарантированный профит, the same as БУ (O4); `СЛ` — стоп-лосс (O4); `ТП` — тейк-профит; `ТФ` — таймфрейм; `ТВХ` — точка входа, the entry price or averaged entry; `СТ` — триггерный стоп. Vocabulary outside the standard dictionary (`МДС`, `#crypto_invest`, `#table`, …) is not interpreted: the message is ignored with an unprocessed mark (O4).

A deal is identified by its hashtag `#<ticker>_<l|s>_<n>`; `_l_` is a long and `_s_` a short (O5), and single- and double-letter tickers are valid instruments (O1). The 📌 header names the instrument (`TICKER / QUOTE - TF`, or `Name (TICKER) - TF`) and the timeframe. The channel's pinned rules (message 9280) state that breakeven is moved after the first take unless the message says otherwise, that a БУ stop is fixed while other stops are trigger (candle-close) stops, and that deal data — stop, takes, add-ons — is given at once.

Message classes the profile recognizes:

| Class | Standard wording | Reading |
|-------|------------------|---------|
| Announcement | `📌 … Отложка` / `С текущих` / `Хэдж-шорт` / `Отложка, на N СП` / `без тейка` / `⚠️ РИСК` | New deal. `Отложка` is a deferred (limit) entry, `С текущих` a market entry, `Открыл хэдж-шорт` a market short («opened», and the export closes them as positions). Size `на N СП`, default 1 СП (O12). `без тейка` defers the take (O3). `⚠️ РИСК` is a risk mark, not an action. One message may announce several deals (`1) BTC - на 3 СП 2) ETH - на 3 СП … #btc_s_6 | #eth_s_5`). |
| Pending change | `поменял отложку` / `снова поменял отложку` / `вернул отложку …` | Deferred level changed: cancel plus place, limit (O17); the price is on the chart (O8). |
| Pending cancel | `снял отложку` / `снял эту отложку` / `убрал отложку` / `снял … лимитки` | Cancel only (O17). |
| Pending replaced by market | `убрал отложку, … и вошел по текущим` / `поменял ТФ … и вошел по текущим` | Cancel plus a market entry under new chart parameters. |
| Activation | `откупился` / `этот откупился` / `активировал вручную … по PRICE` | A pending filled; a manual activation names its price. |
| Add-on | `добавлюсь еще на N СП по COLOR линиям` / `доберу еще на N СП по COLOR линиям` / `увеличил объем добора до N СП` | More entry size at the colored zones (O18); add-ons count toward the deal's accumulated size (O14). |
| Exit | `закрыл SHARE [по PRICE]` / `зафиксировал SHARE` / `закрылся` / `вышел` / `прошил финальный тейк` / `закрыл последний тейк` / `ударил в тейк` / `вручную` / `по текущим` | Partial or final exit. `SHARE` is `треть`, `2/3`, `половину`, `N%`, `еще треть`, a take index (`первый/второй/последний тейк`) or a remainder (`остаток`, `половину остатка`, `оставшиеся 20%`, whose stated percent is checked like a stated remainder). `ударил в тейк` is a take exit, not a manual close. See [Exits](#exits). |
| Stop hit | `выбил(и) остатки в БУ` / `вылетела в БУ` / `вышла в ноль` (position as subject) | The stop fired at breakeven; the remainder exits and the deal closes (O15). |
| Stop change | `Стоп в БУ [на PRICE]` / `стоп перевел в БУ` / `Без БУ пока что` / `Пока что без БУ` / `Стоп в БУ пока что НЕ перевожу` | Move the stop to breakeven, or withhold the automatic move (O3). |
| Take structure | `разделил тейк пополам` / `разбил тейк пополам` / `выставил 2 равных тейка` / `На остаток тейк на PRICE` / `поднял тейк повыше` / `первый тейк закрыл вручную` | Split, set, raise or cancel take levels (O9, O13, O13a). |
| Bulk | `Вышел из всех лонгов, кроме:` / `Закрыл все оставшиеся лонги, КРОМЕ:` / `ВСЕ оставшиеся отложки снял` / `оставляю только #tag` / `#a / #b / #c — Закрыл эти лонги` | Many deals at once; targets resolve from the ledger's latest state (O7, O23) and are listed in the order the deals entered the ledger. |
| Correction | `извиняюсь, это #tag, а не #tag` / `БУ на PRICE имеется ввиду` | Re-targets or amends the previous message (see [Corrections](#corrections)). |
| Commentary | market views, `Сделка закрыта ✔️`, `Готово ✔️`, `монеро оживает`, `оба … ТП актуальны`, `Сократился в позах`, `среднесрочные лонги` (O10), voice messages (O11) | No signal. |
| Unprocessed | anything the standard dictionary does not parse, including `откупаю все это обратно` (O7) and `на всю малину` outside an entry (O12) | Ignored with an unprocessed mark (O4). |

## Interpreted-fact contract

The profile turns each observation into zero or more channel-independent facts; the temporal engine consumes facts in original time order and never sees message text. A fact is one atomic statement about one deal (or about the book, for bulk facts). Facts carry the source observation's identity, original time, reply target and media reference so that a result can always be traced to its message.

| Field | Meaning |
|-------|---------|
| `kind` | `entry_announced`, `entry_changed`, `entry_cancelled`, `entry_activated`, `entry_replaced_with_market`, `size_added`, `exit`, `stop_hit`, `stop_moved`, `auto_bu_withheld`, `take_split`, `take_levels_set`, `take_level_cancelled`, `bulk_exit`, `bulk_cancel`, `correction`, `close_confirmed`, `duplicate_announcement`, `no_signal`, `unprocessed` |
| `deal_id` | The tag without `#`, the channel's deal identity; `null` for book-wide facts |
| `side` | `long` or `short`, read from the tag |
| `instrument` | `ticker`, `quote`, `display name`, `timeframe` (`1D`, `4H`, `24H`, … or `null`), `asset_class` (`crypto`, `commodity`, `stock`) where the header settles it |
| `entry` | `kind` (`market`, `deferred`), `levels` (each `price` or `null` with `source` `text`/`chart`/`unresolved`), `size` (`units` as a decimal string, `basis` `explicit`/`default`/`added`), `zones` (`cyan`, `yellow`, `purple`, `null`) |
| `share` | `basis` (`original` or `remainder`) and `fraction` (`"2/3"`, `"17/100"`, `"1"`), or `take_index` (1-based), or `null` when unsettled |
| `price` | Decimal string from the text, `null` when the price is on the chart or at market |
| `execution` | `market`, `limit`, `manual`, `stop` |
| `take` | `levels` (prices or `null`), `share_of_original` per level, `deferred` flag, `basis` `chart`/`text`/`split` |
| `stop` | `action` (`to_breakeven`, `set_fixed`, `set_candle_close`, `withhold_auto_bu`), `price` or `null`, `source` |
| `scope` | For bulk facts: `all_open_positions` or `all_unfilled_pendings`, with `side`, `except_deals`, `except_tickers`, `except_asset_classes` |
| `flags` | Uncertainty flags from the vocabulary below |
| `source` | `message_id`, `time` (original, with offset), `reply_to`, `photo` path or `null` |

Facts the engine must accept without channel knowledge: an exit on a deal the window never announced, an add-on under a closed deal's tag, a correction that re-targets an earlier fact, and a bulk fact whose targets the engine resolves itself.

## Deal lifecycle rules

These rules belong to the common engine; the profile supplies facts and never decides them.

**Identity.** One tag is one deal life. Activity under a tag whose deal is closed is a tag reuse (O14): an add-on under the reused tag attaches to the single live deal (announced or open) with the same ticker and side, flagged `U-TAG-REUSE`, and later messages under the old tag route to that deal. A deal the window never announced but that receives an exit is created as pre-existing (`U-NEVER-ANNOUNCED`) with an unknown original size and a remainder of 1. Every announcement reaches the engine, which alone decides identity: a 📌 under a closed or withdrawn tag starts a new life under it (`U-TAG-REUSE`), and a 📌 for a tag whose deal is still live, with no intervening activity under the tag, is an immediate re-post (`duplicate_announcement`). A close — a final or whole-remainder exit, a stop hit or a close confirmation — under a tag whose own deal is closed is that deal's redundant close (O16) unless an earlier reuse has already made the tag follow another deal; it never reaches for a live sibling.

**Status.** `announced` → `open` → `closed`, or `announced` → `withdrawn`. A pending order is a blueprint, not a position (O22): a deal opens when a fill is reported (`откупился`, a manual activation) or when an exit on it proves a fill (`U-ACTIVATION-INFERRED`); a fill on a deal whose pendings were cancelled re-opens it (`U-WITHDRAWN-REFILLED`). A reported fill is carried by the same message's exit when that exit closes the deal; when the deal stays open the activation result precedes the exit. A deal with no fill whose pendings are all cancelled is `withdrawn`; it is excluded from open deals and counted in its own tally.

**Size.** The allocated size is `N` СП from the text or 1 СП by default (O12). Add-ons add to the deal's accumulated size (O14); an exit percentage is computed from the accumulated remainder, never from the announced size alone.

**Takes.** Take levels come from the chart (green) or the text. Each closes an equal share of the original allocated position unless the message states a share; takes set on a remainder split that remainder equally. `выставил 2 равных тейка` sets two takes of equal share of the position (O13). `разделил/разбил тейк пополам` turns one existing take into two halves of that take's size (O13a); with several live takes and no wording that picks one, no take is split and the result carries `U-SHARE-UNKNOWN` with the candidates. `первый тейк закрыл вручную` cancels that take level and exits it at market, with the take's own share (O9). A take index whose share the ledger does not know exits with `U-SHARE-UNKNOWN`.

**Stops.** The stop is the red chart level, a candle-close stop on the deal's timeframe unless the text names a fixed one; without a timeframe it stays `U-TF-UNRESOLSED`. A deal without any stop is emitted as is (`U-NO-STOP`). After the first take the stop moves to breakeven automatically (O15) unless the message withholds it (O3); the withheld state persists until a later `Стоп в БУ`. A stop that arrives in a later message is a stop change at that message's time, never a retro-patch of the entry (O26).

### Exits

A share is of the original allocated position — the deal's accumulated size after add-ons (O14), not the announced size alone — (`треть`, `2/3`, `половину`, `N%`, `еще треть`) unless the wording names the remainder (`остаток`, `оставшийся`, `оставшиеся`, `половину остатка`, `половину оставшегося`), in which case it is of the current remainder (O2, O14). The result carries both the source share and the broker's percentage of free remaining, `share ÷ remainder_before`. A ratio above 1 is emitted as is with `U-EXCEEDS-REMAINING`, never clamped. An exit that leaves nothing, names the last or final take, or says the remainder is closed is `final`; the deal closes. A close on an already-closed deal is emitted with `U-LEDGER-REDUNDANT-CLOSE` and never suppressed (O16); retrospective praise (`большая часть закрыта с профитом`) is commentary, not an exit (O16). A message stating a remainder (`на руках осталась половина`) is compared with the ledger after the message's own exits; agreement is judged to within one hundredth of the position (0.4967 agrees with «половина»), and a disagreement is applied literally and flagged `U-STATED-REMAINING-MISMATCH`. The corpus has no disagreeing instance, so that flag is covered by rule tests only. A bare «Готово ✔️» acknowledges the exit it replies to and is never read as a close; «Сделка закрыта» on a deal the ledger still holds a remainder of closes that remainder with `U-CLOSE-WITH-RESIDUAL`.

**Bulk facts.** Targets resolve from the ledger's latest state (O7): every open position of the side, minus the named deals, tickers or asset classes. Pendings are not positions and are untouched by a bulk exit; a bulk cancel removes every unfilled pending (O23). A bulk exit with no open target in the observed window is emitted with `U-BULK-NO-TARGETS`, because deals from before the window are unobservable. `оставляю только #tag` / `оставил только TICKER` implies a bulk exit of the others when that set is resolvable (`U-BULK-SCOPE-IMPLIED`); a qualifier the ledger cannot resolve (`из последних лонгов`) leaves the message unresolved as `no_signal` rather than guessing targets.

### Corrections

A re-targeting correction moves the previous message's facts to the corrected deal and emits a `correction` result referencing both; a clarification that names a price for the previous stop (`БУ на 86230 имеется ввиду`) amends that stop change. Status statements (`сделка открыта, там пока без фиксаций`) are commentary.

## Result contract

One observation yields zero or more results in a shared form that the output adapter serializes and marks. Every result carries `source` (as the fact), `kind`, `deal_id`, `side`, `instrument`, `flags`, `wire` and `state_after` (`status`, `remaining`, `accumulated_size`, `open_levels`, `takes`, `stop`). Kinds and their specific fields:

| `kind` | Specific fields | When |
|--------|-----------------|------|
| `entry` | `execution` (`market`/`limit`), `levels`, `size`, `takes`, `stop`, `risk_mark` | A market or deferred entry, a re-placed pending, or an activation (`execution: manual`, `price`) |
| `entry_resend` | `levels`, `size`, `takes` | A deferred level changed: cancel plus place, limit (O17) |
| `entry_cancel` | `cancelled_levels` | A pending removed: cancel only (O17) |
| `add_on` | `levels`, `size`, `zones` | More size at the colored zones (O18) |
| `exit` | `share`, `exit_percent_of_remaining`, `price`, `execution`, `trigger` (`take`/`manual`/`stop`), `finality` | Any partial or final exit, including a stop hit |
| `stop_change` | `stop` | To breakeven (with price if stated), set, or withheld |
| `take_change` | `takes`, `change` (`split`/`set`/`raise`/`cancel`) | Take structure changed |
| `correction` | `amends` (message id), `retargets` | A re-targeting or amendment |
| `position_reported` | — | A status statement proves a deal is a position; the ledger learns it and no order goes out |
| `no_signal` | `reason` | Commentary, status, voice, pinned rules |
| `unprocessed` | `reason` | Not in the standard dictionary |

`wire` is `{"support": "supported" | "partial" | "uncarryable", "notes": [...]}` with notes from the gap vocabulary in [Contract readiness](#contract-readiness). A result may be complete as a product result and `uncarryable` on the wire at the same time; the mark never removes meaning. An exit is `supported` because the broker takes a percentage of free remaining; a stop moved to breakeven is `supported` because the broker moves it itself after the first take; a cancel, a withheld breakeven, a correction and a ledger-only result are `uncarryable`.

## No-signal and uncertainty

The engine never invents: a level it cannot read stays `null` with a flag, a share it cannot settle is `null` with a flag, and a mismatch between the message and the ledger is applied literally and flagged. Identity flags (`U-NEVER-ANNOUNCED`, `U-TAG-REUSE`) are carried by every result on the deal; fill-evidence flags (`U-ACTIVATION-INFERRED`, `U-WITHDRAWN-REFILLED`) by the exit and `position_reported` results that assert the position, for the deal's whole life. Uncertainty flags:

| Flag | Meaning |
|------|---------|
| `U-LEVEL-ON-CHART` | The price lives only on the chart |
| `U-CHART-UNREAD` | OCR did not read the level |
| `U-CHART-AMBIGUOUS` | Several candidates and the text does not pick one |
| `U-CHART-DOUBT` | OCR doubts the line it read (O20, with `chart_doubt_count`) |
| `U-TF-UNRESOLSED` | Timeframe absent, so a candle-close stop is unresolved |
| `U-SHARE-UNKNOWN` | The exit share is not settled |
| `U-NEVER-ANNOUNCED` | The deal was not announced in the observed window |
| `U-TAG-REUSE` | Activity under a closed deal's tag (O14) |
| `U-ACTIVATION-INFERRED` | The fill is inferred from an exit or a status list |
| `U-EXCEEDS-REMAINING` | Share over remainder is above 1 |
| `U-LEDGER-REDUNDANT-CLOSE` | A close on a deal the ledger holds closed (O16) |
| `U-STATED-REMAINING-MISMATCH` | The message's stated remainder disagrees with the ledger |
| `U-BULK-NO-TARGETS` | A bulk fact found no target in the window |
| `U-BULK-SCOPE-IMPLIED` | The bulk scope is implied, not stated as an action |
| `U-LATE-REPORT` | The message reports a fill or exit that happened earlier (O26) |
| `U-PRICE-APPROXIMATE` | The text gives the price approximately (`~87900$`) |
| `U-CLOSE-WITH-RESIDUAL` | A stated close closed a remainder the ledger still held |
| `U-WITHDRAWN-REFILLED` | A fill, reported or inferred, on a deal whose pendings had been cancelled |

## Live receipt

The live Telegram input is another adapter to the same observation, profile, engine and result path; what it adds is transport, not meaning. A bot receives the channel's posts over the Bot API's long polling — never a user account — either as `channel_post` (the bot is an administrator of the channel) or as a forwarded `message`, which is unpacked to the original channel, message id and date (O28). A forwarded post and its direct delivery, or the same update delivered twice, are one message: the run applies each message id once per run and makes the skip of a re-delivery visible as `no_signal(reason="duplicate_delivery")`; the ledger never applies a message twice. A re-delivered edit is likewise applied once — deduplicated by message id, edit time and text — so a consumer never receives the same `correction` twice, while a same-second edit whose text differs still goes through. Two genuine edits with the same edit time and the same text are indistinguishable from a re-delivery of the first and are applied once — that is the key's definition, accepted. An edit of a forward is a revision of the original it names, at the edit's time; one that merely repeats the original's text is a no-op correction (identical facts), never a second signal. An edited post is an amendment of that message's earlier facts through the correction path — one `correction` result naming the message, never a second entry or exit — and an edit of a message the process never saw is applied as it stands. A deletion never arrives over long polling; a relay that reports one yields `no_signal(reason="message_deleted")`, never an exit, because no governing model here says a delete closes a position. A deletion report is informational: it never blocks a later edit of the message, which amends as any edit does. A message delivered again — the same update, an edit, a forward — reuses the photo its first delivery downloaded; an edit that carries a different photo (known by its largest size's file identity) downloads that one, so a revision is read from what the message now carries. The deal context lives in memory for the process only. A fresh start confirms the Bot API's backlog so nothing already old is emitted as new, unless `--from-backlog` is given; an optional state file carries only the last confirmed update offset, never results. The token is checked against the Bot API's shape (`<id>:<[A-Za-z0-9_-]+>`, surrounding whitespace stripped), is required only for the live mode, and is never printed — a request that fails while being built or sent is reported by the exception's type, not its text. The transport port is a `Protocol` under `ports/`, so the flow depends on the port and only composition knows the Bot API client.

## Representative cases

The bounded example set is [reference/telegram-signals/expectations/cases.json](../../reference/telegram-signals/expectations/cases.json): 96 linked text and chart examples over 102 messages of the export, with original times, the facts and results the product must yield for them, the rulings each rests on (23 of the 28 read at least one case), and a `basis` that says how the expectation was settled — `owner_ruling` (a ruling reads this message), `pinned_rule` (the channel's own pinned rules) or `derived` (read from the standard vocabulary and the owner's rulings). The owner declined to review the derived cases — there is no reference standard to check them against — and accepted the set as the reference as it stands (2026-12-07); acceptance therefore reports which expectations are derived (62 of 96), and any comparison against this reference states that those expectations are the team's reading, not an independently curated oracle. Chart levels in the cases were read by hand from the screenshots and are marked `source: chart`; the chart reader now produces them, and its tests assert the hand-read labels of the screenshots that carry them. Where a screenshot disagrees with a hand-read the pixels stand: on B10's `photo_5841` the labels `81770.0` and `69240.0` are cyan and `64330.0` and `50890.0` yellow, so «по желтым линиям» takes the yellow pair — which 8936's «Стоп в БУ, на 64330$» corroborates as the filled add-on; the case follows the pixels and the owner's word remains welcome. Acceptance compares the composed product's results on these cases field by field; unspecified fields are not checked.

## Source observations

These are source revision observations, not imported or frozen baselines. Origin links identify repositories without claiming every local commit is remotely reachable. The relative file links describe the discovery checkout only; a prepared baseline captures its selected contracts portably and has no dependency on an absolute host path.

| Repository | Observed revision | Relevant source homes |
|------------|-------------------|-----------------------|
| [tradeoxy_analyst](https://github.com/mind-systems/tradeoxy_analyst.git) | `f956328fbc035616708779360c3a2fd4339784ee` | [Bootstrap](../../../../tradeoxy/tradeoxy_analyst/.ai-factory/handoffs/01-bootstrap-context.md), [roadmap — producer track](../../../../tradeoxy/tradeoxy_analyst/.ai-factory/ROADMAP.md#telegram-producer-track-additional), [live-producer handoff](../../../../tradeoxy/tradeoxy_analyst/.ai-factory/handoffs/04-live-signal-producer.md), [setup handoff — symbol state machine](../../../../tradeoxy/tradeoxy_analyst/.ai-factory/handoffs/03-setup-hat.md#5-the-symbol-state-machine-yours-pure) |
| [tradeoxy_broker](https://github.com/mind-systems/tradeoxy_broker.git) | `760df951f4cf5a30a08d09a23327c3770ebbde40` | [Analyst design](../../../../tradeoxy/tradeoxy_broker/docs/design/telegram-signal-producer.md), [Order execution model — Signal contract](../../../../tradeoxy/tradeoxy_broker/docs/architecture/order-execution-model.md#signal-contract) |
| [tradeoxy_core](https://github.com/mind-systems/tradeoxy_core.git) | `1aa1e999813626942343039881a27c9cc77b08e3` | [signal_contract.proto](../../../../tradeoxy/tradeoxy_core/proto/tradeoxy/v1/signal_contract.proto), [signal.proto — SignalIngressService](../../../../tradeoxy/tradeoxy_core/proto/tradeoxy/v1/signal.proto), [common.proto](../../../../tradeoxy/tradeoxy_core/proto/tradeoxy/v1/common.proto) |

## Contract readiness

The dated producer handoff describes edited-price resend as in-place repricing and deleted messages as exit signals. The current broker [Signal contract](../../../../tradeoxy/tradeoxy_broker/docs/architecture/order-execution-model.md#signal-contract) governs changing a level as cancel plus place, with no in-place repricing from a repeated signal, and defines execution types beyond the current proto's market/limit set. Broker governing behavior outranks that handoff; a missing proto surface is an implementation gap, not a different behavioral authority.

The current integration cannot request a source-relative `2 СП` size override, suppress the broker's automatic move of its stop to breakeven after the first take, or express a stop that triggers on a candle close. A price-crossing triggered order is not candle-close confirmation. The channel profile and engine retain these distinctions in the local result and mark the integration limits; they do not silently turn one behavior into another or claim that the broker executed it. The broker's governing model permits a position without a stop when neither signal nor settings supply one, although the current `SignalEvent` input shape carries stop fields; the product does not turn those fields into a universal stop requirement.

The engine's broker-shaped result covers the channel's meaning even where today's `SignalEvent` cannot express it. Extensions are local product output, not claims that the current broker proto or RPC accepts them. Accepted expected results follow the selected channel observations and broker behavior; unsupported wire mappings remain explicit rather than narrowing the product cases. Reference preparation records the authoritative behavior and the current wire snapshot. No source repository is changed by this scaffold.

Wire gap notes, by result kind:

| Note | Applies to | Gap |
|------|-----------|-----|
| `W-MULTI-LEVEL` | `entry`, `entry_resend`, `add_on` | `SignalEvent` has one `signal_price`; the first level ascending takes the slot and every level stays in the local result (O25) |
| `W-SIZE-SOURCE-RELATIVE` | `entry`, `entry_resend`, `add_on` with a size other than the default unit | Size in СП is source-relative; the wire has no such field |
| `W-CANDLE-CLOSE-STOP` | `entry` with a candle-close stop | The wire cannot express candle-close confirmation |
| `W-NO-STOP` | `entry` without a stop | The current broker requires a stop at placement |
| `W-EXEC-TYPE-UNSETTLED` | `entry` whose kind the text and chart do not settle | `execution_type` would be null |
| `W-CANCEL` | `entry_cancel`, the cancel half of `entry_resend` | The wire has no pending-cancel op |
| `W-AUTO-BU-SUPPRESS` | `stop_change` with `withhold_auto_bu` | The wire cannot suppress the broker's automatic breakeven |
| `W-TAKE-CHANGE` | `take_change` | Only cancel plus place exists |
| `W-CORRECTION` | `correction` | No revoke or amend op |
| `W-SHARE-UNKNOWN` | `exit` by take index before the take's share is known | No percentage can be formed |
| `W-LEDGER-ONLY` | `position_reported`, a bulk result with no target | Nothing to send |

## Corpus preparation

The user selects the source channel/export or examples and their expected behavior. Preparation retains the relevant text, images, original times and edit/delete relationships, then independently curates signal/no-signal outcomes and the matching product expectations under the [first channel chart grammar](#first-channel-chart-grammar). Ambiguous cases and unsupported observed content are settled explicitly against the chosen source profile rather than guessed by generated implementation tests.

The corpus, expectations and extraction configuration become versioned reference inputs under [Experiments](../experiments.md#reference-inputs-and-expectations). Captured inputs supply repeatable messages; OCR and extraction remain real product work. The canonical export is [reference/telegram-signals/ChatExport_2026-11-02_sample/](../../reference/telegram-signals/ChatExport_2026-11-02_sample/), and the questions an earlier run put to the owner, with his answers, are in [owner-answers.md](../../reference/telegram-signals/owner-answers.md). The OCR runs fully in Python inside the service (owner's standing constraint, N1): RapidOCR's PP-OCRv4 recogniser as ONNX on ONNX Runtime, its models shipped in the wheel, no network at install or run time. Its labeled fixtures are the axis crops of ten screenshots under `tests/fixtures/chart_axis/`, whose labels the representative cases read by hand; `scripts/survey_charts.py` measures the reader over every photo of the export.

## Later adapter

The initial implementation remains a lab regression/comparison workload. It builds the channel's engine, covering the channel's functionality and shaped with an eye on what tradeoxy roughly expects. Connecting it to tradeoxy, or to any trading engine up to an exchange directly, is a [later adapter](../experiments.md#later-adapter) outside the workload, and nothing is transferred into the Analyst. The lab's experimental controls, expectations and fault mutations retain their own ownership.
