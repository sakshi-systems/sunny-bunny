# Phase 3 — Resolve the common temporal deal engine

## Gate

Phase 1: the interpreted-fact input and the result contract. The engine is source-independent, so it needs neither Phase 2 nor any profile.

## Problem today

No domain code exists. [ARCHITECTURE](../../ARCHITECTURE.md) binds it already: "The rule" and "Dependency Rules" keep the domain free of Telegram HTML, vendor SDKs and wire models, and "Anti-Patterns" forbids both a channel-name switch in the engine and a stored history of emitted signals. Live and export input must mean the same thing ("Key Principles", item 2); deal context in live processing is transient, and historical reconstruction reads earlier observations in original order.

## Contracts the phase rests on

- The engine relates prior deal context to market and deferred entries, level changes, cancellations, stops, partial takes and final exits, and yields the Phase 1 result or no signal. The roadmap fixes silent-result checks at this phase, with channel grammar, chart colors and OCR outside the lifecycle.
- The engine never looks ahead. The owner's ruling is quoted below.
- A tag can return after its deal closed; the ledger accumulates under the reused tag.
- A signal for an already-closed position is emitted and annotated, never suppressed.
- Cancelling pendings cancels the blueprints.
- Every ruling here cites its `###` heading in the case set (Phase 1 pinned decision (a)).
- Edits and deletes yield no signal and are not processed ([Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes)); the engine revises no earlier result.

## Owner's words that are the reason

No look-ahead, and the product reflects the channel without conforming to the broker:

Owner, `### O26 — deals whose stop arrives after the placement (2026-11-30, Q19)`:

> да, это поверхность адаптера, не движка канала. Мы должны выдавать то, что канал просит, без попыток соответствовать требованию брокера. Но в темпоральном движке - заглядывать в будущее нельзя.. Почему вообще такой вопрос возник? Кор драйвит временем и мы выдаём сигнал, если он появился в этом отрезке времени.. Как мы вообще можем заглянуть в будущее ? Или я чего то не понял?

A reused tag, and the size of the exit:

Owner, `### O14 — exit percent 2.4 in message 8936 (2026-11-30)`:

> 📌 BTC / USDT - 1D
>
> Новая отложка на 3 СП по голубым линиям, без тейка
>
> #btc_l_23
>
> —-
> вот с этого сообщения всё началось. Возможно у тебя в срезе этого сообщения нет? Но эта вся серия сообщений - очень странная. Сначала вход на 3сп по голубым линиям - то есть по 1.5 на каждой линии, так что ли? Потом расставили ещё 2 уровня входа жёлтыми линиями и тоже 3сп написано, это уже 6сп учавствуют в сделке? Одна из этих жёлтых линий добора - сработала и "закрываю 80% позы" срабатывает по маркету по текущей цене.
> Тут , если отбросить странное формирование позиции, я тоже склоняюсь к выбору  (в) .

Owner, `### O14 — exit percent 2.4 in message 8936 (2026-11-30)`:

> 80% от всей позиции. Сумма сп = 6.

Zero exits and automatic breakeven:

Owner, `### O15 — «вышла в ноль» (2026-11-30, point 2)`:

> это обычно значит - сработал БУ - zero loss.  Если стоп был переставлен на точку входа - это срабатывает само по идее и от апи ни какого действия не требуется. А бу всегда выставляется автоматически после первого тэйка, если в канале не сказано другого "тэйк без бу пока что" типа такого там сообщения встречаются.

Redundant closes:

Owner, `### O16 — redundant closes (2026-11-30, point 4)`:

> ты правильно это сообщение прочитал, к моменту сообщения - сделка уже полностью закрыта. по тэйкам и zeroloss. Но движком такое парсить наверное сложно, и в таком случае - не проблема отправить дополнительный сигнал на закрытие, тк если позиция уже закрыта - будет просто ошибка, что нечего закрывать. Как считаешь лучше такое обрабатывать?

Owner, `### O16 — redundant closes (2026-11-30, point 4)`:

> да

A pending is a blueprint and is cancelled as one:

Owner, `### O22 — cancel of a pending that never activated (2026-11-30, Q15)`:

> отложка - это лимитный ордер. Ещё не позиция, но он уже существует, как blueprint сделки. "вот эти 2 лимитки снял" - движку это сложно распарсить как отмену , да?  Ведь по сути это отмена лимиток, не вижу, что тут должно повиснуть?

Owner, `### O23 — bulk pending cancels (2026-11-30, Q16)`:

> предыдущий вывод даёт ответ и на этот вопрос - все блюпринты снимаются.

Bulk exits resolve to the latest states:

Owner, `### O7 — Bulk exits`:

> массовый выход - да, по последним состояниям. «откупаю все это обратно» - это выпадает из стандартного набора сообщений, которые мы парсим, такие инструкции игнорятся с указанием что данное сообщение не было обработано.

Equal shares of the position, and a split take:

Owner, `### O13 — «выставил 2 равных тейка» on a split (2026-11-29, Q13)`:

> при любом нестандартном тексте - все тэйки берут равные доли от позиции. В данном случае "выставил 2 равных тейка" - два тэйка с равными долями.

Owner, `### O13a — «разделил тейк пополам» (owner, 2026-11-29 evening)`:

> Рядом с тем сообщением, про которое ты спросил, есть и другое:
> #xrp_l_16 - разделил тейк пополам
>
> В данном случае происходит изменение уже установленного тэйка на два других. В этом случае это по 1/2 от размера того тэйка, который делится.
