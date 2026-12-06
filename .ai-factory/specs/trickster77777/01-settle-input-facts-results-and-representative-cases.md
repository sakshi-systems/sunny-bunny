# Phase 1 — Settle input facts, results and representative cases

Phase 1 writes the contracts and the oracle that every later phase consumes. It holds no code: its output is documentary, in the governing doc and in the reference folder.

## Gate

Nothing precedes it, and everything after it leans on it. Phases 3 and 4 consume the interpreted-fact contract, Phases 3 and 6 the result contract, Phase 6 applies the expected results as its local acceptance. The phase closes when the heads land the docs step and the case set; it is not decomposed and no orchestrator run executes it, because the implementer does not write the oracle it judges. The owner's held choice sets how questions close: answers come from [owner-answers](../../../reference/telegram-signals/owner-answers.md) and the repository docs; where neither answers, the team decides and records the decision in the docs.

## What is not yet as the docs say

- **Phase 1 holds its contracts and its case set.** The contracts, the grammar, the outcomes and the edits-and-deletes rule stand in [Telegram signals](../../../docs/workloads/telegram-signals.md), and the case set stands under `reference/telegram-signals/cases/` as [Telegram signals case set](../../../docs/workloads/telegram-signals-case-set.md) states it. The phase closes when the heads accept both.
- **The broker and core sources are unreachable from this checkout.** The links in "Source observations" and "Contract readiness" resolve to a sibling `tradeoxy` directory that is not present here. No wire snapshot is planned: "Contract readiness" marks the output against the incompatibilities it names, and the result contract starts from the broker forms the docs and owner-answers describe.
- **What a deletion means is unsettled at the owner.** The sample export carries no edit or delete marker (searching `messages*.html` for `edit` and `delet` finds nothing), so the sample cannot ground either. The product's answer is [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes), and the owner's own question stands as he left it:

Run's closing owner-gate file, `## Questions that stayed open when the run closed`:

> 1. **The delete-semantics ruling** (O28's own note): what a deleted
>    deal message MEANS for the engine. The relay reports deletions as
>    tombstones — the wire fact; the engine interprets nothing. No
>    ruling was given before the mission closed.

- **Two owner answers stop short.** The answer in `### O24 — how far the chart arbitrates level counts (2026-11-30, Q17)` breaks off mid-sentence, and the section "A question put to the owner that he did not answer (the count reading)" has no answer. [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) fixes the form of uncertainty without either.
- **The case set leaves open coverage.** Edits, deletes, the emission of a redundant close and an unreadable chart level have no case; [Coverage](../../../docs/workloads/telegram-signals-case-set.md#coverage) states why.
- **No doc fixes the layout of a case file.** The [case-set page](../../../docs/workloads/telegram-signals-case-set.md#what-a-case-records) states what a case holds, and the syntax belongs to the case files.

## The shape the phase needs

- The interpreted-fact contract and the result contract land as sections of [Telegram signals](../../../docs/workloads/telegram-signals.md). These sections are authored outside this note.
- The case set lands under `reference/telegram-signals/cases/`, one JSON file per case, beside the export and the owner's answers; [Telegram signals case set](../../../docs/workloads/telegram-signals-case-set.md) states what a case holds.
- No preparation of existing code is needed. `src/analyst` holds only the settings boundary, and the module tree in [ARCHITECTURE](../../ARCHITECTURE.md) ("Folder Structure") is unbuilt.
- Order inside the change: docs first, then the case set citing the docs sections and the owner rulings it rests on.
- Facts the sample supports and the rule that produces each: every message block of the export carries its own original time with a UTC offset in the `title` of its `date details` element; deals are the `ShowHashtag` links shaped `<ticker>_<l|s>_<n>`; message blocks are the `message default` blocks of `messages*.html`. Counts of these are measured fresh from the files, never written here.

## Pinned decisions (builder, for this phase)

- **(a) Independence of the oracle.** Every expected result cites the owner ruling it rests on. A result the team decided where no answer exists is marked as a team decision, and the decision is recorded in the docs. This keeps the oracle independent under the owner's automatic mode.
- **(b) The wire is a guide.** The tradeoxy sources are unreachable here. The result contract starts from the broker forms as `docs/` and owner-answers describe them. Per `### O25 — a multi-zone pending and the wire's one price slot (2026-11-30, Q18)` («Провод для нас - ориентир»), mismatches are marked, not resolved.
- **(c) Original times.** Original message times are carried as given; no interpolation.

## Open questions Phase 1 settles together

A «да» or «согласен» in owner-answers accepts a proposal quoted in the same entry; read the proposal before citing the ruling.

| # | Question | Owner-answers anchor, and where it is decided |
|---|----------|--------------------------------------|
| 1 | Shape of the interpreted-fact input | Decided in [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts). Semantics: `### O8 — Prices`, `### O10 — «среднесрочные лонги»` |
| 2 | Time of continuations | `### O6 — Continuation time` answers «acceptable»; pinned (c) governs: times as given |
| 3 | Entry change and cancel | `### O17 — entry resends and execution_type (2026-11-30, point 5)`, `### O22 — cancel of a pending that never activated (2026-11-30, Q15)`, `### O23 — bulk pending cancels (2026-11-30, Q16)` |
| 4 | Take shares | `### O2 — Shares` (first half), `### O13 — «выставил 2 равных тейка» on a split (2026-11-29, Q13)`, `### O13a — «разделил тейк пополам» (owner, 2026-11-29 evening)`, `### O9 — «первый тейк закрыл вручную»`. The second half of Q2, «половину остатка» (message 8948), is decided in [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning): a share keeps its stated base (team decision) |
| 5 | Breakeven and stops | `### O3 — БУ and negation scope`, `### O15 — «вышла в ноль» (2026-11-30, point 2)`, `### O19 — stop price 715.1 of message 9227 (2026-11-30, point 7)`. Stop kinds: channel message 9280, the channel's own rules post (a source observation), classes БУ as fixed and the other stops as triggered; [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning) decides that the other stops act on a candle close at the announced timeframe, unresolved when it is absent (team decision) |
| 6 | Deals without a stop | `### O19`: the engine invents no stop. Decided in [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning): a stop-less deal passes through stating "no stop in channel", and no setting fills one in this slice (team decision) |
| 7 | No signal and not-processed messages | `### O4 — Vocabulary absent from the sample`, `### O7 — Bulk exits`, `### O11 — Voice messages`, `### O5 — Hedge semantics`. Decided in [Result contract](../../../docs/workloads/telegram-signals.md#result-contract): "no signal" and "not processed", each naming message and reason category |
| 8 | Redundant closes, retrospective phrasing | `### O16 — redundant closes (2026-11-30, point 4)` |
| 9 | The standard position (СП) and its default | `### O12 — «на всю малину» (2026-11-29, Q12)`, `### O4`. The scope reading is decided in [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning) |
| 10 | Chart arbitration and the form of uncertainty | `### O18`, `### O24 — how far the chart arbitrates level counts (2026-11-30, Q17)` (the owner's answer breaks off mid-sentence), `### O20 — chart-doubt notes, per event or per fact (2026-11-30, point 8)`. The section "A question put to the owner that he did not answer (the count reading)" has no answer. The form is decided in [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) |
| 11 | Deal identity, tag reuse, messages naming several deals, untagged messages, replies | `### O14` (accumulate under the reused tag; «80% от всей позиции. Сумма сп = 6.»), `### O5`, `### O1 — Tickers`. One fact per deal for a multi-deal message: [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts). A reply link supplies the deal for an untagged message only when the replied message concerns one deal, otherwise it is not processed unless it is a bulk statement under `### O7` and `### O23`: decided in [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning) (team decision) |
| 12 | Edits | No ruling and no sample. Decided in [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes) |
| 13 | Deletes | Open at the owner: "Questions that stayed open when the run closed", item 1. Decided for the product in [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes) |
| 14 | A multi-level pending against the wire's single price slot | `### O25` |
| 15 | Case selection and the expected result per case | `### N2 — the owner's expected results`; pinned (a). Decided in [Telegram signals case set](../../../docs/workloads/telegram-signals-case-set.md) |
| 16 | Cyan and yellow chart conventions | `### O18`, `### O14`; decided in the [chart grammar](../../../docs/workloads/telegram-signals.md#first-channel-chart-grammar) |
| 17 | Broker forms, the percentage-of-remaining convention, current wire limits | Unverifiable here; pinned (b). `### O17` states the broker does not yet place limit orders. Marked in [Contract readiness](../../../docs/workloads/telegram-signals.md#contract-readiness) |

## Decided in the docs step

Each decision lives in its doc section; this note points and does not copy.

- The shape of an interpreted fact, and that the oracle never records facts: [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) and [what a case records](../../../docs/workloads/telegram-signals-case-set.md#what-a-case-records).
- Share bases, stop kinds with channel message 9280 as source, the stop-less deal, and the scope of `### O12`: [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning).
- The two outcomes without a signal and the form of uncertainty: [Result contract](../../../docs/workloads/telegram-signals.md#result-contract).
- ГП follows the owner (`### O4`), with the divergence of message 9280 noted in one sentence: [First channel text grammar](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar).
- An edit or a delete yields no signal and is not processed; the observation keeps the relationship; earlier results are never revised. This is the razor's cut and the one home of delete semantics: [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes).
- No wire snapshot is planned; the output marks the named incompatibilities: [Contract readiness](../../../docs/workloads/telegram-signals.md#contract-readiness).
- The case set: one JSON file per case, three authorities, selection from the owner's cited messages and one team-curated case per remaining action class, the classes without a case stated as open coverage: [Telegram signals case set](../../../docs/workloads/telegram-signals-case-set.md#coverage).
- Untagged messages: a reply link supplies the deal only when the replied message concerns exactly one deal, never a guess: [Deal meaning](../../../docs/workloads/telegram-signals.md#deal-meaning).

## Owner's words that are the reason

The owner agrees to be the third party who confirms expected results:

Owner, `### N2 — the owner's expected results`:

> Про третью сторону - понял, так и сделаем, я подтвержу и расскажу какой сигнал как интерпретировать.

The standard position and the default for non-standard text:

Owner, `### O12 — «на всю малину» (2026-11-29, Q12)`:

> это означает - 1СП , одна стандартная позиция. Вообще, если не указано иначе - люой нестандартный текст = 1СП.

The strategy for changing a pending and for cancelling it, and why the product runs ahead of the broker:

Owner, `### O17 — entry resends and execution_type (2026-11-30, point 5)`:

> «поменял отложку» = cancel+place (LIMIT), «снял отложку» = cancel-only.
> — именно так.
> Брокер ещё не полностью готов к смене уровней и лимитные ордера вообще не умеет выставлять. Но мы должны сделать эту возможность со своей стороны, что б эта поверхность начала проявляться более явно. Тогда будет проще строить всю систему в целом.

The principle that the engine reflects the channel while the broker keeps its own law, and the owner's acceptance of the proposal that followed it:

Owner, `### O19 — stop price 715.1 of message 9227 (2026-11-30, point 7)`:

> я вообще против поведения - тэйк сделали, а бу не выставили. Поэтому я так и заимплементил брокера. С другой стороны, если тг канал имеет такое поведение, движок должен его отражать, тут я с тобой полностью согласен.
> С другой стороны - в тг канале есть сделки, где стопа вообще нет, и брокер такие сделки тоже не принимает, он требует стоп, тут ты тоже прав - где брать стоп, не понятно.
> Что думаешь? Какие у нас варианты?

Owner, `### O19 — stop price 715.1 of message 9227 (2026-11-30, point 7)`:

> согласен
