"""Traders-team text profile tests on verbatim corpus examples (002/003/004).

Corpus texts are embedded verbatim from ``hermes/NOTES-text-grammar.md``
and ``hermes/EXAMPLE-SET.md`` (the task-003 rules cite ORACLE O1–O11);
they are data — corpus export files are NOT fixtures. Messages the
example set carries only partially are constructed from the corpus line
and marked so in the comment above the constant. The 004 examples are
quoted from the corpus messages the spec names.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from analyst.domain.channel.facts import (
    AMBIGUOUS_TICKER,
    BULK_TARGET_UNCLEAR,
    CHART_AUTHORITATIVE,
    LEVEL_ON_CHART,
    TIME_INTERPOLATED,
    FactKind,
    InterpretedFact,
    Level,
    Side,
)
from analyst.domain.channel.observation import SourceObservation
from analyst.ports.profile import ChannelProfileProtocol
from analyst.profiles.traders_team import TradersTeamTextProfile

_TZ = timezone(timedelta(hours=6))
_TIME = datetime(2026, 1, 8, 20, 45, tzinfo=_TZ)

# Verbatim corpus messages (NOTES-text-grammar.md, EXAMPLE-SET.md).
ANNOUNCEMENT_MARKET_8704 = "📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1"
ANNOUNCEMENT_PENDING_8742 = (
    "📌 BTC / USDT - 1D\n\n"
    "Новая отложка на 3 СП по голубым линиям, без тейка\n\n#btc_l_23"
)
# 9202: the mode line embeds a PREVIOUS deal's outcome — E05: one fact.
ANNOUNCEMENT_EMBEDDED_9202 = (
    "📌 LTC / USDT - 1D\n\n"
    "С текущих (т.к. прошлый #ltc_l_7 выбил последнюю треть в БУ)\n\n#ltc_l_8"
)
ANNOUNCEMENT_SHORT_8833 = (
    "📌 Открыл хэдж-шорты на 1D-ТФ:\n\n1) BTC - на 3 СП\n2) ETH - на 3 СП\n"
    "3) XRP - на 1 СП\n\n#btc_s_6 | #eth_s_5 | #xrp_s_2"
)
HEDGE_HEADER_8833 = "📌 Открыл хэдж-шорты на 1D-ТФ:"
PENDING_CHANGE_8701 = "#1000pepe_l_25 - поменял отложку"
MANUAL_ENTRY_8755 = "#jto_l_3 - активировал вручную прямо у ТВХ, по 0.4515$"
# 017 — verbatim corpus lines of the O17 entry families.
CANCEL_FORWARD_8706 = "#wlfi_l_1 - снял эту отложку"
CANCEL_BARE_8716 = "#dusk_l_4 - снял отложку"
CANCEL_REVERSED_8782 = "#scrt_l_2 - эту отложку снял"
CANCEL_REVERSED_TOO_8786 = "#dusk_l_5 - эту отложку тоже снял"
CANCEL_UBRAL_8971 = "#blur_l_3 - убрал отложку"
CANCEL_BULK_9046 = "Снял все оставшимся отложки, которые не откупились"
CANCEL_UNBOUND_9001_HEAD = "⚠️ ВСЕ оставшиеся отложки пока что снял"
COMPOSITE_MARKET_8908 = (
    "#icp_l_2 - убрал отложку, вошел по текущим с новыми параметрами сделки"
)
COMPOSITE_TF_8752 = (
    "#chz_l_4 - поменял ТФ на 4H, параметры сделки и вошел по текущим "
    "(на равных 2 тейка)"
)
RETURN_PENDING_8732 = "#dusk_l_4 - вернул отложку с новыми параметрами"
TP_SPLIT_8757 = "#hype_l_8 - разделил тейк пополам"
# 8702's TP line, verbatim, standing alone: the corpus has no standalone
# TP-with-price message (8702's TP is stacked under its exit).
TP_WITH_PRICE_8702_LINE = "На остаток тейк на 103890$"
STACKED_EXIT_8702 = (
    "#btc_l_22 - по 97000$ закрыл 2/3 позы\n\n"
    "На остаток тейк на 103890$\n\nСтоп в БУ"
)
# 8936: exit + TP + stop, the only corpus stack where every price is in
# text — pins the line-scoped price extraction (E21).
STACKED_PRICES_8936 = (
    "#btc_l_22 - по этой покупке на 3 СП закрываю 80% позы\n\n"
    "На остаток ставлю тейк - 77690$\n\nСтоп в БУ, на 64330$"
)
BU_REPLY_8703 = "БУ на 86230 имеется ввиду"
BU_PLAIN_9066 = "#inj_l_5 - стоп перевел в БУ"
# 8925: the ONE corpus «Стоп в БУ пока что НЕ» message (NOTES §4),
# not in the example set — verbatim.
STOP_IN_BU_NOT_YET_8925 = "#ton_l_9 - закрыл треть\n\nСтоп в БУ пока что НЕ перевожу"
PARTIAL_THIRD_9087 = "#aero_l_3 - зафиксировал треть\n\nБез БУ пока"
# «Без БУ» alone (no exit verb): the O3 take-now reading — constructed
# envelope on the verbatim phrase (E18's second line).
BEZ_BU_ONLY = "Без БУ пока"
FINAL_WELL_DONE_9195 = (
    "#zec_l_15 - закрыл финальный тейк. "
    "Сняли почти +33% чистого роста менее чем за 3 дня\n\nWell Done"
)
BULK_CLOSE_8789 = "#vvv_l_2 и #trx_l_8\n\nЗакрыл этих с мини-профитом"
BULK_KEEP_8712 = (
    "Вышел из всех лонгов, кроме:\n\n#bnb_l_19\n#btc_l_22\n#eth_l_19\n"
    "#sol_l_23\n#zen_l_1\n#dash_l_5\n#xmr_l_2\n\n—\n\n"
    "Трамп с Гренландией внес свои коррективы…"
)
EQUAL_TP_8793 = "#sol_l_24 - выставил 2 равных тейка"
MANUAL_TP_CLOSE_8776 = "#cc_l_1 - первый тейк закрыл вручную\n\nСтоп в БУ"
STOP_OUT_INLINE_DEAL_8723 = (
    "#xmr_l_2 - выбил остатки в БУ\n\nПоставил новую отложку по дневке\n\n#xmr_l_3"
)
BUYBACK_REVERSAL_9165 = (
    "Отмена, откупаю все это обратно, плюс-минус по тем же ценам "
    "с тем же остаточным PnL что и закрыл. Прямо перед новостью про Иран"
)
# Hedge-intent prose, verbatim fragment of 8804's tail (Q5/E35).
HEDGE_PROSE_8804_TAIL = (
    "а там уже буду думать что делать дальше (возможно захэджируюсь шортом)"
)
# 8921: the «без фиксаций и без БУ» status line, verbatim.
STATUS_NO_FIXES_8921 = "по #neo_l_3 сделка открыта, там пока без фиксаций и без БУ"
SIZE_OVERRIDE_8804 = (
    "#btc_l_22 - по желтым линиям доберу BTC еще на 3 СП, если даст\n\n—\n\n"
    "Средняя входа у меня сейчас ~92000$, и текущая цена на 27% ниже моей ТВХ…"
)
# «на всю малину» never occurs in this sample (NOTES §4) — constructed on
# the CHANNEL-RULES vocabulary, per the O4 actionable-word list.
MALINA_SIZE = "#zen_l_1 - на всю малину"
PINNED_9280 = (
    "🔶 Вся важная информация по работе в текущем потоке собрана здесь.\n\n—\n\n"
    "1) САМОЕ ВАЖНОЕ - Как читать мои сделки (сокращения и т.п)…\n\n"
    "4) В классических торговых сделках мы переводим стоп в БУ всегда после "
    "взятия первого тейка, если я не написал обратного. Стоп в БУ - означает, "
    "что стоп мы переводим в Безубыток - на точку входа. если точек входа "
    "было несколько, то на усредненную… Стоп в БУ - фиксированный, не "
    "триггерный. Остальные стопы (СТ и ГП) - триггерные."
)
MARKET_INFO_8813 = (
    "Конечно, вся эта ситуация с Ираном снова начинает путать мне все карты…"
)
# 004 — verbatim corpus messages of the residual action shapes.
MIXED_ACTIONS_8803 = (
    "#link_l_11 - этот откупился\n\n"
    "А вот эти 2 лимитки снял:\n\n"
    "#zec_l_10\n#trx_l_9\n\n"
    "—\n\n"
    "Достаточно, теперь просто жду. Ситуация конечно неприятная, но это "
    "не будет продолжаться долго без существенных отскоков, тем более "
    "что с первой половины ноября цена еще ни разу не отретестила "
    "200Д-МА снизу вверх, а любая медвежка до этого всегда шла через "
    "ретест либо 200 либо 365Д мувингов"
)
FUTURE_PENDING_8794 = (
    "#eth_l_19 - здесь вышел по 2375$, около ноля\n\n"
    "Поменяю отложку, учитывая уже набранный объем позы на других активах"
)
SIZE_REPORT_9175 = (
    "#link_l_11 - закрыл второй тейк\n\n"
    "Сделка закрыта ✔\n\n"
    "+1.5 СП (в сделке было 2СП)"
)
SIZE_REPORT_9227 = (
    "#bnb_l_19 - закрыл треть\n\n"
    "Без БУ\n\n"
    "Тоже еще из старых лонгов, на 2 СП"
)
SIZE_REPORT_9255 = (
    "#sol_l_24 - спустя долгое время закрыт первый тейк\n\n"
    "Без БУ пока\n\n"
    "В сделке 2 СП"
)
ADDON_DEFERRED_TP_8779 = (
    "#bnb_l_19 - по голубым линиям добавлюсь еще на 2 СП\n\nБез тейка"
)
DEFERRED_LEVELS_9166 = (
    "Откупаю но тот же объем что оставался в сделках, имеется ввиду\n\n"
    "Пока что без стопа и тейка, выставлю позже"
)
# 9164's line is partial-verbatim (the first tags of its 12): the test
# needs the reply chain that resolves 9166's deal, not the full list.
BULK_TAGLIST_9164_PARTIAL = (
    "#icp_l_4\n#fil_l_4\n#op_l_5\n\n—\n\n"
    "Закрыл все эти оставшиеся лонги в общий убыток. "
    "Буду пробовать откупать ниже"
)
GOTOV_FINAL_8843 = "#zec_l_11 - откупился и быстро закрыл тейк\n\nГотов ✔️"
# The corpus has no standalone «Готов ✔️» message — constructed on the
# verbatim line (the spec asks for it).
GOTOV_STANDALONE = "Готов ✔️"
REMAINDER_EVIDENCE_9077 = (
    "#dusk_l_7 - закрыл еще треть\n\n"
    "на руках осталась 1/3 позы\n\n"
    "Стоп в БУ"
)
KEEP_EXCEPTION_9001 = "⚠️ ВСЕ оставшиеся отложки пока что снял\n\n* Кроме товарки"
BULK_VERB_TAGLIST_9092 = (
    "#algo_l_11 и #near_l_6 закрыл с небольшим убытком\n\n"
    "Сразу не пошло, и я не стану рисковать оттягивая до основного "
    "стопа, т.к. технически тренд внутри дня поменялся"
)


def _observation(
    message_id: int,
    text: str,
    *,
    time: datetime | None = _TIME,
    reply_to: int | None = None,
) -> SourceObservation:
    return SourceObservation(
        message_id=message_id,
        time=time,
        from_name="Traders team by Mozart" if time is not None else None,
        text=text,
        photo_paths=(),
        thumb_paths=(),
        edited=False,
        reply_to_message_id=reply_to,
        source_page="messages.html",
    )


def _expected(
    message_id: int,
    time: datetime | None,
    kind: FactKind,
    *,
    deal_id: str | None = None,
    deal_by_reply_only: bool = False,
    ticker: str | None = None,
    side: Side | None = None,
    timeframe: str | None = None,
    mode: str | None = None,
    levels: tuple[Level, ...] = (),
    share: float | None = None,
    share_verbatim: str | None = None,
    share_scope: str | None = None,
    size_sp: int | None = None,
    size_semantics: str | None = None,
    negated: bool = False,
    uncertainty: tuple[str, ...] = (),
    evidence: tuple[str, ...] = (),
    continuation: bool | None = None,
) -> InterpretedFact:
    return InterpretedFact(
        message_id=message_id,
        time=time,
        continuation=time is None if continuation is None else continuation,
        deal_id=deal_id,
        deal_by_reply_only=deal_by_reply_only,
        ticker=ticker,
        side=side,
        timeframe=timeframe,
        kind=kind,
        mode=mode,
        levels=levels,
        share=share,
        share_verbatim=share_verbatim,
        share_scope=share_scope,
        size_sp=size_sp,
        size_semantics=size_semantics,
        negated=negated,
        uncertainty=uncertainty,
        evidence=evidence,
    )


def _parse(*observations: SourceObservation) -> list[InterpretedFact]:
    return list(TradersTeamTextProfile().parse_all(observations))


def test_announcement_market() -> None:
    # The typed assignment also pins ChannelProfileProtocol conformance
    # (checked by pyright, not just at runtime).
    profile: ChannelProfileProtocol = TradersTeamTextProfile()
    facts = list(profile.parse_all([_observation(8704, ANNOUNCEMENT_MARKET_8704)]))
    assert facts == [
        _expected(
            8704,
            _TIME,
            FactKind.DEAL_ANNOUNCED,
            deal_id="zen_l_1",
            ticker="ZEN",
            side=Side.LONG,
            timeframe="1D",
            mode="current",
            levels=(Level(None, True, "entry"),),
            size_sp=1,  # O18: the visible default (no size stated)
            uncertainty=("size_source: default", LEVEL_ON_CHART),
            evidence=("📌 ZEN / USDT - 1D", "С текущих"),
        )
    ]


def test_announcement_pending() -> None:
    facts = _parse(_observation(8742, ANNOUNCEMENT_PENDING_8742))
    assert facts == [
        _expected(
            8742,
            _TIME,
            FactKind.DEAL_ANNOUNCED,
            deal_id="btc_l_23",
            ticker="BTC",
            side=Side.LONG,
            timeframe="1D",
            mode="pending",
            levels=(
                Level(None, True, "entry", note="по голубым линиям"),
                Level(None, True, "take", note="tp deferred"),
            ),
            size_sp=3,
            uncertainty=(LEVEL_ON_CHART,),
            evidence=(
                "📌 BTC / USDT - 1D",
                "Новая отложка на 3 СП по голубым линиям, без тейка",
            ),
        )
    ]


def test_announcement_embedded_reference_single_fact() -> None:
    # 9202 (E05): the mode line quotes a PREVIOUS deal's outcome — the
    # tag inside prose is context, not an announced deal: ONE fact, for
    # ltc_l_8 (the bare tag line), no stop-out for ltc_l_7.
    facts = _parse(_observation(9202, ANNOUNCEMENT_EMBEDDED_9202))
    assert facts == [
        _expected(
            9202,
            _TIME,
            FactKind.DEAL_ANNOUNCED,
            deal_id="ltc_l_8",
            ticker="LTC",
            side=Side.LONG,
            timeframe="1D",
            mode="current",
            levels=(Level(None, True, "entry"),),
            size_sp=1,  # O18: the visible default (no size stated)
            uncertainty=("size_source: default", LEVEL_ON_CHART),
            evidence=(
                "📌 LTC / USDT - 1D",
                "С текущих (т.к. прошлый #ltc_l_7 выбил последнюю треть в БУ)",
            ),
        )
    ]


def test_announcement_hedge_short_multi_deal() -> None:
    facts = _parse(_observation(8833, ANNOUNCEMENT_SHORT_8833))
    assert facts == [
        _expected(
            8833,
            _TIME,
            FactKind.DEAL_ANNOUNCED,
            deal_id="btc_s_6",
            ticker="btc",
            side=Side.SHORT,
            timeframe="1D",
            mode="hedge_short",
            levels=(Level(None, True, "entry"),),
            size_sp=3,
            uncertainty=(LEVEL_ON_CHART,),
            evidence=(HEDGE_HEADER_8833, "1) BTC - на 3 СП"),
        ),
        _expected(
            8833,
            _TIME,
            FactKind.DEAL_ANNOUNCED,
            deal_id="eth_s_5",
            ticker="eth",
            side=Side.SHORT,
            timeframe="1D",
            mode="hedge_short",
            levels=(Level(None, True, "entry"),),
            size_sp=3,
            uncertainty=(LEVEL_ON_CHART,),
            evidence=(HEDGE_HEADER_8833, "2) ETH - на 3 СП"),
        ),
        _expected(
            8833,
            _TIME,
            FactKind.DEAL_ANNOUNCED,
            deal_id="xrp_s_2",
            ticker="xrp",
            side=Side.SHORT,
            timeframe="1D",
            mode="hedge_short",
            levels=(Level(None, True, "entry"),),
            size_sp=1,
            uncertainty=(LEVEL_ON_CHART,),
            evidence=(HEDGE_HEADER_8833, "3) XRP - на 1 СП"),
        ),
    ]


def test_entry_change_pending() -> None:
    facts = _parse(_observation(8701, PENDING_CHANGE_8701))
    assert facts == [
        _expected(
            8701,
            _TIME,
            FactKind.ENTRY_CHANGE,
            deal_id="1000pepe_l_25",
            ticker="1000pepe",
            side=Side.LONG,
            # O17: «поменял отложку» is cancel + place of a pending —
            # mode "pending" (the announcement vocabulary reused).
            mode="pending",
            levels=(Level(None, True, "entry"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("#1000pepe_l_25 - поменял отложку",),
        )
    ]


def test_entry_change_manual_activation_with_price() -> None:
    facts = _parse(_observation(8755, MANUAL_ENTRY_8755))
    assert facts == [
        _expected(
            8755,
            _TIME,
            FactKind.ENTRY_CHANGE,
            deal_id="jto_l_3",
            ticker="jto",
            side=Side.LONG,
            levels=(Level(0.4515, False, "entry"),),
            # O8: a text-decimal price — the chart is the authority.
            uncertainty=(CHART_AUTHORITATIVE,),
            evidence=("#jto_l_3 - активировал вручную прямо у ТВХ, по 0.4515$",),
        )
    ]


def test_pending_cancel_is_entry_cancel_forward_word_order() -> None:
    # 8706: «снял эту отложку» — cancel-only, no place half → the O17
    # ENTRY_CANCEL kind; the fact shape is today's ENTRY_CHANGE shape
    # (same deal binding, levels, uncertainty).
    facts = _parse(_observation(8706, CANCEL_FORWARD_8706))
    assert facts == [
        _expected(
            8706,
            _TIME,
            FactKind.ENTRY_CANCEL,
            deal_id="wlfi_l_1",
            ticker="wlfi",
            side=Side.LONG,
            levels=(Level(None, True, "entry"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("#wlfi_l_1 - снял эту отложку",),
        )
    ]


def test_pending_cancel_reversed_word_order_and_too() -> None:
    # 8716/8782/8786: «эту отложку снял» (reversed) and «эту отложку
    # тоже снял» (the «тоже» inside the gap) — both word orders of the
    # cancel verb land ENTRY_CANCEL; no mode is ever set.
    facts = _parse(
        _observation(8716, CANCEL_BARE_8716),
        _observation(8782, CANCEL_REVERSED_8782),
        _observation(8786, CANCEL_REVERSED_TOO_8786),
    )
    assert [(fact.message_id, fact.kind) for fact in facts] == [
        (8716, FactKind.ENTRY_CANCEL),
        (8782, FactKind.ENTRY_CANCEL),
        (8786, FactKind.ENTRY_CANCEL),
    ]
    assert all(fact.mode is None for fact in facts)
    assert all(fact.deal_id is not None for fact in facts)


def test_pending_cancel_убрал_verb_family() -> None:
    # 8971: «убрал отложку» — the убрал cancel verb beside «отложк»,
    # NO place companion → ENTRY_CANCEL (contrast 8908 below, where
    # the market companion keeps the composite).
    facts = _parse(_observation(8971, CANCEL_UBRAL_8971))
    assert facts == [
        _expected(
            8971,
            _TIME,
            FactKind.ENTRY_CANCEL,
            deal_id="blur_l_3",
            ticker="blur",
            side=Side.LONG,
            levels=(Level(None, True, "entry"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("#blur_l_3 - убрал отложку",),
        )
    ]


def test_pending_cancel_unbound_bulk_line() -> None:
    # 9046: «Снял все оставшимся отложки …» — a bulk pending cancel
    # with no deal tag and no reply: cancel-only, unbound (the
    # no_source_binding path downstream).
    facts = _parse(_observation(9046, CANCEL_BULK_9046))
    assert facts == [
        _expected(
            9046,
            _TIME,
            FactKind.ENTRY_CANCEL,
            deal_id=None,
            levels=(Level(None, True, "entry"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("Снял все оставшимся отложки, которые не откупились",),
        )
    ]


def test_market_companion_cancel_stays_entry_change_mode_none() -> None:
    # 8908: «убрал отложку, вошел по текущим …» — a cancel verb WITH a
    # market companion: the composite stays ENTRY_CHANGE and mode
    # stays None (the resend path NEVER derives market; the ruling's
    # «keep null», family C).
    facts = _parse(_observation(8908, COMPOSITE_MARKET_8908))
    entry = [fact for fact in facts if fact.kind is FactKind.ENTRY_CHANGE]
    assert len(entry) == 1
    fact = entry[0]
    assert fact.deal_id == "icp_l_2"
    assert fact.mode is None
    assert fact.levels == (Level(None, True, "entry"),)
    assert fact.uncertainty == (LEVEL_ON_CHART,)


def test_tf_change_with_market_entry_keeps_mode_none() -> None:
    # 8752: «поменял ТФ … вошел по текущим» — no отложка word at all,
    # the place half is market: mode stays None (contrast 8751
    # «поменял отложку и ТФ» → pending).
    facts = _parse(_observation(8752, COMPOSITE_TF_8752))
    entry = [fact for fact in facts if fact.kind is FactKind.ENTRY_CHANGE]
    assert len(entry) == 1
    fact = entry[0]
    assert fact.deal_id == "chz_l_4"
    assert fact.mode is None


def test_returned_pending_places_mode_pending() -> None:
    # 8732: «вернул отложку с новыми параметрами» — the вернул change
    # verb re-places a pending: mode "pending" (LIMIT downstream);
    # dusk_l_4's cancel-then-replace timeline is the ledger test's.
    facts = _parse(_observation(8732, RETURN_PENDING_8732))
    assert facts == [
        _expected(
            8732,
            _TIME,
            FactKind.ENTRY_CHANGE,
            deal_id="dusk_l_4",
            ticker="dusk",
            side=Side.LONG,
            mode="pending",
            levels=(Level(None, True, "entry"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("#dusk_l_4 - вернул отложку с новыми параметрами",),
        )
    ]


def test_tp_change_on_chart_and_with_price() -> None:
    facts = _parse(
        _observation(8757, TP_SPLIT_8757),
        _observation(99002, TP_WITH_PRICE_8702_LINE),
    )
    assert facts == [
        _expected(
            8757,
            _TIME,
            FactKind.TP_CHANGE,
            deal_id="hype_l_8",
            ticker="hype",
            side=Side.LONG,
            levels=(Level(None, True, "take", note="split"),),
            share=0.5,
            share_verbatim="пополам",
            share_scope="of_rung",
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("#hype_l_8 - разделил тейк пополам",),
        ),
        _expected(
            8757,
            _TIME,
            FactKind.TP_CHANGE,
            deal_id="hype_l_8",
            ticker="hype",
            side=Side.LONG,
            levels=(Level(None, True, "take", note="split"),),
            share=0.5,
            share_verbatim="пополам",
            share_scope="of_rung",
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("#hype_l_8 - разделил тейк пополам",),
        ),
        _expected(
            99002,
            _TIME,
            FactKind.TP_CHANGE,
            levels=(Level(103890.0, False, "take"),),
            uncertainty=(CHART_AUTHORITATIVE,),
            evidence=("На остаток тейк на 103890$",),
        ),
    ]


def test_stacked_message_three_actions() -> None:
    # 8702 (E16), the canonical triple stack: exit + TP-for-remainder +
    # «Стоп в БУ» — ALL emitted, in text order (spec 003). The exit price
    # stays verbatim in evidence (no exit-price slot in the contract).
    facts = _parse(_observation(8702, STACKED_EXIT_8702, reply_to=8682))
    assert facts == [
        _expected(
            8702,
            _TIME,
            FactKind.EXIT_PARTIAL,
            deal_id="btc_l_22",
            ticker="btc",
            side=Side.LONG,
            share=2 / 3,
            share_verbatim="2/3",
            share_scope="original",
            evidence=("#btc_l_22 - по 97000$ закрыл 2/3 позы",),
        ),
        _expected(
            8702,
            _TIME,
            FactKind.TP_CHANGE,
            deal_id="btc_l_22",
            ticker="btc",
            side=Side.LONG,
            levels=(Level(103890.0, False, "take"),),
            uncertainty=(CHART_AUTHORITATIVE,),
            evidence=("На остаток тейк на 103890$",),
        ),
        _expected(
            8702,
            _TIME,
            FactKind.STOP_SET,
            deal_id="btc_l_22",
            ticker="btc",
            side=Side.LONG,
            levels=(Level(None, True, "stop", note="fixed at averaged entry"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("Стоп в БУ",),
        ),
    ]


def test_stacked_message_prices_from_own_lines() -> None:
    # 8936 (E21): every price sits in text — each fact's level takes the
    # price from ITS OWN marker line, not from the message zone.
    facts = _parse(_observation(8936, STACKED_PRICES_8936))
    assert facts == [
        _expected(
            8936,
            _TIME,
            FactKind.EXIT_PARTIAL,
            deal_id="btc_l_22",
            ticker="btc",
            side=Side.LONG,
            share=0.80,
            share_verbatim="80%",
            share_scope="original",
            evidence=("#btc_l_22 - по этой покупке на 3 СП закрываю 80% позы",),
        ),
        _expected(
            8936,
            _TIME,
            FactKind.TP_CHANGE,
            deal_id="btc_l_22",
            ticker="btc",
            side=Side.LONG,
            levels=(Level(77690.0, False, "take"),),
            uncertainty=(CHART_AUTHORITATIVE,),
            evidence=("На остаток ставлю тейк - 77690$",),
        ),
        _expected(
            8936,
            _TIME,
            FactKind.STOP_SET,
            deal_id="btc_l_22",
            ticker="btc",
            side=Side.LONG,
            levels=(Level(64330.0, False, "stop", note="fixed at averaged entry"),),
            uncertainty=(CHART_AUTHORITATIVE,),
            evidence=("Стоп в БУ, на 64330$",),
        ),
    ]


def test_breakeven_move() -> None:
    facts = _parse(_observation(9066, BU_PLAIN_9066))
    assert facts == [
        _expected(
            9066,
            _TIME,
            FactKind.BREAKEVEN_MOVE,
            deal_id="inj_l_5",
            ticker="inj",
            side=Side.LONG,
            levels=(Level(None, True, "stop"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("#inj_l_5 - стоп перевел в БУ",),
        )
    ]


def test_stop_in_bu_not_yet_two_facts() -> None:
    # 8925, the one corpus «Стоп в БУ пока что НЕ» (O3): the take WAS
    # made (the message's exit verb), the stop is NOT moved — exit fact
    # + stop-stays fact; the scope is decided, no scope-unclear flag.
    facts = _parse(_observation(8925, STOP_IN_BU_NOT_YET_8925))
    assert facts == [
        _expected(
            8925,
            _TIME,
            FactKind.EXIT_PARTIAL,
            deal_id="ton_l_9",
            ticker="ton",
            side=Side.LONG,
            share=1 / 3,
            share_verbatim="треть",
            share_scope="original",
            evidence=("#ton_l_9 - закрыл треть",),
        ),
        _expected(
            8925,
            _TIME,
            FactKind.STOP_SET,
            deal_id="ton_l_9",
            ticker="ton",
            side=Side.LONG,
            negated=True,
            levels=(Level(None, True, "stop", note="no BU move"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("Стоп в БУ пока что НЕ перевожу",),
        ),
    ]


def test_bez_bu_without_exit_verb_market_exit() -> None:
    # O3: «Без БУ» is an instruction — the take NOW (a market exit is
    # spawned: no levels, the verbatim rides the evidence) + the
    # stop-stays fact; NOT a breakeven move, NOT a negated exit.
    facts = _parse(
        _observation(8702, STACKED_EXIT_8702, reply_to=8682),
        _observation(9911, BEZ_BU_ONLY, reply_to=8702),
    )
    assert facts[3:] == [
        _expected(
            9911,
            _TIME,
            FactKind.EXIT_PARTIAL,
            deal_id="btc_l_22",
            deal_by_reply_only=True,
            ticker="btc",
            side=Side.LONG,
            evidence=("Без БУ пока",),
        ),
        _expected(
            9911,
            _TIME,
            FactKind.STOP_SET,
            deal_id="btc_l_22",
            deal_by_reply_only=True,
            ticker="btc",
            side=Side.LONG,
            negated=True,
            levels=(Level(None, True, "stop", note="no BU move"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("Без БУ пока",),
        ),
    ]


def test_exit_final_well_done() -> None:
    facts = _parse(_observation(9195, FINAL_WELL_DONE_9195))
    assert facts == [
        _expected(
            9195,
            _TIME,
            FactKind.EXIT_FINAL,
            deal_id="zec_l_15",
            ticker="zec",
            side=Side.LONG,
            evidence=(
                "#zec_l_15 - закрыл финальный тейк. "
                "Сняли почти +33% чистого роста менее чем за 3 дня",
                "Well Done",
            ),
        )
    ]


def test_exit_partial_third_bez_bu() -> None:
    # 9087 (E18) under O3: the exit verb's fact (share 1/3, not negated)
    # + the stop-stays fact — two facts, the BU default is an
    # instruction, not a withheld default riding the exit.
    facts = _parse(_observation(9087, PARTIAL_THIRD_9087))
    assert facts == [
        _expected(
            9087,
            _TIME,
            FactKind.EXIT_PARTIAL,
            deal_id="aero_l_3",
            ticker="aero",
            side=Side.LONG,
            share=1 / 3,
            share_verbatim="треть",
            share_scope="original",
            evidence=("#aero_l_3 - зафиксировал треть",),
        ),
        _expected(
            9087,
            _TIME,
            FactKind.STOP_SET,
            deal_id="aero_l_3",
            ticker="aero",
            side=Side.LONG,
            negated=True,
            levels=(Level(None, True, "stop", note="no BU move"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("Без БУ пока",),
        ),
    ]


def test_manual_first_take_close() -> None:
    # 8776 (E20/O9): the first take closed manually — market exit (no
    # share in text) + the TP level's cancellation + the stated
    # «Стоп в БУ» (stacking): three facts.
    facts = _parse(_observation(8776, MANUAL_TP_CLOSE_8776))
    # «cc» is a two-letter ticker (O1): every fact of the deal carries
    # ambiguous_ticker.
    assert facts == [
        _expected(
            8776,
            _TIME,
            FactKind.EXIT_PARTIAL,
            deal_id="cc_l_1",
            ticker="cc",
            side=Side.LONG,
            uncertainty=(AMBIGUOUS_TICKER,),
            evidence=("#cc_l_1 - первый тейк закрыл вручную",),
        ),
        _expected(
            8776,
            _TIME,
            FactKind.TP_CHANGE,
            deal_id="cc_l_1",
            ticker="cc",
            side=Side.LONG,
            levels=(
                Level(None, True, "take", note="tp level cancelled, taken at market"),
            ),
            uncertainty=(AMBIGUOUS_TICKER, LEVEL_ON_CHART),
            evidence=("#cc_l_1 - первый тейк закрыл вручную",),
        ),
        _expected(
            8776,
            _TIME,
            FactKind.STOP_SET,
            deal_id="cc_l_1",
            ticker="cc",
            side=Side.LONG,
            levels=(Level(None, True, "stop", note="fixed at averaged entry"),),
            uncertainty=(AMBIGUOUS_TICKER, LEVEL_ON_CHART),
            evidence=("Стоп в БУ",),
        ),
    ]


def test_equal_tp_two_halves() -> None:
    # 8793 (E39/O3): «выставил 2 равных тейка» — two TP levels, equal
    # halves: one TP_CHANGE fact PER LEVEL, share 1/2 each (no share
    # token in the text — share_verbatim stays None), prices on chart.
    facts = _parse(_observation(8793, EQUAL_TP_8793))
    assert facts == [
        _expected(
            8793,
            _TIME,
            FactKind.TP_CHANGE,
            deal_id="sol_l_24",
            ticker="sol",
            side=Side.LONG,
            levels=(Level(None, True, "take"),),
            share=1 / 2,
            share_scope="original",
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("#sol_l_24 - выставил 2 равных тейка",),
        ),
        _expected(
            8793,
            _TIME,
            FactKind.TP_CHANGE,
            deal_id="sol_l_24",
            ticker="sol",
            side=Side.LONG,
            levels=(Level(None, True, "take"),),
            share=1 / 2,
            share_scope="original",
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("#sol_l_24 - выставил 2 равных тейка",),
        ),
    ]


def test_exit_bulk_close_list() -> None:
    facts = _parse(_observation(8789, BULK_CLOSE_8789))
    assert facts == [
        _expected(
            8789,
            _TIME,
            FactKind.EXIT_BULK,
            deal_id="vvv_l_2",
            ticker="vvv",
            side=Side.LONG,
            evidence=("Закрыл этих с мини-профитом",),
        ),
        _expected(
            8789,
            _TIME,
            FactKind.EXIT_BULK,
            deal_id="trx_l_8",
            ticker="trx",
            side=Side.LONG,
            evidence=("Закрыл этих с мини-профитом",),
        ),
    ]


def test_exit_bulk_keep_list_after_divider() -> None:
    # 8712 (E12): «кроме:» names the survivors — per-deal facts are
    # negated; the commentary after the «—» divider never reclassifies
    # the action or leaks into evidence. O7: the keep-list no longer
    # adds bulk_target_unclear — resolution is engine work.
    facts = _parse(_observation(8712, BULK_KEEP_8712))
    assert [fact.deal_id for fact in facts] == [
        "bnb_l_19",
        "btc_l_22",
        "eth_l_19",
        "sol_l_23",
        "zen_l_1",
        "dash_l_5",
        "xmr_l_2",
    ]
    assert facts[0] == _expected(
        8712,
        _TIME,
        FactKind.EXIT_BULK,
        deal_id="bnb_l_19",
        ticker="bnb",
        side=Side.LONG,
        negated=True,
        evidence=("Вышел из всех лонгов, кроме:",),
    )
    for fact in facts[1:]:
        assert fact.kind is FactKind.EXIT_BULK
        assert fact.negated is True
        assert fact.uncertainty == ()
        assert fact.levels == ()
        assert fact.share is None
        assert fact.evidence == ("Вышел из всех лонгов, кроме:",)
    for fact in facts:
        assert all("Трамп" not in line for line in fact.evidence)


def test_exit_bulk_unknown_ticker_flagged() -> None:
    # O7 pass-1: a bare ticker with no deal anywhere in the stream is the
    # only bearer of bulk_target_unclear; a known ticker is not.
    facts = _parse(
        _observation(99500, "📌 BTC / USDT - 1D\n\nС текущих\n\n#btc_l_22"),
        _observation(99501, "Закрыл BTC и QQQ"),
    )
    bulk = [fact for fact in facts if fact.kind is FactKind.EXIT_BULK]
    assert [(fact.ticker, fact.uncertainty) for fact in bulk] == [
        ("BTC", (AMBIGUOUS_TICKER,)),
        ("QQQ", (AMBIGUOUS_TICKER, BULK_TARGET_UNCLEAR)),
    ]
    # The announcement planted the btc deal (pass-1 knowledge).
    assert facts[0].kind is FactKind.DEAL_ANNOUNCED
    assert facts[0].deal_id == "btc_l_22"


def test_buyback_reversal_unprocessed() -> None:
    # 9165 (E28/O7): «откупаю всё это обратно» is out of the standard
    # set — the whole message is UNPROCESSED: one fact, full text as
    # evidence, no deal attribution (no guessing).
    facts = _parse(_observation(9165, BUYBACK_REVERSAL_9165, reply_to=9164))
    assert facts == [
        _expected(
            9165,
            _TIME,
            FactKind.UNPROCESSED,
            deal_id=None,
            evidence=(BUYBACK_REVERSAL_9165,),
        )
    ]


def test_hedge_prose_unprocessed() -> None:
    # O5: hedge-intent prose («возможно захэджируюсь») is a deviation —
    # UNPROCESSED, not a hedge action.
    facts = _parse(_observation(9912, HEDGE_PROSE_8804_TAIL))
    assert facts == [
        _expected(
            9912,
            _TIME,
            FactKind.UNPROCESSED,
            deal_id=None,
            evidence=(HEDGE_PROSE_8804_TAIL,),
        )
    ]


def test_status_line_without_fixes_stays_commentary() -> None:
    # 8921: «без фиксаций и без БУ» is a STATUS note (no fixes — the O3
    # take-now reading cannot apply): deal commentary, no actions.
    facts = _parse(_observation(8921, STATUS_NO_FIXES_8921, reply_to=8915))
    assert facts == [
        _expected(
            8921,
            _TIME,
            FactKind.COMMENTARY,
            deal_id="neo_l_3",
            ticker="neo",
            side=Side.LONG,
            evidence=(STATUS_NO_FIXES_8921,),
        )
    ]


def test_stop_out_with_inline_announcement() -> None:
    # 8723 (E10): stop-out of xmr_l_2 + the inline new deal xmr_l_3 —
    # the announcement is emitted FIRST (spec 003 order), then the
    # stop-out. «по дневке» is not a contract timeframe token. O15: the
    # «в БУ» evidence carries the at-breakeven stop level (no price).
    facts = _parse(_observation(8723, STOP_OUT_INLINE_DEAL_8723, reply_to=8713))
    assert facts == [
        _expected(
            8723,
            _TIME,
            FactKind.DEAL_ANNOUNCED,
            deal_id="xmr_l_3",
            ticker="xmr",
            side=Side.LONG,
            mode="pending",
            levels=(Level(None, True, "entry"),),
            size_sp=1,
            uncertainty=("size_source: default", LEVEL_ON_CHART),
            evidence=("Поставил новую отложку по дневке", "#xmr_l_3"),
        ),
        _expected(
            8723,
            _TIME,
            FactKind.STOP_OUT,
            deal_id="xmr_l_2",
            ticker="xmr",
            side=Side.LONG,
            levels=(Level(None, False, "stop", note="at breakeven"),),
            evidence=("#xmr_l_2 - выбил остатки в БУ",),
        ),
    ]


# 9274, verbatim: the position-subject zero exit (O15) — the breakeven
# stop was hit; «Оба ранее поставленных тейка актуальны» below is TP
# status talk (no TP fact).
ZERO_EXIT_9274 = (
    "#ada_l_18 - эта также спустя долгое время наконец-то вышла в ноль"
    " (одна из нескольких оставшихся старых сделок с начала года)"
    "\n\nОба ранее поставленных тейка актуальны"
)
# 9014, verbatim: trader-subject zero exit — a plain deliberate close.
ZERO_EXIT_TRADER_9014 = "#rsr_l_7 - вышел в ноль"
# 8863, verbatim: the approximate «около ноля» — a market exit.
ZERO_EXIT_APPROX_8863 = "#near_l_4 - закрыл около ноля"
# 9045, verbatim: trader-subject «закрыл в ноль» with a stated share.
ZERO_CLOSE_TRADER_9045 = "#chr_l_7 - вторую половину закрыл в ноль"


def test_zero_exit_position_subject_is_stop_out() -> None:
    # O15: «вышла … в ноль» — the deal itself exited at the breakeven
    # stop: STOP_OUT with the at-breakeven level, never an exit fact.
    facts = _parse(_observation(9274, ZERO_EXIT_9274))
    assert facts == [
        _expected(
            9274,
            _TIME,
            FactKind.STOP_OUT,
            deal_id="ada_l_18",
            ticker="ada",
            side=Side.LONG,
            levels=(Level(None, False, "stop", note="at breakeven"),),
            evidence=(
                "#ada_l_18 - эта также спустя долгое время наконец-то"
                " вышла в ноль (одна из нескольких оставшихся старых"
                " сделок с начала года)",
            ),
        )
    ]


def test_zero_exit_neutral_and_plural_position_subjects() -> None:
    # The A1 family covers the neutral and plural position-subject
    # forms; the gap allows up to 30 characters between verb and «в
    # ноль» (9274's «наконец-то» sits between).
    for text in (
        "#zen_l_1 - наконец-то вышло в ноль",
        "#algo_l_1 - обе позиции давно уже вышли в ноль",
    ):
        facts = _parse(_observation(1, text))
        assert [fact.kind for fact in facts] == [FactKind.STOP_OUT]
        assert facts[0].levels == (Level(None, False, "stop", note="at breakeven"),)


def test_zero_exit_trader_subject_stays_exit() -> None:
    # O15 boundary: «вышел в ноль» (masculine — the trader acted) is a
    # plain deliberate full close, not a stop-out.
    facts = _parse(_observation(9014, ZERO_EXIT_TRADER_9014))
    assert facts == [
        _expected(
            9014,
            _TIME,
            FactKind.EXIT_FINAL,
            deal_id="rsr_l_7",
            ticker="rsr",
            side=Side.LONG,
            evidence=("#rsr_l_7 - вышел в ноль",),
        )
    ]


def test_zero_close_trader_subject_stays_exit() -> None:
    # O15 boundary: «закрыл в ноль» — the trader closed it himself.
    facts = _parse(_observation(9045, ZERO_CLOSE_TRADER_9045))
    assert facts == [
        _expected(
            9045,
            _TIME,
            FactKind.EXIT_FINAL,
            deal_id="chr_l_7",
            ticker="chr",
            side=Side.LONG,
            share=0.5,
            share_verbatim="половину",
            share_scope="all_remainder",
            evidence=("#chr_l_7 - вторую половину закрыл в ноль",),
        )
    ]


def test_approximate_zero_stays_exit() -> None:
    # O15 boundary: «около ноля» (genitive «ноля», approximate) is a
    # market exit, never the exact breakeven stop-out.
    facts = _parse(_observation(8863, ZERO_EXIT_APPROX_8863))
    assert facts == [
        _expected(
            8863,
            _TIME,
            FactKind.EXIT_FINAL,
            deal_id="near_l_4",
            ticker="near",
            side=Side.LONG,
            evidence=("#near_l_4 - закрыл около ноля",),
        )
    ]


def test_stop_out_without_bu_evidence_keeps_no_level() -> None:
    # Today's shape: a выбил-family stop-out with no «в БУ»/«в ноль»
    # evidence carries no stop level — the outcome was not stated to be
    # at breakeven.
    facts = _parse(_observation(1, "#zen_l_1 - выбило по стопу"))
    assert facts == [
        _expected(
            1,
            _TIME,
            FactKind.STOP_OUT,
            deal_id="zen_l_1",
            ticker="zen",
            side=Side.LONG,
            evidence=("#zen_l_1 - выбило по стопу",),
        )
    ]


def test_negated_intent_kills_the_zero_exit_line() -> None:
    # Guard order: a negated intent still kills the line BEFORE the
    # stop-out slot sees it — no stop_out, the message is commentary.
    facts = _parse(
        _observation(
            1, "#zen_l_1 - почти все вышли в ноль, но докупать не планирую"
        )
    )
    assert facts == [
        _expected(
            1,
            _TIME,
            FactKind.COMMENTARY,
            deal_id="zen_l_1",
            ticker="zen",
            side=Side.LONG,
            evidence=("#zen_l_1 - почти все вышли в ноль, но докупать не планирую",),
        )
    ]


def test_reply_chain_deal_resolution() -> None:
    # 8703 has no hashtag: its deal comes from the reply target 8702.
    # O6: trailing continuation (no next head) keeps the previous
    # head's time, flagged; O8: the text price is chart-authoritative.
    facts = _parse(
        _observation(8702, STACKED_EXIT_8702, reply_to=8682),
        _observation(8703, BU_REPLY_8703, time=None, reply_to=8702),
    )
    assert len(facts) == 4
    assert facts[3] == _expected(
        8703,
        _TIME,
        FactKind.BREAKEVEN_MOVE,
        deal_id="btc_l_22",
        deal_by_reply_only=True,
        ticker="btc",
        side=Side.LONG,
        levels=(Level(86230.0, False, "stop"),),
        uncertainty=(CHART_AUTHORITATIVE, TIME_INTERPOLATED),
        evidence=("БУ на 86230 имеется ввиду",),
        continuation=True,
    )


def test_joined_continuation() -> None:
    facts = _parse(
        _observation(8702, STACKED_EXIT_8702, reply_to=8682),
        _observation(8703, BU_REPLY_8703, time=None, reply_to=8702),
    )
    joined = facts[3]
    assert joined.message_id == 8703
    assert joined.time == _TIME
    assert joined.continuation is True
    assert joined.deal_by_reply_only is True
    assert TIME_INTERPOLATED in joined.uncertainty


def test_time_interpolation_between_heads() -> None:
    # O6: a continuation between two heads takes the midpoint of the
    # head timestamps, flagged; heads keep exact times, no flag.
    start = datetime(2026, 1, 8, 20, 0, tzinfo=_TZ)
    end = datetime(2026, 1, 8, 21, 0, tzinfo=_TZ)
    facts = _parse(
        _observation(99710, "#aero_l_1 - закрыл треть", time=start),
        _observation(99711, "#aero_l_1 - Стоп в БУ", time=None, reply_to=99710),
        _observation(99712, "#aero_l_1 - закрыл остаток", time=end),
    )
    assert [fact.kind for fact in facts] == [
        FactKind.EXIT_PARTIAL,
        FactKind.STOP_SET,
        FactKind.EXIT_FINAL,
    ]
    middle = facts[1]
    assert middle.message_id == 99711
    assert middle.time == datetime(2026, 1, 8, 20, 30, tzinfo=_TZ)
    assert TIME_INTERPOLATED in middle.uncertainty
    assert TIME_INTERPOLATED not in facts[0].uncertainty
    assert TIME_INTERPOLATED not in facts[2].uncertainty
    assert facts[0].time == start
    assert facts[2].time == end


def test_time_interpolation_splits_run() -> None:
    # O6: a run of two continuations splits the head interval evenly
    # (thirds of the span: 20:20 and 20:40 between 20:00 and 21:00).
    start = datetime(2026, 1, 8, 20, 0, tzinfo=_TZ)
    end = datetime(2026, 1, 8, 21, 0, tzinfo=_TZ)
    facts = _parse(
        _observation(99810, "#aero_l_1 - закрыл треть", time=start),
        _observation(99811, "#aero_l_1 - Стоп в БУ", time=None, reply_to=99810),
        _observation(99812, "#aero_l_1 - Стоп в БУ", time=None, reply_to=99810),
        _observation(99813, "#aero_l_1 - закрыл остаток", time=end),
    )
    assert facts[1].time == start + timedelta(minutes=20)
    assert facts[2].time == start + timedelta(minutes=40)
    assert facts[1].uncertainty == (LEVEL_ON_CHART, TIME_INTERPOLATED)
    assert facts[2].uncertainty == (LEVEL_ON_CHART, TIME_INTERPOLATED)


def test_size_override_with_divider() -> None:
    # «доберу … на 3 СП» dominates; the average-entry price after the «—»
    # divider must not leak into levels (level stays on the chart).
    # O14: the add-on line carries size_semantics="increment".
    facts = _parse(_observation(8804, SIZE_OVERRIDE_8804))
    assert facts == [
        _expected(
            8804,
            _TIME,
            FactKind.SIZE_OVERRIDE,
            deal_id="btc_l_22",
            ticker="btc",
            side=Side.LONG,
            size_sp=3,
            size_semantics="increment",
            levels=(Level(None, True, "extra_buy", note="по желтым линиям"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=(
                "#btc_l_22 - по желтым линиям доберу BTC еще на 3 СП, если даст",
            ),
        )
    ]


def test_full_malina_size_override() -> None:
    # O4: «на всю малину» stays actionable — a SIZE_OVERRIDE with the
    # full standard position, size 1 СП.
    facts = _parse(_observation(9913, MALINA_SIZE))
    assert facts == [
        _expected(
            9913,
            _TIME,
            FactKind.SIZE_OVERRIDE,
            deal_id="zen_l_1",
            ticker="zen",
            side=Side.LONG,
            size_sp=1,
            evidence=("#zen_l_1 - на всю малину",),
        )
    ]


def test_channel_meta_pinned_dictionary() -> None:
    # Message 9280 is the channel's own dictionary: pin marker, no deal
    # tag — its «Стоп в БУ»/«СТ»/«ГП» vocabulary is housekeeping, not orders.
    facts = _parse(_observation(9280, PINNED_9280))
    assert facts == [
        _expected(
            9280,
            _TIME,
            FactKind.CHANNEL_META,
            evidence=(
                "🔶 Вся важная информация по работе в текущем потоке "
                "собрана здесь.",
            ),
        )
    ]


def test_commentary_no_action() -> None:
    facts = _parse(_observation(8813, MARKET_INFO_8813))
    assert facts == [
        _expected(
            8813, _TIME, FactKind.COMMENTARY, evidence=(MARKET_INFO_8813,)
        )
    ]


def test_mixed_actions_tagged_exit_and_cancelled_pendings() -> None:
    # 8803: the exit line carries its own tag — EXIT_PARTIAL of link_l_11
    # (002 single-deal semantics); the cancel line («снял … лимитки») and
    # its following tag lines each name a cancelled pending — an
    # ENTRY_CANCEL per tag (O17: cancel-only, no place half); NO
    # EXIT_BULK; the «—» tail never reclassifies the actions.
    facts = _parse(_observation(8803, MIXED_ACTIONS_8803))
    assert facts == [
        _expected(
            8803,
            _TIME,
            FactKind.EXIT_PARTIAL,
            deal_id="link_l_11",
            ticker="link",
            side=Side.LONG,
            evidence=("#link_l_11 - этот откупился",),
        ),
        _expected(
            8803,
            _TIME,
            FactKind.ENTRY_CANCEL,
            deal_id="zec_l_10",
            ticker="zec",
            side=Side.LONG,
            levels=(Level(None, True, "entry"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("А вот эти 2 лимитки снял:", "#zec_l_10"),
        ),
        _expected(
            8803,
            _TIME,
            FactKind.ENTRY_CANCEL,
            deal_id="trx_l_9",
            ticker="trx",
            side=Side.LONG,
            levels=(Level(None, True, "entry"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("А вот эти 2 лимитки снял:", "#trx_l_9"),
        ),
    ]


def test_future_tense_pending_change() -> None:
    # 8794: «Поменяю отложку» — a future-tense entry verb beside «отложк»
    # is an ENTRY_CHANGE; attribution follows the standard rule (the
    # message's deal, eth_l_19); the under-resolution rides the
    # evidence, nothing invented. O17: a pending re-place — mode
    # "pending" (LIMIT by definition downstream).
    facts = _parse(_observation(8794, FUTURE_PENDING_8794))
    assert facts == [
        _expected(
            8794,
            _TIME,
            FactKind.EXIT_FINAL,
            deal_id="eth_l_19",
            ticker="eth",
            side=Side.LONG,
            evidence=("#eth_l_19 - здесь вышел по 2375$, около ноля",),
        ),
        _expected(
            8794,
            _TIME,
            FactKind.ENTRY_CHANGE,
            deal_id="eth_l_19",
            ticker="eth",
            side=Side.LONG,
            mode="pending",
            levels=(Level(None, True, "entry"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=(
                "Поменяю отложку, учитывая уже набранный объем позы "
                "на других активах",
            ),
        ),
    ]


def test_size_report_statement_forms() -> None:
    # 9175/9227/9255: «в сделке было 2СП», «на 2 СП», «В сделке 2 СП» —
    # one SIZE_REPORT per message, size_sp int, attributed to the
    # message's resolved deal; the taken amount («+1.5 СП») stays
    # evidence-only — no invented field.
    facts = _parse(
        _observation(9175, SIZE_REPORT_9175),
        _observation(9227, SIZE_REPORT_9227),
        _observation(9255, SIZE_REPORT_9255),
    )
    reports = [fact for fact in facts if fact.kind is FactKind.SIZE_REPORT]
    assert reports == [
        _expected(
            9175,
            _TIME,
            FactKind.SIZE_REPORT,
            deal_id="link_l_11",
            ticker="link",
            side=Side.LONG,
            size_sp=2,
            evidence=("+1.5 СП (в сделке было 2СП)",),
        ),
        _expected(
            9227,
            _TIME,
            FactKind.SIZE_REPORT,
            deal_id="bnb_l_19",
            ticker="bnb",
            side=Side.LONG,
            size_sp=2,
            evidence=("Тоже еще из старых лонгов, на 2 СП",),
        ),
        _expected(
            9255,
            _TIME,
            FactKind.SIZE_REPORT,
            deal_id="sol_l_24",
            ticker="sol",
            side=Side.LONG,
            size_sp=2,
            evidence=("В сделке 2 СП",),
        ),
    ]
    # The exit/stop facts of the same messages keep their 003 shapes.
    assert [fact.kind for fact in facts if fact.message_id == 9175] == [
        FactKind.EXIT_PARTIAL,
        FactKind.SIZE_REPORT,
    ]
    assert [fact.kind for fact in facts if fact.message_id == 9227] == [
        FactKind.EXIT_PARTIAL,
        FactKind.STOP_SET,
        FactKind.SIZE_REPORT,
    ]
    assert [fact.kind for fact in facts if fact.message_id == 9255] == [
        FactKind.EXIT_PARTIAL,
        FactKind.STOP_SET,
        FactKind.SIZE_REPORT,
    ]


def test_deferred_levels_on_buyback_followup() -> None:
    # 9166: «без стопа и тейка, выставлю позже» on a non-announcement —
    # a TP_CHANGE + STOP_SET with deferred levels; the NOTE is the
    # honesty carrier: NO LEVEL_ON_CHART (no level exists yet — it is
    # not on the chart, not set). The deal resolves through the reply
    # chain (icp_l_4); the exit line keeps its own fact.
    facts = _parse(
        _observation(9164, BULK_TAGLIST_9164_PARTIAL),
        _observation(9165, BUYBACK_REVERSAL_9165, reply_to=9164),
        _observation(9166, DEFERRED_LEVELS_9166, reply_to=9165),
    )
    assert [fact for fact in facts if fact.message_id == 9166] == [
        _expected(
            9166,
            _TIME,
            FactKind.EXIT_FINAL,
            deal_id="icp_l_4",
            deal_by_reply_only=True,
            ticker="icp",
            side=Side.LONG,
            evidence=("Откупаю но тот же объем что оставался в сделках, "
                      "имеется ввиду",),
        ),
        _expected(
            9166,
            _TIME,
            FactKind.TP_CHANGE,
            deal_id="icp_l_4",
            deal_by_reply_only=True,
            ticker="icp",
            side=Side.LONG,
            levels=(Level(None, True, "take", note="tp deferred"),),
            uncertainty=(),
            evidence=("Пока что без стопа и тейка, выставлю позже",),
        ),
        _expected(
            9166,
            _TIME,
            FactKind.STOP_SET,
            deal_id="icp_l_4",
            deal_by_reply_only=True,
            ticker="icp",
            side=Side.LONG,
            levels=(Level(None, True, "stop", note="stop deferred"),),
            uncertainty=(),
            evidence=("Пока что без стопа и тейка, выставлю позже",),
        ),
    ]


def test_deferred_take_on_addon_message() -> None:
    # 8779: «Без тейка» on a non-announcement revises the 003 «no extra
    # fact» — a TP_CHANGE with the deferred take level (no
    # LEVEL_ON_CHART); the size line keeps its SIZE_OVERRIDE shape.
    # O14: the add-on line carries size_semantics="increment".
    facts = _parse(_observation(8779, ADDON_DEFERRED_TP_8779))
    assert facts == [
        _expected(
            8779,
            _TIME,
            FactKind.SIZE_OVERRIDE,
            deal_id="bnb_l_19",
            ticker="bnb",
            side=Side.LONG,
            size_sp=2,
            size_semantics="increment",
            levels=(Level(None, True, "extra_buy", note="по голубым линиям"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("#bnb_l_19 - по голубым линиям добавлюсь еще на 2 СП",),
        ),
        _expected(
            8779,
            _TIME,
            FactKind.TP_CHANGE,
            deal_id="bnb_l_19",
            ticker="bnb",
            side=Side.LONG,
            levels=(Level(None, True, "take", note="tp deferred"),),
            uncertainty=(),
            evidence=("Без тейка",),
        ),
    ]


def test_strong_final_gotov_variant() -> None:
    # 8843: «Готов ✔️» joins the strong-final family — its line rides
    # the exit's evidence (the kind stays the buyback EXIT_PARTIAL); the
    # standalone form parses as EXIT_FINAL (constructed — the corpus
    # has no standalone «Готов» message).
    facts = _parse(
        _observation(8843, GOTOV_FINAL_8843),
        _observation(9914, GOTOV_STANDALONE),
    )
    assert facts == [
        _expected(
            8843,
            _TIME,
            FactKind.EXIT_PARTIAL,
            deal_id="zec_l_11",
            ticker="zec",
            side=Side.LONG,
            evidence=("#zec_l_11 - откупился и быстро закрыл тейк", "Готов ✔️"),
        ),
        _expected(9914, _TIME, FactKind.EXIT_FINAL, evidence=("Готов ✔️",)),
    ]


def test_remainder_line_rides_exit_evidence() -> None:
    # 9077: «на руках осталась 1/3 позы» — exit-adjacent info in the
    # exit's evidence; no new field, no computed share (the stated
    # «треть» stands).
    facts = _parse(_observation(9077, REMAINDER_EVIDENCE_9077))
    assert facts == [
        _expected(
            9077,
            _TIME,
            FactKind.EXIT_PARTIAL,
            deal_id="dusk_l_7",
            ticker="dusk",
            side=Side.LONG,
            share=1 / 3,
            share_verbatim="треть",
            share_scope="original",
            evidence=("#dusk_l_7 - закрыл еще треть", "на руках осталась 1/3 позы"),
        ),
        _expected(
            9077,
            _TIME,
            FactKind.STOP_SET,
            deal_id="dusk_l_7",
            ticker="dusk",
            side=Side.LONG,
            levels=(Level(None, True, "stop", note="fixed at averaged entry"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("Стоп в БУ",),
        ),
    ]


def test_keep_list_exception_rides_entry_evidence() -> None:
    # 9001: «* Кроме товарки» beside the pending-cancel rides the
    # ENTRY_CANCEL's evidence — no new flag, the closed uncertainty set
    # stays closed. O17: «ВСЕ оставшиеся отложки … снял» is cancel-only
    # (no place half, unbound) — FactKind.ENTRY_CANCEL.
    facts = _parse(_observation(9001, KEEP_EXCEPTION_9001))
    assert facts == [
        _expected(
            9001,
            _TIME,
            FactKind.ENTRY_CANCEL,
            deal_id=None,
            levels=(Level(None, True, "entry"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=(
                "⚠️ ВСЕ оставшиеся отложки пока что снял",
                "* Кроме товарки",
            ),
        )
    ]


def test_true_bulk_verb_line_with_tag_list() -> None:
    # Regression (004): the true bulk shapes stay EXIT_BULK per own tag
    # — the verb line with NO tag of its own (8789, the tag list on its
    # own line) and the verb line with the tag list ON it (9092).
    facts = _parse(
        _observation(8789, BULK_CLOSE_8789),
        _observation(9092, BULK_VERB_TAGLIST_9092),
    )
    assert [fact.kind for fact in facts] == [FactKind.EXIT_BULK] * 4
    assert [(fact.message_id, fact.deal_id) for fact in facts] == [
        (8789, "vvv_l_2"),
        (8789, "trx_l_8"),
        (9092, "algo_l_11"),
        (9092, "near_l_6"),
    ]


# 005 — O2 share scopes: the remainder semantics live in the line, beside
# the share token. Corpus lines verbatim (E40 8948, E24 8741, 9093).
SHARE_SCOPE_OF_REMAINDER_8948 = (
    "#aero_l_1 - закрыл ещё половину остатка\n\nПоследний ТП поднял повыше (см. скрин)"
)
SHARE_SCOPE_ALL_REMAINDER_8741 = (
    "#btc_l_22 - закрыл оставшуюся 1/3 лонга от 86230, по текущей цене (~87900$)"
)
SHARE_SCOPE_ALL_REMAINDER_9093 = (
    "#ena_l_6 - закрыл последнюю треть в текущий профит\n\nСделка закрыта ✔️"
)


def test_share_scope_of_remainder() -> None:
    # E40 (8948): «половину остатка» — the fraction applies to what
    # remains, not to the original position.
    facts = _parse(_observation(8948, SHARE_SCOPE_OF_REMAINDER_8948))
    exit_fact = facts[0]
    assert exit_fact.kind is FactKind.EXIT_PARTIAL
    assert exit_fact.share == 0.5
    assert exit_fact.share_scope == "of_remainder"


def test_share_scope_all_remainder() -> None:
    # E24 (8741) «оставшуюся 1/3» and 9093 «последнюю треть»: the fraction
    # names the remaining amount itself — consumed is all of it.
    fact_8741 = _parse(_observation(8741, SHARE_SCOPE_ALL_REMAINDER_8741))[0]
    assert fact_8741.share == 1 / 3
    assert fact_8741.share_scope == "all_remainder"
    fact_9093 = _parse(_observation(9093, SHARE_SCOPE_ALL_REMAINDER_9093))[0]
    assert fact_9093.share == 1 / 3
    assert fact_9093.share_scope == "all_remainder"


def test_share_scope_plain_share_is_original() -> None:
    # 9077: «на руках осталась 1/3 позы» states the remaining amount, but
    # the share token itself («еще треть») names a plain fraction of the
    # original allocation — no remainder pattern sits beside the token.
    facts = _parse(
        _observation(
            9077,
            "#dusk_l_7 - закрыл еще треть\n\n"
            "на руках осталась 1/3 позы\n\nСтоп в БУ",
        )
    )
    assert facts[0].share == 1 / 3
    assert facts[0].share_scope == "original"


# 006 — the profile defect layer: fixtures verbatim from the corpus
# messages the spec's root-cause table names.
MARKET_PROSE_CLOSED_NOUN_9293 = (
    "🟣 По рынку ничего нового сказать не могу, пока что все стоит "
    "буквально на месте\n\n"
    "Вот еще INJ из интересных проектов вроде стал выглядеть более-менее "
    "(но опять же, пока BTC в диапазоне, вероятность для альты сильно "
    "смазана).\n\n"
    "По срокам проведения ТК я говорил уже не раз - не стоит переживать. "
    "Тот факт, что прошло уже 10 дней а еще нет никакого результата "
    "говорит только о состоянии рынка, а не об оставшихся сроках до "
    "закрытия потока"
)
FUTURE_INTENT_EXIT_9283 = (
    "Как я уже сказал во вчерашнем ролике, дергаться прямо сейчас "
    "особых причин нет\n\n"
    "С любых цен мы будем заходить в альты только в одном случае: "
    "биткоин снова закрывается дневкой хотя бы выше 85.5к $\n\n"
    "В другом случае, мы будем откупать альту на дальнейшем падении, "
    "примерно в диапазоне 75-77к $ за 1 BTC"
)
# O16 (016) — вербатимные строки корпуса: рамки не-действия (exit из
# них не рождается) и контрольные строки легитимных семей.
RETROSPECTIVE_9090_LINE = (
    "Тем не менее, бОльшая часть сделка закрыта с профитом ✔️"
)
STOP_OUT_9090 = (
    "#dusk_l_7 - оставшаяся треть вылетела в БУ\n\n"
    "Тем не менее, бОльшая часть сделка закрыта с профитом ✔️"
)
MODAL_CLOSE_8855 = (
    "Если будет расти - будет сильный рост, если падать - с неохотой, "
    "поэтому часть сделок можно будет закрыть с небольшим убытком в "
    "случае негатива. А вот в случае позитива. профит будет прямо хорош"
)
GAP_OBJECT_8710 = (
    "Быстро сейчас вряд ли что-то будет, нужно ждать откатов и "
    "консолидаций. Но единичные альты начали закрывать разрыв от 10 "
    "октября, а это прокси будущего, более широкого ретеста"
)
QUOTED_STATE_8955 = (
    "Ормузский пролив снова закрыли и все чуть пролилось, сейчас так и "
    "будем прыгать от \"открыто\" к \"закрыто\" и обратно, но по другому "
    "никак ... )"
)
INSTRUMENTAL_9167 = (
    "Я вот про это. Неудачно конечно получилось с ранним закрытием, но "
    "здесь не угадаешь, и по сути там мало что меняется, т.к. вернулся "
    "тем же объемом что оставался в сделке, может только с разницей в "
    "1-2% от быстрого скачка + комиссии"
)
FUTURE_WEEK_9301 = (
    "Засада конечно вышла с этим взломом Бинанс (надеюсь у вас все в "
    "порядке) и на цену это не могло не повлиять. Хотя, на удивление, "
    "обвал не был сильным. Сейчас буду смотреть как закроется неделя "
    "(уже пошли выплаты пострадавшим) и по итогу приму дальнейшее "
    "решение - закрыть РИСК-позиции или пока что оставить"
)
# Контроль: связанное пассивное эхо (9049) и «готово» с размышлением
# (8941) — легитимные exit-семьи, байт-в-байт.
BOUND_ECHO_9049 = "#ar_l_7 - прошил финальный тейк\n\nСделка закрыта ✅"
READY_WITH_MUSING_8941 = (
    "#btc_l_22 - готово, можно было и подождать, буквально через пол "
    "часа Ормуз был открыт, но разница небольшая"
)
ASSET_TAKE_8891 = "#xag_l_1 - серебро закрыло последний тейк"
# Конструированная строка формы корпуса: негация exit-глагола рядом с
# новыми стражами (порядок проверок не меняется).
NEGATED_EXIT_LINE = "#near_l_9 - шорты пока не закрываю"
TP_STATUS_ABBREV_9176 = (
    "#sol_l_24 - солана снова оживает, оба поставленных ранее ТП актуальны"
)
TP_NO_CHANGE_UPPER_8882_LINE = (
    "#xag_l_1 - закрыл половину остатка, верхний ТП без изменений"
)
TP_HIT_UPPER_8947 = (
    "#chr_l_5 - эх, каплю не достало до верхнего ТП на байбите\n\n"
    "Закрыл еще половину остатка по текущей цене"
)
SPLIT_HALF_8756 = "#jto_l_3 - разбил тейк пополам"
SPLIT_IN_N_8763 = "#rose_l_8 - это разделил на 2 тейка"
TP_ORDINAL_8948 = (
    "#aero_l_1 - закрыл ещё половину остатка\n\n"
    "Последний ТП поднял повыше (см. скрин)"
)
BULK_SIDE_9277 = (
    "Закрыл все оставшиеся лонги, КРОМЕ: BTC, ETH, BNB, XMR, SOL, "
    "ADA, TRX и AVAX"
)
SIZE_DEFAULT_9015 = "Сократился в позах, т.к. прошлая 4H-свеча в BTC спорная"
SIZE_STATED_GAP_8774 = (
    "#eth_l_19 - поменял параметры добора и увеличил объем добора до 3 СП"
)
# O14 closed the 8774 gap: «добор(а) … до N СП» parses. The O12 rule
# (the default never fills a stated size) stays pinned on the BARE
# target form — no «добор» noun, no parse.
SIZE_STATED_BARE_8000 = "#eth_l_19 - увеличил объем до 3 СП"


def test_exit_verb_finiteness_verbal_noun_is_commentary() -> None:
    # 9293: «…до закрытия потока» — the verbal noun is market prose,
    # no exit fact, no bare-ticker pickup (fix 1 + fix 3).
    facts = _parse(_observation(9293, MARKET_PROSE_CLOSED_NOUN_9293))
    assert [fact.kind for fact in facts] == [FactKind.COMMENTARY]


def test_exit_verb_finiteness_third_person_market_prose() -> None:
    # 9283: «будем откупать» (future infinitive) and «закрывается»
    # (3rd person) are intent/prose, not exits — the whole message is
    # commentary (fix 1 + fix 2).
    facts = _parse(_observation(9283, FUTURE_INTENT_EXIT_9283))
    assert [fact.kind for fact in facts] == [FactKind.COMMENTARY]


# -- O16 (016): non-action exit framing ----------------------------------


def test_retrospective_frame_yields_no_exit_fact() -> None:
    # 9090's second line — «тем не менее, бОльшая часть … закрыта»:
    # a retrospective summary, not an action. Standalone the line is
    # commentary; over the stop-out line NO second fact is born (the
    # dominant action already stands).
    standalone = _parse(_observation(9091, RETROSPECTIVE_9090_LINE))
    assert [fact.kind for fact in standalone] == [FactKind.COMMENTARY]
    stacked = _parse(_observation(9090, STOP_OUT_9090))
    assert [fact.kind for fact in stacked] == [FactKind.STOP_OUT]


def test_modal_conditional_close_is_commentary() -> None:
    # 8855: «можно будет закрыть» — a possibility, not a close.
    facts = _parse(_observation(8855, MODAL_CLOSE_8855))
    assert [fact.kind for fact in facts] == [FactKind.COMMENTARY]


def test_gap_object_close_is_commentary() -> None:
    # 8710: «закрывать разрыв» — the PRICE closes the gap, not the
    # position; the asset-subject take line stays a real exit.
    facts = _parse(_observation(8710, GAP_OBJECT_8710))
    assert [fact.kind for fact in facts] == [FactKind.COMMENTARY]
    control = _parse(_observation(8891, ASSET_TAKE_8891))
    assert [fact.kind for fact in control] == [FactKind.EXIT_FINAL]


def test_instrumental_verbal_noun_is_commentary() -> None:
    # 9167: «с ранним закрытием» — the instrumental verbal noun joins
    # the 006 genitive rule (9293's «до закрытия»): never an exit.
    facts = _parse(_observation(9167, INSTRUMENTAL_9167))
    assert [fact.kind for fact in facts] == [FactKind.COMMENTARY]


def test_future_reflexive_week_is_commentary() -> None:
    # 9301: «закроется неделя» — a week closes, not a position (the
    # line's «вышла» is «засада вышла», an impersonal mishap).
    facts = _parse(_observation(9301, FUTURE_WEEK_9301))
    assert [fact.kind for fact in facts] == [FactKind.COMMENTARY]


def test_quoted_state_words_are_commentary() -> None:
    # 8955: «от "открыто" к "закрыто"» — the strait's state words in
    # quotes (the line's «закрыли» is the strait too).
    facts = _parse(_observation(8955, QUOTED_STATE_8955))
    assert [fact.kind for fact in facts] == [FactKind.COMMENTARY]


def test_bound_passive_echo_stays_exit() -> None:
    # Control 9049: the channel's completion-report style — «Сделка
    # закрыта ✅» bound to a deal is a REAL final close.
    facts = _parse(_observation(9049, BOUND_ECHO_9049))
    assert [fact.kind for fact in facts] == [FactKind.EXIT_FINAL]
    assert facts[0].deal_id == "ar_l_7"


def test_ready_final_with_musing_stays_exit() -> None:
    # Control 8941: «готово» carries the exit; the trailing musing
    # «можно было и подождать» never suppresses it.
    facts = _parse(_observation(8941, READY_WITH_MUSING_8941))
    assert [fact.kind for fact in facts] == [FactKind.EXIT_FINAL]


def test_negated_exit_verb_still_suppresses_the_exit() -> None:
    # The negation guard keeps its place beside the O16 line guards.
    facts = _parse(_observation(8812, NEGATED_EXIT_LINE))
    assert [fact.kind for fact in facts] == [FactKind.COMMENTARY]


def test_tp_status_abbreviation_and_participle_are_no_tp_change() -> None:
    # 9176: «оба поставленных ранее ТП актуальны» — ТП is a status
    # statement, not a TP change (fix 4); the message keeps its deal
    # commentary reading.
    facts = _parse(_observation(9176, TP_STATUS_ABBREV_9176))
    assert [fact.kind for fact in facts] == [FactKind.COMMENTARY]
    assert facts[0].deal_id == "sol_l_24"


def test_upper_tp_without_changes_emits_no_tp_fact() -> None:
    # 8882: «верхний ТП без изменений» rides the exit line — no TP fact
    # (fix 4), and the exit is of_remainder partial (fix 5).
    facts = _parse(_observation(8882, TP_NO_CHANGE_UPPER_8882_LINE))
    assert [fact.kind for fact in facts] == [FactKind.EXIT_PARTIAL]
    assert facts[0].share == 0.5
    assert facts[0].share_scope == "of_remainder"


def test_upper_tp_hit_verb_is_not_a_tp_change() -> None:
    # 8947: «каплю не достало до верхнего ТП» — the hit verb + ТП is
    # the exit event's description; only the exit_partial stands.
    facts = _parse(_observation(8947, TP_HIT_UPPER_8947))
    assert [fact.kind for fact in facts] == [FactKind.EXIT_PARTIAL]
    assert facts[0].share == 0.5
    assert facts[0].share_scope == "of_remainder"


def test_final_vs_partial_remainder_rule() -> None:
    # Fix 5: WHAT is closed decides the kind. of_remainder → partial
    # (8882/8916/9007), all_remainder → final (9226/9093/9232).
    partial = _parse(
        _observation(8916, "#aave_l_17 - закрыл половину оставшегося")
    )[0]
    assert partial.kind is FactKind.EXIT_PARTIAL
    assert partial.share == 0.5
    assert partial.share_scope == "of_remainder"
    final_second_half = _parse(
        _observation(9226, "#eth_l_20 - закрыл вторую половину этого лонга")
    )[0]
    assert final_second_half.kind is FactKind.EXIT_FINAL
    assert final_second_half.share_scope == "all_remainder"
    final_last_third = _parse(
        _observation(9093, "#ena_l_6 - закрыл последнюю треть в текущий профит")
    )[0]
    assert final_last_third.kind is FactKind.EXIT_FINAL
    assert final_last_third.share == 1 / 3
    assert final_last_third.share_scope == "all_remainder"


def test_o12_size_default_one_sp() -> None:
    # 9015/9118: a size action with no stated size at all is
    # SIZE_OVERRIDE with size_sp=1 (O12), not commentary.
    facts = _parse(_observation(9015, SIZE_DEFAULT_9015))
    assert [fact.kind for fact in facts] == [FactKind.SIZE_OVERRIDE]
    assert facts[0].size_sp == 1


def test_o12_default_not_applied_to_a_stated_size() -> None:
    # O14 closed the 8774 gap: «увеличил объем добора до 3 СП» now
    # parses its target (set_to). The O12 rule itself stands — a
    # stated size the matcher still does not cover (the bare «до N СП»
    # without the «добор» noun) stays None, never filled with 1.
    facts = _parse(_observation(8774, SIZE_STATED_GAP_8774))
    assert [fact.kind for fact in facts] == [FactKind.SIZE_OVERRIDE]
    assert facts[0].size_sp == 3
    assert facts[0].size_semantics == "set_to"
    bare = _parse(_observation(8000, SIZE_STATED_BARE_8000))
    assert [fact.kind for fact in bare] == [FactKind.SIZE_OVERRIDE]
    assert bare[0].size_sp is None


def test_split_half_shapes_two_of_rung_facts() -> None:
    # 8756: «разбил тейк пополам» → 2 TP_CHANGE facts, share 1/2 each,
    # share_verbatim «пополам», scope of_rung, level note 'split'.
    facts = _parse(_observation(8756, SPLIT_HALF_8756))
    assert [fact.kind for fact in facts] == [
        FactKind.TP_CHANGE,
        FactKind.TP_CHANGE,
    ]
    for fact in facts:
        assert fact.deal_id == "jto_l_3"
        assert fact.share == 0.5
        assert fact.share_verbatim == "пополам"
        assert fact.share_scope == "of_rung"
        assert fact.levels == (Level(None, True, "take", note="split"),)


def test_split_in_n_uses_the_digit_as_verbatim() -> None:
    # 8763: «разделил на 2 тейка» → 2 facts, share_verbatim «2».
    facts = _parse(_observation(8763, SPLIT_IN_N_8763))
    assert len(facts) == 2
    for fact in facts:
        assert fact.share == 0.5
        assert fact.share_verbatim == "2"
        assert fact.share_scope == "of_rung"
        assert fact.levels == (Level(None, True, "take", note="split"),)


def test_fresh_equal_tps_stay_position_relative() -> None:
    # 8793 regression guard (O13a branch 1): «выставил 2 равных тейка»
    # is a FRESH placement — 2 × 0.5 of the position, scope original,
    # no split note.
    facts = _parse(_observation(8793, EQUAL_TP_8793))
    assert [fact.kind for fact in facts] == [
        FactKind.TP_CHANGE,
        FactKind.TP_CHANGE,
    ]
    for fact in facts:
        assert fact.share == 0.5
        assert fact.share_scope == "original"
        assert fact.levels == (Level(None, True, "take"),)


def test_ordinal_tp_move_carries_the_note() -> None:
    # 8948 (fix 8): «Последний ТП поднял повыше» — the ordinal rides
    # Level.note verbatim (lower-cased); the exit keeps its of_remainder
    # partial reading.
    facts = _parse(_observation(8948, TP_ORDINAL_8948))
    assert [fact.kind for fact in facts] == [
        FactKind.EXIT_PARTIAL,
        FactKind.TP_CHANGE,
    ]
    assert facts[0].share_scope == "of_remainder"
    assert facts[1].levels[0].note == "последний"


def test_bulk_verb_line_stamps_side() -> None:
    # 9277 (fix 9): «все оставшиеся лонги» stamps side=long on the
    # bare-ticker bulk facts.
    facts = _parse(_observation(9277, BULK_SIDE_9277))
    assert len(facts) == 8
    for fact in facts:
        assert fact.kind is FactKind.EXIT_BULK
        assert fact.side is Side.LONG
        assert fact.negated is True


# -- O18 (018): the visible size default --------------------------------


O12_REDUCTION_9015 = (
    "Сократился в позах, т.к. прошлая 4H-свеча в BTC спорная, плюс "
    "коррекции на фонде уже давно не было, а проблема с Ормузом по "
    "факту не решена"
)  # 9015, verbatim
O12_REDUCTION_9118 = "В целом, чуть сократился из-за этого"  # 9118, verbatim
HEDGE_FRACTIONAL_8835 = (
    "📌 Открыл еще один хэдж-шорт по BNB на 1.5 СП\n\n#bnb_s_6"  # 8835
)


def test_o12_default_sites_carry_the_source_flag() -> None:
    # 9015/9118: the O12 default (size 1, no stated size text) becomes
    # VISIBLE — the flag names the source; deal is unbound.
    for message_id, text in (
        (9015, O12_REDUCTION_9015),
        (9118, O12_REDUCTION_9118),
    ):
        (fact,) = _parse(_observation(message_id, text))
        assert fact.kind is FactKind.SIZE_OVERRIDE
        assert fact.size_sp == 1
        assert fact.deal_id is None
        assert fact.uncertainty == ("size_source: default",)


def test_hedge_fractional_size_gets_the_visible_default() -> None:
    # 8835: the stated size is FRACTIONAL («на 1.5 СП») — the int field
    # does not carry it (002 contract; the verbatim stays in evidence),
    # so the operational size is the visible default 1, exactly the
    # value the ledger already silently assumed (1.0).
    (fact,) = _parse(_observation(8835, HEDGE_FRACTIONAL_8835))
    assert fact.kind is FactKind.DEAL_ANNOUNCED
    assert fact.mode == "hedge_short"
    assert fact.size_sp == 1
    assert "size_source: default" in fact.uncertainty
    assert "на 1.5 СП" in " ".join(fact.evidence)
