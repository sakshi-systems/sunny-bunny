"""Projection: (observations, facts, ledger) → MessageResults (007 B+C).

``project`` is a PURE function — computed on demand, nothing stored
between calls (ARCHITECTURE anti-pattern: no second emitted-signal
history). Every observation id gets exactly one ``MessageResult``;
facts map to events per the Part A table; bulk exits resolve from the
LEDGER's deal states, never the applications log (one app per FACT
there — 9277's single app covers 82 deals): every deal whose
``closed[1]`` is the message and whose closer is ``exit_bulk`` or
``bulk_keep`` emits ONE exit event, keep-members emit nothing.

Decisions where the spec leaves room (recorded, never guessed):

- Event order inside a message: fact-level events in fact order (the
  profile's emission order), then the ledger-resolved bulk exits
  sorted by deal_id. No corpus message mixes both families.
- ``voice`` vs ``no_facts`` for a fact-less observation: the
  observation model carries no media type — a text-less observation
  is voice-class (O11; the two corpus cases 8787/9284 are voice
  messages), a text one is ``no_facts``.
- No-signal precedence for messages whose facts emit nothing:
  UNPROCESSED > all-negated (``negated_only``) > COMMENTARY >
  CHANNEL_META; the residual fallback (non-negated bulk facts that
  resolved to no ledger closure, no informational fact beside them)
  reads as ``commentary`` — the message carries no signal; 0 corpus
  cases after 006 (the 9293 false positives died with fix 3).
- ``entry_resend``'s execution_type is derived, O17: ``limit`` iff the
  fact's ``mode`` is ``pending`` — a pending order is a limit order by
  definition (a market order cannot wait), so «поменял отложку»
  (cancel + place) carries LIMIT; this is a derivation, not an
  invention. The family-C exception keeps ``None`` (the ruling's
  "non-отложка resends keep null"): market-companion composites
  («убрал отложку, вошел по текущим», 8908) and manual activation
  («активировал вручную», 8755) state no pending — the projection
  NEVER derives ``market`` on the resend path. Part D decides the
  wire rendering; ``signal_price`` comes from the fact's levels,
  on-chart noted.
- ``entry_cancel`` (O17): «снял/убрал отложку» is CANCEL-ONLY — a
  distinct shape with no place half: no ``cancel_plus_place`` note
  (nothing is placed), no ``execution_type`` (not applicable — no
  order is sent). The event carries the cancelled pending's own level
  state, so the wire sees what was pulled; ``strategy_source_id``
  rides the deal binding, ``no_source_binding`` when unbound
  (9001/9046's bulk lines).
- An announcement with no mode (0 in this corpus) still emits an
  ``entry`` — with ``execution_type=None`` and a ``mode_unclear``
  note: never default the wire's market reading into the domain.
- Percent of what remains (Part C): exit_final/all_remainder/bulk →
  1.0 (a stated full close closes everything that remains — knowable
  without the absolute remainder); of_remainder → the share itself;
  original → share / remaining_before with remaining_before =
  1 − Σ consumed takes strictly before this message. Guards: any
  prior consumed None → percent None + ``unknown_fraction``
  (the unknown chain); remaining_before ≤ 0 → None + ``overclose``
  (the §3 oversell guard). O14 (014): the state the percent reads is
  the APPLIED deal's — a routed fact reads the economic successor's
  take history (8936 → btc_l_23: 0.8 over an untouched history →
  0.8 — the whole accumulated position, never the triggering rung
  alone); the literal formula keeps NO >1 clamp for a genuinely
  reopened deal.
- ``never_announced_deal`` rides every exit event whose deal is a
  ledger stub — fact-level and bulk-resolved alike (wlfi_l_1 at 8712,
  sber_l_10 at 9277).
- «Без БУ»/«Стоп в БУ пока что НЕ» (O3): a message's fact-level exit
  events carry ``auto_bu_suppression_requested_not_carryable`` when
  the same message holds a negated STOP_SET (the stop-stays fact) —
  the take is made, the automatic post-take BU move is requested but
  not carryable (contract readiness). The negated fact itself emits
  nothing. Bulk closures never pair with a stop-stays fact — no note.
- 9274 «вышла в ноль» (O15, resolved): the phrase is the breakeven
  stop being hit — the profile emits a STOP_OUT fact (not an exit),
  and the event is the standard stop_out shape. The former
  ``reading_point_exit_at_breakeven_vs_price_returned`` note is
  RETIRED — the reading point it marked is closed by the ruling, and
  the note appears nowhere after the fix.
- ``stop_kind`` keeps CHANNEL-RULES distinctness: BREAKEVEN_MOVE →
  ``БУ`` (ГП is БУ per O4); STOP_SET «fixed at averaged entry» and
  the O15 stop_out carrier «at breakeven» → ``БУ``; a СТ/СЛ/МДС/ЛС
  level note → the token verbatim; ``stop deferred`` → ``None``
  (no level exists yet).
- ``level_on_chart`` notes ride every event whose order level price
  is None because it lives on the chart image (entries, resends,
  take levels, stop statements alike — one honesty carrier). 009:
  a chart-SETTLED level (price filled from image evidence,
  ``on_chart`` kept True) carries ``chart_price`` instead — settled
  and unsettled levels of one event each tell their own truth; the
  settled price rides the event's own price slots (``signal_price``,
  ``stop_price``) and the local levels' price. Prices add data; they
  never re-classify an event, and the ``chart_price`` note stays
  local (data provenance, not contract readiness). 011 B2: every
  event built from a fact also carries the fact's chart-doubt
  uncertainty flags (``no_chart_candidate``,
  ``chart_ambiguous_candidates``/``chart_price_unreadable`` with
  their payload after ``: ``, ``chart_alignment_by_price_order``)
  appended to its notes — verbatim, in fact order, deduped — so the
  REASON an unfilled chart level stayed unfilled reaches the
  serialized output (8779's two cyan candidates ride the extra-buy
  event's local.notes). A local extension only: ``wire_notes``
  matches its own closed note set, so the wire shape is untouched;
  the flags exist only when a reader was wired, so the default path
  stands. O20 (020): за флаговыми нотами едет одна итоговая нота
  ``chart_doubt_count: N`` — число вхождений сомнительных флагов на
  факте (мультисет, без дедупа): дедуп на уровне события остаётся,
  но фолд честный — одна нота, видимый счёт; локально только.
- SIZE_REPORT events (informational deal-size statements the ledger
  already consumed as denominators) carry the ``size_kind_report``
  note; SIZE_OVERRIDE stays the directive form, unmarked.
- O18 (018): два новых локальных носителя едут через тот же
  факт-флаг→ноты проход: ``size_source: default`` (видимый дефолт
  1 СП — O12-дефолт стал общим правилом; инъекция с явным источником)
  и ``chart_zone_split: <per>+<per>`` (равный сплит заявленного
  размера по зонам семейства, когда график арбитрирует их количество).
  Локально только: ``wire_notes`` и ``wire_support`` не тронуты —
  ``size_sp`` локальное поле; 8742-пендинг теряет wire-ноту
  ``signal_price_none`` только потому, что цена появилась
  (классификация остаётся degraded 6.2).
- O14 (014) continuation visibility: every event whose fact ROUTED
  gains the local note ``o14_continuation_to_<deal>`` (the successor
  the engine applied it to); every event of a closing-pair no-op'd
  fact gains ``o14_post_close_no_reopen``. Local notes only — never
  wire_notes, and ``strategy_source_id`` keeps the channel's own tag
  (the binding is never rewritten; the continuation rides the note).
- O16 (016) redundant closes: EMIT + ANNOTATE, never suppress. A
  close event for an already-closed position is a normal outcome —
  the consumer treats the broker's "nothing to close" error as
  CONFIRMATION of closure — so the event always stands. When the
  ledger's own math says ``remaining == 0.0`` at emission (the
  application log's ``remaining_share_before`` for fact-level exits,
  ``redundant_close_keys`` for bulk-resolved ones), the exit event
  gains ``ledger_redundant_close`` in local notes: visible,
  informational, non-suppressing. ``wire_support`` and ``wire_notes``
  are untouched (the note is local-only); stop_out events never carry
  it (broker-side execution reports, not close requests).
- O19 (019) расхождения «канал/брокер» — зеркало-и-закон: движок
  отражает канал честно и помеченно, брокер остаётся законом
  исполнения, расхождения между ними — ЯВНЫЕ маркеры с
  предсказанием поведения, счётные поверхности, никогда тихая
  подгонка. Part A: каждый носитель ноты подавления авто-БУ несёт
  маркер ``divergence_channel_no_bu_broker_auto_bu`` (канал: без БУ
  после этого тейка; закон брокера: авто-БУ — БУ БУДЕТ применён;
  едет и в wire_notes) и локальную ссылку на стоп, которого
  касается подавление (``stop_ref_<цена>`` / ``stop_ref_on_chart`` /
  ``stop_ref_unknown`` — O14-паттерн вложенного значения; локально
  только, никогда в wire_notes: слоты стопа на проводе принадлежат
  входам). Разрешение ссылки — по событию: negated STOP_SET того же
  сообщения со сделкой события (иначе единственный negated STOP_SET
  сообщения), иначе стоп леджерной сделки, к которой выход применён;
  ни того, ни другого — ``stop_ref_unknown``. ``wire_support``
  Part A не меняется: exit-строки классифицируются по percent'у,
  маркеры не классифицируют. Part B: placement-события (entry /
  deferred_entry / entry_resend) сделки без единого стопа
  (``ledger stop.level is None`` — критерий путенезависим:
  существование уровня задаёт профиль, читатель графика заполняет
  только цены существующих уровней) несут ``no_stop_in_channel``;
  движение никогда не выдумывает стоп и не заполняет его настройками.
  Несвязанные факты (``deal_id=None``) не помечаются — их покрывает
  ``no_source_binding``; entry_cancel не помечается — отмена ничего
  не размещает; НЕ-placement события безстоповых сделок не
  помечаются — правление называет НЕ УДАВШЕЕСЯ размещение, наблюдения
  исхода остаются как есть. Классификацию Part B держит матрица
  (``MatrixCondition.STOP_LESS`` → UNCARRYABLE,
  ``broker_requires_stop``).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import replace
from datetime import datetime
from typing import Final

from analyst.domain.channel.facts import (
    CHART_ALIGNMENT_BY_PRICE_ORDER,
    CHART_AMBIGUOUS_CANDIDATES,
    CHART_PRICE,
    CHART_PRICE_UNREADABLE,
    CHART_ZONE_SPLIT,
    LEVEL_ON_CHART,
    MODE_UNCLEAR,
    NO_CHART_CANDIDATE,
    SIZE_SOURCE,
    FactKind,
    InterpretedFact,
    Level,
)
from analyst.domain.channel.observation import SourceObservation
from analyst.domain.engine import DealLedger
from analyst.domain.engine.state import DealState
from analyst.domain.signals.result import (
    EventKind,
    MessageResult,
    NoSignal,
    SignalEvent,
)

# Ledger closer vocabulary (DealState.closed[0]): only these two close
# whole deals through bulk statements — exit_final/stop_out closures
# belong to their own fact-level events.
_BULK_CLOSERS: Final = frozenset({"exit_bulk", "bulk_keep"})

# O2 share scopes the projection reads (profile-defined vocabulary).
_SCOPE_ALL_REMAINDER: Final = "all_remainder"
_SCOPE_OF_REMAINDER: Final = "of_remainder"

# Note names (the honesty carriers of Part B).
NOTE_HEDGE_SHORT: Final = "hedge_short"
NOTE_TRIGGERED_SEMANTICS_DEGRADED_TO_LIMIT: Final = (
    "triggered_semantics_degraded_to_limit"
)
NOTE_CANCEL_PLUS_PLACE: Final = "cancel_plus_place"
NOTE_FULL_CLOSE_IS_CANCEL_THEN_EXIT_100: Final = (
    "full_close_is_cancel_then_exit_100"
)
NOTE_NEVER_ANNOUNCED_DEAL: Final = "never_announced_deal"
NOTE_NO_SOURCE_BINDING: Final = "no_source_binding"
NOTE_AUTO_BU_SUPPRESSION_REQUESTED_NOT_CARRYABLE: Final = (
    "auto_bu_suppression_requested_not_carryable"
)
NOTE_UNKNOWN_FRACTION: Final = "unknown_fraction"
NOTE_OVERCLOSE: Final = "overclose"
NOTE_SIZE_KIND_REPORT: Final = "size_kind_report"
NOTE_CORRECTION_NO_RETROACTIVE_REWRITE: Final = (
    "correction_no_retroactive_rewrite"
)
# O14 (014): continuation visibility notes — LOCAL only, never
# wire_notes (strategy_source_id keeps the channel's own tag; the
# continuation rides the note).
NOTE_O14_CONTINUATION_TO: Final = "o14_continuation_to"
NOTE_O14_POST_CLOSE_NO_REOPEN: Final = "o14_post_close_no_reopen"
# O16 (016): redundant close — закрытие пришло, когда математика
# леджера уже говорила remaining == 0.0. Информационная пометка в
# local.notes: потребитель читает «нечего закрывать» как подтверждение
# закрытия, событие остаётся как есть (wire_support/wire_notes не
# меняются — пометка локальная); stop_out события её не несут.
NOTE_LEDGER_REDUNDANT_CLOSE: Final = "ledger_redundant_close"
# O19 (019) Part A: маркер расхождения «зеркало-и-закон» — канал
# попросил не двигать стоп в БУ после тейка, закон брокера применит
# авто-БУ. Предсказание поведения брокера: едет и в wire_notes
# (WIRE_DOMAIN_NOTES) — счётная поверхность.
NOTE_DIVERGENCE_CHANNEL_NO_BU_BROKER_AUTO_BU: Final = (
    "divergence_channel_no_bu_broker_auto_bu"
)
# O19 (019) Part A: локальная ссылка на стоп, которого касается
# подавление (O14-паттерн вложенного значения). Рендер:
# ``stop_ref_<repr(price)>`` / ``stop_ref_on_chart`` /
# ``stop_ref_unknown``. Локально только — никогда в wire_notes.
NOTE_STOP_REF: Final = "stop_ref"
_NOTE_STOP_REF_ON_CHART: Final = "stop_ref_on_chart"
_NOTE_STOP_REF_UNKNOWN: Final = "stop_ref_unknown"
# O19 (019) Part B: сделка без единого стопа в канале — размещение
# названо, движок никогда не выдумывает стоп (заполнение — только
# явная инъекция оператора, не эта задача). Классифицируется
# матрицей: MatrixCondition.STOP_LESS → UNCARRYABLE,
# broker_requires_stop.
NOTE_NO_STOP_IN_CHANNEL: Final = "no_stop_in_channel"
# O20 (020): счёт сомнительных chart-флагов — фолд честный: дедуп
# сомнительных нот на уровне события остаётся (чистый провод), но за
# флагами едет ОДНА нота ``chart_doubt_count: N`` — число вхождений
# на факте (мультисет, без дедупа). Локально только, никогда в
# wire_notes.
NOTE_CHART_DOUBT_COUNT: Final = "chart_doubt_count"

# O16 (016): ключ применения факта в журнале леджера —
# (сообщение, вид факта, источник-тег).
_FactKey = tuple[int, str, str | None]

# Stop-kind tokens the level note can carry verbatim (CHANNEL-RULES).
_STOP_KIND_TOKENS: Final = frozenset({"СТ", "СЛ", "МДС", "ЛС"})
_NOTE_FIXED_AT_AVERAGED_ENTRY: Final = "fixed at averaged entry"
# O15 (015): the stop_out at-breakeven carrier — the level note that
# states the OUTCOME at breakeven (never a price).
_NOTE_AT_BREAKEVEN: Final = "at breakeven"

# 011 B2: the chart-doubt uncertainty flags (facts.py closed set) whose
# verbatim values ride the event's local.notes — the REASON an unfilled
# chart level stayed unfilled. The two listing forms carry their payload
# after ": "; ``level_on_chart``/``chart_price`` are NOT doubt flags
# (they state where a price lives, not why it is missing).
_CHART_DOUBT_FLAGS: Final = (
    NO_CHART_CANDIDATE,
    CHART_AMBIGUOUS_CANDIDATES,
    CHART_PRICE_UNREADABLE,
    CHART_ALIGNMENT_BY_PRICE_ORDER,
)

# O18 (018): флаги факта, чьи значения едет local.notes события —
# видимый дефолт размера (``size_source: default``) и равный сплит зон
# (``chart_zone_split: <per>+<per>``); payload после ": ". Локально
# только: ``wire_notes`` держит свой закрытый набор (``size_sp`` —
# локальное поле), ``wire_support`` классификацию не меняет.
_O18_FLAGS: Final = (SIZE_SOURCE, CHART_ZONE_SPLIT)


def project(
    observations: Iterable[SourceObservation],
    facts: Iterable[InterpretedFact],
    ledger: DealLedger,
) -> tuple[MessageResult, ...]:
    """One MessageResult per observation, in source order.

    The projection is pure: no state survives the call. Facts are
    grouped by message_id in source order; negated facts and the
    never-emitting kinds (EXIT_BULK, COMMENTARY, CHANNEL_META,
    UNPROCESSED) yield nothing at fact level — bulk exits come from
    the ledger's deal states instead.
    """
    facts_by_message: dict[int, list[InterpretedFact]] = {}
    for fact in facts:
        facts_by_message.setdefault(fact.message_id, []).append(fact)
    # O16 (016): индекс применений по ключу факта — доля остатка
    # ПРИМЕНЁННОЙ сделки до факта (первое применение ключа выигрывает;
    # ключи exit-семейства в корпусе не повторяются). Реплея нет:
    # состояние префикса едет журналом применений.
    remaining_before: dict[_FactKey, float | None] = {}
    for application in ledger.applications:
        remaining_before.setdefault(
            (
                application.message_id,
                application.kind.value,
                application.deal_id,
            ),
            application.remaining_share_before,
        )
    closures = _bulk_closures(ledger)
    results: list[MessageResult] = []
    for observation in observations:
        message_facts = facts_by_message.get(observation.message_id, ())
        message_closures = closures.get(observation.message_id, ())
        results.append(
            _message_result(
                observation,
                message_facts,
                message_closures,
                ledger,
                remaining_before,
            )
        )
    return tuple(results)


# -- message level ------------------------------------------------------


def _bulk_closures(ledger: DealLedger) -> dict[int, tuple[DealState, ...]]:
    """Deals closed by a bulk statement, grouped by closure message.

    Only ``exit_bulk``/``bulk_keep`` closers participate (the spec's
    rule); the deals of one message are sorted by deal_id so the
    emitted stream is deterministic.
    """
    grouped: dict[int, list[DealState]] = {}
    for state in ledger.deals.values():
        closed = state.closed
        if closed is None or closed[0] not in _BULK_CLOSERS:
            continue
        grouped.setdefault(closed[1], []).append(state)
    return {
        message_id: tuple(sorted(states, key=lambda state: state.deal_id))
        for message_id, states in grouped.items()
    }


def _message_result(
    observation: SourceObservation,
    facts: tuple[InterpretedFact, ...] | list[InterpretedFact],
    closure_deals: tuple[DealState, ...],
    ledger: DealLedger,
    remaining_before: Mapping[_FactKey, float | None],
) -> MessageResult:
    # O19 (019): negated STOP_SET сообщения — источник и для ноты
    # подавления (как было), и для ссылки на стоп (``stop_ref_*``).
    bu_stays_facts = tuple(
        fact for fact in facts if fact.kind is FactKind.STOP_SET and fact.negated
    )
    events: list[SignalEvent] = []
    for fact in facts:
        events.extend(
            _fact_events(fact, ledger, bu_stays_facts, remaining_before)
        )
    for state in closure_deals:
        events.append(_bulk_exit_event(state, ledger))
    time = facts[0].time if facts else observation.time
    if events:
        return MessageResult(
            message_id=observation.message_id,
            time=time,
            events=tuple(events),
        )
    return MessageResult(
        message_id=observation.message_id,
        time=time,
        no_signal=_no_signal(observation, tuple(facts)),
    )


def _no_signal(
    observation: SourceObservation, facts: tuple[InterpretedFact, ...]
) -> str:
    """The closed-set reason for a message that emitted nothing."""
    if not facts:
        # No media type on the observation model: a text-less
        # observation is a voice message (O11) in this channel.
        if observation.text is None:
            return NoSignal.VOICE
        return NoSignal.NO_FACTS
    kinds = {fact.kind for fact in facts}
    if FactKind.UNPROCESSED in kinds:
        return NoSignal.UNPROCESSED
    if all(fact.negated for fact in facts):
        return NoSignal.NEGATED_ONLY
    if FactKind.COMMENTARY in kinds:
        return NoSignal.COMMENTARY
    if FactKind.CHANNEL_META in kinds:
        return NoSignal.CHANNEL_META
    # Non-negated bulk facts that resolved to no ledger closure (and
    # no informational fact beside them): the message carries no
    # signal — informational class, 0 corpus cases.
    return NoSignal.COMMENTARY


# -- fact level ---------------------------------------------------------


def _fact_events(
    fact: InterpretedFact,
    ledger: DealLedger,
    bu_stays_facts: tuple[InterpretedFact, ...],
    remaining_before: Mapping[_FactKey, float | None],
) -> list[SignalEvent]:
    """The Part A table, one row per kind; negated facts never emit.

    011 B2: every event built from a fact carries the fact's
    chart-doubt flags appended to its notes (see
    ``_with_chart_doubt_notes``); bulk-resolved events have no fact
    and carry none. O18 (018): за ними едет проход флагов размера и
    сплита зон (``_with_o18_notes``), затем O14 — тот же порядок
    локальных расширений. O19 (019): placement-события безстоповых
    сделок получают ``no_stop_in_channel`` здесь же, на уровне
    построения события. O20 (020): сомнительный проход замыкает
    хвостовая нота счёта ``chart_doubt_count: N`` (N — число
    вхождений сомнительных флагов на факте).
    """
    if fact.negated:
        return []
    kind = fact.kind
    events: list[SignalEvent]
    if kind is FactKind.DEAL_ANNOUNCED:
        events = [_entry_event(fact, ledger)]
    elif kind is FactKind.ENTRY_CHANGE:
        events = [_resend_event(fact, ledger)]
    elif kind is FactKind.ENTRY_CANCEL:
        events = [_cancel_event(fact)]
    elif kind in (FactKind.EXIT_PARTIAL, FactKind.EXIT_FINAL):
        events = [_exit_event(fact, ledger, bu_stays_facts, remaining_before)]
    elif kind is FactKind.STOP_OUT:
        events = [_stop_out_event(fact)]
    elif kind is FactKind.TP_CHANGE:
        events = [_take_level_event(fact)]
    elif kind in (FactKind.STOP_SET, FactKind.BREAKEVEN_MOVE):
        events = [_stop_statement_event(fact)]
    elif kind in (FactKind.SIZE_OVERRIDE, FactKind.SIZE_REPORT):
        events = [_size_event(fact)]
    elif kind is FactKind.CORRECTION:
        events = [_correction_event(fact)]
    else:
        return []
    noted = [_with_chart_doubt_notes(event, fact) for event in events]
    noted = [_with_o18_notes(event, fact) for event in noted]
    return [_with_o14_notes(event, fact, ledger) for event in noted]


def _entry_event(fact: InterpretedFact, ledger: DealLedger) -> SignalEvent:
    """DEAL_ANNOUNCED → entry / deferred_entry (mode decides).

    O19 (019) B: сделка без единого стопа — событие несёт
    ``no_stop_in_channel``; движок не выдумывает стоп.
    """
    notes: list[str] = []
    if fact.mode == "pending":
        execution_type: str | None = "limit"
        notes.append(NOTE_TRIGGERED_SEMANTICS_DEGRADED_TO_LIMIT)
    elif fact.mode in ("current", "hedge_short"):
        execution_type = "market"
        if fact.mode == "hedge_short":
            notes.append(NOTE_HEDGE_SHORT)
    else:
        execution_type = None
        notes.append(MODE_UNCLEAR)
    entry_level = _level(fact, "entry")
    stop_level = _level(fact, "stop")
    signal_price, signal_note = _level_state(entry_level)
    stop_price, stop_note = _level_state(stop_level)
    if signal_note is not None:
        notes.append(signal_note)
    if stop_note is not None:
        notes.append(stop_note)
    if _stop_less_deal(fact, ledger):
        notes.append(NOTE_NO_STOP_IN_CHANNEL)
    return SignalEvent(
        message_id=fact.message_id,
        created_at=_unix_seconds(fact.time),
        kind=EventKind.DEFERRED_ENTRY
        if fact.mode == "pending"
        else EventKind.ENTRY,
        strategy_source_id=fact.deal_id,
        direction=fact.side,
        signal_price=signal_price,
        execution_type=execution_type,
        stop_price=stop_price,
        levels=fact.levels,
        size_sp=fact.size_sp,
        stop_kind=_stop_kind(fact),
        notes=tuple(notes),
    )


def _resend_event(fact: InterpretedFact, ledger: DealLedger) -> SignalEvent:
    """ENTRY_CHANGE → entry_resend (stateless correlation, §3).

    O17 (017): ``execution_type`` is DERIVED — ``limit`` iff the fact's
    ``mode`` is ``pending`` (a pending order is a limit order by
    definition — «поменял отложку» is cancel + place of a LIMIT);
    family C keeps ``None`` (the market-companion composites and the
    manual activation never derive ``market`` here). Everything else
    stands: ``cancel_plus_place`` stays — «поменял отложку» IS
    cancel + place.

    O19 (019) B: сделка без единого стопа — событие несёт
    ``no_stop_in_channel`` (размещение названо; несвязанный факт
    остаётся на ``no_source_binding``).
    """
    notes: list[str] = [NOTE_CANCEL_PLUS_PLACE]
    entry_level = _level(fact, "entry")
    signal_price, signal_note = _level_state(entry_level)
    if signal_note is not None:
        notes.append(signal_note)
    if fact.deal_id is None:
        notes.append(NOTE_NO_SOURCE_BINDING)
    elif _stop_less_deal(fact, ledger):
        notes.append(NOTE_NO_STOP_IN_CHANNEL)
    return SignalEvent(
        message_id=fact.message_id,
        created_at=_unix_seconds(fact.time),
        kind=EventKind.ENTRY_RESEND,
        strategy_source_id=fact.deal_id,
        direction=fact.side,
        signal_price=signal_price,
        execution_type="limit" if fact.mode == "pending" else None,
        levels=fact.levels,
        notes=tuple(notes),
    )


def _cancel_event(fact: InterpretedFact) -> SignalEvent:
    """ENTRY_CANCEL → entry_cancel (O17: the cancel-only shape).

    «снял/убрал отложку» pulls a pending that was never a position —
    no place half: no ``cancel_plus_place`` note (nothing is placed),
    no ``execution_type`` (not applicable — no order is sent; the
    wire-side None-blocker set agrees by excluding this kind). The
    cancelled pending's own level state rides the event (price from
    the fact's entry level, on-chart noted) so the wire sees what was
    pulled; ``no_source_binding`` when the fact is unbound (9001/
    9046's bulk lines).
    """
    notes: list[str] = []
    entry_level = _level(fact, "entry")
    signal_price, signal_note = _level_state(entry_level)
    if signal_note is not None:
        notes.append(signal_note)
    if fact.deal_id is None:
        notes.append(NOTE_NO_SOURCE_BINDING)
    return SignalEvent(
        message_id=fact.message_id,
        created_at=_unix_seconds(fact.time),
        kind=EventKind.ENTRY_CANCEL,
        strategy_source_id=fact.deal_id,
        direction=fact.side,
        signal_price=signal_price,
        levels=fact.levels,
        notes=tuple(notes),
    )


def _exit_event(
    fact: InterpretedFact,
    ledger: DealLedger,
    bu_stays_facts: tuple[InterpretedFact, ...],
    remaining_before: Mapping[_FactKey, float | None],
) -> SignalEvent:
    """EXIT_PARTIAL / EXIT_FINAL → exit, percent per Part C.

    O14 (014): the percent resolves against the APPLIED deal's state —
    a fact that routed to the economic successor reads ITS take
    history (8936 → btc_l_23, takes empty before it → 0.8). The
    ``never_announced_deal`` note keeps the SOURCE deal's state (the
    tag the channel carried — 8936/8941 keep the stub note on
    btc_l_22).

    O16 (016): если математика леджера на момент эмиссии уже говорила
    remaining == 0.0 (индекс применений), событие несёт
    ``ledger_redundant_close`` — информационно: событие остаётся как
    есть, wire_support/wire_notes не меняются.

    O19 (019) A: на каждом носителе ноты подавления — маркер
    расхождения (канал: без БУ; закон брокера: авто-БУ будет применён,
    едет и в wire_notes) и локальная ссылка на стоп
    (``stop_ref_*``); ``wire_support`` не меняется.
    """
    notes: list[str] = []
    source_state = ledger.deals.get(fact.deal_id) if fact.deal_id else None
    target_id = ledger.continuation_targets.get(
        (fact.message_id, fact.kind.value, fact.deal_id), fact.deal_id
    )
    percent_state = ledger.deals.get(target_id) if target_id else None
    percent, percent_notes = _exit_percent(fact, percent_state)
    notes.extend(percent_notes)
    if fact.kind is FactKind.EXIT_FINAL:
        notes.append(NOTE_FULL_CLOSE_IS_CANCEL_THEN_EXIT_100)
    if fact.deal_id is None:
        notes.append(NOTE_NO_SOURCE_BINDING)
    elif source_state is not None and source_state.never_announced:
        notes.append(NOTE_NEVER_ANNOUNCED_DEAL)
    if bu_stays_facts:
        notes.append(NOTE_AUTO_BU_SUPPRESSION_REQUESTED_NOT_CARRYABLE)
        notes.append(NOTE_DIVERGENCE_CHANNEL_NO_BU_BROKER_AUTO_BU)
        notes.append(
            _stop_ref_note(_suppressed_stop_level(fact, bu_stays_facts, ledger))
        )
    if (
        remaining_before.get((fact.message_id, fact.kind.value, fact.deal_id))
        == 0.0
    ):
        notes.append(NOTE_LEDGER_REDUNDANT_CLOSE)
    return SignalEvent(
        message_id=fact.message_id,
        created_at=_unix_seconds(fact.time),
        kind=EventKind.EXIT,
        strategy_source_id=fact.deal_id,
        direction=fact.side,
        percent=percent,
        share=fact.share,
        share_scope=fact.share_scope,
        levels=fact.levels,
        notes=tuple(notes),
    )


def _exit_percent(
    fact: InterpretedFact, deal_state: DealState | None
) -> tuple[float | None, tuple[str, ...]]:
    """Part C: the fraction of the FREE volume the exit closes."""
    if fact.kind is FactKind.EXIT_FINAL:
        # A stated full close closes everything that remains — the
        # share names the remainder's size, still 100% OF the remainder.
        return 1.0, ()
    share = fact.share
    if share is None:
        return None, (NOTE_UNKNOWN_FRACTION,)
    if fact.share_scope == _SCOPE_ALL_REMAINDER:
        return 1.0, ()
    if fact.share_scope == _SCOPE_OF_REMAINDER:
        # A fraction OF what remains — knowable without the ledger.
        return share, ()
    # "original": share of the original allocation → convert against
    # the free volume: 1 − Σ consumed takes strictly before this
    # message (the ledger appends takes in processing order).
    if deal_state is None:
        return None, (NOTE_UNKNOWN_FRACTION,)
    consumed: list[float] = []
    for take in deal_state.takes:
        if take.message_id >= fact.message_id:
            continue
        if take.consumed is None:
            return None, (NOTE_UNKNOWN_FRACTION,)
        consumed.append(take.consumed)
    remaining_before = 1.0 - sum(consumed)
    if remaining_before <= 0.0:
        return None, (NOTE_OVERCLOSE,)
    return share / remaining_before, ()


def _stop_out_event(fact: InterpretedFact) -> SignalEvent:
    """STOP_OUT → stop_out (a broker-side execution report).

    O15 (015): the at-breakeven level («в БУ», «в ноль») states WHERE
    the stop sat — it rides ``stop_kind`` as ``БУ`` and never the
    event's ``levels`` slot: the stop took the position out by itself
    (no signal-side action, CONTRACTS §6), the event reports the
    outcome, not an order. ``wire_support`` stays uncarryable with
    ``broker_side_execution_report`` for the same reason.
    """
    notes: list[str] = []
    if fact.deal_id is None:
        notes.append(NOTE_NO_SOURCE_BINDING)
    return SignalEvent(
        message_id=fact.message_id,
        created_at=_unix_seconds(fact.time),
        kind=EventKind.STOP_OUT,
        strategy_source_id=fact.deal_id,
        direction=fact.side,
        stop_kind=_stop_kind(fact),
        notes=tuple(notes),
    )


def _take_level_event(fact: InterpretedFact) -> SignalEvent:
    """TP_CHANGE → take_level (no per-level wire carrier, §6.5)."""
    notes: list[str] = []
    if any(
        level.price is None and level.on_chart for level in fact.levels
    ):
        notes.append(LEVEL_ON_CHART)
    if any(
        level.price is not None and level.on_chart for level in fact.levels
    ):
        # 009: a chart-settled level carries chart_price — settled and
        # unsettled levels of one event each tell their own truth.
        notes.append(CHART_PRICE)
    if fact.deal_id is None:
        notes.append(NOTE_NO_SOURCE_BINDING)
    return SignalEvent(
        message_id=fact.message_id,
        created_at=_unix_seconds(fact.time),
        kind=EventKind.TAKE_LEVEL,
        strategy_source_id=fact.deal_id,
        direction=fact.side,
        share=fact.share,
        share_scope=fact.share_scope,
        levels=fact.levels,
        notes=tuple(notes),
    )


def _stop_statement_event(fact: InterpretedFact) -> SignalEvent:
    """STOP_SET / BREAKEVEN_MOVE → stop_statement (uncarryable)."""
    notes: list[str] = []
    stop_level = _level(fact, "stop")
    stop_price, stop_note = _level_state(stop_level)
    if stop_note is not None:
        notes.append(stop_note)
    if fact.deal_id is None:
        notes.append(NOTE_NO_SOURCE_BINDING)
    return SignalEvent(
        message_id=fact.message_id,
        created_at=_unix_seconds(fact.time),
        kind=EventKind.STOP_STATEMENT,
        strategy_source_id=fact.deal_id,
        direction=fact.side,
        stop_price=stop_price,
        stop_kind=_stop_kind(fact),
        levels=fact.levels,
        notes=tuple(notes),
    )


def _size_event(fact: InterpretedFact) -> SignalEvent:
    """SIZE_OVERRIDE / SIZE_REPORT → size (source-relative, uncarryable)."""
    notes: list[str] = []
    if fact.kind is FactKind.SIZE_REPORT:
        notes.append(NOTE_SIZE_KIND_REPORT)
    if fact.deal_id is None:
        notes.append(NOTE_NO_SOURCE_BINDING)
    return SignalEvent(
        message_id=fact.message_id,
        created_at=_unix_seconds(fact.time),
        kind=EventKind.SIZE,
        strategy_source_id=fact.deal_id,
        direction=fact.side,
        size_sp=fact.size_sp,
        levels=fact.levels,
        notes=tuple(notes),
    )


def _correction_event(fact: InterpretedFact) -> SignalEvent:
    """CORRECTION → correction (local note; the re-send is re-stated)."""
    notes: list[str] = [NOTE_CORRECTION_NO_RETROACTIVE_REWRITE]
    if fact.deal_id is None:
        notes.append(NOTE_NO_SOURCE_BINDING)
    return SignalEvent(
        message_id=fact.message_id,
        created_at=_unix_seconds(fact.time),
        kind=EventKind.CORRECTION,
        strategy_source_id=fact.deal_id,
        direction=fact.side,
        levels=fact.levels,
        notes=tuple(notes),
    )


# -- bulk level ---------------------------------------------------------


def _bulk_exit_event(state: DealState, ledger: DealLedger) -> SignalEvent:
    """One exit per deal closed by a bulk statement (Part B).

    From the deal STATE, not the applications log: the applications
    log records one app per fact — 9277's single app covers 82 deals.
    O16 (016): если закрытие применено, когда математика сделки уже
    говорила remaining == 0.0 (``redundant_close_keys`` — keep-list
    применяет одну запись ко многим сделкам, доля каждой едет ключом),
    событие несёт ``ledger_redundant_close`` — той же информационной
    пометкой, что и фактовые выходы.
    """
    closed = state.closed
    assert closed is not None  # grouped by closure in _bulk_closures
    notes: list[str] = [NOTE_FULL_CLOSE_IS_CANCEL_THEN_EXIT_100]
    if state.never_announced:
        notes.append(NOTE_NEVER_ANNOUNCED_DEAL)
    if (closed[1], state.deal_id) in ledger.redundant_close_keys:
        notes.append(NOTE_LEDGER_REDUNDANT_CLOSE)
    return SignalEvent(
        message_id=closed[1],
        created_at=_unix_seconds(closed[2]),
        kind=EventKind.EXIT,
        strategy_source_id=state.deal_id,
        direction=state.side,
        percent=1.0,
        notes=tuple(notes),
    )


# -- helpers ------------------------------------------------------------


def _with_chart_doubt_notes(
    event: SignalEvent, fact: InterpretedFact
) -> SignalEvent:
    """011 B2: append the fact's chart-doubt flags to the event notes.

    Verbatim, in fact order, deduped — a local extension only
    (``wire_notes`` matches its own closed note set, so the wire
    shape is untouched). An event whose fact carries no doubt flags
    comes back unchanged.

    O20 (020): за флаговыми нотами едет ОДНА нота
    ``chart_doubt_count: N`` — число вхождений сомнительных флагов
    на факте (мультисет, БЕЗ дедупа): фолд честный, одна нота —
    видимый счёт. Нота — последняя в doubt-блоке; добавляется и
    когда все флаги уже были в нотах события (фолд всё равно
    случился — в этом смысл), сама нота счёта — максимум один раз.
    Локально только: ``wire_notes`` держит своё закрытое множество,
    классификация/kinds/counts не тронуты.
    """
    count = _chart_doubt_occurrence_count(fact)
    if count == 0:
        return event
    notes = list(event.notes)
    notes.extend(
        flag for flag in _chart_doubt_notes(fact) if flag not in notes
    )
    count_note = f"{NOTE_CHART_DOUBT_COUNT}: {count}"
    if count_note not in notes:
        notes.append(count_note)
    return replace(event, notes=tuple(notes))


def _with_o18_notes(event: SignalEvent, fact: InterpretedFact) -> SignalEvent:
    """O18 (018): append the size-default / zone-split flags, local only.

    The fact's ``size_source: default`` (the visible 1-СП default) and
    ``chart_zone_split: <per>+<per>`` (the zone family's equal split)
    ride the event's notes verbatim, in fact order, deduped — a local
    extension only: ``wire_notes`` matches its own closed set, the
    wire shape and ``wire_support`` are untouched (``size_sp`` is a
    local field). An event whose fact carries none comes back
    unchanged.
    """
    flags = [
        flag
        for flag in fact.uncertainty
        if _is_o18_flag(flag) and flag not in event.notes
    ]
    if not flags:
        return event
    notes = list(event.notes)
    notes.extend(flags)
    return replace(event, notes=tuple(notes))


def _is_o18_flag(flag: str) -> bool:
    for name in _O18_FLAGS:
        if flag == name or flag.startswith(f"{name}: "):
            return True
    return False


def _with_o14_notes(
    event: SignalEvent, fact: InterpretedFact, ledger: DealLedger
) -> SignalEvent:
    """O14 (014): append the continuation visibility note, local only.

    A fact that ROUTED to the economic successor names it
    (``o14_continuation_to_<deal>``); a closing-pair no-op'd fact
    carries ``o14_post_close_no_reopen``. Local extension only:
    ``wire_notes`` matches its own closed set, the wire shape and
    ``strategy_source_id`` (the channel's own tag) are untouched —
    the continuation is carried by the note, a reading point for the
    owner at acceptance.
    """
    key = (fact.message_id, fact.kind.value, fact.deal_id)
    target = ledger.continuation_targets.get(key)
    note: str | None = None
    if target is not None:
        note = f"{NOTE_O14_CONTINUATION_TO}_{target}"
    elif key in ledger.post_close_noop_facts:
        note = NOTE_O14_POST_CLOSE_NO_REOPEN
    if note is None or note in event.notes:
        return event
    notes = list(event.notes)
    notes.append(note)
    return replace(event, notes=tuple(notes))


def _suppressed_stop_level(
    fact: InterpretedFact,
    bu_stays_facts: tuple[InterpretedFact, ...],
    ledger: DealLedger,
) -> Level | None:
    """O19 (019) A: уровень стопа, которого касается подавление БУ.

    Разрешение по событию, в порядке: (a) negated STOP_SET того же
    сообщения со сделкой события (``deal_id == strategy_source_id``;
    иначе единственный negated STOP_SET сообщения) — его первый
    уровень role=stop; (b) fallback — стоп леджерной сделки, к
    которой выход ПРИМЕНЁН (продолжение O14 или собственный тег
    факта); (c) ни того, ни другого — ``None`` (рендер
    ``stop_ref_unknown``). Движок никогда не выдумывает уровень.
    """
    candidates = [
        stays
        for stays in bu_stays_facts
        if fact.deal_id is not None and stays.deal_id == fact.deal_id
    ]
    if not candidates and len(bu_stays_facts) == 1:
        candidates = list(bu_stays_facts)
    level: Level | None = None
    if candidates:
        level = _level(candidates[0], "stop")
    if level is None:
        target_id = ledger.continuation_targets.get(
            (fact.message_id, fact.kind.value, fact.deal_id), fact.deal_id
        )
        state = ledger.deals.get(target_id) if target_id else None
        if state is not None:
            level = state.stop.level
    return level


def _stop_ref_note(level: Level | None) -> str:
    """O19 (019) A: рендер ссылки на стоп (локальная нота события).

    Цена известна → ``stop_ref_<repr(price)>`` (кратчайший точный
    round-trip, как сериализация проводных строк); уровень есть, но
    цена ``None`` (на графике, не прочитан) → ``stop_ref_on_chart``;
    уровня нет вовсе → ``stop_ref_unknown``.
    """
    if level is None:
        return _NOTE_STOP_REF_UNKNOWN
    if level.price is not None:
        return f"{NOTE_STOP_REF}_{level.price!r}"
    return _NOTE_STOP_REF_ON_CHART


def _stop_less_deal(fact: InterpretedFact, ledger: DealLedger) -> bool:
    """O19 (019) B: сделка факта — без единого стопа в канале.

    Критерий леджерный и путенезависимый: ``stop.level is None`` —
    существование уровня определяется профилем, читатель графика
    заполняет только ЦЕНЫ существующих уровней, никогда не создаёт
    уровень. Несвязанный факт (``deal_id=None``) не помечается: его
    покрывает ``no_source_binding``.
    """
    if fact.deal_id is None:
        return False
    state = ledger.deals.get(fact.deal_id)
    return state is not None and state.stop.level is None


def _chart_doubt_notes(fact: InterpretedFact) -> tuple[str, ...]:
    """The fact's chart-doubt uncertainty values, verbatim, deduped."""
    doubt: list[str] = []
    for flag in fact.uncertainty:
        if _is_chart_doubt_flag(flag) and flag not in doubt:
            doubt.append(flag)
    return tuple(doubt)


def _chart_doubt_occurrence_count(fact: InterpretedFact) -> int:
    """O20 (020): число вхождений chart-doubt-флагов факта (мультисет)."""
    return sum(1 for flag in fact.uncertainty if _is_chart_doubt_flag(flag))


def _is_chart_doubt_flag(flag: str) -> bool:
    for name in _CHART_DOUBT_FLAGS:
        if flag == name or flag.startswith(f"{name}: "):
            return True
    return False


def _unix_seconds(time: datetime | None) -> int | None:
    """Unix seconds from a tz-aware datetime; None stays None.

    Export timestamps are timezone-aware, so ``.timestamp()`` is exact
    (CONTRACTS §4); a pre-head continuation keeps ``None`` — never
    invented.
    """
    if time is None:
        return None
    return int(time.timestamp())


def _level(fact: InterpretedFact, role: str) -> Level | None:
    """The fact's first level of the role, or None."""
    for level in fact.levels:
        if level.role == role:
            return level
    return None


def _level_state(level: Level | None) -> tuple[float | None, str | None]:
    """(price, provenance note) of a level — 009 Part C.

    An unsettled chart level (price None, on the image) keeps the
    ``level_on_chart`` note; a chart-settled level (price filled from
    image evidence, ``on_chart`` still True) carries ``chart_price``
    instead; a text-priced level carries neither (its provenance is
    the fact's ``chart_authoritative`` flag — a local note, not an
    event note). ``(None, None)`` when the level is absent.
    """
    if level is None:
        return None, None
    if level.price is not None:
        return level.price, CHART_PRICE if level.on_chart else None
    return None, LEVEL_ON_CHART if level.on_chart else None


def _stop_kind(fact: InterpretedFact) -> str | None:
    """СЛ/СТ/МДС/ЛС/БУ stay distinct (CHANNEL-RULES), never folded."""
    if fact.kind is FactKind.BREAKEVEN_MOVE:
        return "БУ"
    level = _level(fact, "stop")
    if level is None or level.note is None:
        return None
    if level.note == _NOTE_FIXED_AT_AVERAGED_ENTRY:
        return "БУ"
    if level.note == _NOTE_AT_BREAKEVEN:
        # O15: the stop_out at-breakeven outcome carrier.
        return "БУ"
    if level.note in _STOP_KIND_TOKENS:
        return level.note
    return None


# Note names re-exported for consumers (tests; the 008 wire adapter).
__all__ = [
    "NOTE_AUTO_BU_SUPPRESSION_REQUESTED_NOT_CARRYABLE",
    "NOTE_CANCEL_PLUS_PLACE",
    "NOTE_CORRECTION_NO_RETROACTIVE_REWRITE",
    "NOTE_DIVERGENCE_CHANNEL_NO_BU_BROKER_AUTO_BU",
    "NOTE_FULL_CLOSE_IS_CANCEL_THEN_EXIT_100",
    "NOTE_HEDGE_SHORT",
    "NOTE_LEDGER_REDUNDANT_CLOSE",
    "NOTE_NEVER_ANNOUNCED_DEAL",
    "NOTE_NO_SOURCE_BINDING",
    "NOTE_NO_STOP_IN_CHANNEL",
    "NOTE_O14_CONTINUATION_TO",
    "NOTE_O14_POST_CLOSE_NO_REOPEN",
    "NOTE_OVERCLOSE",
    "NOTE_SIZE_KIND_REPORT",
    "NOTE_STOP_REF",
    "NOTE_TRIGGERED_SEMANTICS_DEGRADED_TO_LIMIT",
    "NOTE_UNKNOWN_FRACTION",
    "EventKind",
    "MessageResult",
    "NoSignal",
    "SignalEvent",
    "project",
]
