# Phase-1 example set — bounded observations for the owner's markup

Product roadmap Phase 1 (agreement loop). 51 observations selected from the
576 of `ChatExport_2026-11-02_sample`, covering every behavior class of the
text-grammar survey (`hermes/NOTES-text-grammar.md`) and every open
ambiguity. Texts are VERBATIM from the export (via `uv run analyst
observations`); long prose is quoted in full or cut at an explicit «…» mark.

**How to mark up (owner):** under each numbered example, either CONFIRM the
reading or write the correction (any format — Russian welcome). Then answer
questions Q1–Q11 at the end. Your annotated answers are the acceptance
oracle; they will be kept verbatim in `hermes/ORACLE-001.md` and never
rewritten by the agent.

Reading vocabulary follows the plan-002 contract (`InterpretedFact`):
`kind` (FactKind), `deal`, `share`, `size_sp`, levels (role + price or
`on_chart`), `negated`, uncertainty flags. Chart presence = the export's
`photo_paths` for that message.

---

## A. Deal announcements

### E01 — 8700 (new-deal-pending, plain)
> 📌 1000PEPE / USDT - 1D
>
> Отложка
>
> #1000pepe_l_25

- 2026-01-05T20:21:32+06:00, no reply, 1 chart.
- Reading: DEAL_ANNOUNCED, deal `1000pepe_l_25`, ticker 1000PEPE, side long,
  TF 1D, mode pending (limit order). Entry/TP/SL levels are on the chart —
  `price=None, on_chart=True` for each role.
- Uncertainty: `level_on_chart` (all levels).

### E02 — 8742 (new-deal-pending, size + zone + no-TP, joined continuation)
> 📌 BTC / USDT - 1D
>
> Новая отложка на 3 СП по голубым линиям, без тейка
>
> #btc_l_23

- time=None (continuation), no reply, 1 chart.
- Reading: DEAL_ANNOUNCED, deal `btc_l_23`, BTC, long, 1D, mode pending;
  size 3 СП; entry zone = blue lines on the chart (no price in text);
  **no take-profit set** («без тейка» → negated TP). SL on chart.
- Uncertainty: `level_on_chart`; TP negation is explicit.
- Also shows: a continuation message can itself open a deal.

### E03 — 8704 (new-deal-market, plain)
> 📌 ZEN / USDT - 1D
>
> С текущих
>
> #zen_l_1

- time=None (continuation), no reply, 1 chart.
- Reading: DEAL_ANNOUNCED, `zen_l_1`, ZEN, long, 1D, mode current (market
  entry). Levels on chart.
- Uncertainty: `level_on_chart`.

### E04 — 8720 (new-deal-market, risky, unusual ticker «H»)
> 📌 H / USDT - 4H
>
> С текущих, но это рисковая сделка
>
> #h_l_1

- 2026-01-19T17:27:42+06:00, no reply, 1 chart.
- Reading: DEAL_ANNOUNCED, `h_l_1`, ticker «H», long, 4H, mode current; risk
  caveat is commentary, not a parameter.
- Uncertainty: `ambiguous_ticker` (see Q1).

### E05 — 9202 (new-deal-market, mode line embeds previous deal outcome)
> 📌 LTC / USDT - 1D
>
> С текущих (т.к. прошлый #ltc_l_7 выбил последнюю треть в БУ)
>
> #ltc_l_8

- time=None (continuation), no reply, 1 chart.
- Reading: two facts from one message: (1) DEAL_ANNOUNCED `ltc_l_8` (LTC,
  long, 1D, current); (2) evidence that `ltc_l_7` ended by stop-out in BU —
  but as CONTEXT, not a new fact for ltc_7 (its stop-out was already
  reported when it happened; reconstruction must not double-count). Levels
  on chart.
- Uncertainty: whether the embedded «выбил» should emit a STOP_OUT fact for
  `ltc_l_7` (default reading: no — it is historical context inside an
  announcement).

## B. Hedge-short announcements

### E06 — 8808 (new-deal-short, single)
> 📌 HYPE / USDT - 1D
>
> Хэдж-шорт
>
> #hype_s_1

- 2026-02-24T17:33:27+06:00, no reply, 1 chart.
- Reading: DEAL_ANNOUNCED, `hype_s_1`, HYPE, side short (from `_s_` +
  «Хэдж-шорт»), 1D, mode hedge_short. Levels on chart.
- Uncertainty: hedge pairing (see Q5).

### E07 — 8833 (new-deal-short, multi-deal numbered list)
> 📌 Открыл хэдж-шорты на 1D-ТФ:
>
> 1) BTC - на 3 СП
> 2) ETH - на 3 СП
> 3) XRP - на 1 СП
>
> #btc_s_6 | #eth_s_5 | #xrp_s_2

- 2026-03-27T01:03:38+06:00, no reply, 1 chart.
- Reading: three DEAL_ANNOUNCED facts — `btc_s_6` (3 СП), `eth_s_5` (3 СП),
  `xrp_s_2` (1 СП), all short, 1D. Position size maps by list order to the
  `|`-joined tag order.
- Uncertainty: whether the single chart covers all three deals' levels
  (default: yes — one photo, three deals); hedge pairing (Q5).

## C. Corrections

### E08 — 8810 (erratum, bare ticker, deal by reply only)
> второй XRP, извиняюсь

- time=None (continuation), reply→8809 (a XRP announcement), no chart.
- Reading: CORRECTION — the reply target's message was about the SECOND XRP
  deal; the announcement 8809 must be re-attributed accordingly. Deal
  resolved from the reply target only (`deal_by_reply_only`).
- Uncertainty: exact mapping — needs the owner's reading (what does «второй
  XRP» renumber?).

### E09 — 8920 (erratum, retag)
> извиняюсь, это #vet_l_5, а не #neo_l_3

- time=None (continuation), reply→8915 (`#neo_l_3 - закрыл половину, стоп в
  БУ`), no chart.
- Reading: CORRECTION — the EXIT_PARTIAL (half, stop to BU) of 8915 belongs
  to `vet_l_5`, not `neo_l_3`; facts of 8915 must be re-attributed to
  vet_l_5 and neo_l_3 discounted.

## D. Stop-outs

### E10 — 8723 (stop-out + new deal in the same message)
> #xmr_l_2 - выбил остатки в БУ
>
> Поставил новую отложку по дневке
>
> #xmr_l_3

- 2026-01-20T17:14:21+06:00, reply→8713, 1 chart.
- Reading: two facts: (1) STOP_OUT `xmr_l_2` — price hit the fixed BU stop,
  remainder closed by the stop, exit share = rest-of-position, price not in
  text (on chart/unknown); (2) DEAL_ANNOUNCED `xmr_l_3` — new pending on the
  daily TF («по дневке»), levels on the chart.
- Uncertainty: `level_on_chart`.

### E11 — 8871 (stop-out, plain)
> #dash_l_6 - этот выбил остатки в БУ

- time=None (continuation), reply→8864, no chart.
- Reading: STOP_OUT `dash_l_6` — stopped at BU, remainder gone; no price in
  text.

## E. Bulk multi-deal exits

### E12 — 8712 (bulk exit, hashtag KEEP-list)
> Вышел из всех лонгов, кроме:
>
> #bnb_l_19
> #btc_l_22
> #eth_l_19
> #sol_l_23
> #zen_l_1
> #dash_l_5
> #xmr_l_2
>
> —
>
> Трамп с Гренландией внес свои коррективы на выходные. Изначально крипта никак не отреагировала, но затем все это дело в понедельник решили слить
>
> Если день закроется также или хуже, придется взять несколько защитных шортов

- 2026-01-19T15:52:55+06:00, no reply, no chart.
- Reading: EXIT_BULK, scope = ALL open long deals EXCEPT the seven listed
  (keep-list semantics — the listed deals survive, everything else long
  closes). Share 1.0 each, prices not given. Prose after «—» is commentary.
- Uncertainty: `bulk_target_unclear` — the closed set is implicit (all open
  longs at that moment minus the keep-list); requires the open-deal state.

### E13 — 9171 (bulk exit, hashtag CLOSE-list)
> #icp_l_4
> #fil_l_4
> #op_l_5
> #atom_l_5
> #dusk_l_8
> #zec_l_14
> #dash_l_9
> #aero_l_4
> #tia_l_5
> #comp_l_4
> #ondo_l_11
> #sei_l_14
>
> —
>
> ⚠️ Снова закрыл все эти лонги, где-то чуть выше, где-то чуть ниже ТВХ, суммарно практически без изменений от реверса 28 мая, т.е. зафиксировал практически тот же убыток что и 28 мая. … Пока что работаю только с отложками

- 2026-06-01T16:22:16+06:00, reply→9164 (the same 12 tags closed «в общий
  убыток» on 2026-05-28, then bought back — see 9165), no chart.
- Reading: EXIT_BULK, CLOSE-list semantics — exactly the 12 listed deals
  close, share 1.0, prices not given («чуть выше/чуть ниже ТВХ»); reply
  context ties it to the 9164/9165 reversal pair.
- Uncertainty: none in-text beyond missing prices.

### E14 — 9277 (bulk exit, BARE TICKER keep-list, external table)
> Закрыл все оставшиеся лонги, КРОМЕ: BTC, ETH, BNB, XMR, SOL, ADA, TRX и AVAX
>
> В остальном там что то закрыто в профит, что-то около нуля, что-то в небольшой убыток, перечислять здесь досконально не буду, т.к. большого влияния на портфель нет. В таблицу все результаты записал
>
> Завтра начнем новый поток с меньшим количеством позиций, так удобнее, плюс будет гораздо больше свободной ликвидности на откуп в случае более сильной коррекции

- 2026-10-07T21:18:40+06:00, no reply, no chart.
- Reading: EXIT_BULK keep-list by bare ticker names — deals resolved by
  ticker (each surviving/closed ticker maps to its latest open deal); share
  1.0, prices absent (results live in an external «таблица» the export does
  not carry).
- Uncertainty: `bulk_target_unclear` (see Q7) + `deal_by_ticker_name`.

### E15 — 9025 (bare-ticker keep-list, single survivor)
> из последних лонгов оставил только ICP

- time=None (continuation), no reply, no chart.
- Reading: EXIT_BULK — all recent long deals close except the ICP one
  (latest open ICP deal); mirror case of E14.
- Uncertainty: `bulk_target_unclear` (Q7).

## F. Partial exits

### E16 — 8702 (partial exit, canonical triple stack)
> #btc_l_22 - по 97000$ закрыл 2/3 позы
>
> На остаток тейк на 103890$
>
> Стоп в БУ

- 2026-01-15T00:37:29+06:00, reply→8682 (pre-window), no chart.
- Reading: THREE facts, one message: (1) EXIT_PARTIAL `btc_l_22`, share 2/3,
  price 97000; (2) TP_CHANGE for the remainder — take 103890; (3) STOP_SET
  «Стоп в БУ» → fixed stop at averaged entry (price not in this text).
- Uncertainty: none in-text (all three parameters explicit).

### E17 — 8743 (partial exit + BU)
> #rose_l_7 - закрыл 2/3 позы по 0.0197
>
> Стоп в БУ

- 2026-01-26T13:15:18+06:00, reply→8733, no chart.
- Reading: EXIT_PARTIAL share 2/3 at 0.0197 + STOP_SET BU (fixed, averaged
  entry, price not in text).

### E18 — 9087 (partial exit, NEGATED BU)
> #aero_l_3 - зафиксировал треть
>
> Без БУ пока

- time=None (continuation), reply→9078 (announcement of aero_l_3), 1 chart.
- Reading: EXIT_PARTIAL share 1/3, price on chart/unknown; **BREAKEVEN_MOVE
  negated** — the channel default (BU after first TP, pinned 9280) is
  explicitly withheld «пока».
- Uncertainty: negation scope — temporary («пока») vs. cancelled (see Q3).

### E19 — 8713 (partial exit, percent share)
> #xmr_l_2 - закрыл 75% позы
>
> Стоп в БУ

- time=None (continuation), reply→8707, 1 chart.
- Reading: EXIT_PARTIAL share 0.75 + STOP_SET BU; no exit price in text
  (chart attached).

### E20 — 8776 (partial exit by TP index, manual)
> #cc_l_1 - первый тейк закрыл вручную
>
> Стоп в БУ

- 2026-01-31T22:54:31+06:00, reply→8753, 1 chart.
- Reading: EXIT_PARTIAL — first take-profit hit and closed manually
  (reason manual, not order-fill); share = the first TP's share of position
  (chart geometry, not in text); + STOP_SET BU (consistent with the pinned
  default after first TP).
- Uncertainty: share unknown from text (see Q9).

### E21 — 8936 (partial exit, present tense, prices for TP and BU)
> #btc_l_22 - по этой покупке на 3 СП закрываю 80% позы
>
> На остаток ставлю тейк - 77690$
>
> Стоп в БУ, на 64330$

- 2026-04-17T18:43:25+06:00, no reply, 1 chart.
- Reading: three facts: EXIT_PARTIAL share 0.80 (present tense counts as
  action); TP_CHANGE take 77690 for remainder; STOP_SET BU **with explicit
  price 64330** — the only message in the sample where BU carries a level.
- Uncertainty: none in-text.

### E22 — 9189 (partial exit + BU, terse)
> #zec_l_15 - закрыл 2/3 позы, стоп в БУ

- 2026-09-04T17:05:40+06:00, reply→9187, 1 chart.
- Reading: EXIT_PARTIAL share 2/3 + STOP_SET BU, same line, no prices.

## G. Final exits

### E23 — 9195 (final exit, Well Done, PnL)
> #zec_l_15 - закрыл финальный тейк. Сняли почти +33% чистого роста менее чем за 3 дня
>
> Well Done

- 2026-09-06T17:48:20+06:00, reply→9189, 1 chart.
- Reading: EXIT_FINAL `zec_l_15` — final TP hit, share 1.0 (rest), PnL ≈
  +33% (commentary-grade number), marker «Well Done» = deal done.
- Uncertainty: exit price not in text.

### E24 — 8741 (final exit of the remainder, with entry reference)
> #btc_l_22 - закрыл оставшуюся 1/3 лонга от 86230, по текущей цене (~87900$)

- time=None (continuation), reply→8702 (the 2/3 partial), no chart.
- Reading: EXIT_FINAL — closes the REMAINING 1/3 (share 1.0 of what is
  left / 1/3 of original); «от 86230» references the averaged entry, not an
  order price; actual price «по текущей цене» ≈ 87900 (approximation —
  «~»).
- Uncertainty: price approximate (current-market close, not a limit).

### E25 — 9085 (final exit, manual, at final TP)
> #sushi_l_4 - зафиксировал остаток руками, у финального тейка
>
> Сделка закрыта ✔️

- 2026-05-10T19:27:47+06:00, reply→9063, 1 chart.
- Reading: EXIT_FINAL — remainder closed manually near the final TP level;
  «Сделка закрыта ✔️» = deal-done marker.

### E26 — 8807 (final exit at zero)
> #xrp_l_16 - здесь вышел в ноль на отскоке, освобожу часть ликвидности на случай непредвиденных обстоятельств

- 2026-02-06T22:26:37+06:00, reply→8792, 1 chart.
- Reading: EXIT_FINAL share 1.0, PnL ≈ 0 («в ноль»), manual (on bounce).

### E27 — 8959 (final exit at a loss, СП-denominated)
> #safe_l_1 - тоже выхожу с небольшим убытком в -0.19 СП, не пошло сразу

- time=None (continuation), reply→8926, 1 chart.
- Reading: EXIT_FINAL share 1.0, PnL −0.19 СП (PnL in СП units, not % or
  price — the wire must carry the unit); «тоже» links to the reply chain's
  other exits (context, not a second fact).

### E28 — 9165 (reversal buyback — close, then reopen)
> Отмена, откупаю все это обратно, плюс-минус по тем же ценам с тем же остаточным PnL что и закрыл. Прямо перед новостью про Иран

- time=None (continuation), reply→9164 (bulk close of 12 longs «в общий
  убыток»), no chart.
- Reading: EXIT_BULK-adjacent reversal — the 12 deals of 9164 are bought
  back («откупаю все это обратно») at ≈ the same prices with the same
  residual PnL: for the engine this is a RE-ENTRY (positions restored) for
  the 9164 deal set, not a second exit. No hashtag — scope entirely from
  the reply target.
- Uncertainty: deal set by reply only; prices approximate (Q7-related).

## H. Entry-mode changes

### E29 — 8755 (manual activation with price)
> #jto_l_3 - активировал вручную прямо у ТВХ, по 0.4515$

- 2026-01-28T19:11:19+06:00, reply→8754 (`#jto_l_3 - поменял отложку`), 1
  chart.
- Reading: ENTRY_CHANGE `jto_l_3` — the pending limit was activated
  manually near the entry zone; 0.4515 is the actual fill/entry price
  evidence. Mode pending→manual/market.

### E30 — 8918 (pending removed + params changed + re-entry)
> #aero_l_1 - убрал отложку, поменял параметры сделки и зашел по текущим

- time=None (continuation), no reply, 1 chart.
- Reading: three-in-one on one deal: ENTRY_CHANGE (pending cancelled) +
  parameters changed (levels on chart) + mode→current (market entry).
- Uncertainty: `level_on_chart` for the new parameters.

### E31 — 8752 (TF change + re-entry)
> #chz_l_4 - поменял ТФ на 4H, параметры сделки и вошел по текущим (на равных 2 тейка)

- time=None (continuation), reply→8714, 1 chart.
- Reading: DEAL parameters changed in place (same deal id `chz_l_4`):
  timeframe → 4H, new levels on chart, market entry, two equal TPs
  (geometry on chart).

## I. Pending changes

### E32 — 8701 (pending moved — price only on chart)
> #1000pepe_l_25 - поменял отложку

- 2026-01-08T13:04:23+06:00, reply→8700 (announcement), 1 chart.
- Reading: ENTRY_CHANGE `1000pepe_l_25` — pending moved; NEW LEVEL NOT IN
  TEXT (on the attached screenshot).
- Uncertainty: `level_on_chart` (see Q8).

### E33 — 8706 (pending cancelled)
> #wlfi_l_1 - снял эту отложку

- 2026-01-16T02:26:54+06:00, no reply, no chart.
- Reading: ENTRY_CHANGE — pending cancelled; deal never opened (wlfi_l_1
  has no other messages in the sample).

### E34 — 8732 (pending reinstated with new params)
> #dusk_l_4 - вернул отложку с новыми параметрами

- time=None (continuation), reply→8711, 1 chart.
- Reading: ENTRY_CHANGE — pending reinstated (after an earlier removal in
  the thread), new parameters on chart.

## J. Position size

### E35 — 8804 (size add, yellow zone, conditional)
> #btc_l_22 - по желтым линиям доберу BTC еще на 3 СП, если даст
>
> —
>
> Средняя входа у меня сейчас ~92000$, и текущая цена на 27% ниже моей ТВХ … (дальше — проза)

- 2026-02-05T23:32:05+06:00, reply→8742, 1 chart.
- Reading: SIZE_OVERRIDE `btc_l_22` — add 3 СП in the YELLOW-line zone
  (yellow is NOT in CHANNEL-RULES — blue is); **conditional** («если даст»)
  — a plan, not a filled add; averaged entry stated ≈ 92000 (commentary).
- Uncertainty: conditional execution unknown from text; zone color price on
  chart.

### E36 — 8779 (size add, blue zone, no TP)
> #bnb_l_19 - по голубым линиям добавлюсь еще на 2 СП
>
> Без тейка

- time=None (continuation), reply→8674 (pre-window), 1 chart.
- Reading: SIZE_OVERRIDE — add 2 СП at the blue lines; TP explicitly absent
  («Без тейка» → negated TP for the whole deal at this point).

### E37 — 9015 (global size reduce, no deal id)
> Сократился в позах, т.к. прошлая 4H-свеча в BTC спорная, плюс коррекции на фонде уже давно не было, а проблема с Ормузом по факту не решена

- time=None (continuation), no reply, no chart.
- Reading: SIZE_OVERRIDE with scope = ALL positions (no deal id, no
  amounts) — partially-executed portfolio action; amount unknown.
- Uncertainty: `bulk_target_unclear`, no size in text.

## K. TP changes

### E38 — 8757 (TP split)
> #hype_l_8 - разделил тейк пополам

- time=None (continuation), reply→8749, 1 chart.
- Reading: TP_CHANGE — the take was split into two equal halves (share 0.5
  each); new levels on chart.

### E39 — 8793 (TP set, equal)
> #sol_l_24 - выставил 2 равных тейка

- time=None (continuation), reply→8769 (announcement «без тейка»), 1 chart.
- Reading: TP_CHANGE — two equal TPs set, REPLACING the earlier «без тейка»
  state of the same deal (negation history matters); levels on chart.

### E40 — 8948 (TP moved + partial close combo)
> #aero_l_1 - закрыл ещё половину остатка
>
> Последний ТП поднял повыше (см. скрин)

- 2026-04-17T22:46:09+06:00, reply→8942, 1 chart.
- Reading: two facts: EXIT_PARTIAL (half of the REMAINDER — share is
  relative to what is left, not the original position) + TP_CHANGE (last TP
  moved up, level on screenshot).

## L. Breakeven

### E41 — 8703 (BU clarification, deal by reply only, continuation)
> БУ на 86230 имеется ввиду

- time=None (continuation), reply→8702 (the 97000/103890/«Стоп в БУ»
  message), no chart.
- Reading: clarification of E16's third fact — the BU stop of `btc_l_22`
  sits at 86230 (the averaged entry); no hashtag, deal inherited from the
  reply target.
- Uncertainty: `deal_by_reply_only`; whether this MERGES into 8702's BU
  fact (adds its price) or stands as its own fact (default: it refines the
  same STOP_SET — one BU stop at 86230 after 8702).

### E42 — 9066 (BU move, plain)
> #inj_l_5 - стоп перевел в БУ

- time=None (continuation), reply→9053, no chart.
- Reading: BREAKEVEN_MOVE/STOP_SET `inj_l_5` — stop moved to BU (fixed, at
  averaged entry, price not in text).

## M. Stop policy (no order change)

### E43 — 8805 (stop policy statement)
> Я также напомню, стопы в последних сделках я ставил только для расчета размера позы, выходить по СТ я не планирую. Жду первого вменяемого отскока, а дальше будет видно

- 2026-02-06T00:22:48+06:00, no reply, no chart.
- Reading: COMMENTARY (policy) — no deal id, no order change; states the
  author's intent not to exit by trigger-stop (СТ) in recent deals. The
  only live «СТ» in the sample. NOT an engine fact (no STOP_SET).

## N. Deal commentary

### E44 — 8806 (averaged entry stated — commentary, not an order)
> #btc_l_22 - 82837$ получается у меня сейчас средняя ТВХ по битку
>
> Достаточно высоко, не ожидал такого сильного пролива без прямых негативных на крипту новостей (фактически ближайший аналог по силе, только коронодамп) … (дальше — проза)

- 2026-02-06T18:10:06+06:00, reply→8804, no chart.
- Reading: COMMENTARY `btc_l_22` — the averaged entry is NOW ≈ 82837 (after
  the E35 adds); states a derived portfolio number, NOT an order. Useful as
  entry-level evidence for reconstruction; must not emit an order fact.
- Uncertainty: whether such averaged-entry statements should feed the
  deal's entry record (default: evidence only, flagged).

### E45 — 8996 (zone reached)
> #xag_l_2 - зацепило )

- 2026-04-23T22:51:36+06:00, reply→8987, 1 chart.
- Reading: COMMENTARY/ENTRY evidence `xag_l_2` — price reached the pending
  zone (the limit likely filled); «зацепило» is the only trigger word.
- Uncertainty: whether «зацепило» should be read as ENTRY filled (default:
  evidence with flag, not a firm fill fact).

### E46 — 9185 (deal color commentary)
> #xmr_l_3 - монеро оживает, спустя долгое время. Возможно, пойдет по пути ZEC

- 2026-08-31T15:38:58+06:00, no reply, 1 chart.
- Reading: COMMENTARY `xmr_l_3` — no order action.

## O. Market info (no deal)

### E47 — 8800 (market info, «лимитки», goals on screenshot)
> С каждой новой волной снижения на 4H-ТФ, сила продавца истощается. Также, формируется конвер как по RSI, так и по более сильному MACD
>
> Цели отскока на скрине. Добавлять, тем не менее, пока больше не планирую. Сижу с тем что есть, жду
>
> Остались только 3 лимитки из актуальных

- 2026-02-05T16:48:33+06:00, no reply, 1 chart.
- Reading: COMMENTARY (market info) — no deal id; mentions 3 live limit
  orders («лимитки») without naming them; chart shows bounce targets.
- Uncertainty: «лимитки» count vs. actual pending deals (state evidence
  only, no facts).

## P. Channel meta

### E48 — 9280 (pinned dictionary — the rules the engine must honor)
> 🔶 Вся важная информация по работе в текущем потоке собрана здесь.
>
> —
>
> 1) САМОЕ ВАЖНОЕ - Как читать мои сделки (сокращения и т.п) …
>
> 4) В классических торговых сделках мы переводим стоп в БУ всегда после взятия первого тейка, если я не написал обратного. Стоп в БУ - означает, что стоп мы переводим в Безубыток - на точку входа. если точек входа было несколько, то на усредненную. Но cреднесрочных лонгов это не касается. Поэтому о переводе стопа в БУ для среднесрочных сделок я пишу отдельно. Дополнительно (кроме БУ) ничего со стопами делать не нужно, пока я не напишу. Стоп в БУ - фиксированный, не триггерный. Остальные стопы (СТ и ГП) - триггерные.
>
> 6) Все данные по торговым сделкам (стоп, тейки, доборы) - обозначаются сразу, поэтому не нужно ждать от меня дополнительных сигналов, закрывайтесь самостоятельно, как по стопам, так и по целям. …
> (пункты 2, 3, 5, 7, 8 и хвост — организационные, опущены)

- 2026-10-08T19:10:52+06:00, no reply, no chart, tag `#info`.
- Reading: CHANNEL_META — the channel's own semantics: (a) BU-after-first-TP
  is the DEFAULT for «классические» deals unless written otherwise;
  (b) «Стоп в БУ» is fixed at averaged entry; СТ/ГП are trigger stops;
  (c) all parameters are declared at announcement time (on the chart).
- Uncertainty: how to recognize «среднесрочные лонги» from messages (Q10).

## Q. Non-standard ticker

### E49 — 8722 (unusual ticker «AT»)
> 📌 AT / USDT - 4H
>
> С текущих, но это тоже рисковая сделка, хотя сейчас мало вариантов для торговли, в любом случае
>
> #at_l_1

- 2026-01-20T02:06:12+06:00, reply→8720 (the «H» deal), 1 chart.
- Reading: DEAL_ANNOUNCED `at_l_1`, ticker «AT», long, 4H, current; risky
  caveat = commentary.
- Uncertainty: `ambiguous_ticker` (Q1).

## R. Empty observations (voice messages)

### E50 — 8787 (voice message — not in the export)
- 2026-02-01T23:55:51+06:00, no reply. `text=None`, no photo. The HTML
  shows `media_voice_message` — «Not included, change data exporting
  settings to download», 07:52 duration.
- Reading: NO parseable content; the export does not carry voice audio.
  Must be recorded as an observation with `content_not_in_export`, never
  as «no signal».
- Correction of the survey notes: 8787/9284 were called «photo-only» —
  they are voice messages with NO photo. Verified counts: 574 texts + 2
  voice = 576; 470 messages carry photos, every one of them with text
  (0 photo-only).

### E51 — 9284 (voice message — not in the export)
- 2026-10-12T17:16:47+06:00, no reply. Same as E50.
- Reading: same — no content in export.

---

## Questions for the owner (answers = the oracle)

- **Q1 (E04/E49):** tickers «H» (`#h_l_1`) and «AT» (`#at_l_1`) — which
  instruments are these? Single/double-letter tickers break mapping tables.
- **Q2 (E18):** «треть/трети/третью» — always share 1/3? And «половину
  остатка» (E40) — share relative to the REMAINDER, not the original
  position, correct?
- **Q3 (E18, E36):** negation scope — «Без БУ пока» = BU default withheld
  until further notice (a state), not a cancelled stop?
  «Стоп в БУ пока что НЕ» (one message, not in this set) — same reading?
  «Без тейка» (E02/E36) = no TP exists now; can a later «выставил 2 равных
  тейка» (E39) silently replace that state (my reading: yes)?
- **Q4:** CHANNEL-RULES vocabulary absent from this sample — СЛ/SL, МДС,
  ЛС, WD (as acronym), ГП (outside the dictionary), «на всю малину»,
  #crypto_invest, #stock_invest, #table: retired, or a different
  stream/period? E14's «В таблицу все результаты записал» — the results
  table lives outside the export; does the engine ever need it?
- **Q5 (E06/E07):** hedge semantics — `_s_` «хэдж-шорт» deals: hedges OF a
  concurrent `_l_` deal on the same ticker (PnL-coupled), or independent
  shorts? E35's prose says «возможно захэджируюсь шортом» — hedging intent,
  but the shorts in E07 were opened while btc_l_22 was open.
- **Q6 (E02/E41):** joined continuations carry `time=None` — for the
  result contract, is interpolating between block-head timestamps
  acceptable, or must continuation facts keep `time: None` + bounds?
- **Q7 (E14/E15/E28):** bulk exits by bare ticker names — resolve to the
  LATEST OPEN deal per ticker? What when two deals share a ticker? And
  E28's «откупаю все это обратно» — read as re-entry of the 9164 deal set,
  correct?
- **Q8 (E32):** «поменял отложку» with no price in text (99/107 have a
  chart) — is chart OCR in scope for the text profile, or do these stay
  `price=None, on_chart=True` until the OCR phase?
- **Q9 (E20):** exit share when only a TP index is given («первый тейк
  закрыл вручную») — derived from the chart's TP-line count (e.g. 2 equal
  TPs → 1/2), or left unknown?
- **Q10 (E48):** how to recognize «среднесрочные лонги» (for which BU is
  written separately, per pinned rule 4) — by TF (1D/24H)? By wording?
- **Q11 (E50/E51):** voice messages — treat as no-content observations
  (never a signal), or is there a plan to carry their content in a
  re-export?
