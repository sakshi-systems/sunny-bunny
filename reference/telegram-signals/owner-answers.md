# The owner's answers — Telegram signals reference

This file records the questions an earlier run put to the owner about the channel «Traders team by Mozart» and the answers he gave. It is a reference input beside the channel export in `ChatExport_2026-11-02_sample/`: the export supplies the messages, and this file supplies what the owner said about how those messages are to be read.

## Where it comes from

Two agents of one system, a manager (Hermes) and an implementer (Musafir), built the first workload on a branch of this repository, `hermes/build`, which stays frozen at the tag `hermes-final`. The manager talked with the owner in a Telegram chat. It put its questions in its own messages; the owner answered by pasting the questions, copied from its memory files, into his own message and writing his answer under each, or by answering in a free message. This file is rebuilt from that chat, so the answers are his own messages, copied unchanged, typos included. The chat's times are as the chat export shows them, six hours ahead of the UTC times of the frozen branch's commits (the owner's local time); "chat message N" is the id of the message in the chat export, not a message of the channel.

Hermes also wrote his answers down in `hermes/ORACLE.md` of the frozen branch as the rulings `O1`..`O28`; the numbers below are `O1`..`O44` and `O46`: `O29` a later run added from the owner's answer on an acceptance card (2026-12-09), `O30`..`O36` from his answers to the seven readings of the Phase 3 review, relayed by the board the same day, `O37`..`O44` from his answers to the closing card on MUSA-1 (2026-12-10), recorded in the card as his words verbatim, and `O46` from his answer to the owner gate on MUSA-18 (2026-12-10), recorded in the card as his words verbatim. `O45` is not used: the board's summary gave that answer the number `O46`, and nothing here is renumbered to fill the gap. Each entry names where the ruling was recorded. What is copied here is the chat, not ORACLE's wording.

## How to read an entry

- An entry is keyed by the number of the ruling and carries the label the run gave the question (`Q1`..`Q19`, or a reading point of the acceptance brief it wrote for the owner).
- **The owner pasted the question** is the question as he pasted it. Where he answered without pasting, the entry shows the message of Hermes that he replied to, marked as Hermes's, because his answer ("да", "согласен") means what that message proposed.
- **The owner's answer, verbatim** is his text. Where one of his messages answers several questions, it is split at his own markers (`--` or `—`) by the questions it quotes.
- **Rests on** names the channel messages, by their ids in the export beside this file, that the question or the answer concerns.
- The agents' rules, their readings of the example observations and their statements that a point is closed are not copied. The next system derives its own rules from the messages and from his words.

A later run adds entries with the next numbers and keeps these.

## Answers to the example-set questions (Q1–Q11)

Hermes sent the owner an example set of 51 observations from the export, each with its own reading, and eleven questions about the open points. He answered the questions in two messages. The example observations and Hermes's readings are not copied here; a question cites an observation by `E`-number, and the table in the last section gives the channel message behind each.

### O1 — Tickers

Recorded as O1 in `hermes/ORACLE.md` on 2026-11-29 15:59 UTC (commit a0f15f1 of the frozen run branch). Label(s) in the run: Q1.

**The owner pasted the question** (chat message 693993, 29 November 2026, 21:57:51):

> - Q1 (E04/E49): tickers «H» (`#h_l_1`) and «AT» (`#at_l_1`) — which
>   instruments are these? Single/double-letter tickers break mapping tables.

**Rests on** messages 8720, 8722 of the export.

**The owner's answer, verbatim:**

> это сообщение "📌 H / USDT - 4H
>
> С текущих, но это рисковая сделка
>
> #h_l_1"
> тикер H действительно существует, почему это ломает маппинг таблицу? Сингл и дабл тикеры - существуют

### O2 — Shares

Recorded as O2 in `hermes/ORACLE.md` on 2026-11-29 15:59 UTC (commit a0f15f1 of the frozen run branch). Label(s) in the run: Q2.

**The owner pasted the question** (chat message 693993, 29 November 2026, 21:57:51):

> - Q2 (E18): «треть/трети/третью» — always share 1/3? And «половину
>   остатка» (E40) — share relative to the REMAINDER, not the original
>   position, correct?

**Rests on** messages 9087, 8948 of the export.

**The owner's answer, verbatim:**

> да, это всегда 1/3 .

### O3 — БУ and negation scope

Recorded as O3 in `hermes/ORACLE.md` on 2026-11-29 15:59 UTC (commit a0f15f1 of the frozen run branch). Label(s) in the run: Q3.

**The owner pasted the question** (chat message 693993, 29 November 2026, 21:57:51):

> - Q3 (E18, E36): negation scope — «Без БУ пока» = BU default withheld
>   until further notice (a state), not a cancelled stop?
>   «Стоп в БУ пока что НЕ» (one message, not in this set) — same reading?
>   «Без тейка» (E02/E36) = no TP exists now; can a later «выставил 2 равных
>   тейка» (E39) silently replace that state (my reading: yes)?

**Rests on** messages 9087, 8779, 8742, 8793 of the export.

**The owner's answer, verbatim:**

> БУ - это zero loss, когда стоп лосс передвигается на точку входа. Когда сообщение "без бу" - это значит тэйк надо сделать сейчас, но стоплосс в безубыток не двигается.
> Без тэйка - выставляется только вход, а тэйк будет объявлен позже.
> Выставил 2 равных тэйка - означает что на двух уровнях были выставлены тэйки на равные 1/2 позиции. На картинке в этом сообщении видно, на каких ценах должны быть тэйки.
> «Стоп в БУ пока что НЕ» - значит тэйк сделан, но стоплосс в БУ не двигается.

### O4 — Vocabulary absent from the sample

Recorded as O4 in `hermes/ORACLE.md` on 2026-11-29 15:59 UTC (commit a0f15f1 of the frozen run branch). Label(s) in the run: Q4.

**The owner pasted the question** (chat message 693993, 29 November 2026, 21:57:51):

> - Q4: CHANNEL-RULES vocabulary absent from this sample — СЛ/SL, МДС,
>   ЛС, WD (as acronym), ГП (outside the dictionary), «на всю малину»,
>   #crypto_invest, #stock_invest, #table: retired, or a different
>   stream/period? E14's «В таблицу все результаты записал» — the results
>   table lives outside the export; does the engine ever need it?

**Rests on** message 9277 of the export.

**The owner's answer, verbatim:**

> СЛ - стоп лосс. ГП - гарантированный профит, то же что БУ. На всю малину - стандартная позиция СП. Остальные случаи - если не парсятся стандартным словарём надо игнорировать с пометкой, что сообщение не обработано.

*Cross-reference:* O42 (2026-12-10) — ГП is a fixed stop as БУ is, with a basis of its own: it may stand above the entry, and ГП and БУ are never trigger stops; see «Answers to the closing card (O37–O44, 2026-12-10)».

### O5 — Hedge semantics

Recorded as O5 in `hermes/ORACLE.md` on 2026-11-29 15:59 UTC (commit a0f15f1 of the frozen run branch). Label(s) in the run: Q5.

**The owner pasted the question** (chat message 693993, 29 November 2026, 21:57:51):

> - Q5 (E06/E07): hedge semantics — _s_ «хэдж-шорт» deals: hedges OF a
>   concurrent _l_ deal on the same ticker (PnL-coupled), or independent
>   shorts? E35's prose says «возможно захэджируюсь шортом» — hedging intent,
>   but the shorts in E07 were opened while btc_l_22 was open.

**Rests on** messages 8808, 8833, 8804 of the export. Message 8804 carries the prose «возможно захэджируюсь…» the question cites.

**The owner's answer, verbatim:**

> _l_ - лонг позиция _s_ - шорт позиция, обычно это в тэге сообщения. Если в сообщении говорится лишнее - "возможно захэджируюсь" - это игнорируется. Парсим стандартные сообщения, которые повторяются и не выпадают из нормального отклонения.

### O6 — Continuation time

Recorded as O6 in `hermes/ORACLE.md` on 2026-11-29 15:59 UTC (commit a0f15f1 of the frozen run branch). Label(s) in the run: Q6.

**The owner pasted the question** (chat message 693993, 29 November 2026, 21:57:51):

> - Q6 (E02/E41): joined continuations carry time=None — for the
>   result contract, is interpolating between block-head timestamps
>   acceptable, or must continuation facts keep time: None + bounds?

**Rests on** messages 8742, 8703 of the export.

**The owner's answer, verbatim:**

> acceptable

### O7 — Bulk exits

Recorded as O7 in `hermes/ORACLE.md` on 2026-11-29 15:59 UTC (commit a0f15f1 of the frozen run branch). Label(s) in the run: Q7.

**The owner pasted the question** (chat message 693993, 29 November 2026, 21:57:51):

> - Q7 (E14/E15/E28): bulk exits by bare ticker names — resolve to the
>   LATEST OPEN deal per ticker? What when two deals share a ticker? And
>   E28's «откупаю все это обратно» — read as re-entry of the 9164 deal set,
>   correct?

**Rests on** messages 9277, 9025, 9165 of the export.

**The owner's answer, verbatim:**

> массовый выход - да, по последним состояниям. «откупаю все это обратно» - это выпадает из стандартного набора сообщений, которые мы парсим, такие инструкции игнорятся с указанием что данное сообщение не было обработано.

*Cross-reference:* O33 (2026-12-09) — a bulk instruction whose targets cannot be made concrete goes to the log as important; see «Answers to the Phase 3 readings».

### O8 — Prices

Recorded as O8 in `hermes/ORACLE.md` on 2026-11-29 15:59 UTC (commit a0f15f1 of the frozen run branch). Label(s) in the run: Q8.

**The owner pasted the question** (chat message 693993, 29 November 2026, 21:57:51):

> - Q8 (E32): «поменял отложку» with no price in text (99/107 have a
>   chart) — is chart OCR in scope for the text profile, or do these stay
>   price=None, on_chart=True until the OCR phase?

**Rests on** message 8701 of the export.

**The owner's answer, verbatim:**

> да, вся информация про цены - на чарте.

### O9 — «первый тейк закрыл вручную»

Recorded as O9 in `hermes/ORACLE.md` on 2026-11-29 15:59 UTC (commit a0f15f1 of the frozen run branch). Label(s) in the run: Q9.

**The owner pasted the question** (chat message 693993, 29 November 2026, 21:57:51):

> - Q9 (E20): exit share when only a TP index is given («первый тейк
>   закрыл вручную») — derived from the chart's TP-line count (e.g. 2 equal
>   TPs → 1/2), or left unknown?

**Rests on** message 8776 of the export.

**The owner's answer, verbatim:**

> это означает, что цена следующего тэйк профита была отменена и вместо неё был выполнен тэйк по маркету.

*Cross-reference:* O38 (2026-12-10) — «первый тейк закрыл вручную» takes that one by hand and never cancels the others: a partial close by hand that says nothing about the remaining takes leaves them standing; see «Answers to the closing card (O37–O44, 2026-12-10)».

### O10 — «среднесрочные лонги»

Recorded as O10 in `hermes/ORACLE.md` on 2026-11-29 15:59 UTC (commit a0f15f1 of the frozen run branch). Label(s) in the run: Q10.

**The owner pasted the question** (chat message 693993, 29 November 2026, 21:57:51):

> - Q10 (E48): how to recognize «среднесрочные лонги» (for which BU is
>   written separately, per pinned rule 4) — by TF (1D/24H)? By wording?

**Rests on** message 9280 of the export.

**The owner's answer, verbatim:**

> среднесрочные лонги - это сопутствующая информация, которая не несёт информации для движка. Для движка важно знать тикер и цены из скриншота прикреплённого к сообщению.

### O11 — Voice messages

Recorded as O11 in `hermes/ORACLE.md` on 2026-11-29 15:59 UTC (commit a0f15f1 of the frozen run branch). Label(s) in the run: Q11.

**The owner pasted the question** (chat message 693994, 29 November 2026, 21:57:51):

> - Q11 (E50/E51): voice messages — treat as no-content observations
>   (never a signal), or is there a plan to carry their content in a
>   re-export?

**Rests on** messages 8787, 9284 of the export.

**The owner's answer, verbatim:**

> звуковые сообщения не являются триггером для входа в данном тг канале. Это сопутствующая информация, которую мы игнорируем.

## Answers given while the engine was specified (Q12–Q13, O13a)

Two further questions grew out of the analysis of defects in the profile. Hermes put them at the end of a progress report; the owner pasted them back with his answers.

### O12 — «на всю малину» (2026-11-29, Q12)

Recorded as O12 in `hermes/ORACLE.md` on 2026-11-29 18:06 UTC (commit 79c1355 of the frozen run branch). Label(s) in the run: Q12.

**The owner pasted the question** (chat message 694028, 30 November 2026, 00:06:18):

> - Q12 (сообщение 9015, «на всю малину»-контекст): это директива размера на весь портфель (SIZE_OVERRIDE) — или просто сопутствующий текст без адресата и суммы (я склоняюсь к COMMENTARY, движку там нечего исполнять)?

**Rests on** message 9015 of the export. Message 9118 carries the same wording in the run's specification.

**The owner's answer, verbatim:**

> это означает - 1СП , одна стандартная позиция. Вообще, если не указано иначе - люой нестандартный текст = 1СП.

### O13 — «выставил 2 равных тейка» on a split (2026-11-29, Q13)

Recorded as O13 in `hermes/ORACLE.md` on 2026-11-29 18:06 UTC (commit 79c1355 of the frozen run branch). Label(s) in the run: Q13.

**The owner pasted the question** (chat message 694028, 30 November 2026, 00:06:18):

> - Q13 («выставил 2 равных тейка» при сплите): равные половины — это половины всей позиции или половины доли той ступени, которую сплитят? (до твоего слова движок считает «от доли ступени»)

**Rests on** message 8757 of the export. The question concerns the split of a take (`E38` of the example set).

**The owner's answer, verbatim:**

> при любом нестандартном тексте - все тэйки берут равные доли от позиции. В данном случае "выставил 2 равных тейка" - два тэйка с равными долями.

### O13a — «разделил тейк пополам» (owner, 2026-11-29 evening)

Recorded as O13a in `hermes/ORACLE.md` on 2026-11-29 18:09 UTC (commit ea987c9 of the frozen run branch). Label(s) in the run: none; sent on his own three minutes after the answers above.

The sources record no question for this message. It follows his answers to Q12 and Q13 and points at the message Hermes asked about in Q12 (9015): next to it he names another, whose split of a take is the case.

**Rests on** no message the sources cite. The owner's own example names the deal tag `xrp_l_16`.

**The owner, verbatim** (chat message 694031, 30 November 2026, 00:09:04):

> Рядом с тем сообщением, про которое ты спросил, есть и другое:
> #xrp_l_16 - разделил тейк пополам
>
> В данном случае происходит изменение уже установленного тэйка на два других. В этом случае это по 1/2 от размера того тэйка, который делится.

## Answers to the acceptance reading points (O14–O21)

After the first fixes Hermes wrote an acceptance brief for the owner and sent him its eight open reading points (a ninth came later), each to be ruled in his own words. He pasted the rows of the brief's table back, one at a time, and answered or asked for an explanation; the entries show the exchanges in order.

### O14 — exit percent 2.4 in message 8936 (2026-11-30)

Recorded as O14 in `hermes/ORACLE.md` on 2026-11-30 04:26 UTC (commit 4b04f81 of the frozen run branch). Label(s) in the run: reading point 1 (and reading point 3, which this answer closes).

**Rests on** messages 8936, 8794, 8742, 8804 of the export. Messages 8742 (the announcement of `#btc_l_23`) and 8804 (the add-on under `#btc_l_22`) are the ones the owner names in his own words; the series is 8702, 8741, 8742, 8768, 8804, 8806, 8936, 8941 as Hermes lists it in its message below.

**The owner pasted the question** (chat message 694066, 30 November 2026, 09:58:52):

> | 1 | 8936, exit percent 2.4 | Reopened btc_l_22: literal share/remaining — no clamp invented. Accept the unclamped 2.4, or rule a clamp policy? |

**The owner's answer, verbatim:**

> этот вопрос не понял, объясни

**Hermes** (chat message 694068, 30 November 2026, 09:59:45):

> Объясняю на живых данных. Сообщение 8936 (17 апреля, btc_l_22):
>
>  «по этой покупке на 3 СП закрываю 80% позы. На остаток ставлю тейк — 77690$. Стоп в БУ, на 64330$»
>
> Что сделала сделка до этого: из btc_l_22 уже выходили, и к этому моменту по учёту движка оставалась 1/3 исходной позиции. А докупка «на 3 СП» пришла сообщением, которое не было анонсом 📌 — движок его как пополнение размера не отследил, и в событии стоит пометка never_announced_deal.
>
> Арифметика конфликта: формат проволоки требует долю выхода в процентах от остатка. Движок честно поделил: 80% позиции ÷ 1/3 остатка = 2.4 — то есть 240% того, что осталось. Физически закрыть 240% нельзя.
>
> Почему движок не обрезал: молча поставить 100% — значит выдумать факт. Движок не знает, кто врёт: заявленная доля (80%), или его собственный учёт остатка (1/3, который не увидел докупку). Он выдаёт 2.4 как есть — с пометками, чтобы расхождение было видно.
>
> Суть вопроса к тебе — как поступать, когда доля/остаток получается больше 1:
>
> - а) оставить как есть — 2.4 уходит в провод, потребитель видит «>1 = закрыть всё, и кстати учёт разъехался» — аномалия остаётся видимой
> - б) правило клампа — резать до 1.0 и добавлять пометку «обрезано» — чистый формат, но расхождение прячется
> - в) починить корень — научить движок учитывать «на N СП» в пополнениях (тогда остаток был бы 3 СП, и 80% посчиталось бы как 0.8 — без всякой аномалии)
>
> Моё мнение как менеджера: в — правильное лечение, потому что конфликт рождается не в правиле выхода, а в слепоте учёта к докупкам. Вариант б — как дешёвая страховка сверху, если хочешь гарантию чистого формата. Но решающее слово — твоё.

**The owner, verbatim** (chat message 694069, 30 November 2026, 10:14:02):

> 📌 BTC / USDT - 1D
>
> Новая отложка на 3 СП по голубым линиям, без тейка
>
> #btc_l_23
>
> —-
> вот с этого сообщения всё началось. Возможно у тебя в срезе этого сообщения нет? Но эта вся серия сообщений - очень странная. Сначала вход на 3сп по голубым линиям - то есть по 1.5 на каждой линии, так что ли? Потом расставили ещё 2 уровня входа жёлтыми линиями и тоже 3сп написано, это уже 6сп учавствуют в сделке? Одна из этих жёлтых линий добора - сработала и "закрываю 80% позы" срабатывает по маркету по текущей цене.
> Тут , если отбросить странное формирование позиции, я тоже склоняюсь к выбору  (в) .

**Hermes** (chat message 694071, 30 November 2026, 10:15:00):

> Твоё сообщение есть в срезе — вся серия видна, и она действительно странная. Вот она целиком, из корпуса:
>
> - 8702 (15.01): #btc_l_22 — закрыл 2/3 позы по 97000$
> - 8741 (joined): #btc_l_22 — «закрыл оставшуюся 1/3 лонга» → l_22 полностью закрыта
> - 8742 (joined, фото): 📌 BTC / USDT - 1D — Новая отложка на 3 СП по голубым линиям, без тейка — #btc_l_23 → новая сделка l_23
> - 8768: #btc_l_23 — поменял отложку
> - 8804 (05.02): #btc_l_22 — по желтым линиям доберу BTC еще на 3 СП, если даст → докупка 3 СП по жёлтым — под СТАРЫМ тегом закрытой l_22, не под l_23!
> - 8806: «82837$ получается средняя ТВХ по битку» → средняя считается по всему накопленному — автор ведёт это как одну позицию
> - 8936 (17.04): сработала жёлтая — «по этой покупке на 3 СП закрываю 80% позы», маркетом
> - 8941: «готово»
>
> То есть аномалия 2.4 объясняется точно, как ты сказал: автор переиспользовал тег закрытой сделки для докупки, экономически это одна позиция под двумя тегами (l_23 голубые + l_22 жёлтые), а движок ведёт их раздельно и докупку «на 3 СП» в остаток не зачёл — отсюда 0.8 ÷ мелкий остаток = 2.4.
>
> Правило (в) записываю как O14 — ledger обязан учитывать докупки («доберу ещё на N СП»), включая приходящие под переиспользованным тегом закрытой сделки; процент выхода считается от фактического накопленного остатка. Это же чинит пункт 3 (8794) — там тот же механизм tag-reuse.
>
> И два уточнения, без которых фикс-спека не знает, как считать:
>
> 1. «80% позы» в 8936 — от этой докупки (3 СП жёлтой линии) или от всей накопленной позиции (голубые + жёлтые)?
> 2. Итоговый размер — сумма ступеней под обоими тегами (3 + 3 = 6 СП в сделке), верно?

**The owner, verbatim** (chat message 694072, 30 November 2026, 10:22:14):

> вот это мы дыру нашли в канале.. Это баг с тэгами внутри этого канала.. От этого весь наш движок рассыпаться может?

**Hermes** (chat message 694074, 30 November 2026, 10:22:53):

> Не рассыпается — и вот замер по всему корпусу, а не ощущением:
>
> - 190 сделок в срезе
> - Баг тегов (активность по тегу после полного закрытия) задел 3 сделки: btc_l_22, eth_l_19, icp_l_4 — это 1.6%
> - Из них реальная докупка с размером — одна: наш btc_l_22 (8804). Два других — поздние разовые сообщения по закрытым тегам (пункт 3 твоей сводки, 8794 #eth_l_19 — это тот же семейный паттерн)
>
> Почему движок устоял — по построению, а не по везению. Его первый принцип: не выдумывать, помечать. Он не стал молча обрезать 2.4 до 100% и не придумал остаток — он выдал аномалию наружу с пометками (never_announced_deal). Именно поэтому дыра всплыла на приёмке как видимый вопрос, а не испортила числа тихо. Урон локальный: ломается математика долей на этих 3 сделках, остальные 187 считаются по чистой модели «один тег = одна жизнь сделки».
>
> O14-фикс закрывает всю семью разом: ledger учитывает докупки (включая пришедшие под чужим/старым тегом) и поздние сообщения по закрытым тегам — тогда и 8936 посчитается без аномалий, и 8794 станет не «reopen-вопросом», а обычным докупочным продолжением.
>
> Так что находка ценная, но это дыра в канале, которую движок честно подсветил, а не дыра в движке. Канонизируем её в оракул как O14 — и канал-баг станет частью контракта, которую движок обязан переваривать.
>
> Жду два уточнения для фикс-спеки: 80% — от докупки или от всей накопленной позиции? И итоговый размер — сумма ступеней под обоими тегами (3+3=6 СП)?

**The owner, verbatim** (chat message 694075, 30 November 2026, 10:25:49):

> 80% от всей позиции. Сумма сп = 6.

Reading point 3 (message 8794, «entry change after an exit — deal reopen or a new deal?») has no message of its own from the owner. Hermes states in the first of its messages above that the same answer closes it; the owner's words above are all there is.

### O15 — «вышла в ноль» (2026-11-30, point 2)

Recorded as O15 in `hermes/ORACLE.md` on 2026-11-30 05:07 UTC (commit 8fb3193 of the frozen run branch). Label(s) in the run: reading point 2.

**Rests on** message 9274 of the export.

**The owner pasted the question** (chat message 694082, 30 November 2026, 11:06:52):

> | 2 | 9274 «вышла в ноль» | exit-at-breakeven vs price-returned — which event shape? |

**The owner's answer, verbatim:**

> это обычно значит - сработал БУ - zero loss.  Если стоп был переставлен на точку входа - это срабатывает само по идее и от апи ни какого действия не требуется. А бу всегда выставляется автоматически после первого тэйка, если в канале не сказано другого "тэйк без бу пока что" типа такого там сообщения встречаются.

*Cross-reference:* O31 (2026-12-09) — the engine reflects the stop the channel states, never the broker's automatic БУ; see «Answers to the Phase 3 readings».

### O16 — redundant closes (2026-11-30, point 4)

Recorded as O16 in `hermes/ORACLE.md` on 2026-11-30 05:20 UTC (commit 3f92267 of the frozen run branch). Label(s) in the run: reading point 4.

**Rests on** message 9090 of the export.

**The owner pasted the question** (chat message 694085, 30 November 2026, 11:10:30):

> | 4 | 9090 | Same-message stop_out + exit_final — which is the closer label? |

**The owner's answer, verbatim:**

> тут не понял, объясни

**Hermes** (chat message 694087, 30 November 2026, 11:11:02):

> Вот сообщение 9090 (11 мая, dusk_l_7):
>
>  «оставшаяся треть вылетела в БУ. Тем не менее, бОльшая часть сделка закрыта с профитом ✔️»
>
> Движок выпустил два закрывающих события на одно сообщение:
> - stop_out — из «вылетела в БУ» (третья долю выбило безубытком)
> - exit 100% — из глагола «закрыта» во второй фразе
>
> Проблема: если оба события считаются закрытием — позиция закрывается дважды, и потребитель провода не знает, какое из них реально завершило сделку.
>
> Как я читаю это сообщение по-человечески: здесь одно событие — остаток выбило БУ-стопом (это и есть закрытие, ровно твоё O15). А «большая часть закрыта с профитом» — ретроспектива, похвала уже состоявшимся тейкам («тем не менее», прошедшее время), а не новое действие. То есть второй exit у движка — ложный, родившийся из-за того, что слово «закрыта» формально совпало с exit-глаголом.
>
> Вопрос к тебе — подтвердить или поправить:
>
> - stop_out = единственный closer в таких сообщениях; ретроспективные «закрыта/закрыл с профитом» — комментарий, exit-событие не порождают
> - или бывают случаи, когда в одном сообщении стоп выбивает часть, а остаток автор закрывает руками — тогда оба события реальные, и нужно правило-различитель (например: «закрыл/закрываю» в будущем-настоящем времени = действие; «закрыта/была закрыта» в прошедшем = ретроспектива)
>
> Моя ставка — первое, с оговоркой на второй случай. Твоё слово станет O16.

**The owner, verbatim** (chat message 694089, 30 November 2026, 11:17:33):

> ты правильно это сообщение прочитал, к моменту сообщения - сделка уже полностью закрыта. по тэйкам и zeroloss. Но движком такое парсить наверное сложно, и в таком случае - не проблема отправить дополнительный сигнал на закрытие, тк если позиция уже закрыта - будет просто ошибка, что нечего закрывать. Как считаешь лучше такое обрабатывать?

**Hermes** (chat message 694090, 30 November 2026, 11:18:05):

> Моё мнение: твой вариант — правильный базовый, и он ложится в наш же принцип «не выдумывать». Но я бы обложил его двумя дешёвыми уточнениями, чтобы шум не рос. Итоговая конструкция:
>
> 1. База — как ты сказал: сигнал уходит всегда, ошибка «нечего закрывать» — не авария, а подтверждение. Это fail-safe по построению: брокер — единственный, кто знает, что реально открыто (наш ledger — реконструкция, и случай l_22 доказал, что она может врать). Значит, ledger никогда не запрещает событие — максимум аннотирует. Правило для оракула: «close-событие по уже закрытой позиции — нормальный исход; потребитель трактует ошибку nothing to close как подтверждение закрытия».
>
> 2. Уточнение на уровне факта — резать шум в источнике. 9090 не требует геройства от парсера: ретроспективные рамки узнаются («тем не менее», «большая часть была закрыта», прошедшее время + похвала). Научить профиль: такие фразы → COMMENTARY, exit-факт не рождается. Тогда у 9090 останется один stop_out (closer по O15), а ложный exit 1.0 исчезнет в зародыше.
>
> 3. Уточнение на уровне события — видимая пометка вместо подавления. Если в момент эиссии собственная математика ledger'а говорит «остаток 0», событие получает пометку ledger_redundant_close (в local-notes, не в подавление). Потребитель видит: «движок тоже считает, что закрывать нечего» — и может пропустить осознанно, а не вслепую.
>
> Итого: ничего не глотается молча (урок l_22), шум режется на двух уровнях, брокер остаётся судьёй факта. Если согласен — записываю как O16 («redundant close — emit + annotate, never suppress; retrospective praise → commentary») и это закроет пункт 4 сводки, а фикс уйдёт в очередь вместе с 014.

**The owner, verbatim, to the proposal above** (chat message 694091, 30 November 2026, 11:20:11):

> да

### O17 — entry resends and execution_type (2026-11-30, point 5)

Recorded as O17 in `hermes/ORACLE.md` on 2026-11-30 05:26 UTC (commit 7b0e00d of the frozen run branch). Label(s) in the run: reading point 5.

**Rests on** no message the sources cite. The question concerns all 123 entry resends of the export; Hermes names 8706 and 8716 as «снял отложку» cases.

**The owner pasted the question** (chat message 694093, 30 November 2026, 11:21:24):

> | 5 | entry_resend execution_type | All 123 resends render execution_type: null with wire notes 6.4 + execution_type_none — the corpus mixes limit/market/manual and no default is invented. Rule a default or accept null. |

**The owner's answer, verbatim:**

> тут объясни в чём вопрос?

**Hermes** (chat message 694095, 30 November 2026, 11:22:22):

> Объясняю. Что там за 123 события и где дырка:
>
> entry_resend — это пере-отправка входа. Канал пишет «#axs_l_2 — поменял отложку», а брокер по контракту не умеет менять цену на месте — только cancel + place (снять старый ордер, поставить новый). Поэтому смена уровня у нас превращается в повторный entry-сигнал. Таких сообщений в корпусе 123.
>
> execution_type — обязательное поле провода: КАК исполняется ордер — MARKET (исполнить сейчас по текущей) или LIMIT (висеть и ждать цену). Прото сегодня знает только эти два.
>
> Дырка: текст «поменял отложку» буквально не говорит, limit это или market. По нашему правилу «не выдумывать» движок поставил null и честно пометил (6.4 — код гэпа, execution_type_none). Но null на проводе означает: потребитель не может разместить ордер как есть — должен сам догадаться или отложить в ручную обработку.
>
> Вопрос сводки: задать дефолт или оставить null?
>
> Моё прочтение: дефолт здесь не выдумка, а вывод из определения — «отложка» по смыслу и есть лимитный ордер (маркетный ордер «повисеть» не может, он исполняется мгновенно). Значит: resend отложки → LIMIT, и gap-пометка уходит; null остаётся только для нестандартных случаев.
>
> И бонус-находка из данных, раз уж полез: «снял отложку» (8706, 8716) сейчас рендерится так же, как «поменял» — entry_resend с пометкой cancel+place. Но «снял» — это чистый cancel, ставить нечего, новый уровень не объявлен. Если потребитель послушается — он может заново поставить ордер, который автор убрал. Предлагаю в этом же правиле развести: «поменял отложку» = cancel+place (LIMIT), «снял отложку» = cancel-only.
>
> Твоё слово — станет O17: LIMIT-дефолт для resend'ов отложек + cancel-only для «снял».

**The owner, verbatim (the first line is the closing line of Hermes's message above, pasted back)** (chat message 694098, 30 November 2026, 11:26:10):

> «поменял отложку» = cancel+place (LIMIT), «снял отложку» = cancel-only.
> — именно так.
> Брокер ещё не полностью готов к смене уровней и лимитные ордера вообще не умеет выставлять. Но мы должны сделать эту возможность со своей стороны, что б эта поверхность начала проявляться более явно. Тогда будет проще строить всю систему в целом.

### O18 — the blue zone of message 8779 (2026-11-30, point 6)

Recorded as O18 in `hermes/ORACLE.md` on 2026-11-30 05:40 UTC (commit 5ba588a of the frozen run branch). Label(s) in the run: reading point 6.

**Rests on** message 8779 of the export.

**The owner pasted the question** (chat message 694100, 30 November 2026, 11:30:57):

> | 6 | 8779 blue zone (with --charts) | Two cyan candidates on the chart, neither picked; both carried verbatim in fact uncertainty. |

**The owner's answer, verbatim:**

> объясни

**Hermes** (chat message 694101, 30 November 2026, 11:32:41):

> Вот кейс целиком, только что прогнал OCR по этому чарту живьём. Сообщение 8779 (31 января, #bnb_l_19):
>
>  «по голубым линиям добавлюсь еще на 2 СП. Без тейка»
>
> А на картинке OCR видит:
> - фиолетовая 950.80 (вход)
> - красная 715.10 (стоп)
> - голубых ДВЕ: 706.70 и 510.80
>
> Движок упёрся: в словаре канала «голубой блок» — зона докупки, а тут два голубых кандидата — какой из них «та самая» зона? Не выбрав, он понёс обе цены в неопределённости (uncertainty-флаги, дословно), ни одну не превратив в уровень докупки.
>
> Но смотри на текст: «по голубым линиям» — множественное число. По-человечески это читается как «добавлюсь по всем голубым линиям на чарте» — и их ровно две, а размер 2 СП красиво делится 1+1. То есть «двусмысленность», которую зафиксировал движок, скорее всего никакая не двусмысленность: множественная грамматика + два кандидата = оба — зоны, поровну.
>
> Предлагаю правило (станет O18):
>
> - «по голубым линиям» (множ.) = все голубые линии на чарте; заявленный размер делится поровну между ними (2 СП / 2 линии = 1+1)
> - «по голубой линии» (ед.) = ровно одна зона; если OCR видит несколько кандидатов при единственном числе — вот тогда настоящая неопределённость, обе несутся во флагах, как сейчас
> - то же правило, полагаю, распространяется на любые цветные множественные упоминания («по жёлтым линиям» из истории l_22 — тот же случай: 3 СП по двум жёлтым)
>
> Согласен — или у автора бывают случаи, когда «по голубым линиям» означает только часть из них?

**The owner, verbatim** (chat message 694103, 30 November 2026, 11:40:08):

> да, согласен. И можно даже проще сделать - если есть скрин, он является более надёжным источником истины. Если там две голубых линии - это две отложки и вход делится по ровну. Размер из сообщения 2сп или 1сп по дефолту, если ничего не указано

*Cross-reference:* O36 (2026-12-09) — the candle-close wire note an add with a stop takes; see «Answers to the Phase 3 readings».

### O19 — stop price 715.1 of message 9227 (2026-11-30, point 7)

Recorded as O19 in `hermes/ORACLE.md` on 2026-11-30 06:29 UTC (commit 2283083 of the frozen run branch). Label(s) in the run: reading point 7.

**Rests on** message 9227 of the export.

**The owner pasted the question** (chat message 694105, 30 November 2026, 11:45:26):

> | 7 | 9227 stop fill 715.1 | Fact-level only; invisible in the serialized event by the 007 projection design. Surface it in wire/local notes, or keep fact-level? |

**The owner's answer, verbatim:**

> тут про что?

**Hermes** (chat message 694106, 30 November 2026, 11:46:00):

> Тут история про два этажа движка и цену, которая застревала между ними. Разбираю:
>
> Сообщение 9227 (joined, #bnb_l_19):
>  «закрыл треть. Без БУ. Тоже еще из старых лонгов, на 2 СП»
>
> Что говорит оракул (O3): «Без БУ» = взять тейк сейчас, а стоп в безубыток не двигать — то есть это запрос на подавление авто-BU у этой сделки.
>
> А где живёт стоп этой сделки? На её чарте — красная линия 715.10 (я её читал OCR'ом, когда разбирал 8779 — тот же bnb_l_19, тот же график). То есть «Без БУ» в 9227 касается конкретного стопа: 715.1.
>
> Два этажа движка: есть слой фактов (интерпретированные записи — там 715.1 есть) и слой событий — провод-форма, которую видит потребитель (её строила задача 007). Дизайн проекции кладёт цены стопов только в стоповые события. Поэтому в серийном событии 9227: stop_price: null, доля 1/3, пометка auto_bu_suppression_requested_not_carryable — а самой цены стопа нет.
>
> Потребитель видит: «запрошено подавление авто-БУ» — но какого стопа, из события не понять. Чтобы это узнать, ему пришлось бы джойнить слой фактов отдельно.
>
> Вопрос сводки: поднять 715.1 в видимость события (в local-notes — например, stop_ref: 715.1) или оставить на уровне факта?
>
> Моя рекомендация — поднять: пометка о подавлении без ссылки на стоп — половина пометки. Провод всё равно не может нести подавление (uncarryable, брокер сам двигает в BU) — значит local-notes единственное место, где эта семантика вообще видна, и она должна быть самодостаточной. Цена — одно поле, выигрыш — потребитель не зависит от джойна с фактами.
>
> Твоё слово — O19, и пункт 7 закрыт.

**The owner, verbatim** (chat message 694115, 30 November 2026, 11:58:41):

> я вообще против поведения - тэйк сделали, а бу не выставили. Поэтому я так и заимплементил брокера. С другой стороны, если тг канал имеет такое поведение, движок должен его отражать, тут я с тобой полностью согласен.
> С другой стороны - в тг канале есть сделки, где стопа вообще нет, и брокер такие сделки тоже не принимает, он требует стоп, тут ты тоже прав - где брать стоп, не понятно.
> Что думаешь? Какие у нас варианты?

**Hermes** (chat message 694117, 30 November 2026, 11:59:28):

> Думаю так: у обоих случаев один и тот же корень — движок и брокер по-разному отвечают на вопрос «кто здесь закон». И ответ у нас уже есть в твоей же стратегии из O17: движок — зеркало канала, брокер — закон исполнения, а расхождения между ними должны стать явной, счётной поверхностью, а не молчаливой подгонкой. Тогда варианты такие:
>
> А. «Тэйк сделали, БУ не выставили» (подавление авто-BU):
> - Движок отражает запрос канала — с сегодняшним дополнением: пометка несёт ссылку на стоп (stop_ref: 715.1), иначе она половинчатая
> - И рядом — маркер расхождения, не просто «провод не несёт»: «канал: без БУ; закон брокера: авто-BU после первого тейка — будет исполнено БУ». Оператор видит не гэп, а предсказание расхождения: вот эта сделка поведёт себя не так, как ожидает канал
> - Брокер остаётся как ты его построил — сигнал его не подавляет и не уговаривает
>
> Б. Сделки вообще без стопа:
> - Движок не изобретает стоп — никогда. Он эмитит сделку как она есть: no_stop_in_channel + маркер на стороне провода broker_requires_stop (uncarryable/rejected). Встреча двух поверхностей видна точно: эти сделки не встанут как есть, и почему — поименовано
> - Заполнение, если захочешь — только из настроек, и только видимо: например, политика МДС («максимально допустимый стоп» — заметь, словарь канала сам предвидит этот случай!) на инструмент, в конфиге, отдельным полем stop_source: settings_mds — не «движок придумал», а «настройщик явно назначил». Или наоборот — брокер эволюционирует принять безстоповые позиции (его собственная модельная документация это уже разрешает: «отсутствует у обоих — позиция просто живёт без стопа»; требование сейчас — свойство реализации)
> - Пустоты НЕ прячутся ни в один из вариантов: счёт таких сделок попадёт в tally приёмки
>
> Общий принцип, который предлагаю закрепить как O19: движок отражает канал честно и помеченно; брокер остаётся законом; их расхождения — явные маркеры с предсказанием поведения («будет БУ, хотя канал просил без», «не встанет — нет стопа»); заполнение дефолтов — только из настроек, с явным источником, никогда из догадок движка.
>
> Согласен с такой формулировкой — или хочешь сдвинуть что-то в части Б (например, прямо сейчас заложить МДС-дефолт из настроек, а не «позже»)?

**The owner, verbatim, to the proposal above** (chat message 694124, 30 November 2026, 12:29:06):

> согласен

*Cross-reference:* O35 (2026-12-09) — the engine knows nothing of the broker's capabilities; a stated stop move is reflected; see «Answers to the Phase 3 readings».

### O20 — chart-doubt notes, per event or per fact (2026-11-30, point 8)

Recorded as O20 in `hermes/ORACLE.md` on 2026-11-30 06:31 UTC (commit 2e1d80b of the frozen run branch). Label(s) in the run: reading point 8.

He did not paste this row. Hermes put the point in the message below, with its own recommendation, and he answered it.

**Rests on** no message the sources cite. The question concerns the chart-doubt flags of the events the chart path emits.

**Hermes** (chat message 694125, 30 November 2026, 12:29:36):

> O19 записан (2283083). Остался последний пункт — №8.
>
> Суть коротко: у движка есть флаги неопределённости chart-doubt (OCR сомневается в прочитанной линии). Сейчас событие с несколькими сомнительными фактами сворачивает их в одну сводную заметку — счёт на уровне событий 50/20/4, а на уровне фактов 87/20/4. Вопрос сводки: оставить дедуп (чистый провод, одна заметка на событие) или размножать заметки 1:1 с фактами (полнее, но шумнее в проводе)?
>
> Моя рекомендация — оставить как есть (дедуп на событии), но добавить в local-notes количество сомнительных фактов (chart_doubt_count: 3), чтобы свёртка была честной: и провод чист, и видно, что за одной заметкой стоят три.
>
> И после твоего слова по №8 картина приёмки закрывается целиком: восемь правил O14–O19 лягут в фикс-задачу 014, драйвер соберёт спеку, musafir реализует, я интегрирую и погоню корпус-чек — и тогда фаза 8 упрётся только в живой смоук (нужен токен тестового канала) и твой финальный вердикт.

**The owner, verbatim, to the message above** (chat message 694126, 30 November 2026, 12:30:59):

> принимаю. го.

### O21 — «вышла в ноль» and «я вышел в ноль» (2026-11-30, point 9 / Q14)

Recorded as O21 in `hermes/ORACLE.md` on 2026-11-30 09:31 UTC (commit 9099aa6 of the frozen run branch). Label(s) in the run: reading point 9 (`Q14`).

The ninth point came up while a fix was verified. Hermes put it in the message below; he pasted two of its passages back with his answers.

**Rests on** messages 8807, 9014, 9020, 9045, 8766, 8794, 8863, 8870, 8967, 9103, 9104 of the export. The first four ids are «вышел/закрыл в ноль», the others «около ноля»/«микро-».

**Hermes** (chat message 694184, 30 November 2026, 13:56:52):

> Едет. Свежий срез:
>
> 015 — приземлено и перепроверено (3d5a223): «вышла в ноль» → stop_out с stop_kind: БУ, авто-BU после первого тейка — как состояние ledger. Гейты 325 passed, пины пересобраны, провод 410/187/91. 016 — у musafir в работе прямо сейчас (O16: избыточные закрытия emit+annotate, dusk_l_7 получает единственного closer'а). Очередь 016–020 консолидирована, все восемь исходных пунктов в ACCEPTANCE помечены закрытыми со своими O-номерами.
>
> И драйвер откопал девятый пункт — во время независимой верификации 015. Граница «нулевых» фраз:
>
> - «вышла в ноль» (позиция — подлежащее, «она») → по O15 это stop_out в БУ ✓
> - Но в корпусе есть 12 сообщений с трейдером в подлежащем: «я вышел/закрыл в ноль» (8807, 9014…), «около ноля», «микро-» (8766, 8794, 8863…) — сейчас они остаются маркет-выходами
>
> Вопрос: грамматическое различие — реальная семантика? Моё мнение (и рекомендация спеки драйвера совпадает): да, оставить выходами — «позиция вышла в ноль» = сработал стоп, «я вышел в ноль» = закрыл руками около нуля. Подлежащее во фразе — это и есть различитель ручного и автоматического.
>
> Если согласен — пункт 9 закрывается твоим словом, конвейер доезжает 016–020 и стучит к тебе уже за смоуком.

**The owner pasted** (chat message 694196, 30 November 2026, 15:30:47):

> - Но в корпусе есть 12 сообщений с трейдером в подлежащем: «я вышел/закрыл в ноль» (8807, 9014…), «около ноля», «микро-» (8766, 8794, 8863…) — сейчас они остаются маркет-выходами

**The owner's answer, verbatim:**

> когда "я вышел, закрыл в ноль, микро убыток"  - это означает - закрыть маркет ордером по текущей цене.

**The owner pasted** (the same message):

> Вопрос: грамматическое различие — реальная семантика? Моё мнение (и рекомендация спеки драйвера совпадает): да, оставить выходами — «позиция вышла в ноль» = сработал стоп, «я вышел в ноль» = закрыл руками около нуля. Подлежащее во фразе — это и есть различитель ручного и автоматического.

**The owner's answer, verbatim:**

> да, выглядит логично. Это уже на живых сделках надо будет проверять. Или на бэктэсте смотреть на сколько валидно всё срабатывает.

*Cross-reference:* O37 (2026-12-10) — a take the channel closes without naming a price is at market too, at the current price; see «Answers to the closing card (O37–O44, 2026-12-10)».

## Answers to the sub-rulings (Q15–Q19, O22–O26)

Hermes drafted these questions while it wrote the fix specifications and put them in the acceptance brief; the owner pasted each into the chat and answered. The pasted text is the brief's wording at the time, with the live data Hermes had measured.

### O22 — cancel of a pending that never activated (2026-11-30, Q15)

Recorded as O22 in `hermes/ORACLE.md` on 2026-11-30 16:26 UTC (commit f516c4b of the frozen run branch). Label(s) in the run: Q15.

**Rests on** messages 8790, 8803 of the export.

**The owner pasted the question** (chat message 694343, 30 November 2026, 22:19:55):

> - Q15 — never-activated cancel: ledger status (spec 017 § Q15).
>   8790 announces trx_l_9 («Здесь поставил новую отложку» →
>   deferred_entry, limit); 8803 («А вот эти 2 лимитки снял … #trx_l_9»)
>   emits ENTRY_CANCEL (uncarryable `6.4`). The ledger keeps trx_l_9
>   status=announced, entry_levels empty, remaining 1.0 — it counts
>   among the 14 open deals because the channel gave no closure event.
>   Options: keep ANNOUNCED (nothing invented; the ledger never claimed
>   an entry) vs a new CANCELLED terminal status excluded from open (new
>   summary semantics). Manager: keep ANNOUNCED.

**The owner's answer, verbatim:**

> о чём тут?

**Hermes** (chat message 694344, 30 November 2026, 22:20:22):

> Тут про сделку, которая родилась наполовину и тихо умерла — и как её честно похоронить. Разбор:
>
> Что сказали сообщения:
> - 8790: #trx_l_9 — «Здесь поставил новую отложку» → движок честно записал отложенный вход (лимит)
> - 8803: «А вот эти 2 лимитки снял … #trx_l_9» → ENTRY_CANCEL: обе отложки убраны
>
> Что получилось по факту: отложка так и не сработала — входа не было, тейков/стопов не было, события закрытия канал не посылал вообще. Сделка trx_l_9 — анонс + отмена, всё.
>
> Что делает ledger сейчас: держит её в статусе announced, уровни пустые, remaining 1.0 — и она числится среди 14 «открытых» сделок в сводке. Навечно.
>
> Развилка:
> 1. Оставить ANNOUNCED (как сейчас, рекомендация драйвера): ledger ничего не выдумывает — он никогда не заявлял, что вход состоялся. Минус: в «открытых» лежит фактически брошенная сделка-зомби, и их может быть несколько
> 2. Ввести терминальный статус CANCELLED: «анонс + все отложки отменены + входа не было» → сделка закрыта, из открытых исключается. Сводка чище, но это вывод: движок сам заключает смерть сделки из трёх фактов — а по нашему же принципу (O19: зеркало, не закон) вывод о смерти — уже интерпретация, не наблюдение
>
> Моё мнение — вариант 1, но с уточнением по завету O19: оставить статус announced (ничего не выдумываем), а в сводку добавить отдельную корзину «announced-never-entered» — такие сделки видны отдельным счётчиком, не смешиваются с живыми открытыми, и при этом никакой новой семантики не изобретается. Просто честная маркировка, как no_stop_in_channel — видимая пометка вместо молчаливого решения.
>
> Твоё слово станет O22: похоронить в отдельной корзине как «не состоявшиеся» — или оставить лежать в общих открытых?

**The owner, verbatim** (chat message 694345, 30 November 2026, 22:26:04):

> отложка - это лимитный ордер. Ещё не позиция, но он уже существует, как blueprint сделки. "вот эти 2 лимитки снял" - движку это сложно распарсить как отмену , да?  Ведь по сути это отмена лимиток, не вижу, что тут должно повиснуть?

*Cross-reference:* O30 (2026-12-09) — a cancelled pending carries no price, whatever the ledger holds; see «Answers to the Phase 3 readings».

### O23 — bulk pending cancels (2026-11-30, Q16)

Recorded as O23 in `hermes/ORACLE.md` on 2026-11-30 16:28 UTC (commit 23ea6b9 of the frozen run branch). Label(s) in the run: Q16.

**Rests on** messages 9001, 9046 of the export.

**The owner pasted the question** (chat message 694348, 30 November 2026, 22:28:33):

> - Q16 — bulk pending cancels stay unbound (spec 017 § Q16). 9001
>   («⚠️ ВСЕ оставшиеся отложки пока что снял») and 9046 («Снял все
>   оставшимся отложки…») emit ENTRY_CANCEL with no strategy_source_id
>   and the no_source_binding note — the ledger tracks no pending
>   fills, so resolving «which pendings» would invent targets. Options:
>   keep unbound vs proximity binding. Manager: keep unbound.

**The owner's answer, verbatim:**

> предыдущий вывод даёт ответ и на этот вопрос - все блюпринты снимаются.

*Cross-reference:* O33 (2026-12-09) — with concrete tags everything is processed; what stays unclear goes to the log as important; see «Answers to the Phase 3 readings».

### O24 — how far the chart arbitrates level counts (2026-11-30, Q17)

Recorded as O24 in `hermes/ORACLE.md` on 2026-11-30 16:37 UTC (commit 59066f3 of the frozen run branch). Label(s) in the run: Q17.

**Rests on** messages 8742, 8779, 8804, 8776, 8763, 8792, 9111 of the export.

**The owner pasted the question** (chat message 694351, 30 November 2026, 22:31:15):

> - **Q17 — O18's count-arbitration scope (spec 018; task 018 LANDED,
>   05e2515).** The chart arbitrates zone counts ONLY for the
>   «по … линиям» cyan-zone family (8742/8779/8804, 3 sites).
>   Measured boundary evidence: 8776's take note is «tp level cancelled,
>   taken at market» with 3 green candidates (cancelled lines stay
>   drawn); 8763/8792/9111's green candidate lists contain leaked timer
>   texts. The chart is not a reliable count source for those roles;
>   take/stop/non-family counts keep the never-pick. Landed data
>   (12:34, --charts pin `3cf6c49c…`): the charts-path diff is
>   exactly the 183 family+default ids — 8776/8763/8792/9111 are
>   byte-identical, the never-pick held. Options: family-only vs
>   extend by a further ruling. Manager: keep family-only.

**The owner's answer, verbatim:**

> про что тут?

**Hermes** (chat message 694352, 30 November 2026, 22:31:35):

> Это вопрос о радиусе действия твоего O18 («скрин — источник истины по структуре»). Напомню контекст и покажу границу, которую вскрыли замеры:
>
> O18 в реализованном виде (задача 018, уже легла): чарт арбитрует количество уровней — но только там, где текст сам делегирует линиям: семья «по … линиям» (голубые/жёлтые зоны докупок — 8742/8779/8804, три места в корпусе). В этих сообщениях автор буквально говорит «вхожу по этим линиям» — текст отсылает к множеству нарисованного, и чарт это множество честно несёт.
>
> Почему не дальше — два измеренных факта:
>
> 1. Отменённые линии остаются нарисованными. Сообщение 8776: «тейк снят, взят по маркету» — а на чарте все 3 зелёные линии так и нарисованы. Уровень отменён, чертёж не стёрли. Посчитаешь зелёные — посчитаешь мёртвый уровень
> 2. OCR шумит. У 8763/8792/9111 в кандидаты зелёных утекают тексты таймеров с осей графика — счёт линий для тейков/стопов физически ненадёжен
>
> Поэтому у тейков/стопов и всех не-семейных ролей осталась старая осторожность: never-pick — при расхождении «заявлено N, кандидатов M» ничего не выбираем, несём неопределённость во флагах. Верификация на приземлённой версии это подтверждает: в диффе ровно 183 семейных id, а 8776/8763/8792/9111 байт-в-байт не тронуты — never-ppick удержался.
>
> Вопрос к тебе: оставить арбитраж чарта только для семьи «по … линиям» (как легло) — или расширить твоим отдельным ruling'ом на другие роли?
>
> Моя рекомендация — оставить: у семьи текст делегирует счёт чарту, у остальных чарт доказанно врёт (не стёртые отмены + шум). Расширение станет возможным, только если научимся отличать отменённую линию от живой по начертанию — сейчас не умеем.

**The owner, verbatim** (chat message 694353, 30 November 2026, 22:36:30):

> ты вроде говоришь правильные вещи, но тут смешаны разные истины.
> Когда текст говорит "эти уровни отменил" значит как минимум блюпринт уже есть, или позиция. К тому же текст обычно говорит - что конкретно отменяется. Тут текст имеет больший вес, чем картинка. Следует найти, о каких уровнях говорится и отменить их.
>
> Другое дело - когда чарт не парсится нормально. Если мы можем этот шум поймать -

### O25 — a multi-zone pending and the wire's one price slot (2026-11-30, Q18)

Recorded as O25 in `hermes/ORACLE.md` on 2026-11-30 16:44 UTC (commit fedd75f of the frozen run branch). Label(s) in the run: Q18.

**Rests on** message 8742 of the export.

**The owner pasted the question** (chat message 694357, 30 November 2026, 22:38:37):

> - **Q18 — multi-zone pending renders ONE signal_price (spec 018;
>   task 018 LANDED, 05e2515).** Live: 8742's deferred_entry renders
>   signal_price "71560.0" (first level ascending) in the wire's
>   single price slot; both pendings live in local.levels
>   (`entry@71560.0, entry@84090.0 «по голубым линиям»`) and the
>   split in local.notes (`chart_zone_split: 1.5+1.5`); the take
>   stays unsettled (`no_chart_candidate` — the take's). Options:
>   keep (the wire cannot carry two prices; the levels carry both)
>   vs drop the second level entirely. Manager: keep.

**The owner's answer, verbatim:**

> тут о чём?

**Hermes** (chat message 694358, 30 November 2026, 22:38:55):

> Тут про то, как одна сделка с двумя зонами входа выезжает в провод, у которого одно ценовое поле. Разбор:
>
> Кейс 8742 (анонс btc_l_23): «отложка на 3 СП по голубым линиям, без тейка». По O18 чарт арбитрует: на нём две голубых — значит две отложки, 3 СП делится 1.5 + 1.5.
>
> А провод сегодня узкий: у SignalEvent есть ровно один слот signal_price. Движок рендерит так:
> - signal_price: 71560.0 — первый уровень по возрастанию (71560 из двух: 71560 и 84090) — детерминированный выбор для единственного слота
> - оба уровня живут в local.levels (entry@71560.0, entry@84090.0 «по голубым линиям»)
> - сплит — в local.notes (chart_zone_split: 1.5+1.5)
> - тейк не разрешён (у него нет кандидата — «без тейка» = отложен, O3)
>
> Развилка: оставить как есть (в провод — лучший одиночный представитель, вся правда — в local-блоке) — или выбросить второй уровень насовсем, отрендерив сделку как одноуровневую, чтобы «провод выглядел чисто».
>
> Моя рекомендация — оставить, и это не вкусовщина, а прямое следствие уже принятого:
>
> 1. Выбросить второй уровень = подрезать продукт под проволоку — ровно тот анти-паттерн, который тестлаб запрещает своим главным правилом («результат выражает смысл канала, даже если сегодняшняя прото его не несёт; сужать продукт до провода — нельзя»)
> 2. O17-стратегия: многозонность должна оставаться видимой со стороны сигналов — тогда проводу придётся вырасти под неё (multi-level слот), а не нам сжаться под него
> 3. Практика уже сложилась: local-блок — это истинная поверхность продукта, провод — деградированная проекция с маркировкой
>
> Твоё слово — O25: «оставить: первый уровень в слот, оба + сплит в local, вторая зона никогда не выбрасывается»?

**The owner, verbatim** (chat message 694359, 30 November 2026, 22:43:50):

> ты всё правильно говоришь - мы строим то, что даёт канал. Провод для нас - ориентир. Если что то не будет потом совпадать - под это будет построен адаптер.
> То есть мой выбор :
> 2. O17-стратегия: многозонность должна оставаться видимой со стороны сигналов — тогда проводу придётся вырасти под неё (multi-level слот), а не нам сжаться под него
>
> и 3 - тоже логично звучит, только мы не строим адаптер. Наша задача - движок данного тг канала.

### O26 — deals whose stop arrives after the placement (2026-11-30, Q19)

Recorded as O26 in `hermes/ORACLE.md` on 2026-11-30 16:51 UTC (commit f13526e of the frozen run branch). Label(s) in the run: Q19.

**Rests on** messages 8884, 8702 of the export. Message 8884 is the question's example placement and 8702 the later stop it names; the question concerns the deals whose stop arrives after the placement.

**The owner pasted the question** (chat message 694363, 30 November 2026, 22:46:31):

> - **Q19 — later-stop deals carry stop_price None at placement (spec
>   019; task 019 LANDED e92e863).** Live (default path, current build): 49 deals
>   emit stop statements (the 019 census counts 47 later-stop; the
>   2-deal edge is the non-later family); every one of them with a
>   placement event in the export (48 — btc_l_22's tag-reuse series has
>   no placement event) renders stop_price: null at placement, e.g.
>   aave_l_17 @8884 entry (market). The stop arrives later — 8702
>   btc_l_22 «Стоп в БУ», itself uncarryable per §6.5 (the chart fills
>   it on `--charts`). O19-B is deal-scoped («without ANY stop»), so 019
>   leaves them unmarked. Options: keep out of 019 (the ruling's
>   wording is deal-scoped; the temporal surface exists if you want
>   entry-time scoping later — blast radius 47 deals' placement events)
>   vs scope entries too. Manager: keep out of 019.

**The owner's answer, verbatim:**

> о чём это?

**Hermes** (chat message 694364, 30 November 2026, 22:47:00):

> Тут про время появления стопа — и про границу того, что движок может знать, не подглядывая в будущее. Разбор:
>
> Привычка канала: автор часто входит сначала — рынком, а стоп объявляет следующим сообщением. Пример: aave_l_17, маркет-вход @8884 — в момент входа стопа ещё нет, он приезжает позже отдельным сообщением (как 8702 у btc_l_22: «Стоп в БУ» — и тот сам uncarryable, пока чарт не заполнит цену). Таких «позже-стоповых» сделок — 47, у всех 48 placement-событий stop_price: null в момент входа.
>
> Почему O19-маркер на них не встал: твой O19-Б — про-сделочный: «без ВООБЩЕ стопа» → no_stop_in_channel + broker_requires_stop. А у этих сделок стоп будет — просто позже. Deal-scoped формулировка их не ловит, и 019 их не пометил.
>
> Развилка: оставить как есть (события входа без пометки) — или расширить маркировку на момент входа («стоп будет позже»)?
>
> Моя рекомендация — оставить, и вот жёсткая причина, почему расширение опасно:
>
> - В момент эиссии входа движок не может отличить «стоп придёт позже» от «стопа не будет никогда» — это различие видно только задним числом, когда стоп-сообщение уже приехало. Помечать вход как «stop to follow» = взгляд в будущее (в живом режиме невозможен) или ретро-патчинг уже эмитнутых событий (ломает честность потока и паритет live/export)
> - Честный поток и есть зеркало канала: вход с null-стопом → стоп-сообщение позже — включая саму последовательность. Канал так живёт — движок так отражает
> - Расхождение «брокер хочет стоп при входе, канал шлёт позже» — реальное, но по O25 это территория адаптера, не наша
> - А ретроспективное знание (47 позже-стоповых сделок) честно живёт в census/tallies сводки — счётчиком, без мутации событий
>
> Твоё слово — O26: «оставить; temporal-поверхность — в tallies, не в событиях»?

**The owner, verbatim** (chat message 694365, 30 November 2026, 22:51:27):

> да, это поверхность адаптера, не движка канала. Мы должны выдавать то, что канал просит, без попыток соответствовать требованию брокера. Но в темпоральном движке - заглядывать в будущее нельзя.. Почему вообще такой вопрос возник? Кор драйвит временем и мы выдаём сигнал, если он появился в этом отрезке времени.. Как мы вообще можем заглянуть в будущее ? Или я чего то не понял?

## A ruling the owner gave without a question put to him (O27)

### O27 — the transfer into the Analyst (2026-11-30)

Recorded as O27 in `hermes/ORACLE.md` on 2026-11-30 16:56 UTC (commit 95b68ba of the frozen run branch). Label(s) in the run: none; his reaction to the list of what remained.

Hermes had just listed the remaining steps, ending with «финальный вердикт → фаза 9 (патч переноса в Аналиста)». His answer opens his next message; the rest of that message is the count reading below.

**Rests on** no message the sources cite.

**Hermes** (chat message 694367, 30 November 2026, 22:52:02):

> O26 записан (f13526e), Q19 закрыт — и на этом вопросный пул приёмки исчерпан целиком: девять исходных пунктов + Q14–Q19, всё закрыто твоими словами, оракул вырос до O1–O26.
>
> Что осталось до вердикта:
> - 020 (chart_doubt_count — спека готова) + два новых фикса из O24 (биндинг текстовых отмен, decoy-фильтр OCR) + O22/O23 (WITHDRAWN-семантика ledger) — конвейер дотащит сам
> - пересбор tallies с новыми счётчиками (withdrawn, later-stop, no_stop)
> - живой смоук — стукач постучит за токеном тестового канала
> - финальный вердикт → фаза 9 (патч переноса в Аналиста)
>
> Движок уже сейчас отражает канал до последней буквы твоих правил. Дальше — само.

**The owner, verbatim** (chat message 694368, 30 November 2026, 22:56:02, first paragraph):

> в аналиста мы ничего не будем переносить. Всё должно остаться в готовом виде в этом репо. Это точка в нашей миссии.

## An answer to a question put in the chat (O28)

### O28 — the production path to the real channel: forwarding or a userbot relay (2026-11-30)

Recorded as O28 in `hermes/ORACLE.md` on 2026-11-30 17:17 UTC (commit b601d01 of the frozen run branch). Label(s) in the run: none; he was answering a question Hermes put.

The question is Hermes's, at the end of its message below («Вопрос тебе на потом … каким видишь продакшен-путь — ручной/авто-форвард или userbot-релей?»). The owner pasted the second path back and commented on it. On 2 December, when Hermes offered the relay as an optional step before the verdict, he answered again; both are below.

**Rests on** no message the sources cite.

**Hermes** (chat message 694396, 30 November 2026, 23:13:51):

> Хороший вопрос — тут два разных режима, и у них разные ответы. Разбираю:
>
> Для смоука (сейчас) — ничего форвардить не надо. Бот-админ сидит в твоём тестовом канале, ты постишь сценарий прямо туда — движок получает посты по Bot API. Всё.
>
> Для продакшена с реальным «Traders team by Mozart» — форвард понадобится, и вот почему: канал не твой, бота туда админом не посадить (Bot API отдаёт боту только посты каналов, где он админ). Реальные пути:
>
> 1. Форвардинг — рабочий минимум. Ты (или авто-релей) пересылаешь сообщения боту в личку или в тестовый канал. Форвард сохраняет содержимое (текст, фото) и — важно — несёт forward_origin: исходный канал, id исходного сообщения, оригинальную дату. Но в движке пока нет распаковки форвардов: сегодня живой адаптер видит «пришло сообщение сейчас», а должен — «исходник был тогда-то, из того канала, id такой-то». Это малая задача (queue-able): развернуть forward_origin в наблюдение с настоящим временем и идентичностью — иначе time-honest движок (O26) обработает вчерашний сигнал как сегодняшний. Ручной форвард сработает и так, но правильные таймстемпы — только с распаковкой
> 2. Userbot-релей — полный фиделити-путь. Самостоятельный MTProto-клиент (твой или выделенный аккаунт), подписан на реальный канал как обычный подписчик, и в реальном времени переливает всё в движок. Бонусы против Bot API: видит удаления (наш «deletes unobservable» — это ограничение Bot API, а не Telegram — пользовательский клиент удаление получает) и без 24-часового окна. Это отдельный компонент на входной стороне — строить, если нужен настоящий продакшен-поток
> 3. Экспорты остаются историческим/батчевым путём — то, что у нас уже есть и проверено
>
> Моя рекомендация по шагам: сначала смоук на тестовом канале (проверяем живой шов как есть) → затем малая задача «распаковка форвардов» (включает ручной форвард как лёгкий продакшен) → userbot-релей отдельно, если решишь, что нужен полный поток с удалениями.
>
> Вопрос тебе на потом (не блокирует смоук): каким видишь продакшен-путь — ручной/авто-форвард или userbot-релей? От этого зависит, ставлю ли задачу распаковки форвардов в очередь сразу после смоука.

**The owner pasted** (chat message 694397, 30 November 2026, 23:17:10):

> 2. Userbot-релей — полный фиделити-путь. Самостоятельный MTProto-клиент (твой или выделенный аккаунт), подписан на реальный канал как обычный подписчик, и в реальном времени переливает всё в движок. Бонусы против Bot API: видит удаления (наш «deletes unobservable» — это ограничение Bot API, а не Telegram — пользовательский клиент удаление получает) и без 24-часового окна. Это отдельный компонент на входной стороне — строить, если нужен настоящий продакшен-поток

**The owner's answer, verbatim:**

> этот подход выглядит максимально архитектурно-правильным.

**The owner pasted** (chat message 694770, 2 December 2026, 22:23:30, second passage):

> 2. MTProto-релей (O28) — опционально: он больше не «первый в очереди», а пункт по желанию — хочешь прямой поток с боевого канала (без форвардов, с видимостью удалений) перед закрытием — […] и команда его достроит; не хочешь — вердикт закрывает миссию, релей можно поднять и после, отдельным заходом

**The owner's answer, verbatim:**

> хочу именно это, сейчас. Давай делать.

A later answer bears on this one (N4, 2026-12-09): no MTProto credentials are supplied in this build, and the live smoke runs through the test bot in the test channel.

## A ruling given on the acceptance card (O29)

The first build's run closed with the delete semantics unanswered (see the last section). A later run put the question to the owner again on an acceptance card on the board — the task MUSA-10, «Owner acceptance of the acceptance corpus and the open rulings» — and he answered in the card. The card's question is the team's, not his; his answer is his own words, copied unchanged.

### O29 — the delete semantics (2026-12-09)

Recorded here on 2026-12-09 by the later run, from the card on MUSA-10; the frozen branch's `hermes/ORACLE.md` stops at O28. Label(s) in the run: none; the card's second question, «2 · Deleted deal messages».

**The team put the question** (the card on MUSA-10, 2026-12-09):

> What does a deleted deal message mean for the engine?

The card offered three readings to choose from — reported and never acted on (the contract's provisional rule of the time), a withdrawal of what the deleted message stated (cancel, never exit), or an exit of the position — and left room for another ruling; he chose none of the three and wrote his own.

**Rests on** no export message: the export is a snapshot and holds no deletions.

**The owner's answer, verbatim** (the card on MUSA-10, 2026-12-09, 11:42 UTC):

> когда удаляется сообщение - если находится открытая сделка, она закрывается и лог. Если такой сделки нет - лог.

The team's translation, not his words: "When a message is deleted: if an open trade is found, it is closed, and logged. If there is no such trade: logged."

*Cross-reference:* O40 (2026-12-10) — a deleted message whose deal holds no open position but unfilled pendings withdraws them: the pending is the position's blueprint and the blueprint is deleted with the message; see «Answers to the closing card (O37–O44, 2026-12-10)».

*Cross-reference:* O46 (2026-12-10) — a delete that closes an open position leaves the pendings that remain standing, as any final close does: the team's derivation under O46, put to the owner and left standing, not his ruling; see «Answers to the owner gate (O46, 2026-12-10)».

## Answers to the Phase 3 readings (O30–O36, 2026-12-09)

When the deal engine's phase closed (the task MUSA-4), the reviewer put seven readings to the owner on a question card: five where the engine departs from the accepted corpus, two where a brief or a contract sentence disagrees with the corpus the engine follows. The card asked him to select the readings he confirmed as the engine's and to leave unselected the ones where the corpus or the contract sentence should stand. It expired unanswered when MUSA-4 closed. He answered afterwards in the chat with the board, and the board relayed his answers as a comment on MUSA-1 (2026-12-09, 15:18 UTC), one answer per reading — «his words verbatim, per reading as Khamul named them» — closing with «Route what these change as you see fit.» The card's option under each entry is the team's wording, copied as the team wrote it; the answer is his own message as the board relayed it, copied unchanged, typos included. The number each answer gets is the team's.

**The team put the question** (the card on MUSA-4, 2026-12-09, 14:44 UTC):

> Phase 3's deal engine differs from the accepted corpus (items 1–5) or from a brief/contract sentence (items 6–7) on seven readings. Each is declared in tests/test_corpus_cases.py (KNOWN) or pinned by a test, and named in the MUSA-4 review comments. Select the readings you confirm as the engine's; leave unselected the ones where the corpus or the contract sentence should stand — a follow-up task will then realign the other side.

### O30 — the price of a cancelled pending (2026-12-09)

Recorded here on 2026-12-09 by the later run, from the board's relay on MUSA-1; the frozen branch's `hermes/ORACLE.md` stops at O28. Label(s) in the run: the card's option `cancel-price`.

**The card's option:**

> A cancel keeps the ledger's price on the cancelled pending
>
> Corpus: price unread + level_unresolved_chart (cancel-8716/8782/8786/8788/9200, fill-and-cancels-8803, cancel-fill-plan-8752). Engine: the announce's price on the cancelled level, the marker kept (RES-3, LEDGER-1).

**Rests on** messages 8716, 8782, 8786, 8788, 9200, 8803, 8752, 8755 of the export.

**The owner's answer, verbatim** (relayed by the board on MUSA-1, 2026-12-09, 15:18 UTC):

> ни какой? Блюпринт удаляется.
>
> отложка - это лимитный ордер. У отмены лимитного ордера не может быть цены. Это отмена.

The team's translation, not his words: "None at all? The blueprint is deleted." / "A pending is a limit order. A cancellation of a limit order cannot have a price. It is a cancellation."

*Cross-reference:* O41 (2026-12-10) — «поменял отложку» comes with a chart showing which level changed to what, and without one the record is a warning; whether a cancel has no price for the pending an entry change replaces is not asked; see «Answers to the closing card (O37–O44, 2026-12-10)».

### O31 — the stop a take carries (2026-12-09)

Recorded here on 2026-12-09 by the later run, from the board's relay on MUSA-1. Label(s) in the run: the card's option `stop-on-take`.

**The card's option:**

> A take carries the position's stop as the channel last drew it
>
> Corpus: null on 8776, 9068, 9113, 9056 and on 8920's replacement take; carried on six other takes. Engine: always carried as a reference (RES-6); it does not make the take unsupported (RES-7).

**Rests on** messages 8776, 9068, 9113, 9056, 8920, 8925, 8991, 9032, 9255, 8713, 8702, 8915, 9066, 9067, 9175, 8843, 9274 of the export.

**The owner's answer, verbatim** (relayed by the board on MUSA-1, 2026-12-09, 15:18 UTC):

> странный вопрос. Нет. Брокер построен так, что после тэйка автоматически переносит стоп в безубыток - бу. Но этот канал иногда вообще не выставляет стоп, иногда после тэйка его не двигает. Это право канала так работать и движок обязан это отражать. Как это потом подружится с брокером - проблемы адаптера. Тестовый тз этого не строит.
>
> …как это будт обрабатывать - ответственность адаптера и мы его не строим. Начало этого сообщения верное - движок должен отражать что канал делает.

The team's translation, not his words: "Strange question. No. The broker is built so that after a take it moves the stop to breakeven — BU — automatically. But this channel sometimes does not set a stop at all, sometimes does not move it after a take. That is the channel's right to work that way, and the engine is obliged to reflect it. How that is then reconciled with the broker is the adapter's problem. The test specification does not build it." / "… how this will be handled is the adapter's responsibility, and we do not build it. The beginning of this message is correct — the engine must reflect what the channel does."

### O32 — a position is born only from its first message (2026-12-09)

Recorded here on 2026-12-09 by the later run, from the board's relay on MUSA-1. Label(s) in the run: the card's option `context-marker`.

**The card's option:**

> context_before_window on every result of a deal first met through an action
>
> Corpus: omitted on exit-8936's three records and on delete-no-open-8706's no-signal, carried on the same deal's 8702 records. Engine: a standing marker on every result under the tag (LEDGER-8).

**Rests on** messages 8702, 8703, 8741, 8706, 8774, 8779, 8794, 8804, 8936, 8712 of the export, and the delete case of 8716.

**The owner's answer, verbatim** (relayed by the board on MUSA-1, 2026-12-09, 15:18 UTC):

> ну у неё ж нет позиции. Несчем работать. Если юзер закроет руками позицию, а в канале начнут по ней апдэйты прилетать - ситуация почти такая же. Там конеш есть история и проще принять решение, но когда позиции нет - и делать нечего. Позиция может вестись только если она с первого сообщения существует. Родилась легально. Другого способа родиться - нет.

The team's translation, not his words: "Well, it has no position. There is nothing to work with. If the user closes a position by hand and updates about it start arriving in the channel — the situation is almost the same. There, of course, there is a history and it is easier to make a decision, but when there is no position — there is nothing to do. A position can be led only if it exists from the first message. It was born legally. There is no other way to be born."

*Cross-reference:* O44 (2026-12-10) — the record of a deal that began outside the visible messages is a warning and ignore: it is logged as important; see «Answers to the closing card (O37–O44, 2026-12-10)».

### O33 — bulk instructions (2026-12-09)

Recorded here on 2026-12-09 by the later run, from the board's relay on MUSA-1. Label(s) in the run: the card's option `bulk-quote`.

**The card's option:**

> A bulk scoped record leaves quote null
>
> Corpus: USDT on bulk-cancel-9001, bulk-cancel-9046 and bulk-exit-8712. Engine: null — the scope names no quote (FACT-13, RES-12).

**Rests on** messages 9001, 9046, 8712 of the export.

**The owner's answer, verbatim** (relayed by the board on MUSA-1, 2026-12-09, 15:18 UTC):

> если есть конкретные тэги, коотрые закрываются - всё обрабатывается, если не понятно - идёт в лог как важное.

The team's translation, not his words: "If there are concrete tags that are being closed — everything is processed; if it is unclear — it goes to the log as important."

*Cross-reference:* O39, O41, O43 and O44 (2026-12-10) — his «ворнинг» names the same log, «в лог как важное»: one warning log, the record's `importance: important`; see «Answers to the closing card (O37–O44, 2026-12-10)».

### O34 — the timeframe change is the channel's (2026-12-09)

Recorded here on 2026-12-09 by the later run, from the board's relay on MUSA-1. Label(s) in the run: the card's option `timeframe-changed`.

**The card's option:**

> timeframe_changed on every result of a message whose fact states another timeframe
>
> Corpus: omitted on late-report-9056's fill and take (the message's chart is 4H against the announce's 24H); carried on 8752's three results. Engine: derived on both, by 8752's rule.

**Rests on** messages 8752, 9056 of the export.

**The owner's answer, verbatim** (relayed by the board on MUSA-1, 2026-12-09, 15:18 UTC):

> как возможность движка канала - видимо да, раз он так делает. С точки зрения брокера - опять же нет такой возможности. Но я понимаю для чего тг канал это использует - это делается для триггерных стопов, когда стоп срабатывает на закрытие свечи ниже уровня стопа. Многие торговые движки это поддерживают.

The team's translation, not his words: "As a capability of the channel's engine — apparently yes, since it does so. From the broker's point of view — again, there is no such capability. But I understand what the TG channel uses it for — it is done for trigger stops, when the stop fires on the close of a candle below the stop level. Many trading engines support this."

### O35 — no knowledge of the broker (2026-12-09)

Recorded here on 2026-12-09 by the later run, from the board's relay on MUSA-1. Label(s) in the run: the card's option `stop-set-supported`.

**The card's option:**

> A STOP_SET after the first take is `supported`, not `informational`
>
> Brief: informational when it matches the broker's automatic BU. Corpus: `supported` on all seven such records (8713, 8776, 8843, 8915, 9066, 9068, 9175). Engine follows the corpus.

**Rests on** messages 8713, 8776, 8843, 8915, 9066, 9068, 9175 of the export.

**The owner's answer, verbatim** (relayed by the board on MUSA-1, 2026-12-09, 15:18 UTC):

> да ненужно движку канала ничего знать о возможностях брокера, канал сказал - подвинул стоп, это отразилось.

The team's translation, not his words: "Yes — the channel engine needs to know nothing about the broker's capabilities; the channel said it moved the stop — that is reflected."

### O36 — an update is shown when parsed (2026-12-09)

Recorded here on 2026-12-09 by the later run, from the board's relay on MUSA-1. Label(s) in the run: the card's option `add-candle-close-note`.

**The card's option:**

> An add with a candle-close stop carries no candle_close_stop_not_carryable
>
> Contract RES-7: the note attaches to results that enter/add to a position. Corpus add-8779: no note. Engine follows the corpus.

**Rests on** message 8779 of the export.

**The owner's answer, verbatim** (relayed by the board on MUSA-1, 2026-12-09, 15:18 UTC):

> если он меняется?
>
> свечной стоп - это триггерный? если есть апдэйт, движок канала должен его показать если получилось распарсить.

The team's translation, not his words: "If it changes?" / "A candle stop is a trigger one? If there is an update, the channel engine must show it if it managed to parse it."

## Answers to the closing card (O37–O44, 2026-12-10)

When the build stood accepted, the team put the readings the source or a ruling still left open to the owner on a question card on MUSA-1 — «Open readings and the live smoke»: eight readings and the live smoke's token. He answered in the card on 2026-12-10 (04:40 UTC); the board's summary on the card reads «The owner's answers, his words verbatim (relayed by the board)». The card's questions are the team's wording, copied as the team wrote them; each answer is his own text as the card recorded it, copied unchanged, typos included. The number each answer gets is the team's.

**The team put the question** (the card on MUSA-1, 2026-12-10):

> Eight readings the source or a ruling leaves open. Each is a principle, not a case check; answer in one line, in your own words.

### O37 — an unpriced take is at market (2026-12-10)

Recorded here on 2026-12-10 by the later run, from the card on MUSA-1; the frozen branch's `hermes/ORACLE.md` stops at O28. Label(s) in the run: the card's question `take_price`, «1 · A take closed without a price».

**The team put the question** (the card on MUSA-1, 2026-12-10):

> When the channel closes a take without naming a price («закрыл еще 17% позы», 9067; «закрыл половину», 9071), the engine books it as a limit fill at the plan's take level — even where the screenshot's current price has already moved below that level. Is that right, and where is the line: when is such a close a hand close at the market price instead?

**Rests on** messages 8713, 8776, 8925, 8991, 9032, 9067, 9068, 9113, 9175, 8915, 9255, 8843, 9056, 9077, 8947, 8951, 9071 of the export, and 8920 — the correction that re-issues 8915's take under another tag.

**The owner's answer, verbatim** (the card on MUSA-1, 2026-12-10, 04:40 UTC):

> такая формулировка - это по маркету, по текущей цене. Маркет тэйк на указанный размер

The team's translation, not his words: "Such wording is at market, at the current price. A market take of the stated size."

### O38 — a manual close leaves the plan standing (2026-12-10)

Recorded here on 2026-12-10 by the later run, from the card on MUSA-1. Label(s) in the run: the card's question `manual_partial_close`, «2 · A partial close by hand».

**The team put the question** (the card on MUSA-1, 2026-12-10):

> The channel closes part of a position by hand, at the current price, without naming a take («Закрыл еще половину остатка по текущей цене», 8947). Does the plan's remaining take stay standing — so that only an indexed manual take («первый тейк закрыл вручную», 8776; your O9) cancels its level?

**Rests on** messages 8947, 8951, 8776 of the export.

**The owner's answer, verbatim** (the card on MUSA-1, 2026-12-10, 04:40 UTC):

> если ничего про оставшиеся тэйки не говорится - да

The team's translation, not his words: "If nothing is said about the remaining takes — yes."

*Cross-reference:* O46 (2026-12-10) — «последний тейк закрыл вручную» with two takes still active closes at market and cancels no take level; with one take left, it names that one: the team's derivation under O46, put to the owner and left standing, not his ruling; see «Answers to the owner gate (O46, 2026-12-10)».

### O39 — an edit acts on the corrected text, with a warning (2026-12-10)

Recorded here on 2026-12-10 by the later run, from the card on MUSA-1. Label(s) in the run: the card's question `edits`, «3 · An edited message, live».

**The team put the question** (the card on MUSA-1, 2026-12-10):

> In live reading, the channel's edit of an action message arrives as a new revision. Should the engine act on the corrected text only — undoing what the first revision did — or on both revisions?

**Rests on** no export message: the export is a snapshot and holds no edit as a second revision (OBS-2). The reading is pinned on a synthetic edit, beside the synthetic delete cases.

**The owner's answer, verbatim** (the card on MUSA-1, 2026-12-10, 04:40 UTC):

> по исправленной. и ворнинг лог

The team's translation, not his words: "By the corrected one. And a warning log."

*Cross-reference:* O46 (2026-12-10) — a revision the live loop meets first is the message itself: the corrected text is applied as a message's, nothing is withdrawn and nothing is logged: the team's derivation under O46, put to the owner and left standing, not his ruling; see «Answers to the owner gate (O46, 2026-12-10)».

### O40 — a delete withdraws the blueprint (2026-12-10)

Recorded here on 2026-12-10 by the later run, from the card on MUSA-1. Label(s) in the run: the card's question `delete_pendings`, «4 · A deleted message over pendings».

**The team put the question** (the card on MUSA-1, 2026-12-10):

> A deleted deal message whose deal has no open position yet but still has unfilled pendings: are those pendings withdrawn with it, or is the delete only logged?

**Rests on** messages 8700, 8716 of the export — the tombstones the corpus's no-open delete cases feed over them.

**The owner's answer, verbatim** (the card on MUSA-1, 2026-12-10, 04:40 UTC):

> отложка, которая ещё не исполнилась - это блюпринт позиции. Про это писал.

The team's translation, not his words: "A pending that has not yet executed is the blueprint of a position. I wrote about this." («Про это писал» points back to his O30: «ни какой? Блюпринт удаляется.»)

*Cross-reference:* O46 (2026-12-10) — a deleted message withdraws every pending of every deal it fed, whatever the deleted message said: the team's derivation under O46, put to the owner and left standing, not his ruling; see «Answers to the owner gate (O46, 2026-12-10)».

### O41 — «поменял отложку» comes with a chart; without one, a warning (2026-12-10)

Recorded here on 2026-12-10 by the later run, from the card on MUSA-1. Label(s) in the run: the card's question `cancel_replace`, «5 · «Поменял отложку»».

**The team put the question** (the card on MUSA-1, 2026-12-10):

> «У отмены лимитного ордера не может быть цены» — does that also hold for the pending an entry change replaces («поменял отложку»: the old level is cancelled and a new one placed — 8701, 8768)?

**Rests on** messages 8701, 8768 of the export.

**The owner's answer, verbatim** (the card on MUSA-1, 2026-12-10, 04:40 UTC):

> поменял отложку обычно идёт с картинкой где уровень куда поменялось. если такого нет - ворнинг.

The team's translation, not his words: "«поменял отложку» usually comes with a picture showing which level changed to what. If there is no such picture — a warning."

### O42 — ГП and БУ are never trigger stops (2026-12-10)

Recorded here on 2026-12-10 by the later run, from the card on MUSA-1. Label(s) in the run: the card's question `gp`, «6 · «ГП» on a chart».

**The team put the question** (the card on MUSA-1, 2026-12-10):

> Your O4 reads «ГП» as BU — a fixed stop at the entry. The channel's pinned rule 4 says «СТ and ГП are trigger stops». Which stands for the engine?

**Rests on** message 9280 of the export: the pinned rules post is the only message of the export that uses «ГП».

**The owner's answer, verbatim** (the card on MUSA-1, 2026-12-10, 04:40 UTC):

> гп (гарантированный профит) отличается от бу (безубыток) тем что стоп может стоять выше точки входа. гп и бу - никогда не триггерные.

The team's translation, not his words: "ГП (guaranteed profit) differs from БУ (breakeven) in that the stop can stand above the entry point. ГП and БУ are never trigger stops."

### O43 — a chart of an unknown grammar is a warning (2026-12-10)

Recorded here on 2026-12-10 by the later run, from the card on MUSA-1. Label(s) in the run: the card's question `s_lines`, «7 · The S-lines of message 8795».

**The team put the question** (the card on MUSA-1, 2026-12-10):

> Message 8795 (#eth_l_20) has a chart of another grammar: orange lines marked S1–S4, a channel, boxed cyan levels and no purple line. What do the S-lines and the cyan boxes mark, and where is the entry on such a chart?

**Rests on** message 8795 of the export.

**The owner's answer, verbatim** (the card on MUSA-1, 2026-12-10, 04:40 UTC):

> ворнингом такие случаи.

The team's translation, not his words: "Such cases [go] with a warning."

*Cross-reference:* O46 (2026-12-10) — the warning stands for every entry change and every announce whose read chart gives it no level, a panel shared by several announces included, and for no add, fill or take-plan change over such a chart — that record stays unresolved and unlogged: the team's derivation under O46, put to the owner and left standing, not his ruling; see «Answers to the owner gate (O46, 2026-12-10)».

### O44 — a deal that began outside the visible messages: a warning, and ignore (2026-12-10)

Recorded here on 2026-12-10 by the later run, from the card on MUSA-1. Label(s) in the run: the card's question `unborn_important`, «8 · A deal the engine never saw announced».

**The team put the question** (the card on MUSA-1, 2026-12-10):

> A message about a deal whose announce the engine never received is recorded, and nothing is done under it (your O32). Should that record also be logged as important — «в лог как важное» — the way an unclear bulk instruction is?

**Rests on** messages 8702, 8703, 8706, 8741, 8774, 8779, 8794 of the export — the messages under tags the engine never saw announced.

**The owner's answer, verbatim** (the card on MUSA-1, 2026-12-10, 04:40 UTC):

> это тоже уже разбирали - если начало за пределами видимой области сообщений - это ворнинг и игнор.

The team's translation, not his words: "This has been discussed too — if the beginning is outside the visible area of messages, it is a warning and ignore."

## Answers to the owner gate (O46, 2026-12-10)

When the rulings update of MUSA-15 stood in review, its approval left five readings to the task setter — readings the team had taken of the answers above, each written in the contract and marked as the team's, none his words. The task setter put them to the owner on a question card on MUSA-18, the owner gate: «Owner: five readings your answers of 2026-12-10 leave open». He answered in the card on 2026-12-10 (12:29 UTC); the board's summary on the card reads «The owner's answer to all five, his words verbatim (relayed by the board)». The card's questions are the team's wording, copied as the team wrote them, each with the help text it carried; his answer is his own text as the card recorded it, copied unchanged, typos included — one text, given under each of the five questions. The number the answer gets is the board's, as its summary gives it.

**The team put the question** (the card on MUSA-18, 2026-12-10):

> The engine is built with your rulings O37–O44. Five points where the team had to choose a reading are put to you here; each is a principle, not a case check. A question left blank keeps the team's reading.

The card's own introduction:

> Five readings the team took of your answers of 2026-12-10 (O37–O44). Each is a principle, not a case check; answer in one line, in your own words. A question left blank keeps the team's reading it describes.

### O46 — the five open readings stand as built (2026-12-10)

Recorded here on 2026-12-10 by the later run, from the card on MUSA-18; the frozen branch's `hermes/ORACLE.md` stops at O28. Label(s) in the run: the card's five questions `first_met_edit`, `delete_reach`, `delete_open_position`, `no_level_warning` and `last_take_two_active`.

**The team put the question** (the card on MUSA-18, 2026-12-10) — the five questions as the card carried them, in its order:

**1 · An edit the engine meets first** (`first_met_edit`)

> You ruled (O39): an edit is acted on by the corrected text, and there is a warning log. When the engine starts live after a message was posted and the first thing it receives is already the edited text — it never saw the first version, so there is nothing to undo — it books the corrected text and logs no warning. Is that right, or should that case be in the warning log too?

The card's help text, the team's wording: Today: no warning. A run started at 10:00 meets a message of 09:50 that was edited at 09:55 to «закрыл 1/2 позы»: it books 1/2 and logs nothing. The other reading books 1/2 and logs the warning as well. The team's reading: no warning.

**2 · Which pendings a deleted message withdraws** (`delete_reach`)

> You ruled (O40): a pending that has not yet executed is the position's blueprint, and it is withdrawn when the message is deleted. Does a deleted message withdraw every pending the deal still holds, whatever the deleted message said — so a deleted «снял отложку» withdraws also the pending that was still standing, and a deleted stop withdraws the announce's unfilled pending — or only the pending that the deleted message itself placed?

The card's help text, the team's wording: Today: every pending of every deal the deleted message fed is withdrawn, whatever the message said. The other reading: only what the deleted message placed; a deleted message that placed nothing is logged and nothing else happens. The team's reading: every pending is withdrawn, whatever the deleted message said.

**3 · A delete that closes an open position** (`delete_open_position`)

> A deleted message of a deal that already holds an open position and still an unfilled pending — a second zone not filled: the position closes (your O29). What happens to the unfilled pending, the blueprint? Is it withdrawn with the message too (your O40), or does it stay?

The card's help text, the team's wording: Today: the pending stays, as after any final close. The other reading, by your words for O40 — «это блюпринт позиции»: it is withdrawn with the message. The team's reading: the pending stays.

**4 · A chart that gives no level** (`no_level_warning`)

> You ruled (O43): a chart of an unknown grammar is a warning. When a chart is read and gives no level, should the warning stand for every such record — an announce, an entry change, an add, a fill, a take-plan change, and an announce whose panel cannot be told apart because several announces share one chart — or only for some? Which?

The card's help text, the team's wording: Today: the warning for every entry change and every announce whose chart gives it no level, a panel shared by several announces included; no warning for an add, a fill or a take-plan change over such a chart — the record stays unresolved and is not logged. The team's reading: the warning for announces and entry changes only.

**5 · «последний тейк» with two takes still active** (`last_take_two_active`)

> A hand close that says «последний тейк закрыл вручную» while two takes are still active: «последний» cannot name one of two. Which is right: the close cancels the plan's last take's level, or it cancels no take level (today's reading)?

The card's help text, the team's wording: Your O9: «первый тейк закрыл вручную» takes that one take by hand and cancels its level. Your O38: a partial close by hand that says nothing about the remaining takes leaves them standing. With one take left, «последний тейк» names it. The team's reading: the close is at market and cancels no take level.

**Rests on** the export messages and the synthetic cases each reading concerns; the answer itself is a principle, and he checked no case (N2):

- `first_met_edit` — no export message: the export is a snapshot and holds no edit as a second revision (OBS-2, as O39). The reading is pinned at the live loop over the scripted transport and on the engine, on synthetic revisions.
- `delete_reach` — messages 8700 — its pending re-placed by the change 8701, on which no tombstone falls — and 8716 of the export: the tombstones the corpus's `delete-pendings-8700` and `delete-no-open-8716` feed over them; and two synthetic shapes of the engine's test, a deleted cancel of one of two pendings and a deleted stop set before the fill.
- `delete_open_position` — message 8704 of the export: the tombstone the corpus's `delete-open-8704` feeds over it, the close half of the reading. The unfilled pending beside the open position has no export instance; it is pinned on a synthetic shape of the engine's test.
- `no_level_warning` — messages 8795 and 8833 of the export: the announce over a chart of another grammar (the corpus's `announce-s-lines-8795`) and the three announces that share one chart (`shorts-8833`). An entry change without its chart, and an add, a fill or a take-plan change over such a chart, have no export instance — the plan changes 8916, 8948 and 9007 are left unresolved and unlogged too, but over candidates the chart shows and the engine leaves unpicked (`candidates_not_picked`), not over a chart that gives no level — and are pinned on synthetic charts in the profile's tests.
- `last_take_two_active` — messages 8776, 8947 and 8951 of the export: 8776's «первый тейк закрыл вручную» (O9) and 8951's «последний тейк» naming the one take 8947 left standing (O38). The shape with two takes still active has no export instance; it is pinned on 8753's plan of two takes under the words of 8776 changed to «последний тейк закрыл вручную».

**The owner's answer, verbatim** (the card on MUSA-18, 2026-12-10, 12:29 UTC) — one text, given under each of the five questions:

> пусть остаётся как есть или сам реши.

The team's translation, not his words: "Let it stay as it is, or decide yourself."

**The team's decision — the team's, not his words.** He offered two branches: leave as is, or the team decides. The team takes the first: each reading stays as the help text's «Today» describes it above, and nothing in the engine changes. What stands is therefore the team's reading under O46 — marked `derived` with `ruling:O46` wherever a mark exists — and none of it is his ruling:

1. A revision the live loop meets first is the message itself: the corrected text is applied as a message's, nothing is withdrawn and nothing is logged (OBS-2).
2. A deleted message withdraws every pending of every deal it fed, whatever the deleted message said (LEDGER-14).
3. A delete that closes an open position leaves the deal's unfilled pendings standing, as any final close does (LEDGER-14).
4. The warning stands for every entry change and every announce whose read chart gives it no level — a panel shared by several announces included — and for no add, fill or take-plan change over such a chart: that record stays unresolved and unlogged (UNC-7, RES-8).
5. «последний тейк закрыл вручную» with two takes still active closes at market and cancels no take level; with one take left, it names that one (FACT-5, RES-4).

**A decision taken since, under the answer's second branch** (the task setter, on the review of MUSA-19 — MUSA-20, 2026-12-10; the team's, not his words). Reading 5's record as built closes nothing: no take of the plan matches the message, so its share stays unresolved. The task setter decided that record is logged as important — a close the engine cannot size does not pass silently (RES-8; FACT-5) — and the reading itself stands as built. The contract states it in FACT-5 and RES-8, marked `derived` with `ruling:O46`; no expected result names it.

The contract states each where its rule lives. The corpus is unchanged: O46 names no expected result.

## Answers no ruling captured

These are questions Hermes put that the owner answered, and the run recorded the answer elsewhere or not at all. They are numbered `N1`.. so that they do not collide with the rulings.

### N1 — the OCR provider

Hermes listed two decisions it needed from him; the first is the OCR and extraction provider, paid or local. The run recorded his answer as a standing constraint in its coordination files, not as a ruling. His answer to the second decision, the live adapter, is not in this exchange.

**Hermes** (chat message 693886, 29 November 2026, 18:38:05, the point):

> 3. Два решения от тебя: OCR/extraction-провайдер (платный vision API или локальный — влияет на бюджет и воспроизводимость) и нужен ли live-Telegram-адаптер в этом срезе (токен бота + channel id).

**The owner, verbatim** (chat message 693891, 29 November 2026, 18:57:59, first paragraph):

> ocr - должен полностью на питоне работать внутри сервиса, который мы сделаем.

### N2 — the owner's expected results

Hermes asked for his expected results and, when he did not understand, explained why they must come from him and not from its own tests; he agreed.

**Hermes** (chat message 693890, 29 November 2026, 18:51:43, the last paragraph):

> И напомню про вторую половину фазы 1: к корпусу мне в итоге нужны твои ожидаемые результаты по выбранным сообщениям (сигнал/не-сигнал и какой) — их можно тоже текстом сюда, когда дойдём.

**The owner, verbatim** (chat message 693891, 29 November 2026, 18:57:59, last line):

> По ожидаемым результатом - не понял, что ты имеешь ввиду, поясни

**Hermes** (chat message 693894, 29 November 2026, 18:59:26, the explanation):

> Про «ожидаемые результаты» — поясняю на пальцах.
>
> Движок будет превращать сообщения канала в сигналы. Вопрос: как узнать, что он превратил правильно? Если правильный ответ выводит мой же код и мой же тест — это сам себе экзамен: я закодирую своё понимание грамматики канала, и если я её понял неверно, тест этого никогда не покажет — ошибка будет и в коде, и в «правильном ответе».
>
> Поэтому нужна третья сторона — ты. Схема простая:
>
> 1. Из корпуса я выбираю ограниченный набор примеров (пара десятков сообщений: тексты + картинки, с правками и без)
> 2. Раскладываю их перед тобой: вот сообщение, вот чарт — что должен выдать движок? Например: «вход лимитом 2400, доля 1/3 от объёма, второй тейк на 2500 закрывает половину исходной позиции» — или «сигнала нет», или «уровень на картинке не читается однозначно — движок обязан оставить неопределённость»
> 3. Твои ответы становятся эталоном. Приёмка фазы 8 — движок совпал с твоими ответами, а не с моими тестами
>
> Это не额外 бюрократия — это ровно то, что тестлаб сам называет «independently curated expectations», и фаза 1 продуктового роадмапа («agree a bounded set of examples with independently accepted results or explicit uncertainty»). Мои тесты останутся — но как регрессия, не как приёмка.

**The owner, verbatim** (chat message 693895, 29 November 2026, 19:03:40, the second sentence):

> Про третью сторону - понял, так и сделаем, я подтвержу и расскажу какой сигнал как интерпретировать.

**The resolution (2026-12-09).** The corpus the later run built — 87 cases pinning 94 export messages to expected results derived from the rulings and the pinned rules — was put to him on the acceptance card on MUSA-10 («1 · Expected results»: «Do you accept the 87 proposed cases as pinned at 865b34d, the six unsettled readings below included?»), with the six unsettled readings listed on the card and a field for corrections. His answer, verbatim (the card on MUSA-10, 2026-12-09, 11:42 UTC):

> проверять не буду, эталона нет; принимай на своих кейсах как есть и пометь в приёмке, какие выведены

The team's translation, not his words: "I will not check it; there is no reference standard. Accept it on your own cases as they are, and mark in the acceptance which ones are derived." The corrections field stayed empty: no case is corrected. The corpus is therefore accepted as proposed, without an individual check against a reference of his own — he has none — and the acceptance marks which expected results are derived (the `provenance` of every expected result in the corpus). The verdict on the built product is a separate matter: it was never given (N3).

### N3 — the final verdict

On 2 December Hermes listed what the gate needed from him: the final verdict, and the MTProto relay as an optional step. He pasted the first item back; his answer on the relay is under O28. The verdict was never given (see the last section).

**The owner pasted** (chat message 694770, 2 December 2026, 22:23:30, first passage):

> 1. Финальный вердикт — подтвердить собранное поведение, и миссия закрывается точкой в репо (O27: продукт = этот репо, драйвер напишет FINAL-REPORT и уберёт конвейер)

**The owner's answer, verbatim:**

> это наверное после мтпрото сделаем.

### N4 — the live-smoke path (2026-12-09)

On the same acceptance card (MUSA-10, «3 · Live smoke credentials») the team asked whether he would supply test credentials for the MTProto relay he had chosen in O28. His answer settles how the live smoke runs, not a reading rule, so it is numbered here and not as a ruling.

**The team put the question** (the card on MUSA-10, 2026-12-09):

> For the live smoke of Phase 7, the MTProto relay you chose in O28: will you supply test credentials?

**The owner's answer, verbatim** (the card on MUSA-10, 2026-12-09, 11:42 UTC):

> No MTProto credentials. The live smoke runs through the test bot @mozart_analyst_2_bot in «Mozart Analyst Test», as for the other builds: the bot token is the Paperclip secret, posts reach the bot from that channel.

### N5 — the live smoke's token (2026-12-10)

On the closing card (MUSA-1, «9 · The live smoke») the team asked how the live smoke of Phase 7 would proceed: it had not run, no bot token reaching the agents' environment. The answer is the board's own — the card's answer field holds the board's words, not the owner's — and it settles how the smoke runs, not a reading rule, so it is numbered here beside N4 and not as a ruling.

**The team put the question** (the card on MUSA-1, 2026-12-10):

> The live smoke through @mozart_analyst_2_bot in «Mozart Analyst Test» has not run: no bot token reaches the agent's environment. It runs once the token is bound to Angmar's environment as ANALYST_TELEGRAM_BOT_TOKEN, the channel set as the README's live-smoke procedure describes. How do you want to proceed?

**The board's answer, verbatim** (the card on MUSA-1, 2026-12-10, 04:40 UTC):

> The board binds the bot token and the channel to the agents' environment, as for the first build, and says on MUSA-1 when they are in place; then the team runs the smoke and appends the evidence to docs/live-smoke.md.

The board wrote on MUSA-1 on 2026-12-10 (05:05 UTC) that the token (`ANALYST_TELEGRAM_BOT_TOKEN`, the test bot) and the channel (`ANALYST_CHANNEL_ID`, «Mozart Analyst Test») are in each agent's environment. The smoke itself is its own task; its evidence goes to `docs/live-smoke.md`.

## A question put to the owner that he did not answer (the count reading)

The acceptance brief put one more item with the sub-rulings above: how `chart_doubt_count` is read. He pasted it into the same message as O27 and asked for an explanation. Hermes explained; his next message is about something else. The run's final brief closes the item as «CLOSED by O27 («020 landed»)», which O27 does not say.

**The owner pasted** (chat message 694368, 30 November 2026, 22:56:02, second part):

> - O20 count reading (spec 020; task 020 LANDED e50a6c2). chart_doubt_count: N
>   = the count of chart-doubt flag occurrences on the fact that
>   produced the event. Landed data (new --charts pin b1e8eac6…,
>   2026-11-30 15:23): the 72 doubt events now carry the note —
>   chart_doubt_count: 1 on each, sum N=72, inserted last of the doubt
>   block, never in wire_notes; one event ← one fact, the profile
>   dedups per fact, so N=1 on all 72 (61 messages) in this corpus —
>   task 018's zone arbitration resolved the two size-kind ambiguities
>   (8779/8804), which is why this is 72/61 now, not the 74/62 measured
>   pre-018; the 87-vs-50 gap you saw pre-ruling is the negation
>   filter (37 negated «без бу» stop_set facts never emit — exactly
>   O19's surface), not a fold. The count is general-case honesty: a
>   fact CAN carry several distinct flags, and then N is the true fold
>   count. If you read N differently at acceptance, it is a one-line
>   change with the same blast radius. Manager: keep as pinned.

**The owner, verbatim:**

> тут про что, объясни.

**Hermes** (chat message 694372, 30 November 2026, 22:56:45):

> Теперь про O20 и его счётчик — на пальцах:
>
> Что такое chart_doubt_count: N. По твоему O20: свёртка сомнений на событии остаётся (одна заметка, чистый провод), но заметка несёт число N — сколько флагов chart-doubt сидело на факте, который породил это событие. Свёртка честная: «за одной заметкой стоит вот столько».
>
> Что легло в данные (новый --charts-пин b1e8eac6): 72 события несут chart_doubt_count: 1 (на 61 сообщении). Все — единицы, и вот почему: профиль ставит один флаг сомнения на факт, и каждое из этих событий происходит ровно из одного помеченного факта. N>1 физически не встречается в этом корпусе — но счётчик построен на общий случай: если когда-нибудь один факт понесёт несколько разных сомнений (уровень на чарте + неясный тикер + ещё что), N покажет истинное число, а не молчаливую единицу.
>
> Два сдвига чисел, чтобы ты не ловил их как странность:
> - 74 → 72: до задачи 018 сомнительных событий было 74 на 62 сообщениях; твой O18 (чарт арбитрует зоны) разрешил две неоднозначности размера (8779/8804 — голубые зоны) — их флаги упали. Население сомнений честно ужалось
> - 87 фактов против ~50 событий (загадка из старого пункта 8): это не свёртка-дедуп. Это фильтр негации: 37 фактов stop_set с «без бу» вообще не эмитятся в события — они живут на уровне фактов и ledger'а, ровно как O19 и предписывает (подавленный авто-BU — поверхность расхождения, не событие провода). 87 − 37 = 50. Вот и вся «магия»
>
> Рекомендация менеджера (и моя): оставить как запинено. Если при приёмке ты прочтёшь N иначе — например, захочешь считать факты, питающие событие, а не флаги на одном факте — это однострочная правка с тем же blast radius, ничего не ломает.
>
> Итог по конвейеру: 020 приземлено (e50a6c2), остались фиксы O22/O23/O24 → tallies → смоук → вердикт = МИССИЯ ЗАВЕРШЕНА, продукт — этот репо (драйвер по протоколу сам уберёт себя и напишет финальный отчёт).

**The owner's next message, verbatim** (chat message 694385, 30 November 2026, 23:04:03):

> го тогда? Доделываем?

## Questions that stayed open when the run closed

Copied from the run's closing owner-gate file (`hermes/OWNER-GATE.md` at commit 911f9e7), section "Still owner-gated". It has no answer in the chat. On 2 December he deferred the verdict: see N3. The gate's first item, the delete-semantics ruling, was ruled on 2026-12-09 (O29) and is no longer open.

> 2. **The final verdict** on the whole build (`hermes/ACCEPTANCE.md`
>    is the one-page brief; the oracle is ORACLE.md O1–O28). The
>    mission closed at the owner's word without it.

## Example observations cited by the questions

The questions of Q1–Q13 cite example observations by `E`-number. The numbers come from the agents' example set, which is not kept here; each stands for one message of the export.

| Example | Message |
|---|---|
| E02 | 8742 |
| E04 | 8720 |
| E06 | 8808 |
| E07 | 8833 |
| E14 | 9277 |
| E15 | 9025 |
| E18 | 9087 |
| E20 | 8776 |
| E28 | 9165 |
| E32 | 8701 |
| E35 | 8804 |
| E36 | 8779 |
| E37 | 9015 |
| E38 | 8757 |
| E39 | 8793 |
| E40 | 8948 |
| E41 | 8703 |
| E48 | 9280 |
| E49 | 8722 |
| E50 | 8787 |
| E51 | 9284 |

