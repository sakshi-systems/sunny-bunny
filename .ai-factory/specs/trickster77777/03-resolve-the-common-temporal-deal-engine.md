# Phase 3 — Resolve the common temporal deal engine

## Gate

Phase 1 gives the interpreted-fact input and the result contract; Phase 2 has landed. The engine consumes facts, not observations, and touches no Phase 2 type except to carry the source, message id and time the observation gives. It needs no profile.

## Problem today

Domain code exists for observations only: `domain/channel/` holds the Phase 2 observation types, and `ports/` holds the source port. There is no `domain/signals/`, no profile port, no `app/`, and no fact type, result type or engine. [ARCHITECTURE](../../ARCHITECTURE.md) binds the engine already: "The rule" and "Dependency Rules" keep the domain free of Telegram HTML, vendor SDKs and wire models, and "Anti-Patterns" forbids both a channel-name switch in the engine and a stored history of emitted signals. Live and export input must mean the same thing ("Key Principles", item 2); deal context in live processing is transient, and historical reconstruction reads earlier observations in original order.

## The shape the phase needs

- The change is additive. It adds the fact type, the result type and the engine as new modules, and no existing code needs preparation.
- The engine is stateful and incremental. One step takes the facts of one observation and returns its results. Replay feeds earlier facts back in through the same step, and no history of emitted signals is stored ([ARCHITECTURE](../../ARCHITECTURE.md) "Layer/Module Communication" and "Anti-Patterns").
- The temporal deal rules live in `domain/channel/` and the results in `domain/signals/` ([ARCHITECTURE](../../ARCHITECTURE.md) "Folder Structure"). The domain stays stdlib-only ("Dependency Rules").
- The engine takes the facts in the order given and does not re-sort them. The order of the observations is the flow's, built at [Phase 6](06-complete-the-local-message-to-result-path.md).

## Contracts the phase rests on

- The engine relates prior deal context to market and deferred entries, level changes, cancellations, stops, partial takes and final exits, and yields the Phase 1 result or no signal. The roadmap fixes silent-result checks at this phase, with channel grammar, chart colors and OCR outside the lifecycle.
- The engine never looks ahead. The owner's ruling is quoted below.
- A deal is keyed by the open deal of the same ticker and direction. An add-on posted under the tag of a closed deal joins that open deal, and the position is the sum of its steps under both tags ([Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Deal and position).
- A signal for an already-closed position is emitted and annotated, never suppressed.
- Cancelling pendings cancels the blueprints.
- Every ruling here cites its `###` heading in the case set (Phase 1 pinned decision (a)).
- `Observation` has one kind, so the engine never meets an edit or a delete in this phase. [The Phase 7 note](07-receive-live-telegram-observations.md) ("Contracts the phase rests on") widens `Observation`, and [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes) states what an edit and a delete yield. The engine revises no earlier result.

## Settled in the docs step

The docs step settled the gaps this phase's decomposition reads. Each rule stands at its home:

1. Who produces the "no signal" and "not processed" outcomes: [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) (Marks, Outcomes without a signal).
2. The untagged reply binding against a fact's deal identity: [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts).
3. Bulk statements: [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) for the bulk selector and [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) for the bulk result.
4. Who marks wire support: [Contract readiness](../../../docs/workloads/telegram-signals.md#contract-readiness).
5. The redundant-close annotation: [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) (Marks).
6. The action-class names: [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) (Closed values).
7. The numeric forms: the compared fields of the [case set](../../../docs/workloads/telegram-signals-case-set.md#what-a-case-records).
8. One result citing a source message: [Result contract](../../../docs/workloads/telegram-signals.md#result-contract).

Numeric types are a task-spec choice: `Decimal` for prices and sizes and `Fraction` for shares.

## Test shape

The [case set](../../../docs/workloads/telegram-signals-case-set.md#what-a-case-records) holds no fact-level input. The engine's checks hand-build facts from the [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) contract, each citing the `### O…` heading of [owner-answers](../../../reference/telegram-signals/owner-answers.md) that it pins (Phase 1 pinned decision (a)). The case set applies end to end at Phase 6 ([the Phase 6 note](06-complete-the-local-message-to-result-path.md), "Gate").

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
