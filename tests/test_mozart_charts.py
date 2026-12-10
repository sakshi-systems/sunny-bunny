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
from analyst.profiles.mozart.charts import CHART_NOTE, GONE_NOTE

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


def test_a_manual_take_never_asks_the_chart() -> None:
    """«первый тейк закрыл вручную» (8776): a manual close has no price to read (O9) and a stop in БУ
    is the text's — the provider is not consulted at all (O30's principle: no request the family does not state)."""
    charts = CachedCharts()
    facts = MozartProfile(charts).interpret(CORPUS[8776], EMPTY)
    take = one_of(facts, Take)
    assert take.manual and prices(take) == [("take", None, None)]
    assert charts.reads == []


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


def test_o24_a_take_at_an_index_is_the_indexed_green_nearest_first() -> None:
    """«второй тейк» on a long: the second green from the entry up — the second lowest (0.19780), not
    the first drawn; on a short the second highest (0.19780 here too, being the middle of three)."""
    take = take_fact("#cc_l_1 - второй тейк закрылся", GREENS)
    assert prices(take) == [("take", Decimal("0.19780"), None)]
    short = take_fact("#cc_s_1 - второй тейк закрылся", GREENS, side="short")
    assert prices(short) == [("take", Decimal("0.19780"), None)]
    first = take_fact("#cc_l_1 - первый тейк закрылся", GREENS)
    assert prices(first) == [("take", Decimal("0.18000"), None)]


def test_o24_a_take_without_an_index_needs_exactly_one_green() -> None:
    """«тейк закрылся» with three greens still drawn (the first may have been cancelled — lines stay
    drawn, 8776): the chart is no count source, nothing is picked (O24)."""
    take = take_fact("#cc_l_1 - тейк закрылся", GREENS)
    assert prices(take) == [("take", None, None)] and "candidates_not_picked" in take.markers
    assert uncertainties(take, "candidates_not_picked")[0].startswith("take: the text names 1, the chart shows 3 takes — none picked: 0.18000, 0.19780, 0.21390")
    one_green = take_fact("#cc_l_1 - тейк закрылся", GREENS[:1])
    assert prices(one_green) == [("take", Decimal("0.21390"), None)]


def test_o24_an_index_beyond_the_greens_is_a_never_pick() -> None:
    take = take_fact("#cc_l_1 - третий тейк закрылся", GREENS[:2])
    assert prices(take) == [("take", None, None)] and "level_count_never_pick" in take.markers
    assert uncertainties(take, "level_count_never_pick")[0].startswith("take: the text names 3, the chart shows 2 takes — none picked")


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


def test_9068_a_take_beside_a_plan_change_is_priced_at_the_plan_in_force() -> None:
    """Finding 2: «закрыл 80% позы / На остаток поднял тейк повыше» — the chart shows the raised take
    1.341 only; the close is at the plan's level in force 1.289 (RES-4, FACT-17), and the plan change
    places 1.341 (the corpus's take-9068)."""
    recs, facts = replay(9058, 9068, "fil_l_3")
    take, plan = one_of(facts, Take), one_of(facts, TakePlanChange)
    assert prices(take) == [("take", Decimal("1.289"), None)] and "candidates_not_picked" not in take.markers
    assert take.levels[0].note is not None and take.levels[0].note.startswith("the plan's level in force")
    assert prices(plan) == [("take", Decimal("1.341"), None)]
    assert [(r["action"], [level["price"] for level in r["levels"]]) for r in recs[:2]] == [("take", [1.289]), ("take_plan_change", [1.289, 1.341])]
    assert recs[1]["levels"][0]["status"] == "cancelled"


def test_9067_two_greens_are_told_apart_by_the_plan_the_ledger_knows() -> None:
    """Finding 2: «закрыл еще 17% позы» over a chart with two greens (3.890 and 4.329) — the ledger knows
    4.329 as the plan's take (filled by the close of 9053, the line still drawn), so the close is at
    4.329, not a never-pick (the corpus's take-9067)."""
    recs, facts = replay(9034, 9067, "inj_l_5")
    take = one_of(facts, Take)
    assert prices(take) == [("take", Decimal("4.329"), None)] and "candidates_not_picked" not in take.markers
    assert recs[0]["levels"][0]["price"] == 4.329


def test_8776_a_manual_take_carries_the_plan_s_first_take_without_asking_the_chart() -> None:
    """«первый тейк закрыл вручную»: the close is at market (O9) and the chart is not read for it; the
    level it cancels is the plan's first take as the ledger knows it from the announce's chart, 0.19780
    (the corpus's take-manual-8776)."""
    engine = DealEngine()
    charts = CachedCharts()
    announce = one_of(MozartProfile(charts).interpret(CORPUS[8753], EMPTY), DealAnnounce)
    engine.apply(announce)
    facts = MozartProfile(charts).interpret(CORPUS[8776], InterpretationContext.from_ledger(engine.deals, engine.journal))
    take = one_of(facts, Take)
    assert take.manual and prices(take) == [("take", Decimal("0.19780"), None)]
    assert charts.reads == [photo(5802)], "the announce's chart alone; the manual take's message is not read"
    rec = records(engine, facts)[0]
    assert rec["levels"][0]["status"] == "cancelled" and rec["levels"][0]["price"] == 0.1978 and rec["execution"] == "market"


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
    keep their levels unresolved and neither is marked mapped."""
    scripted = Scripted({SYNTHETIC: evidence([("purple", "68450.0", 0, 100), ("red", "82100.0", 0, 200)], panels=1)})
    text = "📌 Открыл хэдж-шорты на 1D-ТФ:\n\n1) BTC - на 3 СП\n2) ETH - на 3 СП\n\n#btc_s_6 | #eth_s_5"
    facts = MozartProfile(scripted).interpret(with_photo(text, SYNTHETIC), EMPTY)
    announces = [fact for fact in facts if isinstance(fact, DealAnnounce)]
    assert len(announces) == 2
    for announce in announces:
        assert [level.price for level in announce.levels] == [None, None] and "panel_mapping_by_order" not in announce.markers
        assert "panel_mapping_unsettled" in {entry.kind for entry in announce.uncertainties}
    assert scripted.reads == [SYNTHETIC]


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


def test_a_plan_change_with_no_priced_plan_leaves_the_close_unresolved_with_a_named_note() -> None:
    """The message changes the plan and the ledger never priced one: the close is not guessed off the
    changed chart — unresolved, with the note saying why (RES-4)."""
    _, context = born(deal_header="📌 FIL / USDT - 4H\n\nС текущих 1 СП\n\n#fil_l_3")
    text = "#fil_l_3 - закрыл 80% позы\n\nНа остаток поднял тейк повыше (см. скрин)"
    facts = MozartProfile(Scripted({SYNTHETIC: evidence([("green", "1.341", 0, 50)])})).interpret(with_photo(text, SYNTHETIC, message_id=8001, reply_to=8000), context)
    take = one_of(facts, Take)
    assert prices(take) == [("take", None, None)] and "candidates_not_picked" not in take.markers
    assert uncertainties(take, "level_unresolved_chart") == ["take: the message changes the take plan; the close's level is the plan's level in force (RES-4), which this chart no longer draws"]
    assert prices(one_of(facts, TakePlanChange)) == [("take", Decimal("1.341"), None)]


def test_9175_an_indexed_take_counts_the_greens_nearest_first() -> None:
    """«закрыл второй тейк» over two greens (10.360 and 12.340): the index counts the plan as the chart
    draws it, nearest first — 12.340 — even where the ledger never saw the first take's chart (the
    corpus's take-9175); the plan's levels disambiguate an unindexed close only (9067)."""
    recs, facts = replay(8778, 9175, "link_l_11")
    take = one_of(facts, Take)
    assert take.take_index == 2 and prices(take) == [("take", Decimal("12.340"), None)]
    assert recs[0]["levels"][0]["price"] == 12.34


# ---- the closing pass (MUSA-14): gone levels, the ledger's plan order, an explicit panel mapping ----------------------


def test_a_manual_take_counts_the_whole_plan_in_the_ledger_s_order_once_an_earlier_take_has_closed() -> None:
    """Phase 5 review, item 14 (MUSA-14, 3a): after 8753 and «закрыл 50% по 0.1978$» — the first take, filled —
    «#cc_l_1 - второй тейк закрыл вручную» carries the plan's second take, 0.21390: the index counts the whole
    plan in the ledger's order, filled takes included, as the engine numbers an indexed take — not the first
    take's 0.19780, which the plan in force alone would offer as its first."""
    engine = DealEngine()
    charts = CachedCharts()
    engine.apply(one_of(MozartProfile(charts).interpret(CORPUS[8753], EMPTY), DealAnnounce))
    first = one_of(MozartProfile(charts).interpret(message("#cc_l_1 - закрыл 50% по 0.1978$", message_id=8775, reply_to=8753), InterpretationContext.from_ledger(engine.deals, engine.journal)), Take)
    engine.apply(first)
    held = InterpretationContext.from_ledger(engine.deals, engine.journal).plan("cc_l_1")
    assert [(take.level.price, take.state) for take in held] == [(Decimal("0.19780"), "filled"), (Decimal("0.21390"), "active")], held
    second = CORPUS[8776].model_copy(update={"text": "#cc_l_1 - второй тейк закрыл вручную"})
    take = one_of(MozartProfile(charts).interpret(second, InterpretationContext.from_ledger(engine.deals, engine.journal)), Take)
    assert take.manual and prices(take) == [("take", Decimal("0.21390"), None)]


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
    scripted = Scripted({SYNTHETIC: evidence([("green", "6.490", 0, 50), ("green", "5.830", 0, 100), ("green", "4.844", 0, 150)])})
    facts = MozartProfile(scripted).interpret(with_photo("#ordi_l_4 - закрыл половину, на остаток сделал 2 тейка (см. скрин)\n\nСтоп в БУ", SYNTHETIC, message_id=8001, reply_to=8000), context)
    plan = one_of(facts, TakePlanChange)
    assert sorted(level.price for level in plan.levels) == [Decimal("4.844"), Decimal("6.490")] and "level_count_never_pick" not in plan.markers
    assert [note for note in plan.notes if note.startswith(GONE_NOTE)] == [f"{GONE_NOTE}: 5.830"], "the line this message's own take closed"
    assert prices(one_of(facts, Take)) == [("take", Decimal("5.830"), None)], "the close is the plan's level in force before the change (RES-4)"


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
