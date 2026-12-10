"""The Mozart profile with chart evidence (Phase 5): the roles each message family asks of the chart,
the owner's count arbitration (O18, O24), the never-pick rules, the doubts carried unresolved, the
multi-panel mapping by text order (UNC-7) and the text-over-chart precedence — over the real
extractor on the corpus photos, and over synthetic candidate lists where the corpus has no example."""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal
from fractions import Fraction
from typing import Any

from chart_support import CachedCharts, evidence, extract, photo
from fact_builder import run, signal
from mozart_support import EMPTY, corpus, message

from analyst.adapters.output.json import project
from analyst.domain.channel import (
    Add,
    DealAnnounce,
    DealEngine,
    EntryCancel,
    EntryChange,
    EntryFill,
    Fact,
    Level,
    SourceObservation,
    Stop,
    StopSet,
    Take,
    TakePlanChange,
)
from analyst.domain.signals.results import SignalResult
from analyst.ports import InterpretationContext, LedgerDeal, LedgerTake
from analyst.ports.extraction import ChartEvidence
from analyst.profiles.mozart import MozartProfile
from analyst.profiles.mozart.charts import CHART_NOTE, CURRENT_PRICE_NOTE, GONE_NOTE

CORPUS = corpus()
SYNTHETIC = "photos/synthetic@chart.jpg"
"""The path of a photo the scripted providers answer — no file behind it: the profile never opens one."""


class Scripted:
    """``SignalExtractionProtocol`` returning a fixed evidence per photo path; ``reads`` records the asks."""

    def __init__(self, evidences: Mapping[str, ChartEvidence]) -> None:
        self.evidences = dict(evidences)
        self.reads: list[str] = []

    def extract(self, image: Any) -> ChartEvidence:
        self.reads.append(str(image.path))
        return self.evidences[str(image.path)]


def with_photo(text: str, path: str, *, message_id: int = 1, reply_to: int | None = None) -> SourceObservation:
    from analyst.domain.channel import MediaReference

    observation = message(text, message_id=message_id, reply_to=reply_to)
    return observation.model_copy(update={"media": (MediaReference(kind="photo", path=path),)})


def prices(fact: Any) -> list[tuple[str, Decimal | None, Fraction | None]]:
    return [(level.role, level.price, level.share) for level in fact.levels]


def stop_of(fact: Any) -> Stop:
    """The fact's stop; the tests that expect none read ``fact.stop`` directly."""
    stop = getattr(fact, "stop", None)
    assert stop is not None, "the fact carries a stop"
    return stop


def uncertainties(fact: Any, kind: str) -> list[str]:
    return [entry.detail for entry in fact.uncertainties if entry.kind == kind]


# ---- the real extractor on the corpus (the brief's examples) ----------------------------------------------------------


def test_8742_announces_two_deferred_levels_of_one_and_a_half_shares() -> None:
    """«Новая отложка на 3 СП по голубым линиям, без тейка»: the plural names every blue zone, the three
    shares split equally (O18, RES-3); the chart draws no stop and none is presumed (READY-7)."""
    charts = CachedCharts()
    announce = one_of(MozartProfile(charts).interpret(CORPUS[8742], EMPTY), DealAnnounce)
    assert prices(announce) == [("zone", Decimal("84090.0"), None), ("zone", Decimal("71560.0"), None)]
    assert announce.stop is None and not uncertainties(announce, "level_unresolved_chart")
    assert charts.reads == [photo(5793)]
    engine = DealEngine()
    record = project(signal(run(engine, announce)))
    assert [(level["role"], level["price"], level.get("share")) for level in record["levels"]] == [("zone", 84090.0, 0.5), ("zone", 71560.0, 0.5)]
    assert record["size_sp"] == 3.0 and record["representative_price"] == 71560.0 and record["stop"] is None
    assert "no_stop_in_channel" in record["markers"]


def test_8779_adds_two_shares_as_one_plus_one_over_the_blue_zones() -> None:
    """«по голубым линиям добавлюсь еще на 2 СП»: an ADD of 2 СП as 1 + 1 at 706.70 and 510.80; the
    deal's stop stays the one its announce carried (the deal lies before the export's window, so its
    announce is synthesized on the same chart)."""
    charts = CachedCharts()
    profile = MozartProfile(charts)
    engine = DealEngine()
    announce = one_of(profile.interpret(with_photo("📌 BNB / USDT - 1D\n\nОтложка\n\n#bnb_l_19", photo(5825), message_id=8000), EMPTY), DealAnnounce)
    run(engine, announce)
    context = InterpretationContext.from_ledger(engine.deals, engine.journal)
    add = one_of(profile.interpret(CORPUS[8779], context), Add)
    assert prices(add) == [("zone", Decimal("706.70"), None), ("zone", Decimal("510.80"), None)]
    assert add.stop is not None and add.stop.price == Decimal("715.10") and add.stop.kind == "candle_close"
    record = project(signal(run(engine, add)))
    assert [(level["role"], level["price"], level.get("share")) for level in record["levels"]] == [("zone", 706.7, 0.5), ("zone", 510.8, 0.5)]
    assert record["size_sp"] == 2.0 and record["position_size_sp"] == 3.0, "2 СП added to a 1 СП position"
    assert record["stop"]["price"] == 715.1 and record["stop"]["kind"] == "candle_close"


def test_8804_adds_three_shares_as_one_and_a_half_plus_one_and_a_half_at_the_yellow_zones() -> None:
    """«по желтым линиям доберу BTC еще на 3 СП» (8804, «желтым» without ё): 3 СП over the two yellow
    zones, 1.5 each; the blues on the same chart are not asked for."""
    charts = CachedCharts()
    profile = MozartProfile(charts)
    engine = DealEngine()
    run(engine, one_of(profile.interpret(with_photo("📌 BTC / USDT - 1D\n\nОтложка 1 СП\n\n#btc_l_22", photo(5841), message_id=8100), EMPTY), DealAnnounce))
    context = InterpretationContext.from_ledger(engine.deals, engine.journal)
    add = one_of(profile.interpret(CORPUS[8804], context), Add)
    assert prices(add) == [("zone", Decimal("64330.0"), None), ("zone", Decimal("50890.0"), None)]
    assert all(level.color == "yellow" for level in add.levels)
    record = project(signal(run(engine, add)))
    assert [(level["price"], level.get("share")) for level in record["levels"]] == [(64330.0, 0.5), (50890.0, 0.5)]
    assert record["size_sp"] == 3.0, "3 СП over two zones: 1.5 each"


def test_8700_announce_reads_entry_take_and_stop_off_the_chart() -> None:
    """«Отложка» on 1000PEPE: the purple entry, the green take and the red candle-close stop on the
    chart's timeframe, the red two-line current box never a stop (FACT-15, O34)."""
    announce = one_of(MozartProfile(CachedCharts()).interpret(CORPUS[8700], EMPTY), DealAnnounce)
    assert prices(announce) == [("entry", Decimal("0.006244"), None), ("take", Decimal("0.008815"), None)]
    assert stop_of(announce) is not None and stop_of(announce).price == Decimal("0.003720") and stop_of(announce).kind == "candle_close" and stop_of(announce).origin == "chart"
    assert stop_of(announce).timeframe == "1D"
    assert "level_unresolved_chart" not in announce.markers and not announce.uncertainties
    record = project(signal(run(DealEngine(), announce)))
    assert [(level["role"], level["price"], level.get("share")) for level in record["levels"]] == [("entry", 0.006244, 1.0), ("take", 0.008815, 1.0), ("stop", 0.00372, None)]
    assert record["stop"]["price"] == 0.00372 and record["stop"]["timeframe"] == "1D"


def test_8753_two_takes_from_the_chart_split_equally() -> None:
    """«С текущих, попробую» (8753): two green lines are two takes of half each — the chart's count is
    taken because the text announces none."""
    announce = one_of(MozartProfile(CachedCharts()).interpret(CORPUS[8753], EMPTY), DealAnnounce)
    assert prices(announce) == [("entry", Decimal("0.16770"), None), ("take", Decimal("0.19780"), None), ("take", Decimal("0.21390"), None)], "nearest the entry first"
    record = project(signal(run(DealEngine(), announce)))
    assert [(level["role"], level["price"], level.get("share")) for level in record["levels"]] == [("entry", 0.1677, 1.0), ("take", 0.1978, 0.5), ("take", 0.2139, 0.5), ("stop", 0.1204, None)]


def test_8833_maps_the_three_panels_to_the_three_deals_in_text_order() -> None:
    """The hedge-short announce over a three-panel composite: BTC, ETH and XRP in the text's order get
    their own panel's levels, with ``panel_mapping_by_order`` beside the standing ``panel_mapping_unsettled``
    (UNC-7); a short's takes are the greens nearest its entry — the highest first."""
    facts = MozartProfile(CachedCharts()).interpret(CORPUS[8833], EMPTY)
    announces = [fact for fact in facts if isinstance(fact, DealAnnounce)]
    assert [announce.deal for announce in announces] == ["btc_s_6", "eth_s_5", "xrp_s_2"]
    assert [(prices(announce), stop_of(announce).price) for announce in announces] == [
        ([("entry", Decimal("68450.0"), None), ("take", Decimal("55100.0"), None)], Decimal("82100.0")),
        ([("entry", Decimal("2045.00"), None), ("take", Decimal("1410.00"), None)], Decimal("2690.00")),
        ([("entry", Decimal("1.3466"), None), ("take", Decimal("0.9575"), None)], Decimal("1.7455")),
    ]
    for announce in announces:
        assert "panel_mapping_by_order" in announce.markers and "panel_mapping_unsettled" in {entry.kind for entry in announce.uncertainties}
        assert any(note.startswith("panel_mapping_by_order:") for note in announce.notes)
    assert [next(note for note in announce.notes if note.startswith("panel_mapping_by_order:")) for announce in announces][2].startswith("panel_mapping_by_order: 3 panels read on the chart; panel 3 of 3 is xrp_s_2")


def test_8768_re_places_the_zones_of_a_deal_announced_on_zones() -> None:
    """«поменял отложку» on btc_l_23 (announced on the blue zones of 8742): the new pendings are the
    blue zones of the new chart — the deal's entry kind, read off its announce in the ledger."""
    charts = CachedCharts()
    profile = MozartProfile(charts)
    engine = DealEngine()
    run(engine, one_of(profile.interpret(CORPUS[8742], EMPTY), DealAnnounce))
    context = InterpretationContext.from_ledger(engine.deals, engine.journal)
    change = one_of(profile.interpret(CORPUS[8768], context), EntryChange)
    assert prices(change) == [("zone", Decimal("81770.0"), None), ("zone", Decimal("69240.0"), None)]
    assert "level_unresolved_chart" not in change.markers


def current_price_of(message_id: int) -> Decimal:
    """The current-price marker the real extractor reads on the message's first photo: the price of a close at
    market (O37)."""
    (first, *_) = [path.path for path in CORPUS[message_id].photos if path.path is not None]
    return extract(first).panels[0].current_price  # type: ignore[return-value]


def test_o37_a_manual_take_without_a_text_price_asks_the_chart_for_one_thing_the_current_price() -> None:
    """«первый тейк закрыл вручную» (8776): a manual close is at market (O9) and its level is the chart's
    current-price marker (O37) — the one thing the chart is asked for; the plan's take the index names is the
    engine's to cancel, never a green line read off the chart."""
    take = take_fact("#cc_l_1 - первый тейк закрыл вручную", GREENS, current=[(0, "0.19900")])
    assert take.manual and take.names_take and take.take_index == 1
    assert prices(take) == [("take", Decimal("0.19900"), None)] and take.levels[0].color is None
    assert "level_unresolved_chart" not in take.markers and take.uncertainties == ()


def test_o9_a_manual_take_with_the_price_the_text_states_asks_nothing_of_the_chart() -> None:
    """«закрыл половину по 12.5$ вручную»: the text's price is the close's own — its level and its reference —
    and the chart is not consulted (O9, O30's principle: no request the family does not state)."""
    scripted = Scripted({SYNTHETIC: evidence(GREENS, current=[(0, "0.19900")])})
    _, context = born(deal_header="📌 CC / USDT - 4H\n\nС текущих 1 СП\n\n#cc_l_1")
    take = one_of(MozartProfile(scripted).interpret(with_photo("#cc_l_1 - закрыл половину по 12.5$ вручную", SYNTHETIC, message_id=8001, reply_to=8000), context), Take)
    assert take.manual and not take.names_take and take.reference_price == Decimal("12.5")
    assert prices(take) == [("take", Decimal("12.5"), None)] and take.levels[0].origin == "text" and scripted.reads == []


def test_without_a_provider_the_levels_stay_unresolved_as_before() -> None:
    announce = one_of(MozartProfile().interpret(CORPUS[8700], EMPTY), DealAnnounce)
    stop = stop_of(announce)
    assert [level.price for level in announce.levels] == [None, None] and stop.price is None
    assert uncertainties(announce, "level_unresolved_chart") and "level_unresolved_chart" in announce.markers


def test_the_profile_never_asserts_a_doubted_level() -> None:
    """A level the extraction doubts is never a candidate (UNC-1): the role stays unresolved, the doubt
    is carried and folded into ``chart_doubt`` with its count (UNC-5, O20)."""
    scripted = Scripted({SYNTHETIC: evidence([("purple", "0.006244", 0, 100), ("green", "0.008815", 0, 50), ("red", "0.003720", 0, 200)], doubts={("green", "0.008815"): "low_confidence: 0.80"})})
    announce = one_of(MozartProfile(scripted).interpret(with_photo("📌 X / USDT - 1D\n\nОтложка\n\n#x_l_1", SYNTHETIC), EMPTY), DealAnnounce)
    assert prices(announce) == [("entry", Decimal("0.006244"), None), ("take", None, None)]
    assert "chart_doubt" in announce.markers and "level_unresolved_chart" in announce.markers
    assert uncertainties(announce, "chart_doubt") == ["green 0.008815: low_confidence: 0.80"]
    assert any(note.startswith("chart_doubt_count: 1") for note in announce.notes)
    assert stop_of(announce).price == Decimal("0.003720")


# ---- the arbitration over synthetic candidate lists (O18, O24) --------------------------------------------------------


BLUES = [("blue", "706.70", 0, 300), ("blue", "510.80", 0, 600)]


def born(*, deal_header: str, reply_to: int = 8000) -> tuple[DealEngine, InterpretationContext]:
    """A deal born from a market announce read without a provider (nothing of the chart is needed to be
    born), and the ledger context for the follow-up."""
    engine = DealEngine()
    announce = one_of(MozartProfile().interpret(message(deal_header, message_id=reply_to), EMPTY), DealAnnounce)
    results = engine.apply(announce)
    assert any(isinstance(result, SignalResult) for result in results), [type(result).__name__ for result in results]
    return engine, InterpretationContext.from_ledger(engine.deals, engine.journal)


def add_fact(text: str, levels: list[tuple[str, str, int, int]], **kwargs: Any) -> tuple[Add, DealEngine]:
    scripted = Scripted({SYNTHETIC: evidence(levels, **kwargs)})
    engine, context = born(deal_header="📌 BNB / USDT - 1D\n\nС текущих 1 СП\n\n#bnb_l_19")
    add = one_of(MozartProfile(scripted).interpret(with_photo(text, SYNTHETIC, message_id=8001, reply_to=8000), context), Add)
    return add, engine


def test_o18_the_plural_names_every_zone_of_the_color_split_equally() -> None:
    add, engine = add_fact("#bnb_l_19 - по голубым линиям добавлюсь еще на 2 СП", BLUES)
    assert prices(add) == [("zone", Decimal("706.70"), None), ("zone", Decimal("510.80"), None)]
    record = project(signal(run(engine, add)))
    assert [(level["price"], level.get("share")) for level in record["levels"]] == [(706.7, 0.5), (510.8, 0.5)]


def test_o18_the_singular_with_several_candidates_is_a_never_pick() -> None:
    """«по голубой линии» with two blue lines on the chart: one line is named, two are drawn — nothing
    is picked and both candidates are carried (O18)."""
    add, _ = add_fact("#bnb_l_19 - по голубой линии добавлюсь еще на 2 СП", BLUES)
    assert prices(add) == [("zone", None, None)]
    assert "candidates_not_picked" in add.markers and "level_unresolved_chart" in add.markers
    assert uncertainties(add, "candidates_not_picked") == ["zone: the text names one line, the chart shows 2 — none picked: 706.70 (blue, 0.99), 510.80 (blue, 0.99)"]


def test_o18_the_singular_with_one_candidate_is_that_zone() -> None:
    add, _ = add_fact("#bnb_l_19 - по голубой линии добавлюсь еще на 2 СП", BLUES[:1])
    assert prices(add) == [("zone", Decimal("706.70"), None)]


def test_a_zone_of_another_color_is_not_a_candidate() -> None:
    add, _ = add_fact("#bnb_l_19 - по жёлтым линиям добавлюсь еще на 2 СП", BLUES)
    assert prices(add) == [("zone", None, None)]
    assert uncertainties(add, "level_unresolved_chart") == ["zone: no line of that color on the message's chart"]


GREENS = [("green", "0.21390", 0, 50), ("green", "0.19780", 0, 150), ("green", "0.18000", 0, 250)]


def take_fact(text: str, levels: list[tuple[str, str, int, int]], *, side: str = "long", **kwargs: Any) -> Take:
    scripted = Scripted({SYNTHETIC: evidence(levels, **kwargs)})
    header = "📌 CC / USDT - 4H\n\nС текущих 1 СП\n\n#cc_l_1" if side == "long" else "📌 Открыл еще один хэдж-шорт по CC на 1 СП\n\n#cc_s_1"
    _, context = born(deal_header=header)
    return one_of(MozartProfile(scripted).interpret(with_photo(text, SYNTHETIC, message_id=8001, reply_to=8000), context), Take)


def test_o37_a_take_at_an_index_is_at_market_at_the_current_price_not_at_an_indexed_green() -> None:
    """«такая формулировка - это по маркету, по текущей цене» (O37): «второй тейк закрылся» on a long or a short
    names no price — the close is at market at the chart's current price. The greens are the plan's take levels,
    no candidates: which take of the plan the index names is the engine's, off the ledger (O24's count
    arbitration holds for plan changes, not for a close)."""
    for side, tag in (("long", "#cc_l_1"), ("short", "#cc_s_1")):
        take = take_fact(f"{tag} - второй тейк закрылся", GREENS, current=[(0, "0.19900")], side=side)
        assert take.take_index == 2 and take.names_take and prices(take) == [("take", Decimal("0.19900"), None)]
        assert {"candidates_not_picked", "level_count_never_pick", "level_unresolved_chart"}.isdisjoint(take.markers), side


def test_o37_a_take_without_an_index_is_at_market_over_any_number_of_greens() -> None:
    """«тейк закрылся» over three greens or over one: the same close at market — the chart is no count source
    for a close (O24), and nothing is picked among the greens (O37)."""
    many = take_fact("#cc_l_1 - тейк закрылся", GREENS, current=[(0, "0.19900")])
    assert prices(many) == [("take", Decimal("0.19900"), None)] and "candidates_not_picked" not in many.markers
    one_green = take_fact("#cc_l_1 - тейк закрылся", GREENS[:1], current=[(0, "0.19900")])
    assert prices(one_green) == [("take", Decimal("0.19900"), None)]


def test_o37_a_chart_with_no_current_price_marker_leaves_the_close_unresolved_never_a_green() -> None:
    """No current-price marker was read (9051, 9151): the close is still at market and its level stays unresolved
    with the marker and the note saying why (UNC-1) — a green line is never substituted for the price the close
    was made at, whatever the index (O37)."""
    take = take_fact("#cc_l_1 - закрыл третий тейк", GREENS[:2])
    assert take.take_index == 3 and prices(take) == [("take", None, None)]
    assert "level_unresolved_chart" in take.markers and {"candidates_not_picked", "level_count_never_pick"}.isdisjoint(take.markers)
    assert uncertainties(take, "level_unresolved_chart") == [f"take: {CURRENT_PRICE_NOTE}"]
    unreadable = take_fact("#cc_l_1 - закрыл третий тейк", [], panels=0)
    assert prices(unreadable) == [("take", None, None)] and uncertainties(unreadable, "level_unresolved_chart") == [f"take: {CHART_NOTE}"]


def test_a_text_price_stands_over_the_chart_and_says_so() -> None:
    """«тейк 0.2 закрыл»: the text's price is the level (origin text); no green agrees, so the level
    notes ``price_from_text_overrides_chart`` instead of silently substituting a drawn line."""
    take = take_fact("#cc_l_1 - закрыл 50% по 0.2000", GREENS)
    assert prices(take) == [("take", Decimal("0.2000"), None)] and take.levels[0].origin == "text"
    assert "price_from_text_overrides_chart" in take.markers
    assert take.levels[0].note is not None and take.levels[0].note.startswith("price_from_text_overrides_chart: the text's 0.2000 over the chart's 0.21390")
    agreeing = take_fact("#cc_l_1 - закрыл 50% по 0.21390", GREENS)
    assert agreeing.levels[0].note is None and "price_from_text_overrides_chart" not in agreeing.markers


def plan_fact(text: str, levels: list[tuple[str, str, int, int]]) -> TakePlanChange:
    scripted = Scripted({SYNTHETIC: evidence(levels)})
    _, context = born(deal_header="📌 SOL / USDT - 4H\n\nС текущих 1 СП\n\n#sol_l_24")
    return one_of(MozartProfile(scripted).interpret(with_photo(text, SYNTHETIC, message_id=8001, reply_to=8000), context), TakePlanChange)


def test_o24_a_plan_of_two_takes_needs_two_greens() -> None:
    """«выставил 2 равных тейка» (8793's family): two greens are the two takes of half each; three
    greens are a count mismatch — nothing picked (O24)."""
    plan = plan_fact("#sol_l_24 - выставил 2 равных тейка", GREENS[:2])
    assert prices(plan) == [("take", Decimal("0.19780"), None), ("take", Decimal("0.21390"), None)], "nearest the entry first"
    engine, _ = born(deal_header="📌 SOL / USDT - 4H\n\nС текущих 1 СП\n\n#sol_l_24")
    record = project(signal(run(engine, plan)))
    assert [(level["price"], level.get("share"), level.get("status")) for level in record["levels"]] == [(None, 1.0, "cancelled"), (0.1978, 0.5, None), (0.2139, 0.5, None)], "the plan set anew lists the take it replaced — the announce's unread one — cancelled first (READY-1)"
    mismatch = plan_fact("#sol_l_24 - выставил 2 равных тейка", GREENS)
    assert prices(mismatch) == [("take", None, None), ("take", None, None)] and "level_count_never_pick" in mismatch.markers


def test_a_raised_take_is_the_one_green_on_the_chart() -> None:
    """«поднял тейк повыше» (9068's family): one green is the raised take; several are a never-pick."""
    raised = plan_fact("#sol_l_24 - поднял тейк повыше (см. скрин)", GREENS[1:2])
    assert prices(raised) == [("take", Decimal("0.19780"), None)]
    several = plan_fact("#sol_l_24 - поднял тейк повыше (см. скрин)", GREENS)
    assert prices(several) == [("take", None, None)] and "candidates_not_picked" in several.markers


# ---- the stop and the multi-panel edge -------------------------------------------------------------------------------


def announce_fact(text: str, levels: list[tuple[str, str, int, int]], **kwargs: Any) -> DealAnnounce:
    return one_of(MozartProfile(Scripted({SYNTHETIC: evidence(levels, **kwargs)})).interpret(with_photo(text, SYNTHETIC), EMPTY), DealAnnounce)


def test_the_stop_is_the_one_red_line_and_two_reds_are_a_never_pick() -> None:
    """One red line is the candle-close stop on the chart's timeframe; two are a count mismatch — the
    stop stays unresolved with both carried (O24); no red line means the channel drew no stop."""
    text = "📌 X / USDT - 1D\n\nОтложка\n\n#x_l_1"
    one_red = announce_fact(text, [("purple", "1.0000", 0, 100), ("green", "1.2000", 0, 50), ("red", "0.8000", 0, 200)])
    assert stop_of(one_red) is not None and stop_of(one_red).price == Decimal("0.8000") and stop_of(one_red).kind == "candle_close" and stop_of(one_red).timeframe == "1D"
    two_reds = announce_fact(text, [("purple", "1.0000", 0, 100), ("red", "0.8000", 0, 200), ("red", "0.7000", 0, 300)])
    assert stop_of(two_reds).price is None and "level_count_never_pick" in two_reds.markers
    assert uncertainties(two_reds, "level_count_never_pick")[0].startswith("stop: one stop expected, the chart shows 2 red lines — none picked: 0.8000 (red, 0.99), 0.7000 (red, 0.99)")
    no_red = announce_fact(text, [("purple", "1.0000", 0, 100), ("green", "1.2000", 0, 50)])
    assert no_red.stop is None


def test_a_doubted_red_is_not_the_stop() -> None:
    announce = announce_fact("📌 X / USDT - 1D\n\nОтложка\n\n#x_l_1", [("purple", "1.0000", 0, 100), ("red", "0.8000", 0, 200)], doubts={("red", "0.8000"): "axis_check_failed: 0.8000 reads, the scale puts this y at about 0.700"})
    assert stop_of(announce).price is None
    assert uncertainties(announce, "chart_doubt") == ["red 0.8000: axis_check_failed: 0.8000 reads, the scale puts this y at about 0.700"]
    assert any(note.startswith("chart_doubt_count: 1") for note in announce.notes)


def test_a_fact_that_cannot_be_mapped_to_a_panel_keeps_its_levels_unresolved() -> None:
    """A take over a three-panel chart with no announce to map by: no panel is guessed, the level stays
    unresolved with the generic note (UNC-7)."""
    scripted = Scripted({SYNTHETIC: evidence([("green", "0.21390", 0, 50), ("green", "0.19780", 1, 50), ("green", "0.18000", 2, 50)], panels=3)})
    _, context = born(deal_header="📌 CC / USDT - 4H\n\nС текущих 1 СП\n\n#cc_l_1")
    take = one_of(MozartProfile(scripted).interpret(with_photo("#cc_l_1 - тейк закрылся", SYNTHETIC, message_id=8001, reply_to=8000), context), Take)
    assert prices(take) == [("take", None, None)] and uncertainties(take, "level_unresolved_chart") == [f"take: {CHART_NOTE}"]


def test_an_empty_panel_yields_no_candidate_not_a_guess() -> None:
    """A chart with an axis but no line of the asked color: the role is unresolved with the no-candidate
    note, never another color's line."""
    scripted = Scripted({SYNTHETIC: evidence([("blue", "706.70", 0, 300)])})
    announce = one_of(MozartProfile(scripted).interpret(with_photo("📌 X / USDT - 1D\n\nОтложка\n\n#x_l_1", SYNTHETIC), EMPTY), DealAnnounce)
    assert prices(announce)[:1] == [("entry", None, None)]
    assert uncertainties(announce, "level_unresolved_chart") == ["entry: no line of that color on the message's chart", "take: no line of that color on the message's chart"]
    assert announce.stop is None, "no red line: the channel drew no stop, nothing is presumed (READY-7)"


def test_an_unreadable_chart_leaves_the_generic_note() -> None:
    class Nothing:
        def extract(self, image: Any) -> ChartEvidence:
            return ChartEvidence(size=(0, 0), panels=(), levels=(), ticks=(), markers=("image_unreadable",))

    announce = one_of(MozartProfile(Nothing()).interpret(with_photo("📌 X / USDT - 1D\n\nОтложка\n\n#x_l_1", SYNTHETIC), EMPTY), DealAnnounce)
    assert prices(announce)[:1] == [("entry", None, None)]
    assert uncertainties(announce, "level_unresolved_chart") == [f"entry: {CHART_NOTE}", f"take: {CHART_NOTE}", f"stop: {CHART_NOTE}"]


def one_of(facts: tuple[Fact, ...], kind: type) -> Any:
    matching = [fact for fact in facts if isinstance(fact, kind)]
    assert len(matching) == 1, [fact.kind for fact in facts]
    return matching[0]


# ---- the review of 2026-12-09: the text's price, the plan in force, the references a change or a fill draws ----


class DealCharts:
    """``SignalExtractionProtocol`` over the cached real extraction for the photos of the messages that
    name one deal; any other photo of the window reads as nothing, so a replay reads only the deal's
    own charts (the suite's cost) and the ledger's other deals are left to the text alone."""

    def __init__(self, deal: str, paths: set[str]) -> None:
        self.deal = deal
        self.paths = paths

    def extract(self, image: Any) -> ChartEvidence:
        return extract(str(image.path)) if str(image.path) in self.paths else ChartEvidence(size=(0, 0), panels=(), levels=(), ticks=())


def replay(first: int, last: int, deal: str) -> tuple[list[dict[str, Any]], tuple[Fact, ...]]:
    """The export's messages ``first``..``last`` through the composed profile and the engine, in order,
    reading the charts of the messages that name ``#deal`` only: the records of the last message and
    its facts."""
    messages = [entry for entry in sorted(corpus().values(), key=lambda entry: entry.id) if first <= entry.id <= last]
    paths = {path.path for entry in messages if f"#{deal}" in entry.text for path in entry.photos if path.path is not None}
    profile = MozartProfile(charts=DealCharts(deal, paths))
    engine = DealEngine()
    facts: tuple[Fact, ...] = ()
    recs: list[dict[str, Any]] = []
    for observation in messages:
        facts = profile.interpret(observation, InterpretationContext.from_ledger(engine.deals, engine.journal))
        recs = [project(result) for fact in facts for result in engine.apply(fact)]
    return recs, facts


def records(engine: DealEngine, facts: tuple[Fact, ...]) -> list[dict[str, Any]]:
    """The engine's records for facts not yet applied."""
    out: list[dict[str, Any]] = []
    for fact in facts:
        out.extend(project(result) for result in engine.apply(fact))
    return out


def test_8755_a_text_priced_fill_is_compared_with_the_chart_never_replaced() -> None:
    """Finding 1: «активировал вручную прямо у ТВХ, по 0.4515$» beside a cancel — the fill's text level
    0.4515 (origin text) stands; the chart's purple 0.4510 is the pending, named on the level as the
    override; the cancel's level carries no price and never asks (O30); the fill carries the stop the
    change 8754 drew, 0.3517 4H (the corpus's fill-manual-8755)."""
    recs, facts = replay(8750, 8755, "jto_l_3")
    cancel, fill = one_of(facts, EntryCancel), one_of(facts, EntryFill)
    assert prices(cancel) == [("entry", None, None)] and "level_unresolved_chart" not in cancel.markers
    assert prices(fill) == [("entry", Decimal("0.4515"), None)] and fill.levels[0].origin == "text"
    assert "price_from_text_overrides_chart" in fill.markers
    assert fill.levels[0].note is not None and fill.levels[0].note.startswith("price_from_text_overrides_chart: the text's 0.4515 over the chart's 0.4510")
    assert fill.stop is None, "8755's own chart draws no red line"
    assert [(r["action"], [(level["role"], level["price"], level.get("origin")) for level in r["levels"]]) for r in recs] == [("entry_cancel", [("entry", None, "chart")]), ("entry_filled", [("entry", 0.4515, "text")])]
    assert recs[1]["stop"]["price"] == 0.3517 and recs[1]["stop"]["timeframe"] == "4H"


def test_8701_a_change_carries_the_takes_and_the_stop_its_chart_draws() -> None:
    """Finding 3: «поменял отложку» — the new purple entry, the green as the plan's new take and the red
    as the stop reference (FACT-4, RES-6): the record is the corpus's entry-change-8701."""
    recs, facts = replay(8700, 8701, "1000pepe_l_25")
    change = one_of(facts, EntryChange)
    assert prices(change) == [("entry", Decimal("0.005999"), None), ("take", Decimal("0.00857"), None)]
    assert stop_of(change).price == Decimal("0.003475")
    rec = recs[0]
    assert [(level["role"], level["price"], level.get("status")) for level in rec["levels"]] == [("entry", 0.006244, "cancelled"), ("entry", 0.005999, None), ("take", 0.00857, None), ("stop", 0.003475, None)]
    assert rec["stop"]["price"] == 0.003475 and rec["stop"]["timeframe"] == "1D"


def test_8752_a_fill_carries_the_stop_its_own_chart_draws() -> None:
    """Finding 3: «вошел по текущим» — the fill carries the red of its own chart as the stop reference
    (RES-6, RES-7: 0.0398 4H), the pending's purple as its level, and the plan change the greens of the
    same chart (0.0679 and 0.07280 as the corpus now reads them)."""
    engine = DealEngine()
    announce = one_of(MozartProfile().interpret(message("📌 CHZ / USDT - 1D\n\nОтложка 1 СП\n\n#chz_l_4", message_id=8714), EMPTY), DealAnnounce)
    engine.apply(announce)
    facts = MozartProfile(CachedCharts()).interpret(CORPUS[8752], InterpretationContext.from_ledger(engine.deals, engine.journal))
    fill, plan = one_of(facts, EntryFill), one_of(facts, TakePlanChange)
    assert prices(fill) == [("entry", Decimal("0.0564"), None)] and stop_of(fill).price == Decimal("0.0398")
    assert prices(plan) == [("take", Decimal("0.0679"), None), ("take", Decimal("0.0728"), None)]
    recs = records(engine, facts)
    assert recs[1]["stop"]["price"] == 0.0398 and recs[1]["stop"]["timeframe"] == "4H", "the engine resolves the timeframe from the deal"
    assert [(level["price"], level.get("status")) for level in recs[2]["levels"]] == [(None, "cancelled"), (0.0679, None), (0.0728, None)] and recs[2]["stop"]["price"] == 0.0398, "the announce's unread take gives way and is listed cancelled first (READY-1)"


def test_9068_a_take_beside_a_plan_change_is_at_market_and_the_change_places_the_raised_take() -> None:
    """«закрыл 80% позы / На остаток поднял тейк повыше» — the close names no price: at market, at the current
    price the message's chart shows (O37), never at the plan's level in force 1.289; the plan change places
    1.341, the chart's one green, and lists the level it replaces cancelled (FACT-17: the corpus's take-9068)."""
    recs, facts = replay(9058, 9068, "fil_l_3")
    take, plan = one_of(facts, Take), one_of(facts, TakePlanChange)
    current = current_price_of(9068)
    assert prices(take) == [("take", current, None)] and take.levels[0].origin == "chart" and take.levels[0].note is None
    assert prices(plan) == [("take", Decimal("1.341"), None)]
    assert [(r["action"], r["execution"], [level["price"] for level in r["levels"]]) for r in recs[:2]] == [("take", "market", [float(current)]), ("take_plan_change", "limit", [1.289, 1.341])]
    assert recs[1]["levels"][0]["status"] == "cancelled", "the plan's take the message's own close consumed gives way"


def test_9067_a_close_over_two_greens_is_at_market_not_told_apart_by_the_plan() -> None:
    """«закрыл еще 17% позы» over a chart with two greens (3.890 and 4.329) — the card's own example: the greens
    are the plan's take levels and no evidence of where the close was made; the close is at market at the
    current price 4.042 (O37), and the share is the text's 17% (the corpus's take-9067)."""
    recs, facts = replay(9034, 9067, "inj_l_5")
    take = one_of(facts, Take)
    assert prices(take) == [("take", Decimal("4.042"), None)] and {"candidates_not_picked", "level_count_never_pick"}.isdisjoint(take.markers)
    (record, *rest) = recs
    assert rest == [] and record["action"] == "take" and record["execution"] == "market" and record["levels"][0]["price"] == 4.042 and record["share"]["of_original"] == 0.17


def test_8776_a_manual_take_asks_the_chart_for_the_current_price_and_the_engine_cancels_the_plan_s_take() -> None:
    """«первый тейк закрыл вручную»: the close is at market at the current price the message's chart shows,
    0.19304 — below the plan's 0.19780, the card's point (O37) — and the chart is read for that alone; the plan's
    take the index names, 0.19780, is cancelled by the engine and carried as the ledger knows it (O9), and no
    other take is (O38: the corpus's take-manual-8776)."""
    engine = DealEngine()
    charts = CachedCharts()
    announce = one_of(MozartProfile(charts).interpret(CORPUS[8753], EMPTY), DealAnnounce)
    engine.apply(announce)
    facts = MozartProfile(charts).interpret(CORPUS[8776], InterpretationContext.from_ledger(engine.deals, engine.journal))
    take = one_of(facts, Take)
    assert take.manual and take.take_index == 1 and take.names_take and prices(take) == [("take", Decimal("0.19304"), None)]
    assert charts.reads == [photo(5802), photo(5822)], "the announce's chart, then the take's for its current price"
    rec = records(engine, facts)[0]
    assert [(level["price"], level.get("status")) for level in rec["levels"]] == [(0.1978, "cancelled"), (0.19304, None)] and rec["execution"] == "market"
    assert rec["representative_price"] == 0.19304
    states = {str(plan_take.level.price): plan_take.state for plan_take in engine.deals["cc_l_1"].takes}
    assert states == {"0.19780": "cancelled", "0.21390": "active"}, "the named take is cancelled, the other stands (O38)"


def test_o41_an_entry_change_without_its_chart_is_marked_and_logged_as_important() -> None:
    """«поменял отложку обычно идёт с картинкой где уровень куда поменялось. если такого нет - ворнинг.» (O41):
    the change's level is read off its chart; with no chart on the message the level stays unresolved, the fact
    is marked ``chart_gives_no_level`` and the engine logs the record as important — as with a chart that shows
    no entry line (a chart of another grammar). With the chart, the new purple entry is the level and nothing
    is logged."""
    engine, context = born(deal_header="📌 X / USDT - 1D\n\nОтложка\n\n#x_l_1")
    no_chart = one_of(MozartProfile(Scripted({SYNTHETIC: evidence([("purple", "1.0000", 0, 100)])})).interpret(message("#x_l_1 - поменял отложку", message_id=8001, reply_to=8000), context), EntryChange)
    assert "chart_gives_no_level" in no_chart.markers and prices(no_chart)[:1] == [("entry", None, None)]
    record = records(engine, (no_chart,))[0]
    assert record["action"] == "entry_change" and record["importance"] == "important" and record["levels"][0]["price"] is None
    other_grammar = one_of(MozartProfile(Scripted({SYNTHETIC: evidence([("green", "1.1000", 0, 50), ("blue", "0.9000", 0, 200)])})).interpret(with_photo("#x_l_1 - поменял отложку", SYNTHETIC, message_id=8002, reply_to=8000), context), EntryChange)
    assert "chart_gives_no_level" in other_grammar.markers and prices(other_grammar)[:1] == [("entry", None, None)]
    assert records(engine, (other_grammar,))[0]["importance"] == "important"
    with_chart = one_of(MozartProfile(Scripted({SYNTHETIC: evidence([("purple", "0.9500", 0, 100)])})).interpret(with_photo("#x_l_1 - поменял отложку", SYNTHETIC, message_id=8003, reply_to=8000), context), EntryChange)
    assert "chart_gives_no_level" not in with_chart.markers and prices(with_chart)[:1] == [("entry", Decimal("0.9500"), None)]
    assert "importance" not in records(engine, (with_chart,))[0]
    # The review record's item 4: a change whose only media is not a photo — a file — carries no chart either,
    # and is marked and logged the same way. The reading asks for the photos, as the chart phase does.
    from analyst.domain.channel import MediaReference

    with_file = one_of(
        MozartProfile(Scripted({SYNTHETIC: evidence([("purple", "1.0000", 0, 100)])})).interpret(
            message("#x_l_1 - поменял отложку", message_id=8004, reply_to=8000).model_copy(update={"media": (MediaReference(kind="file", path="files/plan.pdf"),)}), context
        ),
        EntryChange,
    )
    assert "chart_gives_no_level" in with_file.markers and prices(with_file)[:1] == [("entry", None, None)]
    assert records(engine, (with_file,))[0]["importance"] == "important"


def test_o42_a_guaranteed_profit_the_text_does_not_price_is_read_off_the_chart_s_red_line() -> None:
    """A ГП is a fixed stop with a basis of its own (O42): unpriced by the text, it is read off the chart's red
    line — the color the channel draws a stop in — as an announce's stop is; none or several leave it unresolved
    with the reason, and the engine never resolves it at the entry."""
    engine, context = born(deal_header="📌 X / USDT - 1D\n\nС текущих 1 СП\n\n#x_l_1")
    text = "#x_l_1 - Стоп в ГП"
    stop = one_of(MozartProfile(Scripted({SYNTHETIC: evidence([("red", "1.2000", 0, 300)])})).interpret(with_photo(text, SYNTHETIC, message_id=8001, reply_to=8000), context), StopSet)
    assert stop.stop is not None and stop.stop.basis == "guaranteed_profit" and stop.stop.price == Decimal("1.2000") and stop.stop.origin == "chart"
    assert records(engine, (stop,))[0]["stop"] == {"kind": "fixed", "basis": "guaranteed_profit", "price": 1.2, "timeframe": None, "origin": "chart"}, "above the entry, carried as it stands"
    none = one_of(MozartProfile(Scripted({SYNTHETIC: evidence([("green", "1.1000", 0, 50)])})).interpret(with_photo(text, SYNTHETIC, message_id=8002, reply_to=8000), context), StopSet)
    assert none.stop is not None and none.stop.price is None and "level_unresolved_chart" in none.markers and uncertainties(none, "level_unresolved_chart")
    record = records(engine, (none,))[0]
    assert record["stop"] == {"kind": "fixed", "basis": "guaranteed_profit", "price": None, "timeframe": None, "origin": None} and "stop_price_unresolved" in record["markers"]
    assert record["support"] == "unsupported"
    several = one_of(MozartProfile(Scripted({SYNTHETIC: evidence([("red", "1.2000", 0, 300), ("red", "1.3000", 0, 400)])})).interpret(with_photo(text, SYNTHETIC, message_id=8003, reply_to=8000), context), StopSet)
    assert several.stop is not None and several.stop.price is None and "level_count_never_pick" in several.markers and uncertainties(several, "level_count_never_pick")
    # A БУ unpriced by the text still asks nothing of the chart: the engine resolves it at the entry (FACT-15).
    breakeven = one_of(MozartProfile(Scripted({SYNTHETIC: evidence([("red", "1.2000", 0, 300)])})).interpret(with_photo("#x_l_1 - Стоп в БУ", SYNTHETIC, message_id=8004, reply_to=8000), context), StopSet)
    assert breakeven.stop is not None and breakeven.stop.price is None and "level_unresolved_chart" not in breakeven.markers


def test_o43_an_announce_over_a_chart_of_another_grammar_is_not_guessed_and_is_logged() -> None:
    """8795 #eth_l_20: orange S1–S4 lines, a channel, boxed cyan levels and no purple line — «ворнингом такие
    случаи.» (O43): the chart is not guessed. The entry stays unresolved with the chart phase's marker, the
    fact is marked ``chart_gives_no_level`` and the engine logs the record as important (acceptance defect 4)."""
    engine = DealEngine()
    facts = MozartProfile(CachedCharts()).interpret(CORPUS[8795], EMPTY)
    announce = one_of(facts, DealAnnounce)
    assert announce.deal == "eth_l_20" and announce.levels and [level.price for level in announce.levels] == [None] * len(announce.levels)
    assert {"chart_gives_no_level", "level_unresolved_chart"} <= set(announce.markers)
    record = records(engine, facts)[0]
    assert record["action"] == "entry_deferred" and record["importance"] == "important" and record["levels"][0]["price"] is None
    # An announce over a chart that was not read at all says nothing of the grammar: an unreadable photo is
    # the live loop's own notice (MUSA-14), not this marker.
    unreadable = one_of(MozartProfile(Scripted({SYNTHETIC: ChartEvidence(size=(0, 0), panels=(), levels=(), ticks=(), markers=("image_unreadable",))})).interpret(with_photo("📌 X / USDT - 1D\n\nОтложка\n\n#x_l_1", SYNTHETIC), EMPTY), DealAnnounce)
    assert "chart_gives_no_level" not in unreadable.markers and "level_unresolved_chart" in unreadable.markers


def test_a_cancel_never_asks_the_chart_even_with_a_photo() -> None:
    """Finding 5 (O30): a cancel-only message with a photo does not call the provider."""
    scripted = Scripted({SYNTHETIC: evidence([("purple", "1.0000", 0, 100)])})
    facts = MozartProfile(scripted).interpret(with_photo("#x_l_1 - снял отложку", SYNTHETIC, message_id=8001, reply_to=8000), EMPTY)
    assert [fact.kind for fact in facts] == ["ENTRY_CANCEL"] and scripted.reads == []
    assert prices(facts[0]) == [("entry", None, None)]


def test_o18_the_singular_on_a_change_is_a_never_pick() -> None:
    """Finding 6: «поменял отложку по голубой линии» with two blue lines — one is named, two are drawn,
    none picked (O18); the plural takes both."""
    _, context = born(deal_header="📌 BNB / USDT - 1D\n\nС текущих 1 СП\n\n#bnb_l_19")
    singular = one_of(MozartProfile(Scripted({SYNTHETIC: evidence(BLUES)})).interpret(with_photo("#bnb_l_19 - поменял отложку по голубой линии", SYNTHETIC, message_id=8001, reply_to=8000), context), EntryChange)
    assert prices(singular)[:1] == [("zone", None, None)] and "candidates_not_picked" in singular.markers
    plural = one_of(MozartProfile(Scripted({SYNTHETIC: evidence(BLUES)})).interpret(with_photo("#bnb_l_19 - поменял отложку по голубым линиям", SYNTHETIC, message_id=8001, reply_to=8000), context), EntryChange)
    assert prices(plural) == [("zone", Decimal("706.70"), None), ("zone", Decimal("510.80"), None)]


def test_several_announces_over_one_panel_keep_their_levels_unresolved() -> None:
    """Finding 12: two announces over a single-panel chart — no panel is attributed by guesswork, both
    keep their levels unresolved and neither is marked mapped. The chart was read and gives neither announce
    a level, so both carry ``chart_gives_no_level`` and the engine logs both records as important — the
    warning reaches every announce whose chart was read and gives it none (O43 as the team reads it, put to the
    owner on the owner gate and left standing: O46)."""
    scripted = Scripted({SYNTHETIC: evidence([("purple", "68450.0", 0, 100), ("red", "82100.0", 0, 200)], panels=1)})
    text = "📌 Открыл хэдж-шорты на 1D-ТФ:\n\n1) BTC - на 3 СП\n2) ETH - на 3 СП\n\n#btc_s_6 | #eth_s_5"
    facts = MozartProfile(scripted).interpret(with_photo(text, SYNTHETIC), EMPTY)
    announces = [fact for fact in facts if isinstance(fact, DealAnnounce)]
    assert len(announces) == 2
    for announce in announces:
        assert [level.price for level in announce.levels] == [None, None] and "panel_mapping_by_order" not in announce.markers
        assert "panel_mapping_unsettled" in {entry.kind for entry in announce.uncertainties}
        assert "chart_gives_no_level" in announce.markers, "a chart was read and gives this announce no level"
    assert scripted.reads == [SYNTHETIC]
    logged = records(DealEngine(), facts)
    assert [record["action"] for record in logged] == ["entry_market", "entry_market"], "«Открыл …» is a market announce"
    assert all(record["importance"] == "important" and "chart_gives_no_level" in record["markers"] for record in logged), "both records are the warning log (RES-8)"


def test_an_add_a_fill_or_a_plan_change_over_a_chart_that_gives_no_level_is_unresolved_and_unlogged_o46() -> None:
    """The other half of the owner gate's fourth reading, left standing under O46 («пусть остаётся как есть или сам
    реши.» — the team's reading, `derived`, not his ruling): the no-level warning reaches every entry change and
    every announce whose read chart gives it no level (O41, O43 — the tests above, and the panel test); a chart
    that gives no level to an add, a fill or a take-plan change marks no record — its levels stay unresolved and
    the record is not logged as important (RES-8). The chart is of another grammar: an orange line and a cyan
    box, nothing the engine asks a chart for."""
    other = Scripted({SYNTHETIC: evidence([("orange", "2123.00", 0, 100), ("cyan", "1508.99", 0, 200)])})
    engine = DealEngine()
    announce = one_of(MozartProfile(other).interpret(with_photo("📌 ETH / USDT - 1D\n\nОтложка\n\n#eth_l_20", SYNTHETIC), EMPTY), DealAnnounce)
    assert "chart_gives_no_level" in announce.markers and records(engine, (announce,))[0]["importance"] == "important", "the announce over such a chart is the warning (O43)"
    context = InterpretationContext.from_ledger(engine.deals, engine.journal)
    for message_id, text, kind, action in (
        (8796, "#eth_l_20 - по голубым линиям добавлюсь еще на 2 СП", Add, "add"),
        (8797, "#eth_l_20 - откупился", EntryFill, "entry_filled"),
        (8798, "#eth_l_20 - поднял тейк повыше (см. скрин)", TakePlanChange, "take_plan_change"),
    ):
        fact = one_of(MozartProfile(other).interpret(with_photo(text, SYNTHETIC, message_id=message_id, reply_to=8795), context), kind)
        assert "chart_gives_no_level" not in fact.markers and all(level.price is None for level in fact.levels if level.role in ("entry", "zone", "take")), (text, "no level from such a chart, and no warning marker")
        fresh = DealEngine()
        fresh.apply(announce.model_copy(deep=True))
        (record,) = records(fresh, (fact,))
        assert record["action"] == action and "importance" not in record and "chart_gives_no_level" not in record["markers"] and all(level["price"] is None for level in record["levels"]), (text, "unresolved and unlogged (O46)")
    assert other.reads == [SYNTHETIC] * 4, "each message's chart was read; none of the three is the warning"


def test_a_text_priced_plan_change_and_stop_are_compared_with_the_chart() -> None:
    """Finding 10: a plan change or a stop the text prices is compared with the chart's lines of its
    role like a take is — the text's price stands and the override is marked where they disagree."""
    _, context = born(deal_header="📌 SOL / USDT - 4H\n\nС текущих 1 СП\n\n#sol_l_24")
    plan = one_of(MozartProfile(Scripted({SYNTHETIC: evidence(GREENS[:1])})).interpret(with_photo("#sol_l_24 - На остаток тейк на 0.20000$", SYNTHETIC, message_id=8001, reply_to=8000), context), TakePlanChange)
    assert prices(plan) == [("take", Decimal("0.20000"), None)] and plan.levels[0].origin == "text" and "price_from_text_overrides_chart" in plan.markers
    stop = one_of(MozartProfile(Scripted({SYNTHETIC: evidence([("red", "0.9000", 0, 300)])})).interpret(with_photo("#sol_l_24 - Стоп в БУ, на 0.10000$", SYNTHETIC, message_id=8002, reply_to=8000), context), StopSet)
    assert stop.stop.price == Decimal("0.10000") and "price_from_text_overrides_chart" in stop.markers
    agreeing = one_of(MozartProfile(Scripted({SYNTHETIC: evidence([("red", "0.10000", 0, 300)])})).interpret(with_photo("#sol_l_24 - Стоп в БУ, на 0.10000$", SYNTHETIC, message_id=8002, reply_to=8000), context), StopSet)
    assert "price_from_text_overrides_chart" not in agreeing.markers


def test_a_never_picked_stop_reference_leaves_the_position_s_stop_alone() -> None:
    """An add's or a change's chart with two red lines: no stop is picked and the position's stop stands
    (RES-6); an announce's is carried unresolved — the channel drew a stop the engine must not presume."""
    _, context = born(deal_header="📌 BNB / USDT - 1D\n\nС текущих 1 СП\n\n#bnb_l_19")
    change = one_of(MozartProfile(Scripted({SYNTHETIC: evidence([("purple", "1.0000", 0, 100), ("red", "0.8000", 0, 200), ("red", "0.7000", 0, 300)])})).interpret(with_photo("#bnb_l_19 - поменял отложку", SYNTHETIC, message_id=8001, reply_to=8000), context), EntryChange)
    assert change.stop is None and "level_count_never_pick" in change.markers
    assert uncertainties(change, "level_count_never_pick")[0].startswith("stop: one stop expected, the chart shows 2 red lines — none picked")
    announce = announce_fact("📌 X / USDT - 1D\n\nОтложка\n\n#x_l_1", [("purple", "1.0000", 0, 100), ("red", "0.8000", 0, 200), ("red", "0.7000", 0, 300)])
    assert stop_of(announce).price is None and "level_count_never_pick" in announce.markers


def test_a_plan_change_with_no_priced_plan_leaves_the_close_at_market_not_guessed() -> None:
    """The message changes the plan and the ledger never priced one (nothing is drawn to compare): the close is
    not guessed off the changed chart — at market, at the current price when the chart shows one, unresolved with
    its note when it does not (O37); the plan change places the green it announces."""
    _, context = born(deal_header="📌 FIL / USDT - 4H\n\nС текущих 1 СП\n\n#fil_l_3")
    text = "#fil_l_3 - закрыл 80% позы\n\nНа остаток поднял тейк повыше (см. скрин)"
    facts = MozartProfile(Scripted({SYNTHETIC: evidence([("green", "1.341", 0, 50)], current=[(0, "1.246")])})).interpret(with_photo(text, SYNTHETIC, message_id=8001, reply_to=8000), context)
    take = one_of(facts, Take)
    assert prices(take) == [("take", Decimal("1.246"), None)] and "candidates_not_picked" not in take.markers
    assert prices(one_of(facts, TakePlanChange)) == [("take", Decimal("1.341"), None)]
    facts = MozartProfile(Scripted({SYNTHETIC: evidence([("green", "1.341", 0, 50)])})).interpret(with_photo(text, SYNTHETIC, message_id=8001, reply_to=8000), context)
    take = one_of(facts, Take)
    assert prices(take) == [("take", None, None)] and uncertainties(take, "level_unresolved_chart") == [f"take: {CURRENT_PRICE_NOTE}"]


def test_9175_an_indexed_take_is_at_market_at_the_current_price() -> None:
    """«закрыл второй тейк» over two greens (10.360 and 12.340): the greens are the plan's take levels and no
    index counts them — the close is at market at the current price 11.748 (O37); the take of the plan the index
    names is the engine's, off the ledger (the corpus's take-9175)."""
    recs, facts = replay(8778, 9175, "link_l_11")
    take = one_of(facts, Take)
    assert take.take_index == 2 and take.names_take and prices(take) == [("take", Decimal("11.748"), None)]
    assert recs[0]["execution"] == "market" and recs[0]["levels"][0]["price"] == 11.748 and recs[0]["closes_deal"]


# ---- the closing pass (MUSA-14): gone levels, the ledger's plan order, an explicit panel mapping ----------------------


def test_a_manual_indexed_take_cancels_the_plan_s_take_the_index_names_and_no_other() -> None:
    """Phase 5 review, item 14, under O37–O38: after 8753 and «закрыл 50% по 0.1978$» — the first take, filled —
    «#cc_l_1 - второй тейк закрыл вручную» names the plan's second take, 0.21390: the index counts the whole
    plan in the ledger's order, filled takes included, and the engine cancels that take alone. The close itself is
    at market at the current price the message's chart shows, never a level read off the greens."""
    engine = DealEngine()
    charts = CachedCharts()
    engine.apply(one_of(MozartProfile(charts).interpret(CORPUS[8753], EMPTY), DealAnnounce))
    first = one_of(MozartProfile(charts).interpret(message("#cc_l_1 - закрыл 50% по 0.1978$", message_id=8775, reply_to=8753), InterpretationContext.from_ledger(engine.deals, engine.journal)), Take)
    engine.apply(first)
    held = InterpretationContext.from_ledger(engine.deals, engine.journal).plan("cc_l_1")
    assert [(take.level.price, take.state) for take in held] == [(Decimal("0.19780"), "filled"), (Decimal("0.21390"), "active")], held
    second = CORPUS[8776].model_copy(update={"text": "#cc_l_1 - второй тейк закрыл вручную"})
    take = one_of(MozartProfile(charts).interpret(second, InterpretationContext.from_ledger(engine.deals, engine.journal)), Take)
    assert take.manual and take.take_index == 2 and prices(take) == [("take", Decimal("0.19304"), None)]
    rec = records(engine, (take,))[0]
    assert [(level["price"], level.get("status")) for level in rec["levels"]] == [(0.2139, "cancelled"), (0.19304, None)] and rec["execution"] == "market"
    assert [(plan_take.level.price, plan_take.state) for plan_take in engine.deals["cc_l_1"].takes] == [(Decimal("0.19780"), "filled"), (Decimal("0.21390"), "cancelled")], "the named take alone is cancelled (O38)"


def test_a_manual_last_take_by_hand_with_two_takes_active_closes_at_market_and_cancels_no_take_level_o46() -> None:
    """The owner gate's fifth reading, left standing under O46 («пусть остаётся как есть или сам реши.» — the team's
    reading, `derived`, not his ruling): «последний тейк закрыл вручную» while two takes are still active names no
    one of the two — «as the remaining one» (FACT-5) holds only while one take is active. The close is at market,
    at the current price the message's chart shows (O9, O37), and no take level is cancelled: neither take is
    named, the share the plan would give the named take stays unresolved (FACT-12) and nothing is closed. The
    record is logged as important — the warning log (RES-8): a close the engine cannot size does not pass
    silently, the task setter's decision on this reading under O46 (MUSA-20). With one take left, the word names
    it: its level is cancelled and the close takes all that remains of it (O9, O38) — sized, so not logged."""
    charts = CachedCharts()
    engine = DealEngine()
    engine.apply(one_of(MozartProfile(charts).interpret(CORPUS[8753], EMPTY), DealAnnounce))
    context = InterpretationContext.from_ledger(engine.deals, engine.journal)
    assert [(take.level.price, take.state) for take in context.plan("cc_l_1")] == [(Decimal("0.19780"), "active"), (Decimal("0.21390"), "active")], "two takes still active"
    last = CORPUS[8776].model_copy(update={"text": "#cc_l_1 - последний тейк закрыл вручную"})
    take = one_of(MozartProfile(charts).interpret(last, context), Take)
    assert take.manual and take.names_take and take.take_index is None and prices(take) == [("take", Decimal("0.19304"), None)], "by hand, naming a take as the remaining one and by no index; at market, at the current price (O37)"
    (record,) = records(engine, (take,))
    assert record["action"] == "take" and record["execution"] == "market" and record["levels"] == [{"role": "take", "price": 0.19304, "share": None, "origin": "chart"}], "O46: no take level is cancelled — the close's own level alone"
    assert record["share"] == {"basis": "original", "of_original": None, "of_free_remaining": None} and record["closes_deal"] is False, "no take of the plan matches the message: the share is unresolved and nothing is closed (FACT-12)"
    assert record["importance"] == "important" and any("share is unresolved" in note for note in record["notes"]), "a close the engine cannot size is the warning log (RES-8): the task setter's decision under O46, MUSA-20"
    assert engine.deals["cc_l_1"].status == "open" and [(plan_take.level.price, plan_take.state) for plan_take in engine.deals["cc_l_1"].takes] == [(Decimal("0.19780"), "active"), (Decimal("0.21390"), "active")], "both takes stand, none cancelled"

    engine = DealEngine()
    engine.apply(one_of(MozartProfile(charts).interpret(CORPUS[8753], EMPTY), DealAnnounce))
    engine.apply(one_of(MozartProfile(charts).interpret(message("#cc_l_1 - закрыл 50% по 0.1978$", message_id=8775, reply_to=8753), InterpretationContext.from_ledger(engine.deals, engine.journal)), Take))
    named = one_of(MozartProfile(charts).interpret(last, InterpretationContext.from_ledger(engine.deals, engine.journal)), Take)
    (record,) = records(engine, (named,))
    assert [(level["price"], level.get("status")) for level in record["levels"]] == [(0.2139, "cancelled"), (0.19304, None)] and record["execution"] == "market" and record["closes_deal"], "with one take left, «последний тейк» names it: cancelled, and the close takes all that remains (O9, O38)"
    assert "importance" not in record, "sized by the take it names: not the warning log"


def test_a_plan_change_sets_aside_the_greens_the_ledger_holds_as_gone() -> None:
    """Acceptance defect 5 (MUSA-14, item 5), the setter's reading of O24: the chart arbitrates the count of
    the levels in force. A raise beside the line the ledger holds as cancelled — still drawn — sees one live
    green and is that take, and its record names the line set aside; never-pick arbitrates among live
    candidates only. A line the same message's own take closed is gone by the time its plan change applies
    (FACT-17: 8981 «закрыл половину тейка … на остаток сделал 2 тейка» over three greens is two takes)."""
    live, gone = (Level(role="take", price=Decimal("108.40"), origin="chart"), Level(role="take", price=Decimal("121.39"), origin="chart"))
    context = InterpretationContext(deals={"aave_l_17": LedgerDeal(status="open", fed_by=(8892,), plan=(LedgerTake(live, "active"), LedgerTake(gone, "cancelled")))})
    scripted = Scripted({SYNTHETIC: evidence([("green", "121.39", 0, 50), ("green", "108.40", 0, 150)])})
    text = "#aave_l_17 - последний тейк поднял повыше"
    raised = one_of(MozartProfile(scripted).interpret(with_photo(text, SYNTHETIC, message_id=8001, reply_to=8000), context), TakePlanChange)
    assert raised.change == "raise" and prices(raised) == [("take", Decimal("108.40"), None)] and "candidates_not_picked" not in raised.markers
    assert [note for note in raised.notes if note.startswith(GONE_NOTE)] == [f"{GONE_NOTE}: 121.39"], raised.notes
    still_two = one_of(MozartProfile(scripted).interpret(with_photo(text, SYNTHETIC, message_id=8001, reply_to=8000), InterpretationContext.empty()), TakePlanChange)
    assert "candidates_not_picked" in still_two.markers, "with no ledger to say a line is gone, two greens are a never-pick (O24 as before)"

    closed = Level(role="take", price=Decimal("5.830"), origin="chart")
    context = InterpretationContext(deals={"ordi_l_4": LedgerDeal(status="open", fed_by=(8903,), plan=(LedgerTake(closed, "active"),))})
    scripted = Scripted({SYNTHETIC: evidence([("green", "6.490", 0, 50), ("green", "5.830", 0, 100), ("green", "4.844", 0, 150)], current=[(0, "4.828")])})
    facts = MozartProfile(scripted).interpret(with_photo("#ordi_l_4 - закрыл половину, на остаток сделал 2 тейка (см. скрин)\n\nСтоп в БУ", SYNTHETIC, message_id=8001, reply_to=8000), context)
    plan = one_of(facts, TakePlanChange)
    assert sorted(level.price for level in plan.levels) == [Decimal("4.844"), Decimal("6.490")] and "level_count_never_pick" not in plan.markers
    assert [note for note in plan.notes if note.startswith(GONE_NOTE)] == [f"{GONE_NOTE}: 5.830"], "the line the message's own take closed, as the ledger holds the plan"
    assert prices(one_of(facts, Take)) == [("take", Decimal("4.828"), None)], "the close itself is at market, at the current price the chart shows (O37)"


def test_several_announces_over_a_chart_that_gives_them_no_panel_say_so() -> None:
    """MUSA-14, 3b: several announces and no panel each — one panel for two deals (Phase 5 review, item 12) or
    three panels for two — is never a silent panel 0: each announce carries the explicit uncertainty, its
    marker and a note that counts the panels read against the deals announced (UNC-7) — one entry of the kind,
    the chart phase's, not one from each phase (the MUSA-14 review)."""
    text = "📌 Открыл хэдж-шорты на 1D-ТФ:\n\n1) BTC - на 3 СП\n2) ETH - на 3 СП\n\n#btc_s_6 | #eth_s_5"
    for levels, panels in (([("purple", "68450.0", 0, 100), ("red", "82100.0", 0, 200)], 1), ([], 3)):
        scripted = Scripted({SYNTHETIC: evidence(levels, panels=panels)})
        facts = MozartProfile(scripted).interpret(with_photo(text, SYNTHETIC), EMPTY)
        announces = [fact for fact in facts if isinstance(fact, DealAnnounce)]
        assert len(announces) == 2 and scripted.reads == [SYNTHETIC]
        for announce in announces:
            assert [level.price for level in announce.levels] == [None, None] and "panel_mapping_by_order" not in announce.markers
            assert "panel_mapping_unsettled" in announce.markers and {entry.kind for entry in announce.uncertainties} >= {"panel_mapping_unsettled"}
            assert any(note.startswith(f"several announces share one chart that gives no panel to each: {panels} panel{'s' if panels != 1 else ''} read on the chart for 2 announced deals") for note in announce.notes), announce.notes
            entries = [entry for entry in announce.uncertainties if entry.kind == "panel_mapping_unsettled"]
            assert len(entries) == 1 and entries[0].detail == f"{announce.deal}: several announces share one chart that gives no panel to each", "one marker, one note, one entry"
            assert announce.markers.count("panel_mapping_unsettled") == 1 and sum(note.startswith("several announces share one chart") for note in announce.notes) == 1
