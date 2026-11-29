"""Traders-team text profile tests on verbatim corpus examples (spec 002).

Corpus texts are embedded verbatim from ``hermes/NOTES-text-grammar.md``
§3/§4 — they are data; corpus export files are NOT fixtures.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from analyst.domain.channel.facts import (
    BULK_TARGET_UNCLEAR,
    LEVEL_ON_CHART,
    NEGATION_SCOPE_UNCLEAR,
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

# Verbatim corpus messages (NOTES-text-grammar.md).
ANNOUNCEMENT_MARKET_8704 = "📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1"
ANNOUNCEMENT_PENDING_8742 = (
    "📌 BTC / USDT - 1D\n\n"
    "Новая отложка на 3 СП по голубым линиям, без тейка\n\n#btc_l_23"
)
ANNOUNCEMENT_SHORT_8833 = (
    "📌 Открыл хэдж-шорты на 1D-ТФ:\n\n1) BTC - на 3 СП\n2) ETH - на 3 СП\n"
    "3) XRP - на 1 СП\n\n#btc_s_6 | #eth_s_5 | #xrp_s_2"
)
HEDGE_HEADER_8833 = "📌 Открыл хэдж-шорты на 1D-ТФ:"
PENDING_CHANGE_8701 = "#1000pepe_l_25 - поменял отложку"
MANUAL_ENTRY_8755 = "#jto_l_3 - активировал вручную прямо у ТВХ, по 0.4515$"
TP_SPLIT_8757 = "#hype_l_8 - разделил тейк пополам"
# 8702's TP line, verbatim, standing alone: the corpus has no standalone
# TP-with-price message (8702's TP is stacked under its exit).
TP_WITH_PRICE_8702_LINE = "На остаток тейк на 103890$"
STACKED_EXIT_8702 = (
    "#btc_l_22 - по 97000$ закрыл 2/3 позы\n\n"
    "На остаток тейк на 103890$\n\nСтоп в БУ"
)
BU_REPLY_8703 = "БУ на 86230 имеется ввиду"
BU_PLAIN_9066 = "#inj_l_5 - стоп перевел в БУ"
# The phrase is verbatim (NOTES §4: one corpus message); its full text is
# not quoted there, so the envelope below is minimal and deal-less.
STOP_IN_BU_NOT_YET = "Стоп в БУ пока что НЕ"
PARTIAL_THIRD_9087 = "#aero_l_3 - зафиксировал треть\n\nБез БУ пока"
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
SIZE_OVERRIDE_8804 = (
    "#btc_l_22 - по желтым линиям доберу BTC еще на 3 СП, если даст\n\n—\n\n"
    "Средняя входа у меня сейчас ~92000$, и текущая цена на 27% ниже моей ТВХ…"
)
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
    size_sp: int | None = None,
    negated: bool = False,
    uncertainty: tuple[str, ...] = (),
    evidence: tuple[str, ...] = (),
) -> InterpretedFact:
    return InterpretedFact(
        message_id=message_id,
        time=time,
        continuation=time is None,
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
        size_sp=size_sp,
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
            uncertainty=(LEVEL_ON_CHART,),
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
                Level(None, True, "take", note="без тейка"),
            ),
            size_sp=3,
            uncertainty=(LEVEL_ON_CHART,),
            evidence=(
                "📌 BTC / USDT - 1D",
                "Новая отложка на 3 СП по голубым линиям, без тейка",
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
            evidence=("#jto_l_3 - активировал вручную прямо у ТВХ, по 0.4515$",),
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
            levels=(Level(None, True, "take"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("#hype_l_8 - разделил тейк пополам",),
        ),
        _expected(
            99002,
            _TIME,
            FactKind.TP_CHANGE,
            levels=(Level(103890.0, False, "take"),),
            evidence=("На остаток тейк на 103890$",),
        ),
    ]


def test_stacked_message_single_dominant_action() -> None:
    # 8702 stacks exit + TP-for-remainder + «Стоп в БУ»: the exit dominates
    # (single dominant action per message; stacking is task 003). The exit
    # price stays verbatim in evidence — the contract has no exit-price slot.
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
            evidence=("#btc_l_22 - по 97000$ закрыл 2/3 позы",),
        )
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


def test_stop_in_bu_negated() -> None:
    facts = _parse(_observation(9910, STOP_IN_BU_NOT_YET))
    assert facts == [
        _expected(
            9910,
            _TIME,
            FactKind.STOP_SET,
            negated=True,
            uncertainty=(NEGATION_SCOPE_UNCLEAR,),
            evidence=("Стоп в БУ пока что НЕ",),
        )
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


def test_exit_partial_third_negated_bu() -> None:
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
            negated=True,
            evidence=("#aero_l_3 - зафиксировал треть", "Без БУ пока"),
        )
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
    # «кроме:» names the survivors: per-deal facts are negated and the
    # closed set is flagged unclear; the commentary after the «—» divider
    # never reclassifies the action or leaks into evidence.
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
        uncertainty=(BULK_TARGET_UNCLEAR,),
        evidence=("Вышел из всех лонгов, кроме:",),
    )
    for fact in facts[1:]:
        assert fact.kind is FactKind.EXIT_BULK
        assert fact.negated is True
        assert fact.uncertainty == (BULK_TARGET_UNCLEAR,)
        assert fact.levels == ()
        assert fact.share is None
        assert fact.evidence == ("Вышел из всех лонгов, кроме:",)
    for fact in facts:
        assert all("Трамп" not in line for line in fact.evidence)


def test_reply_chain_deal_resolution() -> None:
    # 8703 has no hashtag: its deal comes from the reply target 8702.
    facts = _parse(
        _observation(8702, STACKED_EXIT_8702, reply_to=8682),
        _observation(8703, BU_REPLY_8703, time=None, reply_to=8702),
    )
    assert len(facts) == 2
    assert facts[1] == _expected(
        8703,
        None,
        FactKind.BREAKEVEN_MOVE,
        deal_id="btc_l_22",
        deal_by_reply_only=True,
        ticker="btc",
        side=Side.LONG,
        levels=(Level(86230.0, False, "stop"),),
        evidence=("БУ на 86230 имеется ввиду",),
    )


def test_joined_continuation() -> None:
    facts = _parse(
        _observation(8702, STACKED_EXIT_8702, reply_to=8682),
        _observation(8703, BU_REPLY_8703, time=None, reply_to=8702),
    )
    joined = facts[1]
    assert joined.message_id == 8703
    assert joined.time is None
    assert joined.continuation is True
    assert joined.deal_by_reply_only is True


def test_size_override_with_divider() -> None:
    # «доберу … на 3 СП» dominates; the average-entry price after the «—»
    # divider must not leak into levels (level stays on the chart).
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
            levels=(Level(None, True, "extra_buy", note="по желтым линиям"),),
            uncertainty=(LEVEL_ON_CHART,),
            evidence=(
                "#btc_l_22 - по желтым линиям доберу BTC еще на 3 СП, если даст",
            ),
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
