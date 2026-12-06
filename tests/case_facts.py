"""The representative cases as engine input: the facts of each case and the ledger the export places before it.

Every case of the reference set is here. ``facts`` are the facts of the case's own messages as
:mod:`tests.export_history` reads them from the export; ``seed`` is every history message that
precedes the case's first message, at its real id, so the ledger a case presupposes is the ledger
the export itself builds. A case's facts are the history's entries for its messages: one reading
of each message, never a stand-in. The few case messages with no ledger effect (a voice message,
the pinned rules, a comment on the market) are built here from the case, since the history does
not carry them.

The expected results are in :mod:`tests.case_expectations`; no field of a case is exempt from the
comparison. A case whose expectations the export-built ledger disagrees with fails visibly, and
its ``note`` names the messages that make the difference.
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
    # -- announcements ------------------------------------------------------------------------------
    case("A01", 8700),
    case("A02", 8704),
    case("A03", 8720),
    case("A04", 8742, note="Chart read by hand: two cyan zones, 3 СП split 1.5 + 1.5 (O18, O25)."),
    case("A05", 8769),
    case("A06", 8833, note="The entry kind comes from the chart and was not read: execution stays unsettled."),
    case("A07", 8835),
    case("A08", 9287),
    case("A09", 9294),
    case("A10", 8946),
    # -- level changes, cancels, activations, add-ons -----------------------------------------------
    case("B01", 8701),
    case("B02", 8706),
    case("B03", 8716),
    case("B04", 8732),
    case("B05", 8752, note="One message: the pending cancelled and replaced by the market entry."),
    case("B06", 8755),
    case("B07", 8751),
    case("B08", 8908),
    case(
        "B09",
        8774,
        note="The deal's announced size is unknown; the ledger holds the 3 СП add-on on top of an unknown base (accumulated shown as 1 + 3).",
    ),
    case("B10", 8804, note="#btc_l_22 was closed by 8741; the add-on under its tag attaches to the announced #btc_l_23 (O14)."),
    case("B11", 8779),
    case("B12", 8790),
    case("B13", 8803),
    case(
        "B14",
        9001,
        note=(
            "The case lists ten pendings; the export also holds #1000pepe_l_25 (8700, changed 8701), #dusk_l_6 (8867), "
            "#arb_l_8 (8911) and, under the case's own unread reading of 8833, the hedge short #btc_s_6 as unfilled pendings "
            "at 9001, and its ten are not in the ledger's order. Seeded from the export, the case fails on these; see the task comment."
        ),
    ),
    case(
        "B15",
        9046,
        note=(
            "The case lists eight pendings; the export also holds #uko_l_1 (8946, a commodity deferred with no exception "
            "in this message) as an unfilled pending at 9046. Seeded from the export, the case fails on it; see the task comment."
        ),
    ),
    # -- exits --------------------------------------------------------------------------------------
    case("E01", 8702, note="Pre-window deal: created pre-existing with an unknown unit and remainder 1."),
    case("E02", 8703),
    case("E03", 8741),
    case("E04", 8743),
    case("E05", 8758, note="8746 closed 2/3 of pippin_l_1 before this message."),
    case("E06", 8776, note="Chart read by hand: two takes, so the first is half of the position."),
    case("E07", 8832),
    case("E08", 8834),
    case("E09", 8831),
    case("E10", 8882),
    case("E11", 8895),
    case("E12", 8916),
    case("E13", 8925),
    case("E14", 8936, note="The exit under the reused #btc_l_22 tag routes to the announced #btc_l_23 and proves its fill."),
    case("E15", 8941),
    case("E16", 8942),
    case("E17", 8948),
    case("E18", 8981),
    case("E19", 9053),
    case("E20", 9066),
    case(
        "E21",
        9067,
        note="The take price 3.89 is the level the 9067 chart still shows; the stated remainder annotates the exit.",
    ),
    case("E22", 9077),
    case("E23", 9090),
    case(
        "E24",
        9274,
        note="The ledger held ada_l_18 as a pending cancelled at 9001 and learned at 9173 that it had filled; the stop hit closes it.",
    ),
    case("E25", 8807),
    case("E26", 8863),
    case("E27", 9104),
    case("E28", 9021),
    case(
        "E29",
        9056,
        note="xcu_l_1 was a pending cancelled at 9046; the take's share was never read, so the close settles the exit.",
    ),
    case("E30", 8713),
    case("E31", 8723),
    case(
        "E32",
        9227,
        note="bnb_l_19 was never announced in the window: 8779's add-on created it pre-existing, and its chart carries the stop the withhold names.",
    ),
    case("E33", 9055),
    case(
        "E34",
        9175,
        note=(
            "9071 closed half of link_l_11 («закрыл половину») six days before this message, so the second take is 1/2 of "
            "the position; the case's fraction 1 supposes a whole one. Seeded from the export, the case fails on it; see the task comment."
        ),
    ),
    case("E35", 9232),
    case("E36", 9050),
    case(
        "E37",
        9113,
        note=(
            "xag_l_3 was announced at 9095, six days after the 9046 bulk cancel, and never cancelled: the fill reported here "
            "opens an ordinary pending, with no U-WITHDRAWN-REFILLED to carry. Seeded from the export, the case fails on that "
            "flag; see the task comment."
        ),
    ),
    # -- take structure -----------------------------------------------------------------------------
    case("T01", 8757),
    case("T02", 8763),
    case("T03", 8793),
    # -- bulk facts ---------------------------------------------------------------------------------
    case("K01", 8712, note="zen_l_1 is open but among the excepted tags; the window's other deals are pendings."),
    case("K02", 8734),
    case("K03", 8789),
    case("K04", 8811),
    case("K05", 8937, 8938, 8939, note="Three consecutive messages, each closing one short."),
    case("K06", 8940),
    case("K07", 9023),
    case("K08", 9025, 9026),
    case(
        "K09",
        9164,
        note=(
            "9161 closed a third of tia_l_5 and 9162 half of fil_l_4 before this message, so the bulk exit closes 2/3 and 1/2 "
            "of them; the case gives every target the whole position. Seeded from the export, the case fails on these two; "
            "see the task comment."
        ),
    ),
    case("K10", 9165, 9166, note="The message and its edit, two messages outside the standard dictionary."),
    case("K11", 9171),
    case(
        "K12",
        9277,
        note=(
            "The case lists ten targets; the export's ledger also holds open longs under #hype_l_8 (8796), #sber_l_10 (8998), "
            "#ondo_l_10 (9143-9156), #ldo_l_6 (9186-9256), #op_l_6 (9211/9230), #rsr_l_10 (9215/9237), #cfx_l_3 (9216) and "
            "#hbar_l_12 (9271), none excepted by ticker, and its ten are not in the ledger's order. Seeded from the export, "
            "the case fails on these; see the task comment."
        ),
    ),
    # -- corrections and non-signals ----------------------------------------------------------------
    case("X01", 8915, 8920, 8921, note="Three messages: the half exit and breakeven at 8915, the re-targeting at 8920, the status at 8921."),
    case("X02", 8735),
    case("X03", 8843),
    case("X04", 8996),
    case("X05", 8787, facts=(no_signal(None, 8787, "voice_message"),)),
    case("X06", 9284, facts=(no_signal(None, 9284, "voice_message"),)),
    case("X07", 9280, facts=(no_signal(None, 9280, "pinned_rules"),)),
    case("X08", 9015, facts=(no_signal(None, 9015, "commentary"),)),
    case("X09", 8824),
    case("X10", 8810, facts=(no_signal(None, 8810, "commentary"),)),
    case("X11", 8805, facts=(no_signal(None, 8805, "commentary"),)),
    case("X12", 8806, note="Since 8804 the btc_l_22 tag routes to the live btc_l_23 deal (O14)."),
    case("X13", 9173, note="No order goes out; the ledger learns the withdrawn pendings are positions. The four already-open deals yield nothing."),
    case("X14", 9176),
    case("X15", 9185),
    case("X16", 8866),
    case("X17", 8794),
    case("X18", 8935),
    case("X19", 8998),
)
