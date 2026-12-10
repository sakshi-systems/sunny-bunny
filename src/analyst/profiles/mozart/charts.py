"""Chart evidence in the Mozart profile: which roles the text asks of the chart, and how the candidates
the chart shows are arbitrated into the fact's levels (Phase 5).

The profile reads the text first and carries every level the text does not price as unresolved
(FACT-10, O8). When a chart provider is composed with the profile, each fact that left something to
the chart is then resolved against the evidence the provider reads off the message's chart — the
roles the text asked for and no others (O31: no chart request a message family does not state):

- an announce — 📌 or inline — asks for the entry prices (the purple lines, or the zones of the named
  color), the takes (the green lines, unless «без тейка») and the stop (the red line, a candle-close
  stop on the deal's timeframe, FACT-15);
- «поменял отложку» asks for the entry prices of the deal's new pendings (purple, or the zones of the
  named color), and for what its chart re-draws beside them (FACT-4, RES-6): the greens as the plan's
  new takes, carried as reference levels (8701), the red as the stop reference;
- «откупился» / «активировал вручную» asks for the purple pending that filled (RES-4: a pending's fill
  is limit at the pending level) and for the red as the stop reference (RES-6, RES-7: 8752, 9056);
  a text price is never replaced (8755: «по 0.4515$»);
- an add and the «по … линиям» family ask for the zones of the named color, and for the stop the add's
  chart draws (RES-7, O36);
- a take in the standard form asks for the take the index names, nearest first — the greens on the
  message's chart, told apart by the plan in force where the ledger holds one (RES-4: limit at the
  deal's current take level — 9067); a message that changes the plan prices its close at the plan's
  level in force and never at a green that change places (FACT-17, 9068);
- a take plan change asks for the greens its count announces; «поднял тейк повыше» for the one raised;
- nothing else asks: a cancel's purple line is never read (O30), a manual take has no price to read
  (O9), a stop-out's or an exit's chart is not consulted (a red line cannot be told from the deal's
  stop, 9274), and a text price stands — compared with the chart's lines of its role and marked
  ``price_from_text_overrides_chart`` where they disagree, never replaced.

The arbitration is the owner's (O18, O24). Count arbitration applies only to the «по … линиям» family:
the plural asks for every zone of that color, the size split equally; the singular with several
candidates is a never-pick that carries the candidates. For the take, the stop and every other role
nothing is picked when the announced count and the candidate count disagree — cancelled lines stay
drawn (8776), so the chart is never a count source for takes; and text outranks the chart for
cancellations. A never-picked stop reference leaves the position's stop as the ledger holds it. A
level the extraction doubts is never asserted (UNC-1): it is carried unresolved with the doubt, and
the fact's doubts fold into ``chart_doubt`` with their count (UNC-5, O20).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal, cast

from analyst.domain.channel import (
    Add,
    DealAnnounce,
    EntryCancel,
    EntryChange,
    EntryFill,
    Fact,
    FactBase,
    Level,
    Stop,
    StopSet,
    Take,
    TakePlanChange,
    Uncertainty,
)
from analyst.domain.signals.vocabulary import LevelColor, Marker, Side
from analyst.ports.extraction import CHART_DOUBT_COUNT, ChartEvidence, ChartLevel
from analyst.ports.profile import InterpretationContext, LedgerTake

Role = Literal["entry", "zone", "take", "stop"]
CHART_NOTE = "the price is on the message's chart and was not read (O8, UNC-1)"
NO_CANDIDATE_NOTE = "no line of that color on the message's chart"
PLAN_CHANGING_NOTE = "the message changes the take plan; the close's level is the plan's level in force (RES-4), which this chart no longer draws"
PLAN_NOTE = "the plan's level in force before this message (RES-4)"
OVERRIDE = "price_from_text_overrides_chart"
UNCONFIRMED_NOTE = "the line was not found on the chart to confirm the label"
ZONE_COLORS: tuple[LevelColor, ...] = ("blue", "yellow")
ROLE_COLOR: dict[str, LevelColor] = {"entry": "purple", "take": "green", "stop": "red"}
"""The color each role is drawn in (the channel's chart grammar)."""


def unresolved(role: Role, note: str = CHART_NOTE) -> Uncertainty:
    return Uncertainty(kind="level_unresolved_chart", detail=f"{role}: {note}")


def needs_chart(fact: FactBase) -> bool:
    """Whether the text left something to the chart for this fact: an unresolved chart level, an
    unresolved chart stop or a zone request — the things the image phase resolves — or a text-priced
    level of a family whose chart lines it is compared against (``price_from_text_overrides_chart``).
    A cancel never asks (O30) and a manual take has no price to read (O9)."""
    if isinstance(fact, EntryCancel):
        return False
    if isinstance(fact, Take):
        return not fact.manual
    if any(level.price is None and level.origin == "chart" for level in getattr(fact, "levels", ())):
        return True
    stop: Stop | None = getattr(fact, "stop", None)
    if stop is not None and stop.price is None and stop.origin == "chart":
        return True
    if getattr(fact, "zone_request", None) is not None:
        return True
    if isinstance(fact, StopSet):
        return stop is not None and stop.price is not None and stop.origin == "text"
    if isinstance(fact, EntryFill) or (isinstance(fact, TakePlanChange) and fact.change != "cancel"):
        return any(level.price is not None and level.origin == "text" for level in fact.levels)
    return False


def entry_color(context: InterpretationContext, deal: str | None) -> LevelColor | None:
    """The color the deal's pendings are drawn in, read off its announce among the facts the ledger
    applied: the zones' color for a deal announced on zones («поменял отложку» on 8768 re-places the
    blue zones of 8742), ``None`` — purple — for a pending entry or a deal the ledger never saw announced."""
    if deal is None:
        return None
    for applied in context.facts.values():
        for fact in applied:
            if isinstance(fact, DealAnnounce) and fact.deal == deal:
                if fact.zone_request is not None:
                    return fact.zone_request.color
                zones: list[LevelColor] = [level.color for level in fact.levels if level.role == "zone" and level.color is not None]
                if zones:
                    return zones[0]
                return None
    return None


# ---- candidates -------------------------------------------------------------------------------------------


def clean(evidence: ChartEvidence, panel: int | None, color: LevelColor | None) -> tuple[ChartLevel, ...]:
    """The candidates a fact may use: the levels of the color — both zone colors when none is named —
    read without a doubt, in the panel the fact's deal is mapped to; none when no panel is."""
    if panel is None:
        return ()
    colors: tuple[LevelColor, ...] = ZONE_COLORS if color is None else (color,)
    return tuple(level for level in evidence.levels if level.panel == panel and level.color in colors and level.doubt is None and level.price is not None)


def doubted(evidence: ChartEvidence, panel: int | None, color: LevelColor | None) -> tuple[ChartLevel, ...]:
    """The levels of the color the extraction doubts, in the panel; they are never asserted."""
    if panel is None:
        return ()
    colors: tuple[LevelColor, ...] = ZONE_COLORS if color is None else (color,)
    return tuple(level for level in evidence.levels if level.panel == panel and level.color in colors and level.doubt is not None)


def nearest_first(candidates: Sequence[ChartLevel], side: Side | None) -> list[ChartLevel]:
    """The takes nearest the entry first: the lowest green for a long, the highest for a short."""
    return sorted(candidates, key=lambda level: (level.price is None, level.price if side != "short" else -(level.price or 0)))


def level_of(candidate: ChartLevel, role: Role) -> Level:
    """A chart level as the fact carries it: the price as the label shows it, the chart's origin, and
    a note when no line confirmed the label."""
    return Level(role=role, price=candidate.price, share=None, origin="chart", color=candidate.color, note=None if candidate.confirmed else UNCONFIRMED_NOTE)


def _priced(candidates: Sequence[ChartLevel]) -> str:
    return ", ".join(f"{level.price} ({level.color}, {level.confidence:.2f})" for level in candidates)


def _doubts(candidates: Sequence[ChartLevel]) -> tuple[Uncertainty, ...]:
    return tuple(Uncertainty(kind="chart_doubt", detail=f"{level.color} {level.text or '?'}: {level.doubt}") for level in candidates)


def _merge(fact: FactBase, *, levels: Sequence[Level], uncertainties: Sequence[Uncertainty], markers: Sequence[Marker], notes: Sequence[str] = ()) -> Fact:
    """A fact with its chart evidence applied: the levels, the uncertainties rebuilt around what stays
    unresolved, the ``level_unresolved_chart`` marker kept only while something is, the new markers and
    the doubts' fold (O20)."""
    kept = [entry for entry in fact.uncertainties if entry.kind != "level_unresolved_chart"]
    doubts = [entry for entry in uncertainties if entry.kind == "chart_doubt"]
    all_markers: list[Marker] = [marker for marker in fact.markers if marker != "level_unresolved_chart"]
    unresolved_now = any(level.price is None for level in levels) or any(entry.kind == "level_unresolved_chart" for entry in uncertainties)
    if unresolved_now:
        all_markers.append("level_unresolved_chart")
    for marker in markers:
        if marker not in all_markers:
            all_markers.append(marker)
    if doubts:
        all_markers.append("chart_doubt")
    extra_notes = tuple(notes)
    if doubts:
        extra_notes += (f"{CHART_DOUBT_COUNT}: {len(doubts)}",)
    return cast(Fact, fact.model_copy(
        update={
            "levels": tuple(levels),
            "uncertainties": tuple(kept) + tuple(uncertainties),
            "markers": tuple(dict.fromkeys(all_markers)),
            "notes": tuple(fact.notes) + extra_notes,
        }
    ))


# ---- the families ------------------------------------------------------------------------------------------


def resolve(
    fact: Fact,
    evidence: ChartEvidence,
    panel: int | None,
    *,
    entry_color: LevelColor | None = None,
    held: Sequence[LedgerTake] = (),
    plan_changing: bool = False,
    closed_now: Sequence[Level] = (),
) -> Fact:
    """One fact with its chart levels resolved against the evidence of the panel it is mapped to.

    ``entry_color`` is the color the deal's pendings are drawn in when the text names none — the zones'
    color for a deal announced on zones, purple for a pending entry (``None``: purple). ``held`` is the
    deal's take plan as the ledger holds it, in its order, each take with its state (``LedgerTake``): the
    active takes are what an unindexed close is narrowed to beside several greens (RES-4, 9067), the
    active and the filled ones are the plan in force, and the plan's whole length is what a take's index
    counts. ``plan_changing`` says the same message changes the plan, so its chart already shows the
    changed plan; ``closed_now`` are the levels the same message's own closes take, which the plan change
    that follows finds gone with the cancelled and the filled ones (FACT-17, O24)."""
    side = fact.side
    if isinstance(fact, DealAnnounce):
        return _announce(fact, evidence, panel, side)
    if isinstance(fact, EntryChange):
        return _change(fact, evidence, panel, entry_color, side)
    if isinstance(fact, EntryFill):
        return _fill(fact, evidence, panel)
    if isinstance(fact, Add):
        return _add(fact, evidence, panel)
    if isinstance(fact, Take):
        return _take(fact, evidence, panel, side, held=held, plan_changing=plan_changing)
    if isinstance(fact, TakePlanChange):
        return _plan(fact, evidence, panel, side, gone=[take.level for take in held if take.state in ("cancelled", "filled")] + list(closed_now))
    if isinstance(fact, StopSet):
        return _stop_set(fact, evidence, panel)
    return fact


def _zones(
    evidence: ChartEvidence,
    panel: int | None,
    color: LevelColor | None,
    *,
    plural: bool,
    role: Literal["zone", "entry"] = "zone",
) -> tuple[list[Level], list[Uncertainty], list[Marker]]:
    """The zones of a color under O18: the plural asks for every zone of that color on the chart, the
    size split equally among them; the singular asks for one, and several candidates are a never-pick
    that carries them. A doubted candidate is never asserted."""
    candidates = clean(evidence, panel, color)
    doubts = doubted(evidence, panel, color)
    uncertainties: list[Uncertainty] = list(_doubts(doubts))
    markers: list[Marker] = []
    if not candidates:
        uncertainties.insert(0, unresolved(role, NO_CANDIDATE_NOTE if panel is not None else CHART_NOTE))
        return [_placeholder(role, color)], uncertainties, markers
    if plural or len(candidates) == 1:
        ordered = sorted(candidates, key=lambda level: level.y)
        return [level_of(candidate, role) for candidate in ordered], uncertainties, markers
    uncertainties.insert(0, Uncertainty(kind="candidates_not_picked", detail=f"{role}: the text names one line, the chart shows {len(candidates)} — none picked: {_priced(candidates)}"))
    markers.append("candidates_not_picked")
    return [_placeholder(role, color)], uncertainties, markers


def _placeholder(role: Role, color: LevelColor | None) -> Level:
    return Level(role=role, price=None, share=None, origin="chart", color=color)


def _entries_or_zones(fact: DealAnnounce | EntryChange | Add, evidence: ChartEvidence, panel: int | None, *, plural: bool, role: Literal["zone", "entry"], color: LevelColor | None = None) -> tuple[list[Level], list[Uncertainty], list[Marker]]:
    """The entry levels of an announce or a change: the zones when the text names them by color — in
    the number it names, O18 — or when the deal's pendings are zones of ``color`` and the text names
    none, else the purple entries, every purple line being an entry point (the chart grammar: they may
    indicate the current price, pending levels, or both)."""
    request = fact.zone_request
    if request is not None:
        return _zones(evidence, panel, request.color, plural=request.plural, role="zone")
    if color in ZONE_COLORS:
        return _zones(evidence, panel, color, plural=plural, role="zone")
    candidates = clean(evidence, panel, "purple")
    doubts = doubted(evidence, panel, "purple")
    uncertainties = list(_doubts(doubts))
    if not candidates:
        uncertainties.insert(0, unresolved("entry", NO_CANDIDATE_NOTE if panel is not None else CHART_NOTE))
        return [_placeholder("entry", "purple")], uncertainties, []
    return [level_of(candidate, "entry") for candidate in sorted(candidates, key=lambda level: level.y)], uncertainties, []


def _stop(fact: FactBase, evidence: ChartEvidence, panel: int | None, timeframe: str | None, *, reference: bool) -> tuple[Stop | None, list[Uncertainty], list[Marker]]:
    """The stop the chart draws: one red line is the candle-close stop on the deal's timeframe (FACT-15);
    no red line means the channel drew none (READY-7, ``no_stop_in_channel`` is the engine's to raise);
    several are a never-pick — cancelled lines stay drawn (O24). An announce's never-picked stop is
    carried unresolved (the channel drew a stop the engine must not presume); a reference one — the
    stop a change, a fill or an add re-draws beside the position's (RES-6, RES-7) — is left out, so
    the position's stop stands as the ledger holds it, and the candidates are carried."""
    candidates = clean(evidence, panel, "red")
    doubts = doubted(evidence, panel, "red")
    uncertainties = list(_doubts(doubts))
    markers: list[Marker] = []
    if len(candidates) == 1:
        return Stop(kind="candle_close", price=candidates[0].price, timeframe=timeframe, origin="chart"), uncertainties, markers
    if not candidates and not doubts and panel is not None:
        return None, uncertainties, markers
    if candidates:
        uncertainties.insert(0, Uncertainty(kind="level_count_never_pick", detail=f"stop: one stop expected, the chart shows {len(candidates)} red lines — none picked: {_priced(candidates)}"))
        markers.append("level_count_never_pick")
    else:
        uncertainties.insert(0, unresolved("stop", NO_CANDIDATE_NOTE if panel is not None else CHART_NOTE))
    return (None if reference else Stop(kind="candle_close", price=None, timeframe=timeframe, origin="chart")), uncertainties, markers


def _announce(fact: DealAnnounce, evidence: ChartEvidence, panel: int | None, side: Side | None) -> Fact:
    levels, uncertainties, markers = _entries_or_zones(fact, evidence, panel, plural=False, role="zone")
    if not fact.take_deferred:
        greens = clean(evidence, panel, "green")
        uncertainties += list(_doubts(doubted(evidence, panel, "green")))
        if greens:
            levels += [level_of(candidate, "take") for candidate in nearest_first(greens, side)]
        else:
            levels.append(_placeholder("take", "green"))
            uncertainties.append(unresolved("take", NO_CANDIDATE_NOTE if panel is not None else CHART_NOTE))
    stop, stop_uncertainties, stop_markers = _stop(fact, evidence, panel, fact.stop.timeframe if fact.stop is not None else fact.timeframe, reference=False)
    return _merge(fact, levels=levels, uncertainties=uncertainties + stop_uncertainties, markers=markers + stop_markers).model_copy(update={"stop": stop})


def _change(fact: EntryChange, evidence: ChartEvidence, panel: int | None, entry_color: LevelColor | None, side: Side | None) -> Fact:
    """«поменял отложку»: the new pendings of the deal's entry kind — its zones' color when it was
    announced on zones and the text names no color, else the purple entries — and what the change's
    chart re-draws beside them (FACT-4, RES-6): every green line is the plan's new take, carried as a
    reference level (8701); the red line is the stop reference, and the engine sets the position's
    stop by it."""
    levels, uncertainties, markers = _entries_or_zones(fact, evidence, panel, plural=True, role="zone", color=entry_color)
    greens = clean(evidence, panel, "green")
    uncertainties += list(_doubts(doubted(evidence, panel, "green")))
    levels += [level_of(candidate, "take") for candidate in nearest_first(greens, side)]
    stop, stop_uncertainties, stop_markers = _stop(fact, evidence, panel, fact.timeframe, reference=True)
    return _merge(fact, levels=levels, uncertainties=uncertainties + stop_uncertainties, markers=markers + stop_markers).model_copy(update={"stop": stop})


def _fill(fact: EntryFill, evidence: ChartEvidence, panel: int | None) -> Fact:
    """The fill's level: the text's price when it names one (8755: «по 0.4515$») — compared with the
    chart's purples and never replaced — else the purple that filled: one candidate is the pending's
    price (RES-4: a pending's fill is limit at the pending level), several name none. The red is the
    stop reference (RES-6, RES-7)."""
    uncertainties = list(_doubts(doubted(evidence, panel, "purple")))
    markers: list[Marker] = []
    text_priced = bool(fact.levels) and fact.levels[0].price is not None
    if text_priced:
        levels = list(fact.levels)
    else:
        candidates = clean(evidence, panel, "purple")
        if len(candidates) == 1:
            levels = [level_of(candidates[0], "entry")]
        else:
            levels = [_placeholder("entry", "purple")]
            if candidates:
                uncertainties.insert(0, Uncertainty(kind="candidates_not_picked", detail=f"entry: one fill, the chart shows {len(candidates)} purple lines — none picked: {_priced(candidates)}"))
                markers.append("candidates_not_picked")
            else:
                uncertainties.insert(0, unresolved("entry", NO_CANDIDATE_NOTE if panel is not None else CHART_NOTE))
    stop, stop_uncertainties, stop_markers = _stop(fact, evidence, panel, fact.timeframe, reference=True)
    resolved = _merge(fact, levels=levels, uncertainties=uncertainties + stop_uncertainties, markers=markers + stop_markers).model_copy(update={"stop": stop})
    return _text_price_over_chart(resolved, evidence, panel, color="purple") if text_priced else resolved


def _add(fact: Add, evidence: ChartEvidence, panel: int | None) -> Fact:
    request = fact.zone_request
    assert request is not None, "an add names its zones (FACT-4)"
    levels, uncertainties, markers = _zones(evidence, panel, request.color, plural=request.plural, role="zone")
    stop, stop_uncertainties, stop_markers = _stop(fact, evidence, panel, None, reference=True)
    return _merge(fact, levels=levels, uncertainties=uncertainties + stop_uncertainties, markers=markers + stop_markers).model_copy(update={"stop": stop})


def _take(fact: Take, evidence: ChartEvidence, panel: int | None, side: Side | None, *, held: Sequence[LedgerTake], plan_changing: bool) -> Fact:
    """A take at a level (RES-4: limit at the deal's current take level). The candidates are the greens
    on the message's chart, nearest first; where the ledger knows the plan's take levels and the chart
    shows several greens, the plan's own — active or filled by an earlier close, the channel keeping
    that line drawn — are the candidates (9067). A message that changes the plan after this close
    (FACT-17: the facts apply in the text's order) shows the changed plan on its chart, so its close
    is at the plan's level in force and never at a green that change places (9068); an index there
    counts the plan in force in the ledger's order. Without an index one candidate is the take and
    several are a never-pick (O24: cancelled lines stay drawn, the chart is no count source for takes);
    an index names the indexed one. A manual take asks nothing of the chart (O9) but carries the plan's
    take it closed by its index (8776); a text price overrides the chart and says so."""
    plan = [take.level for take in held if take.state == "active"]
    taken = [take.level for take in held if take.state == "filled"]
    if fact.manual:
        return _manual_take(fact, [take.level for take in held])
    if fact.levels and fact.levels[0].price is not None:
        return _text_price_over_chart(fact, evidence, panel, color="green")
    uncertainties = list(_doubts(doubted(evidence, panel, "green")))
    markers: list[Marker] = []
    if plan_changing:
        source = "the plan in force holds"
        candidates: list[Level] = [level.model_copy(update={"role": "take", "share": None, "note": PLAN_NOTE}) for level in (plan + taken)]
        if not candidates:
            uncertainties.insert(0, unresolved("take", PLAN_CHANGING_NOTE))
    else:
        source = "the chart shows"
        ordered = nearest_first(clean(evidence, panel, "green"), side)
        if fact.take_index is None:
            # An unindexed close over several greens: the plan's own levels tell them apart (9067). An index
            # counts the plan as the chart draws it, nearest first (9175: «второй тейк» is the second green).
            known = [level.price for level in (*plan, *taken) if level.price is not None]
            in_plan = [green for green in ordered if known and green.price in known]
            ordered = in_plan or ordered
        candidates = [level_of(green, "take") for green in ordered]
    if fact.take_index is not None and len(candidates) >= fact.take_index:
        return _merge(fact, levels=[candidates[fact.take_index - 1]], uncertainties=uncertainties, markers=markers)
    if fact.take_index is None and len(candidates) == 1:
        return _merge(fact, levels=[candidates[0]], uncertainties=uncertainties, markers=markers)
    level = fact.levels[0] if fact.levels else _placeholder("take", "green")
    if candidates:
        kind: Literal["candidates_not_picked", "level_count_never_pick"] = "level_count_never_pick" if fact.take_index is not None else "candidates_not_picked"
        markers.append(kind)
        uncertainties.insert(0, Uncertainty(kind=kind, detail=f"take: the text names {fact.take_index or 1}, {source} {len(candidates)} takes — none picked: {', '.join(str(candidate.price) for candidate in candidates)}"))
    elif not plan_changing:
        uncertainties.insert(0, unresolved("take", NO_CANDIDATE_NOTE if panel is not None else CHART_NOTE))
    return _merge(fact, levels=[level], uncertainties=uncertainties, markers=markers)


def _manual_take(fact: Take, numbered: Sequence[Level]) -> Fact:
    """«первый тейк закрыл вручную»: the close is at market (O9), and the level it cancels is the plan's
    take the index names, as the ledger knows it — carried priced for the engine to cancel (8776);
    without an index or a priced plan it stays unresolved. The index counts the plan in the ledger's
    order, a filled take included: after «закрыл 50% по 0.1978$» took the first, «второй тейк закрыл
    вручную» names the plan's second (0.21390), not the first back (the Phase 5 review, item 14)."""
    index = fact.take_index
    levels = [level for level in numbered if level.price is not None]
    if index is None or not fact.levels or len(levels) < index:
        return fact
    return cast(Fact, fact.model_copy(update={"levels": (levels[index - 1].model_copy(update={"role": "take", "share": None, "note": PLAN_NOTE}),)}))


def _text_price_over_chart(fact: FactBase, evidence: ChartEvidence, panel: int | None, *, color: LevelColor) -> Fact:
    """The text's prices stand (origin text); when no line of the role's color on the chart agrees,
    the fact says so: ``price_from_text_overrides_chart`` on each disagreeing level's note, among the
    fact's notes and markers (FACT-10, O8). A chart without a line of that color says nothing."""
    levels_of_fact = tuple(getattr(fact, "levels", ()))
    priced = [level for level in levels_of_fact if level.price is not None and level.origin == "text"]
    candidates = clean(evidence, panel, color)
    if not priced or not candidates:
        return cast(Fact, fact)
    disagreeing = [level for level in priced if not any(candidate.price == level.price for candidate in candidates)]
    if not disagreeing:
        return cast(Fact, fact)
    levels = tuple(level.model_copy(update={"note": f"{OVERRIDE}: the text's {level.price} over the chart's {_priced(candidates)}"}) if level in disagreeing else level for level in levels_of_fact)
    return cast(Fact, fact.model_copy(update={"levels": levels, "notes": (*fact.notes, f"{OVERRIDE}: the text's {', '.join(str(level.price) for level in disagreeing)} over the chart's {_priced(candidates)}"), "markers": (*fact.markers, OVERRIDE)}))


def _stop_set(fact: StopSet, evidence: ChartEvidence, panel: int | None) -> Fact:
    """A stop the text prices is compared with the chart's red lines the same way; a БУ, or a chart
    without a red line, says nothing."""
    stop = fact.stop
    candidates = clean(evidence, panel, "red")
    if stop.price is None or stop.origin != "text" or not candidates or any(candidate.price == stop.price for candidate in candidates):
        return fact
    return fact.model_copy(update={"notes": (*fact.notes, f"{OVERRIDE}: the text's stop {stop.price} over the chart's {_priced(candidates)}"), "markers": (*fact.markers, OVERRIDE)})


GONE_NOTE = "set aside as levels the ledger holds as gone — cancelled or filled, or closed by this message's own take before the change (O24)"
"""What a plan change says of the green lines it did not count: the ledger knows those levels are no longer in force."""


def _shown(count: int, set_aside: Sequence[ChartLevel]) -> str:
    """How many green lines a never-pick names: the ones in force, and — when the ledger set some aside —
    how many more were drawn."""
    return f"{count} green lines" + (f" in force ({len(set_aside)} more set aside as gone)" if set_aside else "")


def _no_candidate(panel: int | None, set_aside: Sequence[ChartLevel]) -> str:
    if set_aside:
        return f"every green line on the chart is a level the ledger holds as gone: {_priced(set_aside)}"
    return NO_CANDIDATE_NOTE if panel is not None else CHART_NOTE


def _plan(fact: TakePlanChange, evidence: ChartEvidence, panel: int | None, side: Side | None, *, gone: Sequence[Level] = ()) -> Fact:
    """A take plan change: the new takes are the greens the chart shows when they are as many as the text
    announces (two equal takes, a split in two); otherwise nothing is picked (O24). A raise with one
    green is that take; a raise with several is a never-pick that carries them. Takes the text prices
    stand, compared with the chart.

    The chart arbitrates the count of the levels in force only: a green the ledger holds as cancelled or
    filled, or one the same message's own take just closed, is still drawn and is no candidate (O24 —
    «на остаток сделал 2 тейка» over three greens, one of them the take the message closed, is two
    takes, 8981); never-pick arbitrates among the lines still in force."""
    if fact.levels and all(level.price is not None for level in fact.levels):
        return _text_price_over_chart(fact, evidence, panel, color="green")
    gone_prices = {level.price for level in gone if level.price is not None}
    drawn = clean(evidence, panel, "green")
    set_aside = [green for green in drawn if green.price in gone_prices]
    notes = (f"{GONE_NOTE}: {', '.join(str(green.price) for green in set_aside)}",) if set_aside else ()
    doubts = doubted(evidence, panel, "green")
    uncertainties = list(_doubts(doubts))
    markers: list[Marker] = []
    ordered = nearest_first([green for green in drawn if green.price not in gone_prices], side)
    count = len(fact.levels) or 1
    if fact.change in ("set", "split", "equal"):
        if len(ordered) == count:
            return _merge(fact, levels=[level_of(candidate, "take") for candidate in ordered], uncertainties=uncertainties, markers=markers, notes=notes)
        placeholders = [_placeholder("take", "green") for _ in range(count)]
        if ordered:
            uncertainties.insert(0, Uncertainty(kind="level_count_never_pick", detail=f"take: the text announces {count}, the chart shows {_shown(len(ordered), set_aside)} — none picked: {_priced(ordered)}"))
            markers.append("level_count_never_pick")
        else:
            uncertainties.insert(0, unresolved("take", _no_candidate(panel, set_aside)))
        return _merge(fact, levels=placeholders, uncertainties=uncertainties, markers=markers, notes=notes)
    assert fact.change == "raise", fact.change
    if len(ordered) == 1:
        return _merge(fact, levels=[level_of(ordered[0], "take")], uncertainties=uncertainties, markers=markers, notes=notes)
    if ordered:
        uncertainties.insert(0, Uncertainty(kind="candidates_not_picked", detail=f"take: one raised take, the chart shows {_shown(len(ordered), set_aside)} — none picked: {_priced(ordered)}"))
        markers.append("candidates_not_picked")
    else:
        uncertainties.insert(0, unresolved("take", _no_candidate(panel, set_aside)))
    return _merge(fact, levels=[_placeholder("take", "green")], uncertainties=uncertainties, markers=markers, notes=notes)


__all__ = ["CHART_NOTE", "entry_color", "needs_chart", "resolve", "unresolved"]
