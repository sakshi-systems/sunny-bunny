# Phase 4 — Interpret the first channel's text

## Gate

Phase 1's interpreted-fact contract and the vocabulary rulings; Phase 3's engine is the consumer. The profile is the first implementation of `ChannelProfileProtocol` ([ARCHITECTURE](../../ARCHITECTURE.md) "What varies"); a later channel supplies its own profile and the engine stays unchanged.

## Problem today

No profile code exists. The channel's text surface is visible in [the sample export](../../../reference/telegram-signals/ChatExport_2026-11-02_sample/) and defined by the owner's rulings, not by any doc: [Telegram signals](../../../docs/workloads/telegram-signals.md) ("First channel chart grammar") governs only the chart colors. The header form of an announcement (a pin, the ticker and the timeframe) and the deal tag `#<ticker>_<l|s>_<n>` are read from the export; the timeframe feeds the candle-close stop rule of the grammar.

## Contracts the phase rests on

- The profile yields the same interpreted-fact contract for text that Phase 5 yields for images. Unresolved image evidence stays explicit in the fact for Phase 5.
- Text that the standard vocabulary does not parse is ignored with a mark that the message is not processed; the mark's form is Phase 1's decision.
- The text rulings of Phases 1 and 3 apply here by citation: `### O12`, `### O17`, `### O4` (Phase 1 note), and `### O13`, `### O13a`, `### O14`, `### O15`, `### O16`, `### O22`, `### O7`, `### O26` (Phase 3 note). Chart-side rulings (`### O8`, `### O18`, `### O24`) belong to Phase 5.
- A message can carry several deal tags: 8803 carries `#link_l_11`, `#zec_l_10` and `#trx_l_9`.
- The docs step declares the home of a channel profile's implementation before the decomposition, since [ARCHITECTURE](../../ARCHITECTURE.md) "Folder Structure" names none; the architecture head is called there.
- A `take-level change` replaces all of the deal's takes, and the profile holds no deal state, so dividing one of two held takes would drop the other. The deepening decides whether the profile names the divided take, for example by its chart price, so that the engine replaces only that one. Until then this is a known limit, and no case exercises it.

## Owner's words that are the reason

Tickers:

Owner, `### O1 — Tickers`:

> это сообщение "📌 H / USDT - 4H
>
> С текущих, но это рисковая сделка
>
> #h_l_1"
> тикер H действительно существует, почему это ломает маппинг таблицу? Сингл и дабл тикеры - существуют

Shares:

Owner, `### O2 — Shares`:

> да, это всегда 1/3 .

Breakeven and its negation:

Owner, `### O3 — БУ and negation scope`:

> БУ - это zero loss, когда стоп лосс передвигается на точку входа. Когда сообщение "без бу" - это значит тэйк надо сделать сейчас, но стоплосс в безубыток не двигается.
> Без тэйка - выставляется только вход, а тэйк будет объявлен позже.
> Выставил 2 равных тэйка - означает что на двух уровнях были выставлены тэйки на равные 1/2 позиции. На картинке в этом сообщении видно, на каких ценах должны быть тэйки.
> «Стоп в БУ пока что НЕ» - значит тэйк сделан, но стоплосс в БУ не двигается.

Vocabulary outside the sample:

Owner, `### O4 — Vocabulary absent from the sample`:

> СЛ - стоп лосс. ГП - гарантированный профит, то же что БУ. На всю малину - стандартная позиция СП. Остальные случаи - если не парсятся стандартным словарём надо игнорировать с пометкой, что сообщение не обработано.

Long and short, and ignored remarks:

Owner, `### O5 — Hedge semantics`:

> _l_ - лонг позиция _s_ - шорт позиция, обычно это в тэге сообщения. Если в сообщении говорится лишнее - "возможно захэджируюсь" - это игнорируется. Парсим стандартные сообщения, которые повторяются и не выпадают из нормального отклонения.

The first take closed by hand:

Owner, `### O9 — «первый тейк закрыл вручную»`:

> это означает, что цена следующего тэйк профита была отменена и вместо неё был выполнен тэйк по маркету.

Mid-term longs are accompanying information:

Owner, `### O10 — «среднесрочные лонги»`:

> среднесрочные лонги - это сопутствующая информация, которая не несёт информации для движка. Для движка важно знать тикер и цены из скриншота прикреплённого к сообщению.

Voice messages are never a trigger:

Owner, `### O11 — Voice messages`:

> звуковые сообщения не являются триггером для входа в данном тг канале. Это сопутствующая информация, которую мы игнорируем.

The trader as subject («я вышел в ноль»), and the distinction the owner accepts:

Owner, `### O21 — «вышла в ноль» and «я вышел в ноль» (2026-11-30, point 9 / Q14)`:

> когда "я вышел, закрыл в ноль, микро убыток"  - это означает - закрыть маркет ордером по текущей цене.

Owner, `### O21 — «вышла в ноль» and «я вышел в ноль» (2026-11-30, point 9 / Q14)`:

> да, выглядит логично. Это уже на живых сделках надо будет проверять. Или на бэктэсте смотреть на сколько валидно всё срабатывает.
