"""The Mozart profile with chart evidence (Phase 5): the roles each message family asks of the chart,
the owner's count arbitration (O18, O24), the never-pick rules, the doubts carried unresolved, the
multi-panel mapping by text order (UNC-7) and the text-over-chart precedence — over the real
extractor on the corpus photos, and over synthetic candidate lists where the corpus has no example."""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal
from fractions import Fraction
from typing import Any

from chart_support import CachedCharts, evidence, photo
from fact_builder import run, signal
from mozart_support import EMPTY, corpus, message

from analyst.adapters.output.json import project
from analyst.domain.channel import (
    Add,
    DealAnnounce,
    DealEngine,
    EntryChange,
    Fact,
    SourceObservation,
    Stop,
    Take,
    TakePlanChange,
)
from analyst.domain.signals.results import SignalResult
from analyst.ports import InterpretationContext
from analyst.ports.extraction import ChartEvidence
from analyst.profiles.mozart import MozartProfile
from analyst.profiles.mozart.charts import CHART_NOTE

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
    assert uncertainties(take, "candidates_not_picked")[0].startswith("take: the text names 1, the chart shows 3 green lines — none picked: 0.18000 (green, 0.99)")
    one_green = take_fact("#cc_l_1 - тейк закрылся", GREENS[:1])
    assert prices(one_green) == [("take", Decimal("0.21390"), None)]


def test_o24_an_index_beyond_the_greens_is_a_never_pick() -> None:
    take = take_fact("#cc_l_1 - третий тейк закрылся", GREENS[:2])
    assert prices(take) == [("take", None, None)] and "level_count_never_pick" in take.markers
    assert uncertainties(take, "level_count_never_pick")[0].startswith("take: the text names 3, the chart shows 2 green lines — none picked")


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
    assert [(level["price"], level.get("share")) for level in record["levels"]] == [(0.1978, 0.5), (0.2139, 0.5)]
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
