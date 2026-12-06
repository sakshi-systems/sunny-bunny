"""The representative cases as engine input: the facts of each case and the ledger it presupposes.

Every case of the reference set is here. ``facts`` are the facts the case lists, written with the
builders of :mod:`tests.engine_support` and completed with what a profile settles outside the
engine: the side read from the tag, the chart levels' source, the time of the message. ``seed``
is the ledger the case's own note or the export places before it: the earlier announcements,
exits or cancels the case's results take for granted. Where a case says a deal was announced in
the window but no case carries that announcement, a minimal announcement stands in, deferred
unless the case's flags show the deal was already open.

The expected results are in :mod:`tests.case_expectations`; ``unchecked`` names the few fields a
case states inconsistently with its own neighbours (recorded in the task comment).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from analyst.domain.channel import Fact
from tests.engine_support import (
    Message,
    activated,
    announced,
    bulk_cancel,
    bulk_exit,
    cancelled,
    changed,
    chart_stop,
    close_confirmed,
    correction,
    duplicate,
    exit_,
    no_signal,
    replaced_with_market,
    size_added,
    stop_hit,
    stop_moved,
    take_cancelled,
    take_split,
    takes_set,
    text_stop,
    unprocessed,
    withheld,
)

Observation = Sequence[Fact]
Message = Message


@dataclass(frozen=True, slots=True)
class Case:
    """One representative case: the messages before it, its own messages, and what is not checked."""

    id: str
    facts: tuple[Message, ...]
    seed: tuple[Message, ...] = ()
    unchecked: frozenset[str] = frozenset()
    note: str = ""

    @property
    def seed_observations(self) -> tuple[Observation, ...]:
        return tuple(_observation(message) for message in self.seed)

    @property
    def fact_observations(self) -> tuple[Observation, ...]:
        return tuple(_observation(message) for message in self.facts)


def _observation(message: Message) -> Observation:
    return (message,) if isinstance(message, Fact) else message


def pending(deal: str, mid: int, ticker: str | None = None, tf: str | None = None, **kw: Any) -> Observation:
    """A deferred announcement still unfilled: a blueprint, not a position (O22)."""
    return (announced(deal, mid, ticker=ticker, tf=tf, kind="deferred", **kw),)


def opened(deal: str, mid: int, ticker: str | None = None, tf: str | None = None, **kw: Any) -> Observation:
    """A market announcement, or an announcement whose fill the window already saw."""
    return (announced(deal, mid, ticker=ticker, tf=tf, kind="market", **kw),)


# -- the messages later cases lean on ---------------------------------------------------------------------

A01: Observation = (
    announced(
        "1000pepe_l_25",
        8700,
        ticker="1000PEPE",
        tf="1D",
        levels=["0.006244"],
        takes=["0.008815"],
        stop=chart_stop("0.003720"),
    ),
)
A02: Observation = (
    announced(
        "zen_l_1",
        8704,
        ticker="ZEN",
        tf="1D",
        kind="market",
        takes=[None],
        stop=chart_stop(),
    ),
)
A03: Observation = (announced("h_l_1", 8720, ticker="H", tf="4H", kind="market", stop=chart_stop()),)
A04: Observation = (
    announced(
        "btc_l_23",
        8742,
        ticker="BTC",
        tf="1D",
        size="3",
        levels=["71560.0", "84090.0"],
        zones="cyan",
        take_deferred=True,
        stop=chart_stop(),
    ),
)
A05: Observation = (
    announced(
        "sol_l_24",
        8769,
        ticker="SOL",
        tf="1D",
        size="2",
        take_deferred=True,
        stop=chart_stop(),
    ),
)
A06: Observation = (
    announced("btc_s_6", 8833, ticker="BTC", tf="1D", size="3", kind=None),
    announced("eth_s_5", 8833, ticker="ETH", tf="1D", size="3", kind=None),
    announced("xrp_s_2", 8833, ticker="XRP", tf="1D", size="1", kind=None),
)
A07: Observation = (announced("bnb_s_6", 8835, ticker="BNB", tf="1D", size="1.5", kind=None),)
B10: Observation = (
    size_added(
        "btc_l_22",
        8804,
        size="3",
        zones="yellow",
        levels=["81770.0", "69240.0"],
        ticker="BTC",
    ),
)
B12: Observation = (
    announced(
        "trx_l_9",
        8790,
        ticker="TRX",
        tf="1D",
        levels=["0.27221"],
        takes=["0.30450"],
        stop=chart_stop("0.23930"),
    ),
)
E01: Observation = (
    exit_("btc_l_22", 8702, share="2/3", price="97000"),
    takes_set("btc_l_22", 8702, prices=["103890"], source="text", on="remainder"),
    stop_moved("btc_l_22", 8702),
)
E02: Observation = (correction("btc_l_22", 8703, amends=8702, stop=text_stop("86230", "to_breakeven")),)
E03: Observation = (
    exit_(
        "btc_l_22",
        8741,
        share="1",
        basis="remainder",
        price="87900",
        execution="market",
        flags=["U-PRICE-APPROXIMATE"],
    ),
)
E14: Observation = (
    exit_("btc_l_22", 8936, share="80/100", execution="market"),
    takes_set("btc_l_22", 8936, prices=["77690"], source="text", on="remainder"),
    stop_moved("btc_l_22", 8936, price="64330", source="text"),
)
E22: Observation = (
    exit_("dusk_l_7", 9077, share="1/3"),
    stop_moved("dusk_l_7", 9077),
)
BTC_L_23_LIVE: tuple[Observation, ...] = (E01, E03, A04, B10, E14)
"""#btc_l_22 closed at 8741; its 8804 add-on and 8936 exit route to the announced #btc_l_23, which the exit opens."""

K05_SEED: tuple[Message, ...] = (
    pending("xrp_s_2", 8020, ticker="XRP"),
    pending("bnb_s_6", 8021, ticker="BNB"),
    pending("eth_s_5", 8022, ticker="ETH"),
)
K05_FACTS: tuple[Message, ...] = (
    exit_("xrp_s_2", 8937, share="1", basis="remainder"),
    exit_("bnb_s_6", 8938, share="1", basis="remainder"),
    exit_("eth_s_5", 8939, share="1", basis="remainder"),
)
K09_DEALS = (
    "icp_l_4",
    "fil_l_4",
    "op_l_5",
    "atom_l_5",
    "dusk_l_8",
    "zec_l_14",
    "dash_l_9",
    "aero_l_4",
    "tia_l_5",
    "comp_l_4",
    "ondo_l_11",
    "sei_l_14",
)
K09_SEED: tuple[Message, ...] = tuple(opened(deal, 8100 + index) for index, deal in enumerate(K09_DEALS))

CASES: tuple[Case, ...] = (
    # -- announcements ------------------------------------------------------------------------------
    Case("A01", facts=(A01,)),
    Case("A02", facts=(A02,)),
    Case("A03", facts=(A03,)),
    Case(
        "A04",
        facts=(A04,),
        note="Chart read by hand: two cyan zones, 3 СП split 1.5 + 1.5 (O18, O25).",
    ),
    Case("A05", facts=(A05,)),
    Case(
        "A06",
        facts=(A06,),
        note="The entry kind comes from the chart and was not read: execution stays unsettled.",
    ),
    Case("A07", facts=(A07,)),
    Case(
        "A08",
        facts=(
            announced(
                "op_l_7",
                9287,
                ticker="OP",
                tf="1D",
                kind="market",
                risk_mark=True,
                stop=chart_stop(),
            ),
        ),
    ),
    Case(
        "A09",
        facts=(
            announced(
                "nvtk_l_1",
                9294,
                ticker="NVTK",
                tf="1D",
                kind="market",
                asset_class="stock",
                stop=chart_stop(),
            ),
        ),
    ),
    Case(
        "A10",
        facts=(
            announced(
                "uko_l_1",
                8946,
                ticker="UKO",
                tf="24H",
                asset_class="commodity",
                stop=chart_stop(),
            ),
        ),
    ),
    # -- level changes, cancels, activations, add-ons -----------------------------------------------
    Case("B01", seed=(A01,), facts=(changed("1000pepe_l_25", 8701, levels=[None]),)),
    Case("B02", facts=(cancelled("wlfi_l_1", 8706),)),
    Case(
        "B03",
        seed=(pending("dusk_l_4", 8711, ticker="DUSK", tf="1D"),),
        facts=(cancelled("dusk_l_4", 8716),),
    ),
    Case(
        "B04",
        seed=(
            pending("dusk_l_4", 8711, ticker="DUSK", tf="1D"),
            cancelled("dusk_l_4", 8716),
        ),
        facts=(announced("dusk_l_4", 8732, ticker="DUSK", tf="1D", stop=chart_stop()),),
    ),
    Case(
        "B05",
        seed=(pending("chz_l_4", 8714, ticker="CHZ", tf="1D"),),
        facts=(
            (
                cancelled("chz_l_4", 8752),
                announced(
                    "chz_l_4",
                    8752,
                    ticker="CHZ",
                    tf="4H",
                    kind="market",
                    takes_count=2,
                    stop=chart_stop(),
                ),
            ),
        ),
        note="One message: the pending cancelled and replaced by the market entry.",
    ),
    Case(
        "B06",
        seed=(pending("jto_l_3", 8754, ticker="JTO", tf="4H"),),
        facts=(activated("jto_l_3", 8755, price="0.4515", manual=True),),
    ),
    Case(
        "B07",
        seed=(pending("vvv_l_1", 8718, ticker="VVV"),),
        facts=(changed("vvv_l_1", 8751, ticker="VVV", tf="4H", levels=[None]),),
    ),
    Case(
        "B08",
        seed=(pending("icp_l_2", 8001, ticker="ICP", tf="4H"),),
        facts=(
            (
                cancelled("icp_l_2", 8908),
                replaced_with_market("icp_l_2", 8908, ticker="ICP", tf="4H", stop=chart_stop()),
            ),
        ),
    ),
    Case(
        "B09",
        facts=(
            changed(
                "eth_l_19",
                8774,
                ticker="ETH",
                levels=[None],
                size="3",
                size_basis="added",
            ),
        ),
    ),
    Case(
        "B10",
        seed=(E01, E03, A04),
        facts=(B10,),
        note="#btc_l_22 was closed by 8741; the add-on under its tag attaches to the announced #btc_l_23 (O14).",
    ),
    Case(
        "B11",
        facts=(
            (
                size_added(
                    "bnb_l_19",
                    8779,
                    ticker="BNB",
                    size="2",
                    zones="cyan",
                    levels=["706.70", "510.80"],
                    take_deferred=True,
                ),
                no_signal("bnb_l_19", 8779, "take_deferred", report=False),
            ),
        ),
    ),
    Case("B12", facts=(B12,)),
    Case(
        "B13",
        seed=(
            pending("link_l_11", 8002, ticker="LINK", size="2"),
            B12,
            pending("zec_l_10", 8003, ticker="ZEC"),
        ),
        facts=(
            (
                activated("link_l_11", 8803),
                cancelled("zec_l_10", 8803),
                cancelled("trx_l_9", 8803),
            ),
        ),
    ),
    Case(
        "B14",
        seed=(
            pending("sol_l_24", 8010, ticker="SOL"),
            pending("ada_l_18", 8011, ticker="ADA"),
            pending("eth_l_20", 8012, ticker="ETH"),
            pending("enj_l_3", 8013, ticker="ENJ"),
            pending("ont_l_3", 8014, ticker="ONT"),
            pending("comp_l_3", 8015, ticker="COMP"),
            pending("ar_l_6", 8016, ticker="AR"),
            pending("trb_l_4", 8017, ticker="TRB"),
            pending("xmr_l_3", 8018, ticker="XMR"),
            pending("theta_l_5", 8019, ticker="THETA"),
            pending("uko_l_1", 8020, ticker="UKO", asset_class="commodity"),
            *BTC_L_23_LIVE,
        ),
        facts=(bulk_cancel(9001, except_asset_classes=["commodity"]),),
        note="The ledger holds the ten pendings the case names, a commodity pending and #btc_l_23 open since 8936.",
    ),
    Case(
        "B15",
        seed=tuple(
            pending(deal, 8030 + index)
            for index, deal in enumerate(
                (
                    "xag_l_2",
                    "xcu_l_1",
                    "xaut_l_2",
                    "sushi_l_4",
                    "zec_l_13",
                    "dash_l_8",
                    "rsr_l_8",
                    "ordi_l_5",
                )
            )
        ),
        facts=(bulk_cancel(9046),),
    ),
    # -- exits --------------------------------------------------------------------------------------
    Case(
        "E01",
        facts=(E01,),
        note="Pre-window deal: created pre-existing with an unknown unit and remainder 1.",
    ),
    Case("E02", seed=(E01,), facts=(E02,)),
    Case("E03", seed=(E01, E02), facts=(E03,)),
    Case(
        "E04",
        seed=(opened("rose_l_7", 8733, ticker="ROSE"),),
        facts=(
            (
                exit_("rose_l_7", 8743, share="2/3", price="0.0197"),
                stop_moved("rose_l_7", 8743),
            ),
        ),
    ),
    Case(
        "E05",
        seed=(opened("pippin_l_1", 8004), exit_("pippin_l_1", 8746, share="2/3")),
        facts=(exit_("pippin_l_1", 8758, share="1", basis="remainder"),),
        note="8746 closed 2/3 of pippin_l_1 before this message.",
    ),
    Case(
        "E06",
        seed=(opened("cc_l_1", 8753, ticker="CC", takes=["0.19780", "0.21390"]),),
        facts=(
            (
                take_cancelled("cc_l_1", 8776, index=1),
                exit_("cc_l_1", 8776, take_index=1, execution="manual"),
                stop_moved("cc_l_1", 8776),
            ),
        ),
        note="Chart read by hand: two takes, so the first is half of the position.",
    ),
    Case(
        "E07",
        seed=(opened("xaut_l_1", 8821),),
        facts=(
            (
                exit_("xaut_l_1", 8832, share="1/2", price="4540"),
                stop_moved("xaut_l_1", 8832),
            ),
        ),
    ),
    Case(
        "E08",
        seed=(
            opened("xaut_l_1", 8821),
            (
                exit_("xaut_l_1", 8832, share="1/2", price="4540"),
                stop_moved("xaut_l_1", 8832),
            ),
        ),
        facts=(
            (
                exit_("xaut_l_1", 8834, share="1", basis="remainder", price="4700"),
                close_confirmed("xaut_l_1", 8834),
            ),
        ),
    ),
    Case(
        "E09",
        seed=(opened("xag_l_1", 8822),),
        facts=(
            (
                exit_("xag_l_1", 8831, share="2/3", price="73"),
                stop_moved("xag_l_1", 8831),
            ),
        ),
    ),
    Case(
        "E10",
        seed=(
            opened("xag_l_1", 8822),
            (
                exit_("xag_l_1", 8831, share="2/3", price="73"),
                stop_moved("xag_l_1", 8831),
            ),
        ),
        facts=(exit_("xag_l_1", 8882, share="1/2", basis="remainder"),),
    ),
    Case(
        "E11",
        seed=(opened("aave_l_17", 8884, ticker="AAVE"),),
        facts=((exit_("aave_l_17", 8895, share="1/3"), stop_moved("aave_l_17", 8895)),),
    ),
    Case(
        "E12",
        seed=(
            opened("aave_l_17", 8884, ticker="AAVE"),
            (exit_("aave_l_17", 8895, share="1/3"), stop_moved("aave_l_17", 8895)),
        ),
        facts=(
            (
                exit_("aave_l_17", 8916, share="1/2", basis="remainder"),
                takes_set("aave_l_17", 8916, prices=[None], on="remainder", change="raise"),
            ),
        ),
    ),
    Case(
        "E13",
        seed=(opened("ton_l_9", 8005),),
        facts=((exit_("ton_l_9", 8925, share="1/3"), withheld("ton_l_9", 8925)),),
    ),
    Case(
        "E14",
        seed=BTC_L_23_LIVE[:-1],
        facts=(E14,),
        note="The exit under the reused #btc_l_22 tag routes to the announced #btc_l_23 and proves its fill.",
    ),
    Case(
        "E15",
        seed=BTC_L_23_LIVE,
        facts=(no_signal("btc_l_22", 8941, "exit_acknowledged"),),
    ),
    Case(
        "E16",
        seed=(opened("aero_l_1", 8918, ticker="AERO"),),
        facts=((exit_("aero_l_1", 8942, share="1/2"), stop_moved("aero_l_1", 8942)),),
    ),
    Case(
        "E17",
        seed=(
            opened("aero_l_1", 8918, ticker="AERO"),
            (exit_("aero_l_1", 8942, share="1/2"), stop_moved("aero_l_1", 8942)),
        ),
        facts=(
            (
                exit_("aero_l_1", 8948, share="1/2", basis="remainder"),
                takes_set("aero_l_1", 8948, prices=[None], on="remainder", change="raise"),
            ),
        ),
    ),
    Case(
        "E18",
        seed=(opened("ordi_l_4", 8974),),
        facts=(
            (
                exit_("ordi_l_4", 8981, share="1/2"),
                takes_set("ordi_l_4", 8981, count=2, on="remainder"),
                stop_moved("ordi_l_4", 8981),
            ),
        ),
    ),
    Case(
        "E19",
        seed=(opened("inj_l_5", 8006),),
        facts=(
            (
                exit_("inj_l_5", 9053, share="1/3", price="3.89"),
                withheld("inj_l_5", 9053),
            ),
        ),
    ),
    Case(
        "E20",
        seed=(
            opened("inj_l_5", 8006),
            (
                exit_("inj_l_5", 9053, share="1/3", price="3.89"),
                withheld("inj_l_5", 9053),
            ),
        ),
        facts=(stop_moved("inj_l_5", 9066),),
    ),
    Case(
        "E21",
        seed=(
            opened("inj_l_5", 8006),
            (
                exit_("inj_l_5", 9053, share="1/3", price="3.89"),
                withheld("inj_l_5", 9053),
            ),
        ),
        facts=(
            (
                exit_("inj_l_5", 9067, share="17/100", price="3.89"),
                no_signal(
                    "inj_l_5",
                    9067,
                    "stated_remainder",
                    report=False,
                    stated_remainder="1/2",
                ),
            ),
        ),
        note="The take price 3.89 is the level the 9067 chart still shows; the stated remainder annotates the exit.",
    ),
    Case(
        "E22",
        seed=(opened("dusk_l_7", 8007),),
        facts=(E22,),
        note="The case's numbers (a third of 1, remainder 2/3) suppose the ledger had not seen 9050's exit; fed so, they agree.",
    ),
    Case("E23", seed=(opened("dusk_l_7", 8007), E22), facts=(stop_hit("dusk_l_7", 9090),)),
    Case(
        "E24",
        seed=(pending("ada_l_18", 8792, ticker="ADA"), cancelled("ada_l_18", 9001)),
        facts=(
            (
                stop_hit("ada_l_18", 9274),
                no_signal("ada_l_18", 9274, "takes_reaffirmed", report=False),
            ),
        ),
        note="The ledger held ada_l_18 as a pending cancelled at 9001; the stop hit proves it had filled.",
    ),
    Case(
        "E25",
        seed=(pending("xrp_l_16", 8008),),
        facts=(exit_("xrp_l_16", 8807, share="1", basis="remainder", execution="market"),),
    ),
    Case(
        "E26",
        seed=(opened("near_l_4", 8009),),
        facts=(exit_("near_l_4", 8863, share="1", basis="remainder"),),
    ),
    Case(
        "E27",
        seed=(
            pending("ordi_l_5", 8010),
            bulk_cancel(9046),
            exit_("ordi_l_5", 9084, share="1/3"),
        ),
        facts=(exit_("ordi_l_5", 9104, share="1", basis="remainder"),),
    ),
    Case(
        "E28",
        seed=(opened("zec_l_12", 8011),),
        facts=(exit_("zec_l_12", 9021, share="1", basis="remainder"),),
    ),
    Case(
        "E29",
        seed=(pending("xcu_l_1", 8012), bulk_cancel(9046)),
        facts=(
            (
                activated("xcu_l_1", 9056, reported_late=True),
                exit_("xcu_l_1", 9056, take_index=1, execution="limit", trigger="take"),
                close_confirmed("xcu_l_1", 9056),
            ),
        ),
        note="xcu_l_1 was a pending cancelled at 9046; the take's share was never read, so the close settles the exit.",
    ),
    Case(
        "E30",
        seed=(opened("xmr_l_2", 8707, ticker="XMR"),),
        facts=((exit_("xmr_l_2", 8713, share="75/100"), stop_moved("xmr_l_2", 8713)),),
    ),
    Case(
        "E31",
        seed=((exit_("xmr_l_2", 8713, share="75/100"), stop_moved("xmr_l_2", 8713)),),
        facts=(
            (
                stop_hit("xmr_l_2", 8723),
                announced("xmr_l_3", 8723, ticker="XMR", tf="1D", stop=chart_stop()),
            ),
        ),
        note="The case flags the stop hit as never announced while E30 flags nothing: fed E30's facts alone the ledger agrees with E31.",
    ),
    Case(
        "E32",
        seed=(
            opened(
                "bnb_l_19",
                8779,
                ticker="BNB",
                size="2",
                zones="cyan",
                levels=["706.70", "510.80"],
                take_deferred=True,
                stop=chart_stop("715.10"),
            ),
        ),
        facts=(
            (
                exit_("bnb_l_19", 9227, share="1/3"),
                withheld("bnb_l_19", 9227),
                no_signal("bnb_l_19", 9227, "size_restated", report=False),
            ),
        ),
        note="The case carries no U-NEVER-ANNOUNCED although B11 shows the deal unannounced: seeded as announced in the window.",
    ),
    Case(
        "E33",
        seed=(pending("xaut_l_2", 8013), bulk_cancel(9046)),
        facts=(
            (
                exit_("xaut_l_2", 9055, share="1/3", price="4733"),
                withheld("xaut_l_2", 9055),
            ),
        ),
    ),
    Case(
        "E34",
        seed=(
            pending("link_l_11", 8014, ticker="LINK", size="2", takes=[None, None]),
            activated("link_l_11", 8803),
        ),
        facts=(
            (
                exit_("link_l_11", 9175, take_index=2),
                close_confirmed("link_l_11", 9175),
            ),
        ),
        note="«Сделка закрыта» makes the second take the whole remainder.",
    ),
    Case(
        "E35",
        seed=(
            opened("inj_l_8", 8015),
            exit_("inj_l_8", 9207, share="1/3"),
            exit_("inj_l_8", 9212, share="1/3"),
        ),
        facts=(
            (
                exit_("inj_l_8", 9232, share="1", basis="remainder", final=True),
                close_confirmed("inj_l_8", 9232),
            ),
        ),
    ),
    # -- take structure -----------------------------------------------------------------------------
    Case(
        "T01",
        seed=(pending("hype_l_8", 8749, ticker="HYPE", tf="4H", takes=[None]),),
        facts=(take_split("hype_l_8", 8757),),
    ),
    Case(
        "T02",
        seed=(pending("rose_l_8", 8748, ticker="ROSE", tf="1D", takes=[None]),),
        facts=(take_split("rose_l_8", 8763),),
    ),
    Case("T03", seed=(A05,), facts=(takes_set("sol_l_24", 8793, count=2),)),
    # -- bulk facts ---------------------------------------------------------------------------------
    Case(
        "K01",
        seed=(A01, A02),
        facts=(
            bulk_exit(
                8712,
                side="long",
                except_deals=[
                    "bnb_l_19",
                    "btc_l_22",
                    "eth_l_19",
                    "sol_l_23",
                    "zen_l_1",
                    "dash_l_5",
                    "xmr_l_2",
                ],
            ),
        ),
        note="zen_l_1 is open but among the excepted tags; the window's other deals are pendings.",
    ),
    Case(
        "K02",
        seed=(
            A02,
            opened("dash_l_5", 8705, ticker="DASH"),
            A03,
            opened("at_l_1", 8722, ticker="AT"),
        ),
        facts=(bulk_exit(8734, deals=["zen_l_1", "dash_l_5", "h_l_1", "at_l_1"]),),
    ),
    Case(
        "K03",
        seed=(pending("vvv_l_2", 8016), pending("trx_l_8", 8017)),
        facts=(bulk_exit(8789, deals=["vvv_l_2", "trx_l_8"]),),
    ),
    Case(
        "K04",
        seed=(pending("hype_s_1", 8018), pending("xrp_s_1", 8019)),
        facts=(bulk_exit(8811, deals=["hype_s_1", "xrp_s_1"]),),
    ),
    Case(
        "K05",
        seed=K05_SEED,
        facts=K05_FACTS,
        note="Three consecutive messages, each closing one short.",
    ),
    Case(
        "K06",
        seed=(*K05_SEED, *K05_FACTS, pending("btc_s_6", 8023, ticker="BTC")),
        facts=(bulk_exit(8940, side="short", except_deals=["btc_s_6"]),),
    ),
    Case(
        "K07",
        seed=(
            opened("sei_l_12", 8024),
            opened("tia_l_3", 8025),
            opened("near_l_5", 8026),
        ),
        facts=(bulk_exit(9023, deals=["sei_l_12", "tia_l_3", "near_l_5"]),),
    ),
    Case(
        "K08",
        facts=(no_signal(None, 9025, "bulk_scope_unresolved", flags=["U-BULK-SCOPE-IMPLIED"]),),
    ),
    Case("K09", seed=K09_SEED, facts=(bulk_exit(9164, deals=K09_DEALS),)),
    Case(
        "K10",
        facts=(
            unprocessed(None, 9165, "not_in_standard_dictionary"),
            unprocessed(None, 9166, "not_in_standard_dictionary"),
        ),
        note="The message and its edit, two messages outside the standard dictionary.",
    ),
    Case(
        "K11",
        seed=(*K09_SEED, bulk_exit(9164, deals=K09_DEALS)),
        facts=(bulk_exit(9171, deals=K09_DEALS),),
    ),
    Case(
        "K12",
        seed=(
            opened("bch_l_11", 8110, ticker="BCH"),
            opened("xrp_l_17", 8111, ticker="XRP"),
            opened("1inch_l_4", 8112, ticker="1INCH"),
            opened("twt_l_8", 8113, ticker="TWT"),
            opened("vet_l_6", 8114, ticker="VET"),
            opened("ar_l_10", 8115, ticker="AR"),
            opened("arb_l_10", 8116, ticker="ARB"),
            opened("inj_l_9", 8117, ticker="INJ"),
            opened("xag_l_3", 8118, ticker="XAG"),
            opened("xaut_l_2", 8119, ticker="XAUT"),
            exit_("xaut_l_2", 9055, share="1/3"),
            opened("btc_l_23", 8120, ticker="BTC"),
            pending("eth_l_20", 8121, ticker="ETH"),
            opened("bnb_l_19", 8122, ticker="BNB"),
            pending("xmr_l_3", 8123, ticker="XMR"),
            opened("sol_l_24", 8124, ticker="SOL"),
            opened("ada_l_18", 8125, ticker="ADA"),
            pending("trx_l_9", 8126, ticker="TRX"),
            opened("avax_l_1", 8127, ticker="AVAX"),
        ),
        facts=(
            bulk_exit(
                9277,
                side="long",
                except_tickers=[
                    "BTC",
                    "ETH",
                    "BNB",
                    "XMR",
                    "SOL",
                    "ADA",
                    "TRX",
                    "AVAX",
                ],
            ),
        ),
        note="xaut_l_2 closed a third at 9055, so its remainder is 2/3; the excepted tickers are open or pending.",
    ),
    # -- corrections and non-signals ----------------------------------------------------------------
    Case(
        "X01",
        seed=(opened("neo_l_3", 8027),),
        facts=(
            (exit_("neo_l_3", 8915, share="1/2"), stop_moved("neo_l_3", 8915)),
            correction("vet_l_5", 8920, retargets=8915, from_deal="neo_l_3"),
            no_signal("neo_l_3", 8921, "status_statement"),
        ),
        note="Three messages: the half exit and breakeven at 8915, the re-targeting at 8920, the status at 8921.",
    ),
    Case(
        "X02",
        seed=(pending("dusk_l_4", 8732, ticker="DUSK", takes=[None]),),
        facts=(
            (
                activated("dusk_l_4", 8735),
                exit_("dusk_l_4", 8735, take_index=1, execution="limit", trigger="take"),
                close_confirmed("dusk_l_4", 8735),
            ),
        ),
    ),
    Case(
        "X03",
        seed=(pending("zec_l_11", 8028, takes=[None]),),
        facts=(
            (
                activated("zec_l_11", 8843),
                exit_("zec_l_11", 8843, take_index=1, execution="limit", trigger="take"),
                close_confirmed("zec_l_11", 8843),
            ),
        ),
    ),
    Case("X04", facts=(unprocessed("xag_l_2", 8996, "not_in_standard_dictionary"),)),
    Case("X05", facts=(no_signal(None, 8787, "voice_message"),)),
    Case("X06", facts=(no_signal(None, 9284, "voice_message"),)),
    Case("X07", facts=(no_signal(None, 9280, "pinned_rules"),)),
    Case("X08", facts=(no_signal(None, 9015, "commentary"),)),
    Case("X09", facts=(unprocessed(None, 8824, "target_not_in_window"),)),
    Case("X10", facts=(no_signal(None, 8810, "commentary"),)),
    Case("X11", facts=(no_signal(None, 8805, "commentary"),)),
    Case(
        "X12",
        facts=(no_signal("btc_l_22", 8806, "status_statement"),),
        note="Fed alone, the ledger knows no #btc_l_22 and nothing is routed.",
    ),
    Case(
        "X13",
        seed=tuple(
            observation
            for deal, mid in (
                ("sol_l_24", 8130),
                ("ada_l_18", 8131),
                ("eth_l_20", 8132),
                ("xag_l_3", 8133),
            )
            for observation in (pending(deal, mid), cancelled(deal, 9001))
        ),
        facts=(
            (
                no_signal("sol_l_24", 9173, "status_statement", position=True),
                no_signal("ada_l_18", 9173, "status_statement", position=True),
                no_signal("eth_l_20", 9173, "status_statement", position=True),
                no_signal("xag_l_3", 9173, "status_statement", position=True),
            ),
        ),
        unchecked=frozenset({"[1].after.remaining", "[3].after.remaining"}),
        note="The case gives ada_l_18 and xag_l_3 a remainder of 0 and the other two 1 although all four are unfilled cancelled pendings.",
    ),
    Case(
        "X14",
        seed=(opened("sol_l_24", 8029, ticker="SOL"),),
        facts=(no_signal("sol_l_24", 9176, "status_statement"),),
    ),
    Case("X15", facts=(no_signal("xmr_l_3", 9185, "commentary"),)),
    Case("X16", seed=(pending("ton_l_9", 8030),), facts=(duplicate("ton_l_9", 8866),)),
    Case(
        "X17",
        facts=(
            (
                exit_(
                    "eth_l_19",
                    8794,
                    share="1",
                    basis="remainder",
                    price="2375",
                    execution="market",
                ),
                no_signal("eth_l_19", 8794, "hypothetical"),
            ),
        ),
    ),
    Case("X18", facts=(no_signal("scrt_l_3", 8935, "commentary"),)),
    Case(
        "X19",
        facts=((exit_("sber_l_10", 8998, share="1/3"), withheld("sber_l_10", 8998)),),
    ),
)
