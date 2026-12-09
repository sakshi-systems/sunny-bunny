# Telegram signals — the fact, result and uncertainty contract

This document governs the planning contracts of [Telegram signal extraction](telegram-signals.md): what the engine receives, what it may conclude, what it emits and what it must leave explicit. It is written before engine code (roadmap Phase 1) and binds Phases 2–8. Channel behavior is decided by the owner's rulings `O1`–`O28` (and `O13a`, `N1`–`N3`) in [owner-answers.md](../../reference/telegram-signals/owner-answers.md) and by the channel's own pinned rules, export message 9280, cited here as `PIN-4`…`PIN-8`. The acceptance corpus that pins these rules to channel examples is [reference/telegram-signals/expectations/](../../reference/telegram-signals/expectations/README.md).

**How to cite.** A rule is cited by its identifier: `OBS-n` (observations), `FACT-n` (interpreted facts), `LEDGER-n` (temporal ledger), `RES-n` (broker-shaped result), `READY-n` (contract readiness), `NOSIG-n` (no-signal), `UNC-n` (uncertainty). A ruling is cited as `O14`; a pinned channel rule as `PIN-4`. Every rule names the ruling or the channel grammar it rests on; [section 7](#7-rulings-index) maps each ruling to the rules it decides.

**The flow in one line.** A source observation passes through a channel profile and becomes interpreted facts; the temporal engine relates the facts to a deal and yields broker-shaped results or no-signals; the output adapter projects them onto today's wire and marks what the wire cannot carry. The profile owns the channel's grammar; the engine owns deal meaning; neither may borrow the other's knowledge ([architecture](../../.ai-factory/ARCHITECTURE.md)).

## 1. Source observations (channel-independent)

- **OBS-1** One observation is one revision of one message as the source shows it. Its fields: source name (`export` | `telegram`), message id, kind (`message` | `edit` | `delete`), original send time (UTC), observed time (the send time, or the edit/delete time), the replied-to message id if any, the text, and media references. An observation carries no interpretation: a photo is a reference, not a read level.
- **OBS-2** An edit is a new observation with the same message id and a later observed time. The earlier revision stays in the stream; nothing is rewritten.
- **OBS-3** A delete is a tombstone observation: same id, the delete time as observed time, no content. What a deleted deal message means for the engine is an open ruling (see [Open points](#open-points)); until it is given, a tombstone yields a no-signal that says it is a delete, never an exit.
- **OBS-4** Observations are processed in original order — by observed time, ties by message id — and the engine never looks ahead (O26). A result is emitted at its message's own time and is never backdated or retro-patched (O26, RES-10).
- **OBS-5** Times are carried in UTC. The saved export shows `UTC+06:00` and is converted. Joined blocks carry their own time in this export; where a source gives a joined block no time of its own, interpolating between block-head timestamps is acceptable (O6) and the observation is marked `time_interpolated`.
- **OBS-6** Media are references on the observation. An album is several photo references under one observation; this export holds none — a repeated post (8866 after 8865, 8897 after 8896, 8910 after 8909, 9009 after 9008) carries one photo reference, to the same file as the first post, and is a duplicate (NOSIG-4). A voice message is an observation without text (O11); a file, a video or a poll is an observation whose media kind is recorded. Date separators and pin notices are service blocks, not observations.
- **OBS-7** The replied-to message id is carried even when the target lies outside the window (8702 replies to 8682, 8774 to 8683). A reply into a pre-window message is the source's own evidence that the deal began before the window (LEDGER-8).

## 2. Interpreted facts — the profile's output and the engine's only input

### 2.1 What every fact carries

- **FACT-1** Every fact carries: a deterministic id `source:message_id#index` (for example `export:8702#0`); the source reference (message id, send time, observed time, reply link); the deal id — the channel tag — or none; side; symbol; timeframe; the size in СП when the text states it, else the default (FACT-11); the levels it names (FACT-10); the share it closes, when it closes (FACT-12); and explicit uncertainty and provenance markers (FACT-19, section 6). The engine reads facts and nothing else: no Telegram HTML, no OCR output, no chart pixels ([architecture](../../.ai-factory/ARCHITECTURE.md)).
- **FACT-2** `DEAL_ANNOUNCE` — a new deal tag is introduced. Fields: side (`_l_` long, `_s_` short — O5), symbol and quote (FACT-13), timeframe, entry kind (`market` | `deferred` — FACT-14), size in СП, the hedge and risk flags (FACT-16), the take-deferred state («без тейка» — O3), the entry levels, the take levels and the stop (FACT-10, FACT-15). The channel's announce shapes in this export: `📌 SYM / USDT - TF` + «Отложка» (deferred) or «С текущих» (market); `📌 Открыл хэдж-шорты …` (several announces in one message, 8833); `📌 Открыл еще один хэдж-шорт … на 1.5 СП` (8835); `📌 Золото (XAUT) - 1D` (a commodity without a quote, 8821).
- **FACT-3** `ENTRY_CHANGE` — pending level(s) are replaced; the broker does cancel + place (O17, READY-1). `ENTRY_CANCEL` — cancel only, nothing is re-placed («снял отложку» — O17, READY-2). `ENTRY_FILL` — a pending filled or was activated by hand; the channel does not announce fills (PIN-6), so this fact arises only from an explicit report («откупился» 8803, 8843, 9113; «активировал вручную» 8755; the late «Откупилось 4 мая» 9056) and never from inference (LEDGER-2).
- **FACT-4** `ADD` — the position grows by N СП at level(s) («доберу еще на 3 СП» 8804; «добавлюсь еще на 2 СП» 8779). `extends_deal` names the open position the add adds to when the tag's own deal is closed (O14): 8804 is posted under the closed `btc_l_22` and extends `btc_l_23`.
- **FACT-5** `TAKE` — close a share at a take level or at market (FACT-12, RES-4). `TAKE_PLAN_CHANGE` — set, split, raise or cancel take levels without changing the position («На остаток тейк на 103890$» 8702; «разбил тейк пополам» 8756; «выставил 2 равных тейка» 8793; «На остаток поднял тейк повыше» 9068; «первый тейк закрыл вручную» cancels one level — O9).
- **FACT-6** `STOP_SET` — a stop placed or moved: fixed (БУ or ГП — the same thing, O4 — or an explicit price) or candle-close with its timeframe (FACT-15). `STOP_SUPPRESS` — take now, do not move to BU («Без БУ», «Стоп в БУ пока что НЕ перевожу» — O3, O19-A). The channel's standing law is that the stop moves to BU after the first take unless the message says otherwise (PIN-4, O15): a stated «Стоп в БУ» is a `STOP_SET`; a stated «без БУ» is a `STOP_SUPPRESS`; silence produces no fact (LEDGER-11).
- **FACT-7** `EXIT` — a manual close of a share or of all that remains, at market («Вышел из всех лонгов» 8712; «Закрыл эти лонги» 8734; «закрыл оставшуюся 1/3 лонга» 8741; «я вышел/закрыл в ноль, около ноля, в микро-убыток» — O21). `STOP_OUT` — a stop closed the remainder («вышла/вылетела в БУ», «выбил остатки в БУ» — O15). The grammatical subject decides between them (LEDGER-9).
- **FACT-8** `RETRACTION` — withdraws the facts of an earlier message and carries the replacements («извиняюсь, это #vet_l_5, а не #neo_l_3», 8920, retracting 8915). The withdrawn results are not deleted from the stream (OBS-2, RES-10); the retraction record names the message and deal it withdraws and carries the replacement results at its own time.
- **FACT-9** `COMMENTARY` and `UNHANDLED` — no deal action. `UNHANDLED` is non-standard text: ignored with the note «message not processed» (O4, O5, O7 — «откупаю все это обратно» 9165/9166, «зацепило )» 8996). Retrospective praise and completion remarks («большая часть закрыта с профитом», «Готово», «Сделка закрыта ✔») are commentary, never a close (O16).
- **FACT-10** A level is: role (`entry` | `zone` | `take` | `stop`), price — a number or unresolved, never guessed — share, and origin (`text` | `chart`). Color identifies a candidate, not its price or its complete execution rule ([chart grammar](telegram-signals.md#first-channel-chart-grammar)): purple marks entries, green takes, red stops; blue and yellow lines are add zones when the text delegates to them (O18). All price information lives on the chart (O8): a level the text does not name is read from the message's chart or carried as unresolved (`level_unresolved_chart`), never filled from another message or from memory.
- **FACT-11** Size is stated in СП — standard positions (O4, PIN-2) — when the text states it («на 3 СП»); otherwise the default is 1 СП (O12, O18). «На всю малину» is the standard position, 1 СП (O4, O12). A fraction is carried as stated («на 1.5 СП» 8835).
- **FACT-12** The share a close takes is a fraction of the original allocated position by default. The chart default applies when the text gives no share: one take level closes all of it, two close half each, three a third each ([chart grammar](telegram-signals.md#first-channel-chart-grammar)). An explicit share in the text overrides the default: «треть» is always 1/3 (O2); «половину остатка» is a share of the remainder, not of the original (O2) — the fact records the basis (`original` | `remainder`). When a trade has several entries or zones, each receives an equal share of the allocated volume; «выставил 2 равных тейка» means two takes with equal shares of the position (O13); «разделил тейк пополам» changes one take into two, each half of the split take's own share (O13a). Source shares are preserved as they are when expressed under the broker's percentage-of-free-remaining convention: equal shares of the original are not equal percentages of what remains (LEDGER-4).
- **FACT-13** Symbol and quote come from the announce: `BTC / USDT` gives `BTC` and `USDT`. Single- and double-letter tickers are valid symbols (O1: `h_l_1` is H, `at_l_1` is AT). A commodity is announced by name without a quote («Золото (XAUT)», «Серебро (XAG)», «Медь (XCUUSD)», «Нефть (UKO)») and carries the commodity flag; «Кроме товарки» in a bulk instruction scopes by that flag (O23). When no announce is in the window, the symbol is the tag's own token, uppercased (`btc_l_22` → `BTC`), and the quote is unknown.
- **FACT-14** Entry kind: `market` when the text says «С текущих» or reports entering by hand («вошел по текущим» 8752, «активировал вручную» 8755); `deferred` when the text says «Отложка» or «поставил новую отложку». Where the text has neither the market word nor the pending word («Хэдж-шорт» 8808/8809; «Открыл хэдж-шорты» 8833 and 8835, whose verb says the shorts are open but not how they were placed), the kind rests on the purple entry sitting at the chart's current price and the fact carries `entry_kind_not_stated` (UNC-6).
- **FACT-15** Stop kind: `fixed` — БУ (breakeven), ГП (guaranteed profit, the same as БУ — O4) or an explicit price — or `candle_close` with its timeframe. The chart's red line at an announce is a candle-close stop on the deal's timeframe, because most stops act when a candle closes; a fixed stop is used only when the trade explicitly identifies one ([chart grammar](telegram-signals.md#first-channel-chart-grammar)); PIN-4 says the same: «Стоп в БУ — фиксированный, не триггерный. Остальные стопы (СТ и ГП) — триггерные». A candle-close stop whose timeframe the source does not give is carried with `timeframe_unresolved`. A БУ stop's price is the entry point, or the average of several entries (PIN-4); when the entry is outside the window the price is unresolved until the source fixes it (8702 → 8703). СЛ means stop loss (O4).
- **FACT-16** Flags: `hedge` on `_s_` hedge-shorts (O5); `risk` on «рисковая сделка» (8720, 8722), «Высокий риск» (8934) and «⚠️ РИСК» (9287); take-deferred on «без тейка» — only the entry is placed and the take is announced later (O3); the commodity flag (FACT-13).
- **FACT-17** One message may yield several facts, each with its own index, in the order the text states them: 8702 yields a take, a take-plan change and a stop; 8723 yields a stop-out and an announce; 8752 yields a cancel, a fill and a plan change; 8833 yields three announces; 8734 yields four exits.
- **FACT-18** The profile parses the standard, repeating messages and drops the accompanying prose from the facts (O5: «возможно захэджируюсь» is ignored; O10: medium-term remarks carry nothing for the engine — what matters is the ticker and the prices on the screenshot). Conditional and future intent («если даст», «Поменяю отложку», «буду добирать») yields no fact. Non-standard text is `UNHANDLED` (FACT-9); it is never guessed into a deal action (O4, O7).
- **FACT-19** Every fact carries explicit provenance and uncertainty markers (section 6): which levels are unresolved, which reading is contested, whether the deal's context lies before the window, whether the ledger held a position. A fact never silently substitutes broker behavior for what the channel says, and never invents a level, a fill or a size.

## 3. The temporal ledger rules (channel-independent)

- **LEDGER-1** One tag is one deal life: `announced` → `open` → `closed`. A deal whose pendings were all cancelled before any fill is `withdrawn` — announced, never entered (O22: a pending is a limit order, a blueprint of a deal; cancelling the limit orders cancels the blueprint; O23: all blueprints are cancelled by a bulk cancel) — and leaves the set of open pendings. A later message under the tag re-activates it («вернул отложку с новыми параметрами», 8732) with the marker `reactivated`.
- **LEDGER-2** The channel does not announce fills (PIN-6: all deal data are stated up front; subscribers close by themselves at stops and targets). The ledger learns a fill from an explicit report (`ENTRY_FILL`, FACT-3) or infers it from a later close under the tag (LEDGER-13). It never invents a fill, never emits an `entry_filled` result for an inferred fill, and never looks ahead to learn one (O26).
- **LEDGER-3** Position accounting: adds count toward the accumulated position, including adds that arrive under the reused tag of a closed deal when they extend an open position (O14). 8804, posted under the closed `btc_l_22`, adds 3 СП to the `btc_l_23` position; the position totals 6 СП; «80% позы» in 8936 is 80% of the whole position, and «закрываю 80%» closes 4.8 СП leaving 1.2 СП. The author's own average-entry remark (8806) averages over that whole accumulated position.
- **LEDGER-4** Shares and the wire's percentage of free remaining: a result keeps the source shares of the original position and also gives the share of the free remaining volume (RES-5). A ratio above 1 is never clamped; it is flagged `share_above_free_remaining` — the consumer sees «more than everything left, and the ledger disagrees with the channel», the anomaly stays visible (the O14 context: before adds were counted, 80% ÷ 1/3 rendered as 2.4). When the ledger holds no position or no free volume, the free-remaining share is null, never 0 or 1.
- **LEDGER-5** Tag reuse and late messages under closed deals: the facts are still produced and flagged — `tag_of_closed_deal` on a fact under a tag whose own deal life is closed — and the ledger never forbids an event (O16). The fact acts on the deal it names or extends; whether the ledger holds a position for it is recorded, not assumed.
- **LEDGER-6** Redundant close: a close on a position the ledger shows as already closed is emitted and annotated `ledger_redundant_close`, never suppressed (O16). The consumer treats «nothing to close» as a confirmation of the closure; the ledger is a reconstruction and may be wrong (l_22 proved it), the broker is the only one who knows what is open.
- **LEDGER-7** Retrospective praise and completion remarks («большая часть сделка закрыта с профитом ✔», «Готово», «Сделка закрыта ✔», «Well Done») are commentary, not a close (O16). They yield no second result when they accompany an action in the same message (8843's «Готово ✔️») and a `COMMENTARY` fact when they stand alone (8941).
- **LEDGER-8** Deals announced before the export window or never announced are tracked relatively and flagged, never invented. `context_before_window`: the first observation under the tag evidences a deal already alive — it cancels or changes a pending, closes a position, adds to one, or replies to a pre-window message (8702 → 8682; 8706; 8774 → 8683). `never_announced_deal`: a tag is referenced with no announce anywhere in the observations and nothing evidences a life (the exception list of 8712 names `bnb_l_19`, `eth_l_19`, `sol_l_23` before any message under them). In both cases the ledger starts from a relative 1.0 of an unknown position, applies the closes it sees, and leaves size, entry and timeframe unknown rather than guessing them.
- **LEDGER-9** Stop-out versus manual zero exit is decided by the grammatical subject: «вышла/вылетела в БУ (в ноль)» — the position is the subject — is the stop firing (`STOP_OUT`, O15); «я вышел/закрыл в ноль, около ноля, в микро-убыток» — the trader is the subject — is a manual market close (`EXIT`, O21). The reading holds to be checked on live trades and backtests (O21); where a message's own text supports more than one reading, the result carries `reading_contested` (UNC-6).
- **LEDGER-10** Every fact yields at least one result — a signal or a no-signal; nothing is silently dropped. A bulk instruction that resolves to no deal inside the ledger still yields its scoped record (RES-12); a close the ledger cannot place still yields its event with the state it holds (LEDGER-13).
- **LEDGER-11** The channel's standing law (PIN-4, O15): in a classic trade the stop moves to BU after the first take unless the message says otherwise; medium-term longs are excepted and get their own BU message — a distinction the engine need not classify (O10), it reacts to what is stated. A stated «Стоп в БУ» produces `STOP_SET`; a stated «без БУ» produces `STOP_SUPPRESS`; silence after a first take produces no stop fact — the broker's own automatic move (O19) matches the channel's default, so there is no divergence to signal — and the ledger records the stop at breakeven so that later results reference it.
- **LEDGER-12** Bulk instructions resolve against the ledger's latest state per deal (O7: «массовый выход — да, по последним состояниям»; O23: «все блюпринты снимаются»). «Все оставшиеся отложки, кроме товарки» (9001) cancels every pending the ledger holds open except commodity deals; «Снял все оставшиеся отложки, которые не откупились» (9046) cancels every pending it holds open — the ledger cannot know which filled without a message; «Вышел из всех лонгов, кроме …» (8712) exits every open long position it holds except the listed tags; «Закрыл эти лонги» with tags (8734, 9164, 9171) exits each listed tag. What the ledger cannot resolve — positions opened before the window, deals it never saw — is flagged `bulk_targets_outside_ledger` and never invented.
- **LEDGER-13** A close (`TAKE`, `EXIT`, `STOP_OUT`) under a deal the ledger shows as `announced` (pendings live, no fill observed) or `withdrawn` is emitted, never suppressed, with the marker `ledger_no_open_position` and the ledger's state recorded on the result. The message proves the deal entered; the ledger then tracks it as open with the fill inferred from that message, without an `entry_filled` result and without asserting which levels filled or the filled size; the deal's pendings leave the open-pending set with that provenance. A close under a `closed` deal is the redundant close of LEDGER-6 instead.

## 4. The broker-shaped result

- **RES-1** One record per signal. Fields: event id, source reference (message id, send time, observed time, reply link), deal id or none, action class (RES-2), side, symbol, quote, timeframe, size in СП (RES-11), all levels (role, price, share, origin), the single representative price for today's one-slot wire (RES-3), execution type (RES-4), the share fields (RES-5), the stop (RES-6), a support mark with wire notes (RES-7), uncertainty and provenance markers (RES-8), and divergence markers (RES-9). The event id is the fact's id; a fact that yields several results numbers them `source:message_id#index/n`.
- **RES-2** Action classes: `entry_market`, `entry_deferred`, `entry_change`, `entry_cancel`, `entry_filled`, `add`, `take`, `take_plan_change`, `stop_set`, `stop_suppress`, `exit`, `stop_out`. No-signal kinds: `commentary`, `unhandled`, `voice_not_signal`, `duplicate_announcement` (section 6). The control record `retraction` withdraws earlier results and carries replacements (FACT-8). Nothing else is an action class; a fact of one kind maps to the result of the same name.
- **RES-3** The representative price is the single price today's wire can carry: the first level ascending for a long, descending for a short, among the result's active levels of the role the action concerns. For a market result without a resolved level it is null; a reference price the text states for a manual close («по текущей цене (~87900$)») is carried with `reference_price_approximate`. A multi-level result keeps every level and the split in the result although the wire has one price slot; the second level is never dropped (O25).
- **RES-4** Execution type: `market`, `limit` or `unsettled`. «С текущих» and every manual close are `market` (O21); a deferred entry is `limit`; a resend of a pending is `limit` — «отложка» is a limit order by definition (O17, READY-3); a close named with a price («по 97000$») is `limit` at that price; a take reported in the standard form («закрыл треть») is `limit` at the deal's current take level — the screenshot's current-price marker is not evidence of a manual close; a close the text makes manual («вручную», «руками», «по текущим») is `market` (O9, O21); a cancel-only and a stop change place no order and carry null; `unsettled` when neither the text nor the chart settles how the result executes (wire note `execution_type_unsettled`). A pending's fill is `limit` at the pending level; a manual activation is `market` with the marker `manual_activation`.
- **RES-5** Share fields: `basis` (`original` | `remainder`), `of_original` — the source share of the original allocated position — and `of_free_remaining` — the same close as a share of the free remaining volume (LEDGER-4). Fractions are decimal numbers rounded to six places. Null where the ledger holds no position or no free volume, or where the result closes nothing.
- **RES-6** Stop fields: `kind` (`fixed` | `candle_close` | null), `basis` (`breakeven` | `price` | null), `price`, `timeframe`, `origin`. A result that enters, adds to or changes the stop of a position carries that position's stop as the channel last stated or drew it; a `STOP_SUPPRESS` result carries the stop the suppression refers to with the marker `auto_bu_suppressed` (O19-A); an unresolved stop price is null with `stop_price_unresolved` or `level_unresolved_chart`.
- **RES-7** Support mark: `supported` — every aspect of the result's meaning fits today's wire (`SignalEvent`: one price, market or limit, stop fields, a percentage of free remaining); `unsupported` — at least one aspect does not, and the wire notes name each one (section 5); `informational` — the result places no order for the wire: it records what the channel reported (`entry_filled`, `stop_out`) or withdraws and replaces results (`retraction`). The candle-close wire note attaches to the results that place or change a stop or enter/add to a position; a stop carried only as reference on a take or exit does not make that result unsupported.
- **RES-8** Markers: the closed vocabulary of provenance, ledger and uncertainty markers of section 6. A marker states a fact about how the result was derived or what the ledger held; it never changes the action.
- **RES-9** Divergence markers predict where the broker's law will differ from the channel (O19): `broker_requires_stop` — the channel gave no stop and the broker's current input requires one (O19-B); `auto_bu_will_be_applied_by_broker` — the broker will move the stop to BU after the first take although the channel asked not to (O19-A). The engine mirrors the channel honestly and marks the divergence; the broker remains the law of execution; a default is never filled in by the engine — only from settings, with an explicit source (O19).
- **RES-10** Event id and source reference tie every result to the observation that produced it. Results are emitted at the message's own observed time and never backdated: a late report (9056: «Вчера закрылся единственный тейк … Откупилось 4 мая») is a result at 9056's time with the marker `late_report`, not an event moved to the day it describes (O26).
- **RES-11** `size_sp` is the size in СП a result allocates (entries, adds) or the size of the position a closing share applies to; `position_size_sp` is the accumulated position the ledger holds after the result. Both are null when the ledger tracks a deal relatively (LEDGER-8). A size the text states as an aside («+1.5 СП (в сделке было 2СП)», 9175) is a `size_note`, not an instruction.
- **RES-12** A bulk instruction yields a scoped record: `deal` null and `scope` — `all_open_pendings` (with or without `except: commodities`), `all_open_longs` with the excepted tags, or `listed_tags` — plus one concrete result per deal the ledger resolves. Where the ledger holds none of the targets, the scoped record is still emitted (LEDGER-10) with `bulk_targets_outside_ledger`.

## 5. Contract readiness marks

The [contract readiness](telegram-signals.md#contract-readiness) section records that today's integration cannot carry everything the channel means. Each limit is a wire note on the affected result (RES-7); the result keeps the channel's meaning and never narrows itself to the wire.

- **READY-1** In-place repricing is unavailable: a change to any pending level — entry, zone or take — is cancel + place (the broker's [Signal contract](https://github.com/mind-systems/tradeoxy_broker/blob/760df951f4cf5a30a08d09a23327c3770ebbde40/docs/architecture/order-execution-model.md#signal-contract), O17). The wire cannot send the cancel half: wire note `level_change_cancel_place`.
- **READY-2** «Снял отложку» is cancel-only: nothing is re-placed, and a consumer must not re-place what the author removed (O17). The wire has no cancel action: wire note `cancel_not_carryable`.
- **READY-3** Resends of a pending are `limit` (O17): «отложка» is a limit order by definition, and no `execution_type: null` is left on the wire for them.
- **READY-4** A source-relative N СП size is not carryable: 1 СП is the consumer's standard position, and an explicit N ≠ 1 is a size override today's wire cannot request. Wire note `source_relative_size_override_not_carryable`.
- **READY-5** Auto-BU suppression after a take is not carryable: the wire cannot ask the broker not to move its stop. The result keeps `auto_bu_suppressed` with a stop reference (RES-6) and the divergence `auto_bu_will_be_applied_by_broker` (O19-A). Wire note `auto_bu_suppression_not_carryable`.
- **READY-6** A candle-close stop is not carryable: a price-crossing triggered order is not candle-close confirmation. The result keeps the stop's kind and timeframe. Wire note `candle_close_stop_not_carryable`. A fixed stop with a known price fits the wire's stop fields; one whose price is unresolved carries `stop_price_unresolved` until the source fixes it.
- **READY-7** A deal announced without any stop — no red line on its chart and no stop in the text — is emitted as it is with `no_stop_in_channel` and the divergence `broker_requires_stop` (O19-B); the engine never invents a stop. The broker's governing model permits a position without a stop, its current input shape requires one — a property of the implementation, not a reason to narrow the product. Wire note `stop_required_by_wire_input`.
- **READY-8** A multi-level pending keeps every level and the split in the result although the wire has one price slot: the first level goes into the slot (RES-3), the levels carry both, and the second zone is never dropped (O25). Wire note `multi_level_single_price_slot`.
- **READY-9** «Stop to follow later» is not marked at entry time (O26): the engine cannot tell a stop that will come from one that never will, and marking would be a look-ahead or a retro-patch of emitted results. The honest stream is an entry with the stop the channel gave, then the stop message when it comes; the divergence between the broker's stop-at-entry requirement and the channel's later stop is the adapter's surface.

## 6. No-signal and uncertainty

### 6.1 No-signal kinds

- **NOSIG-1** `commentary`: a message without a deal instruction — market remarks (8710, 8813, 8955), status reviews that name tags (8921, 9173), reports about the author's book (9015), the stream's pinned posts (9278, 9281, 9300) and the channel's rules post (9280, whose `#info` is not a deal tag). No result of another kind is produced for it.
- **NOSIG-2** `unhandled`: non-standard text outside the standard dictionary, ignored with the note «message not processed» and the marker `message_not_processed` (O4, O5, O7: 9165, 9166 «откупаю все это обратно», 8996 «зацепило )»). The message is recorded as not processed; nothing is guessed from it.
- **NOSIG-3** `voice_not_signal`: a voice message is not a trigger for an entry in this channel — accompanying information the engine ignores (O11: 8787, 9284).
- **NOSIG-4** `duplicate_announcement`: the same tag and text posted twice within minutes (8865/8866 at 14:52:53 and 14:53:14; 8896/8897; 8909/8910; 9008/9009). The first post is the signal; the second is a no-signal that names the deal. It is detected only against an earlier observation — never by looking ahead (OBS-4).
- **NOSIG-5** Praise and completion phrases inside an action message («Готово ✔️», «Тем не менее, бОльшая часть сделка закрыта с профитом») are notes on that result, not a second result (O16, LEDGER-7).
- **NOSIG-6** A chart without a deal instruction is commentary: colored lines on a photo that carries no tag and no instruction (8800, 8801, 8802) never become levels.

### 6.2 The uncertainty vocabulary

Uncertainty is carried explicitly — on the fact (FACT-19), on the result (RES-8) and on the corpus case — never resolved by guessing.

- **UNC-1** `level_unresolved_chart`: a level's price is on the chart and was not settled (not read, several candidates, a doubt): the level is carried with price null.
- **UNC-2** `timeframe_unresolved`: the timeframe a candle-close stop needs is absent or unclear ([chart grammar](telegram-signals.md#first-channel-chart-grammar)); it is left unresolved, not assumed.
- **UNC-3** `candidates_not_picked`: the chart shows several candidates for one level and the text does not choose — none is picked; all are carried as candidates.
- **UNC-4** `level_count_never_pick`: when the stated count disagrees with the chart's candidates, nothing is picked for takes and stops (O24: cancelled lines stay drawn — 8776's chart still shows the take it cancelled — and OCR leaked timer texts into the candidates). The chart arbitrates the count only for the «по … линиям» zone family, where the text delegates to the drawn set (O18); text outweighs the chart for cancellations («эти уровни отменил» — the text says what is cancelled; O24).
- **UNC-5** `chart_doubt`: the extraction doubts a line it read. Doubts are folded per result into one note that carries the count of doubted facts (`chart_doubt_count`, O20), so the stream stays clean and the fold stays honest.
- **UNC-6** `reading_contested`: the message's own text supports more than one reading and the pinned one is the reading the cited ruling decides (9274: «вышла в ноль» with both takes «актуальны»; 8833/8835: «Открыл» without «С текущих»). The corpus carries the alternative as an explicit uncertainty entry; the owner confirms the reading at acceptance (N2). The companion entry `entry_kind_not_stated` marks an announce whose entry word is absent (FACT-14).
- **UNC-7** `panel_mapping_unsettled`: one message carries several chart panels and names several deals without saying which panel is whose (8833: three hedge shorts, three panels, no symbol drawn on the chart). The mapping pinned in the corpus rests on the text's order, the panels' handwritten numerals and the magnitude of each price scale; it is carried as an explicit uncertainty entry and the owner confirms the mapping at acceptance (N2). The chart is still the only source of each panel's levels (O8); only the assignment panel → deal is unsettled.

### 6.3 The marker vocabulary

Markers are closed; the corpus schema enumerates them and the test keeps the two lists equal.

| Marker | Raised when |
|---|---|
| `context_before_window` | The deal began before the first observation of the window (LEDGER-8). |
| `never_announced_deal` | The tag has no announce in the observations and nothing evidences a life (LEDGER-8). |
| `ledger_no_open_position` | A close under a deal the ledger shows as `announced` or `withdrawn` (LEDGER-13). |
| `ledger_redundant_close` | A close on a position the ledger shows as closed (LEDGER-6, O16). |
| `late_report` | The result reports something that happened earlier; it is emitted at the message's own time (RES-10, O26). |
| `auto_bu_suppressed` | The channel asked not to move the stop to BU (O3, O19-A, READY-5). |
| `no_stop_in_channel` | The deal was announced without any stop (O19-B, READY-7). |
| `share_above_free_remaining` | The share of free remaining exceeds 1; never clamped (LEDGER-4, O14). |
| `tag_of_closed_deal` | The message arrives under a tag whose own deal life is closed (LEDGER-5, O14, O16). |
| `withdrawn` | The result empties the deal's pendings before any fill (LEDGER-1, O22). |
| `reactivated` | The result re-activates a withdrawn deal (LEDGER-1, 8732). |
| `timeframe_changed` | The message changes the deal's timeframe (8752: «поменял ТФ на 4H»). |
| `stop_price_unresolved` | A fixed stop's price is not yet known (FACT-15, 8702 before 8703). |
| `level_unresolved_chart` | A level's price is not settled (UNC-1). |
| `timeframe_unresolved` | A needed timeframe is absent (UNC-2). |
| `candidates_not_picked` | Several candidates, none picked (UNC-3). |
| `level_count_never_pick` | Stated count and candidates disagree; nothing picked (UNC-4). |
| `chart_doubt` | The extraction doubts a read line (UNC-5, O20). |
| `message_not_processed` | An unhandled message: the note that it was not processed (NOSIG-2, O4). |
| `ignored_extra_text` | Accompanying prose was dropped from the facts (FACT-18, O5). |
| `size_note` | A size stated as an aside, not an instruction (RES-11). |
| `reconciliation_note` | A remark that reconciles the position, not an action (9067). |
| `reference_price_approximate` | The text's reference price is approximate («~87900$», 8741). |
| `bulk_targets_outside_ledger` | A bulk instruction's targets lie partly outside the ledger's knowledge (LEDGER-12). |
| `manual_activation` | A pending was activated by hand (8755). |
| `reading_contested` | The message supports more than one reading (UNC-6). |
| `panel_mapping_unsettled` | Several chart panels are mapped to the named deals without the chart naming them (UNC-7). |
| `time_interpolated` | A joined block's time was interpolated between block heads (OBS-5, O6). |

| Wire note | The limit it names |
|---|---|
| `level_change_cancel_place` | READY-1 |
| `cancel_not_carryable` | READY-2 |
| `candle_close_stop_not_carryable` | READY-6 |
| `auto_bu_suppression_not_carryable` | READY-5 |
| `stop_required_by_wire_input` | READY-7 |
| `multi_level_single_price_slot` | READY-8 |
| `source_relative_size_override_not_carryable` | READY-4 |
| `execution_type_unsettled` | RES-4: the wire requires market or limit and the result has `unsettled`. |
| `share_above_free_remaining` | LEDGER-4: the wire's percentage exceeds 100. |
| `stop_price_unresolved` | READY-6: the stop fields have no price to carry. |

| Divergence marker | The prediction |
|---|---|
| `broker_requires_stop` | The entry is emitted without a stop; the broker's current input requires one, so the position will not be accepted as it stands (O19-B). |
| `auto_bu_will_be_applied_by_broker` | The broker moves the stop to BU after the first take although the channel asked not to (O19-A). |

## 7. Rulings index

Each ruling of [owner-answers.md](../../reference/telegram-signals/owner-answers.md) with the rules it decides and the export message ids it rests on. `PIN-n` is rule n of the channel's pinned post (message 9280).

| Ruling | What it decides | Export messages |
|---|---|---|
| O1 | Single- and double-letter tickers are valid symbols — FACT-13. | 8720, 8722 |
| O2 | «треть» is always 1/3; «половину остатка» is a share of the remainder — FACT-12, RES-5. | 9087, 8948 |
| O3 | БУ is the stop at breakeven; «без БУ» means take now and do not move the stop; «без тейка» means the take is announced later; «2 равных тейка» are two equal takes — FACT-6, FACT-12, FACT-16, LEDGER-11, READY-5. | 9087, 8779, 8742, 8793 |
| O4 | СЛ is stop loss; ГП is guaranteed profit, the same as БУ; «на всю малину» is the standard position; unparsable text is ignored with the note that the message was not processed — FACT-9, FACT-11, FACT-15, NOSIG-2. | 9277 |
| O5 | `_l_` is long, `_s_` is short; extra prose («возможно захэджируюсь») is ignored; standard messages are parsed — FACT-2, FACT-16, FACT-18. | 8808, 8833, 8804 |
| O6 | Interpolating a joined block's time between block-head timestamps is acceptable — OBS-5. | 8742, 8703 |
| O7 | Bulk exits resolve by the latest states; «откупаю все это обратно» is outside the standard set and ignored as not processed — LEDGER-12, RES-12, NOSIG-2. | 9277, 9025, 9165 |
| O8 | All price information is on the chart — FACT-10, UNC-1. | 8701 |
| O9 | «первый тейк закрыл вручную»: the take's price is cancelled and the take is executed at market — FACT-5, RES-4. | 8776 |
| O10 | Medium-term remarks carry nothing for the engine; what matters is the ticker and the prices on the screenshot — FACT-18, FACT-2. | 9280 |
| O11 | Voice messages are not a trigger for an entry; accompanying information ignored — NOSIG-3, OBS-6. | 8787, 9284 |
| O12 | «На всю малину» is 1 СП; any non-standard text without a size is 1 СП — FACT-11. | 9015, 9118 |
| O13 | «Выставил 2 равных тейка»: two takes with equal shares of the position — FACT-12. | 8757 |
| O13a | «Разделил тейк пополам»: one take becomes two, each half of the split take's size — FACT-5, FACT-12. | 8792 (the owner's example names `xrp_l_16`) |
| O14 | Adds count toward the accumulated position, including under the reused tag of a closed deal; 80% is of the whole position; the sum is 6 СП — LEDGER-3, LEDGER-4, LEDGER-5, RES-11. | 8936, 8794, 8742, 8804 |
| O15 | «Вышла в ноль» is the BU stop firing; BU is set automatically after the first take unless the channel says otherwise — FACT-7, FACT-6, LEDGER-9, LEDGER-11. | 9274 |
| O16 | A redundant close is emitted and annotated, never suppressed; retrospective praise is commentary — LEDGER-5, LEDGER-6, LEDGER-7. | 9090 |
| O17 | «Поменял отложку» is cancel + place with LIMIT; «снял отложку» is cancel-only — FACT-3, RES-4, READY-1, READY-2, READY-3. | 8706, 8716 |
| O18 | Plural «по голубым линиям» means all the lines on the chart and the size splits equally; the screenshot is the more reliable source; 1 СП by default — FACT-4, FACT-10, FACT-11, UNC-4. | 8779 |
| O19 | The engine mirrors the channel and marks divergences; the broker is the law; defaults only from settings — RES-7, RES-9, READY-5, READY-7. | 9227 |
| O20 | Chart doubt is folded per result with the count of doubted facts — UNC-5. | — |
| O21 | «Я вышел/закрыл в ноль, около ноля, в микро-убыток» is a manual market close; the grammatical subject is the distinguisher — FACT-7, LEDGER-9, RES-4. | 8807, 9014, 9020, 9045, 8766, 8794, 8863, 8870, 8967, 9103, 9104 |
| O22 | A pending is a limit order, a blueprint; cancelling the limit orders cancels the blueprint — LEDGER-1, LEDGER-13, RES-12. | 8790, 8803 |
| O23 | A bulk pending cancel cancels all blueprints — LEDGER-12, RES-12. | 9001, 9046 |
| O24 | The chart arbitrates counts only for the «по … линиям» family; text outweighs the chart for cancellations; never-pick elsewhere — UNC-4, FACT-10. | 8742, 8779, 8804, 8776, 8763, 8792, 9111 |
| O25 | A multi-level pending keeps every level and the split; the first level goes into the single slot — RES-3, READY-8. | 8742 |
| O26 | The temporal engine never looks ahead; «stop to follow later» is the adapter's surface, not a marker — OBS-4, RES-10, READY-9, LEDGER-2. | 8884, 8702 |
| O27 | Nothing is transferred into the Analyst; the product stays complete in this repository — scope of the later adapter ([telegram-signals.md](telegram-signals.md#later-adapter)). | — |
| O28 | The MTProto userbot relay is the architecturally right production path; the live adapter's shape is a later phase — outside this contract's rules. | — |
| N1 | OCR must run fully in Python inside the service — a constraint on the image extraction provider (Phase 5), not on this contract. | — |
| N2 | Expected results come from the owner; the corpus is proposed and he confirms it — the `status: proposed` of every corpus case. | — |
| N3 | The final verdict is deferred — no rule. | — |
| PIN-2 | СП is the standard position, the unit of every size — FACT-11. | 9280 |
| PIN-4 | The stop moves to BU after the first take unless written otherwise; BU is the entry point or the average of several; BU is fixed, СТ and ГП are trigger stops — FACT-6, FACT-15, LEDGER-11. | 9280 |
| PIN-5 | Only СТ are knocked by the bot — no rule for the engine. | 9280 |
| PIN-6 | All deal data are stated up front; subscribers close by themselves at stops and targets unless written otherwise — LEDGER-2. | 9280 |
| PIN-7 | Two exit conditions only: a stop fired, or a post announcing a manual exit — FACT-7, FACT-9. | 9280 |
| PIN-8 | Third-party terminals for trigger stops and multiple takes — no rule for the engine. | 9280 |

## Open points

Questions only the repository owner can settle are raised on the board and recorded here until ruled; none of them blocks the rules above.

- The meaning of a deleted deal message (OBS-3) — the relay reports tombstones, the engine interprets nothing until a ruling is given.
- The readings marked `reading_contested` or `entry_kind_not_stated` in the corpus (9274, 8833, 8835, 8808, 8809) — confirmed or corrected at the owner's acceptance of the corpus (N2).
