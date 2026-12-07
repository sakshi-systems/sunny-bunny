# Phase 4 — Interpret the first channel's text

## Gate

Phase 1's interpreted-fact contract and the vocabulary rulings; Phase 3's engine is the consumer. The profile is the first implementation of `ChannelProfileProtocol` ([ARCHITECTURE](../../ARCHITECTURE.md) "What varies"); a later channel supplies its own profile and the engine stays unchanged.

## Problem today

No profile code exists, and `ports/` holds the source port only: `ChannelProfileProtocol` is named by [ARCHITECTURE](../../ARCHITECTURE.md) "What varies" and is not declared. The engine, the fact types and the result types exist: `Fact` with its three references in `domain/channel/facts.py`, `DealEngine` in `domain/channel/engine.py`, and `Result`, `Outcome` and the reason categories in `domain/signals/results.py`. Edit and delete are never the profile's: the flow produces those outcomes ([Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes)).

The channel's text surface is [the sample export](../../../reference/telegram-signals/ChatExport_2026-11-02_sample/) and the owner's rulings. [Telegram signals](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) ("First channel text grammar") governs the announcement header (a pin, the ticker against USDT and the timeframe), the words «Отложка» and «С текущих», the vocabulary and the remarks the profile ignores; [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning) (Stops) governs the stop rules the timeframe feeds. The deal tag `#<ticker>_<l|s>_<n>` is read from the export. The grammar's closed phrase table gives each wording its fact ([First channel text grammar](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar)); "Settled in the docs step" lists where each rule stands. The engine's pending change reports no stop where the fact states none, and the docs now have it report the stop its deal holds.

## The shape the phase needs

- The change is additive: a profile Protocol in `ports/` and the first profile as a new package under `profiles/`. No existing code needs preparation except the engine's pending change, which reports the held stop of a change that states none ([Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning), Changes and cancels).
- The profile is stateless and deterministic, a pure `interpret(observation)` over one observation, with no LLM, no provider port and no deal state. A reply or a bulk selector is stated for the engine to resolve ([Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts)).
- It returns the facts of the observation in the order the message mentions them, or one `Outcome` without a signal. The flow that merges a profile's outcome with the engine's step output is built at [Phase 6](06-complete-the-local-message-to-result-path.md).
- The bound: the vocabulary is a closed phrase table whose source is the wordings that repeat in the export, the owner's criterion of a standard message (O5): a wording that occurs in at least two messages of the export is a row, and the case-set wordings stay. Every row is a whole wording, and in a message that matches an action row every clause of every line is accounted for by a row's wording, a listed remark or symbols only; any other clause makes the message `outside the vocabulary` (O4, O7), tagged or not. Text matching no row yields no fact, and commentary comes only from its closed rows ([First channel text grammar](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar), Reading the table, Accounting; [Result contract](../../../docs/workloads/telegram-signals.md#result-contract), Marks). The export's other messages get whatever the table gives.
- A text-only fact carries the elements the image supplies as explicit gaps and no placeholder levels; Phase 5 supplies them. A deferred entry with no levels leaves a deal with no pending, so a later cancel closes nothing and the deal stays open. A text-only run therefore does not reproduce the case set's deal lifecycle, which Phases 5 and 6 complete.
- The profile's checks compare facts, not engine results: for each case message, the text-settled elements its result implies, where an element the fact states must agree with the case and an element the fact leaves as a gap is skipped ([the profile port's task](0019-declare-the-profile-port-and-yield-the-outcomes.md), *Checks of the profile*, and [the oracle's task](0020-project-the-case-set-and-the-tables-citations-into-checks.md), *Comparison*), and for each export message a row cites in the table's Messages column, the elements that row's wording states. The export-cited check is per row, at the reading layer before the accounting, and not per message: a cited message can hold another clause the accounting leaves unaccounted, and is then not processed whole. The case set applies end to end at Phase 6.

## Contracts the phase rests on

- The profile yields the same interpreted-fact contract for text that Phase 5 yields for images. Unresolved image evidence stays explicit in the fact for Phase 5.
- A message the profile gives no fact is an `Outcome` of kind `no signal` or `not processed` with one reason category ([Result contract](../../../docs/workloads/telegram-signals.md#result-contract), Marks); whoever finds the cause produces it, and the profile every one whose cause is grammar. The categories `edit` and `delete` are never the profile's: the flow produces those outcomes ([Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes)).
- `ChannelProfileProtocol.interpret` takes a `MessageObservation`, not the `Observation` alias, so that Phase 7's widening never hands a profile an edit or a delete; it returns the facts of one observation or one `Outcome`. The Protocol lives in `ports/` and the implementation under `profiles/`; what a profile may import is [ARCHITECTURE](../../ARCHITECTURE.md) "Dependency Rules".
- The text rulings of Phases 1 and 3 apply here by citation: `### O12`, `### O17`, `### O4` (Phase 1 note), and `### O13`, `### O13a`, `### O14`, `### O15`, `### O16`, `### O22`, `### O7`, `### O26` (Phase 3 note), and `### O1`, `### O2`, `### O3`, `### O5`, `### O9`, `### O10`, `### O11`, `### O21` (quoted below) and `### O23`. Chart-side rulings (`### O8`, `### O18`, `### O24`) belong to Phase 5.
- A message can carry several deal tags: 8803 carries `#link_l_11`, `#zec_l_10` and `#trx_l_9`.

## Settled in the docs step

The docs step settled the questions this phase's decomposition reads. Each rule stands at its home:

1. The closed phrase table and its aliases: [First channel text grammar](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar).
2. The closed list of image-sourced gaps a text-only fact states, the live takes a take-level change states, and the ticker's one form: [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts).
3. The stop-less change reports the held stop: [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning) (Changes and cancels). The engine change, `_change` reporting the ledger's held stop with the stop uncertainty when it is `none`, is part of Phase 4's first engine task, with item 8.
4. A remark inside an action message, and the outcomes told apart (commentary, outside the vocabulary and the companion label): [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) (Marks).
5. The outcomes of an edit and a delete: [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes).
6. The profile's home and what it imports: [ARCHITECTURE](../../ARCHITECTURE.md) "Folder Structure" and "Dependency Rules".
7. Messages in no case file (a reply that corrects a bulk selector, a video, a file or a poll, a multi-tag layout beyond 8833 and 8803) take whatever the table gives: [First channel text grammar](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar).
8. The reason category `hedging remark` is cut: `ReasonCategory` in `src/analyst/domain/signals/results.py` drops `"hedging remark"`, and this is part of Phase 4's first engine task. Where O5's purpose lives now: [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) (Marks).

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
