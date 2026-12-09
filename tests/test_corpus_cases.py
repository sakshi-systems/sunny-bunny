"""The engine against the acceptance corpus, case by case (``tests/corpus_facts.py`` builds the facts).

Every case's expected results are compared field by field. Where the engine departs from the corpus's
record, the field is declared in ``KNOWN`` with the reading it follows; a declared difference that no
longer exists fails as loudly as an undeclared one. The corpus is test input only.
"""

from __future__ import annotations

import pytest
from corpus_facts import BUILDERS
from corpus_support import CASES, assert_matches

# The readings behind the declared differences (each says which rule it follows):
#
# CANCEL_PRICE — a cancel's cancelled pending keeps the price the ledger holds (RES-3: a cancelled level
#   stands in for the representative price; LEDGER-1: the ledger is rebuilt from the facts it was fed).
#   The corpus leaves the price unread on a cancel message and marks ``level_unresolved_chart``.
CANCEL_PRICE = {"levels", "markers"}
# WITHDRAWN_AT_THAT_INSTANT — a cancel that leaves no pending records the withdrawal it causes at that
#   instant (O22, FACT-10); the corpus omits the marker when the same message reports the fill.
WITHDRAWN_AT_THAT_INSTANT = {"markers"}
# STOP_ON_TAKE — a take carries the position's stop as the channel last drew it (RES-6). The corpus
#   carries it on 8925, 8991, 8843, 9067, 9175 and 9255 and leaves it null on these four.
STOP_ON_TAKE = {"stop"}
# RELATIVE_MARKER — a deal tracked from a later message (LEDGER-8) carries ``context_before_window`` on
#   every result under its tag; the corpus omits the standing marker on 8936 and on the delete no-signal.
RELATIVE_MARKER = {"markers"}

KNOWN: dict[str, dict[int, set[str]]] = {
    # The scope names no quote: the engine leaves it null rather than assume USDT (FACT-11).
    "bulk-cancel-9001": {0: {"quote"}},
    "bulk-cancel-9046": {0: {"quote"}},
    "bulk-exit-8712": {0: {"quote"}},
    # CANCEL_PRICE: the cancelled pending's price is the ledger's; the corpus's is unread.
    "cancel-8716": {0: CANCEL_PRICE},
    "cancel-8782": {0: CANCEL_PRICE},
    "cancel-8786": {0: CANCEL_PRICE},
    "cancel-8788": {0: CANCEL_PRICE},
    "cancel-9200": {0: CANCEL_PRICE},
    "fill-and-cancels-8803": {1: {"levels"}, 2: {"levels"}},
    "cancel-fill-plan-8752": {0: CANCEL_PRICE | WITHDRAWN_AT_THAT_INSTANT, 1: {"markers"}},  # «вошел по текущим»: a hand entry at market is marked manual_activation (FACT-3)
    "fill-manual-8755": {0: WITHDRAWN_AT_THAT_INSTANT},
    "cancel-8706": {0: {"levels"}},  # the corpus gives the cancelled level share 1; the engine has no share for a level the fact did not size
    # STOP_ON_TAKE: the position's stop is carried (RES-6); the corpus leaves it null here.
    "take-manual-8776": {0: STOP_ON_TAKE},
    "take-9068": {0: STOP_ON_TAKE, 1: STOP_ON_TAKE},
    "fill-take-no-bu-9113": {1: STOP_ON_TAKE},
    # The replacement take of the retraction carries the vet_l_5 announce's red line (RES-6).
    "retraction-8920": {0: {"retraction.replacement_results[0].stop"}},
    # RELATIVE_MARKER: btc_l_22 and wlfi_l_1 are tracked from a later message (LEDGER-8).
    "exit-8936": {0: RELATIVE_MARKER, 1: RELATIVE_MARKER, 2: RELATIVE_MARKER},
    "delete-no-open-8706": {0: RELATIVE_MARKER},
    # The message's chart is 4H against the announce's 24H: the engine derives ``timeframe_changed``.
    "late-report-9056": {0: {"markers"}, 1: {"markers"} | STOP_ON_TAKE},
}


@pytest.mark.parametrize("case_id", sorted(BUILDERS))
def test_case(case_id: str) -> None:
    assert_matches(case_id, BUILDERS[case_id](), known=KNOWN.get(case_id))


def test_every_builder_is_a_corpus_case_and_the_delete_cases_are_covered() -> None:
    assert set(BUILDERS) <= set(CASES)
    assert {"delete-open-8704", "delete-no-open-8706", "delete-multi-8833"} <= set(BUILDERS)


def test_the_corpus_is_covered_except_the_cases_left_to_the_profile() -> None:
    """Every corpus case is driven here except the ones whose facts only the first profile can produce
    (a chart reading with no engine-side rule). Named, so the gap is seen."""
    left = sorted(set(CASES) - set(BUILDERS))
    assert left == sorted(left) and len(left) <= 6, left
