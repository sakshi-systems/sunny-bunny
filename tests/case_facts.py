"""The representative cases as engine input: the facts of each case and the ledger the export places before it.

Every case of the reference set is here. ``facts`` are the facts of the case's own messages as
:mod:`tests.export_history` reads them from the export; ``seed`` is every history message that
precedes the case's first message, at its real id, so the ledger a case presupposes is the ledger
the export itself builds. A case's facts are the history's entries for its messages: one reading
of each message, never a stand-in. The few case messages with no ledger effect (a voice message,
the pinned rules, a comment on the market) are built here from the case, since the history does
not carry them.

The expected results are in :mod:`tests.case_expectations`; no field of a case is exempt from the
comparison. Each case's ``note`` is the task setter's, copied with the case by
``scripts/regenerate_case_fixtures.py``; a case whose expectations the export-built ledger
disagrees with fails visibly.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from analyst.domain.channel import Fact
from tests.engine_support import Message, announced, facts_of, no_signal
from tests.export_history import EXPORT, before

Observation = Sequence[Fact]
Message = Message


@dataclass(frozen=True, slots=True)
class Case:
    """One representative case: the messages before it, its own messages, and what its note says."""

    id: str
    facts: tuple[Message, ...]
    seed: tuple[Message, ...] = ()
    note: str = ""

    @property
    def seed_observations(self) -> tuple[Observation, ...]:
        return tuple(facts_of(message) for message in self.seed)

    @property
    def fact_observations(self) -> tuple[Observation, ...]:
        return tuple(facts_of(message) for message in self.facts)


def case(case_id: str, *message_ids: int, facts: tuple[Message, ...] | None = None, note: str = "") -> Case:
    """A case driven on the history's reading of its messages, on the ledger the export builds before its first one."""
    own = facts if facts is not None else tuple(EXPORT[mid] for mid in message_ids)
    return Case(id=case_id, facts=own, seed=before(message_ids[0]), note=note)


def pending(deal: str, mid: int, ticker: str | None = None, tf: str | None = None, **kw: object) -> Observation:
    """A deferred announcement still unfilled: a blueprint, not a position (O22). For synthetic rule scenarios."""
    return (announced(deal, mid, ticker=ticker, tf=tf, kind="deferred", **kw),)  # type: ignore[arg-type]


def opened(deal: str, mid: int, ticker: str | None = None, tf: str | None = None, **kw: object) -> Observation:
    """A market announcement, or an announcement whose fill the window already saw. For synthetic rule scenarios."""
    return (announced(deal, mid, ticker=ticker, tf=tf, kind="market", **kw),)  # type: ignore[arg-type]


# -- the messages later cases and the rule scenarios lean on --------------------------------------------------

A01: Message = EXPORT[8700]
A02: Message = EXPORT[8704]
A03: Message = EXPORT[8720]
A04: Message = EXPORT[8742]
A05: Message = EXPORT[8769]
E01: Message = EXPORT[8702]
E03: Message = EXPORT[8741]
B10: Message = EXPORT[8804]
E14: Message = EXPORT[8936]
BTC_L_23_LIVE: tuple[Message, ...] = (E01, E03, A04, B10, E14)
"""#btc_l_22 closed at 8741; its 8804 add-on and 8936 exit route to the announced #btc_l_23, which the exit opens."""

CASES: tuple[Case, ...] = (
    # -- announcements -------------------------------------------------------------------------------------------
    case("A01", 8700),
    case("A02", 8704, note="The magenta entry sits at the current price, as a market entry's does."),
    case("A03", 8720),
    case("A04", 8742, note="Levels in first-hit order for a long (highest first); the wire's single price slot takes the first. The chart shows no red level, only the current-price box, so the stop is unread."),
    case("A05", 8769, note='Chart read by hand: entry 106.80, no green line, stop 72.80.'),
    case("A06", 8833, note="_s_ is a short; hedging prose is ignored (O5). «Открыл хэдж-шорты» opens positions at market: the export closes them as positions (8811, 8937–8940). The photo is a three-panel composite numbered 1/2/3 (BTC, ETH, XRP); until panels are read per deal, every level stays unread rather than one panel's numbers standing for all three."),
    case("A07", 8835),
    case("A08", 9287),
    case("A09", 9294),
    case("A10", 8946),
    # -- level changes, cancels, activations, add-ons ------------------------------------------------------------
    case("B01", 8701),
    case("B02", 8706),
    case("B03", 8716),
    case("B04", 8732),
    case("B05", 8752, note='Two takes of equal share, listed for a long from the lowest (first hit) to the highest.'),
    case("B06", 8755),
    case("B07", 8751),
    case("B08", 8908),
    case("B09", 8774, note="The deal's announced size is unknown; the ledger holds the 3 СП add-on on top of an unknown base (accumulated shown as 1 + 3)."),
    case("B10", 8804, note="One tag = one deal life, but the add-on under the reused btc_l_22 tag is economically the same BTC long (O14); the ledger accumulates 3 + 3 = 6 СП. On photo_5841 the yellow labels are 64330.0 and 50890.0 (the cyan 81770.0 / 69240.0 are not the yellow lines); 8936's «Стоп в БУ, на 64330$» corroborates the yellow 64330 as the filled add-on."),
    case("B11", 8779),
    case("B12", 8790),
    case("B13", 8803),
    case("B14", 9001, note='Targets are the unfilled pendings the ledger holds at this message: #1000pepe_l_25, #xmr_l_3, #sol_l_24, #ada_l_18, #eth_l_20, #enj_l_3, #dusk_l_6, #ont_l_3, #theta_l_5, #comp_l_3, #arb_l_8, #ar_l_6, #trb_l_4. #btc_l_23 is an open position since 8936 proved its fills, and #btc_s_6 opened at market (8833); neither is a pending. Targets are listed in the order the deals entered the ledger.'),
    case("B15", 9046, note='The ledger cancels what it holds as pending: #xag_l_2, #xcu_l_1, #xaut_l_2, #uko_l_1, #sushi_l_4, #zec_l_13, #dash_l_8, #rsr_l_8, #ordi_l_5. Exits on 9055, 9056, 9063, 9068 and 9084 then prove fills (U-ACTIVATION-INFERRED, U-WITHDRAWN-REFILLED).'),
    # -- exits ---------------------------------------------------------------------------------------------------
    case("E01", 8702),
    case("E02", 8703),
    case("E03", 8741),
    case("E04", 8743),
    case("E05", 8758, note='8746 closed 2/3 of pippin_l_1 before this message.'),
    case("E06", 8776, note="Chart read by hand: takes 0.19780 and 0.21390, so the first take is half of the original position; the share is the take's own share, known once OCR reads the count."),
    case("E07", 8832),
    case("E08", 8834),
    case("E09", 8831),
    case("E10", 8882, note="Remainder 1/3 → half of it is 1/6 of the original position; the broker's percentage is 0.5."),
    case("E11", 8895),
    case("E12", 8916),
    case("E13", 8925, note='The withheld state persists until a later «Стоп в БУ» (O3); the broker will still move to breakeven after the first take (O19).'),
    case("E14", 8936, note='«80% от всей позиции. Сумма сп = 6»: the exit proves the cyan and yellow zones filled; 80% of 6 СП leaves 0.2.'),
    case("E15", 8941, note='A bare «Готово» is never read as a close; 9173 still lists #btc_l_23 among the remaining longs.'),
    case("E16", 8942),
    case("E17", 8948),
    case("E18", 8981),
    case("E19", 9053),
    case("E20", 9066),
    case("E21", 9067, note='Remainder 2/3 − 17% = 0.4967, which the message rounds to «половина»; no mismatch flag. The message names no price and no take, so the exit is manual at market; 3.89 is the take 9049 already closed.'),
    case("E36", 9050, note="9033 entered at market, so the fill is not inferred; the withheld breakeven is lifted by 9077's «Стоп в БУ»."),
    case("E22", 9077, note="After 9050's third the remainder is 2/3; this third leaves 1/3, matching «на руках осталась 1/3»."),
    case("E23", 9090, note='One closer only: the stop hit. «бОльшая часть сделка закрыта с профитом» is retrospective and yields no exit (O16).'),
    case("E24", 9274, note='The ledger held ada_l_18 as a pending cancelled at 9001; the stop hit proves it had filled. «Оба ранее поставленных тейка актуальны» is status, not an action.'),
    case("E25", 8807),
    case("E26", 8863),
    case("E27", 9104, note='9084 closed a third after the pending had been cancelled at 9046, so the fill was already inferred there.'),
    case("E28", 9021),
    case("E29", 9056, note="One take («единственный тейк») closes all of it. The result carries the message's own time; nothing is retro-patched (O26)."),
    case("E30", 8713),
    case("E31", 8723),
    case("E32", 9227, note="«на 2 СП» restates the add-on size of 8779 (O19: the withheld request names the deal's stop, which lives on the chart at 715.10)."),
    case("E33", 9055),
    case("E34", 9175, note="The ledger's chart at 8778 shows one take, so the second take's own share is unknown; «Сделка закрыта» settles the exit to the whole remainder, which is one half of the original since 9071."),
    case("E35", 9232, note='9207 and 9212 closed a third each before this message.'),
    # -- take structure ------------------------------------------------------------------------------------------
    case("T01", 8757, note="The split message's chart shows exactly two greens, 36.685 and 39.590, so the halves are priced; listed for a long lowest first."),
    case("T02", 8763),
    case("T03", 8793, note="Two takes of equal share of the position (O13), priced by the two greens of this message's chart and listed for a long lowest first — the one 9255 later marks as the first take taken."),
    # -- bulk facts ----------------------------------------------------------------------------------------------
    case("K01", 8712, note='Deals the window never announced are unobservable; the pendings in the window are not positions and stay.'),
    case("K02", 8734, note='h_l_1 (8720) and at_l_1 (8722) are announced in the window; zen_l_1 and dash_l_5 too (8704, 8705).'),
    case("K03", 8789),
    case("K04", 8811),
    case("K05", 8937, 8938, 8939, note='The hedge shorts opened at market (A06, A07), so their exits infer no fill.'),
    case("K06", 8940),
    case("K07", 9023),
    case("K08", 9025, 9026, note='«оставил только» implies exits, but «последних» names no set the ledger can resolve; the engine does not guess which deals to close.'),
    case("K09", 9164, note='op_l_5 (9081), icp_l_4 (9083), fil_l_4 (9101), comp_l_4 (9137) and tia_l_5 (9152) were deferred entries with no fill report; the other seven entered at market. 9161 had closed a third of tia_l_5 and 9162 half of fil_l_4, so those two exit 2/3 and 1/2.'),
    case("K10", 9165, 9166),
    case("K11", 9171, note='The ledger holds these closed since 9164 because the re-buy at 9165 is unprocessed; the exits go out with the annotation (O16).'),
    case("K12", 9277, note='Targets are the open long positions the ledger holds, with the remainders their earlier exits left: #hype_l_8, #xaut_l_2, #sber_l_10, #ondo_l_10, #xag_l_3, #bch_l_11, #xrp_l_17, #ldo_l_6, #1inch_l_4, #twt_l_8, #vet_l_6, #op_l_6, #rsr_l_10, #cfx_l_3, #inj_l_9, #ar_l_10, #arb_l_10, #hbar_l_12. #btc_l_23 (open with 0.2 since 8941) and the pendings sol_l_24, ada_l_18, eth_l_20 are excepted by ticker; #link_l_11 closed at 9175.'),
    case("E37", 9113, note='«откупился и отскочил прямо от лимитки» reports the fill of an ordinary pending (announced at 9095, six days after the 9046 cancel); the chart shows no red level, so there is no stop to carry.'),
    # -- corrections and non-signals -----------------------------------------------------------------------------
    case("X01", 8915, 8920, 8921, note='After the correction the half exit and the breakeven belong to vet_l_5 and neo_l_3 is whole again.'),
    case("X02", 8735),
    case("X03", 8843),
    case("X04", 8996),
    case("X05", 8787, facts=(no_signal(None, 8787, "voice_message"),)),
    case("X06", 9284, facts=(no_signal(None, 9284, "voice_message"),)),
    case("X07", 9280, facts=(no_signal(None, 9280, "pinned_rules"),)),
    case("X08", 9015, facts=(no_signal(None, 9015, "commentary"),)),
    case("X09", 8824, note='Reply target 8823 is not in the export; the engine cannot know what is cancelled.'),
    case("X10", 8810, facts=(no_signal(None, 8810, "commentary"),)),
    case("X11", 8805, facts=(no_signal(None, 8805, "commentary"),)),
    case("X12", 8806, note='Since 8804 the btc_l_22 tag routes to the live btc_l_23 deal (O14), the same routing E15 relies on.'),
    case("X13", 9173, note='No order goes out; the ledger learns these deals are positions with their whole size. #btc_l_23 is already open since 8936, xaut_l_2 since its 9055 exit and xag_l_3 since its 9113 fill report, so they yield nothing here.'),
    case("X14", 9176),
    case("X15", 9185),
    case("X16", 8866),
    case("X17", 8794, note='«Поменяю отложку» is future intent; 8795 announces eth_l_20 as a new deal.'),
    case("X18", 8935),
    case("X19", 8998),
)
