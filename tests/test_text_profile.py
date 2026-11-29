"""Traders-team text profile tests on verbatim corpus examples (002/003).

Corpus texts are embedded verbatim from ``hermes/NOTES-text-grammar.md``
and ``hermes/EXAMPLE-SET.md`` (the task-003 rules cite ORACLE O1–O11);
they are data — corpus export files are NOT fixtures. Messages the
example set carries only partially are constructed from the corpus line
and marked so in the comment above the constant.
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
            uncertainty=(LEVEL_ON_CHART,),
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
    # stop-out. «по дневке» is not a contract timeframe token.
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
            uncertainty=(LEVEL_ON_CHART,),
            evidence=("Поставил новую отложку по дневке", "#xmr_l_3"),
        ),
        _expected(
            8723,
            _TIME,
            FactKind.STOP_OUT,
            deal_id="xmr_l_2",
            ticker="xmr",
            side=Side.LONG,
            evidence=("#xmr_l_2 - выбил остатки в БУ",),
        ),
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
