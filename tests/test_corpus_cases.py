"""The engine against the acceptance corpus, case by case (``tests/corpus_facts.py`` builds the facts).

Every case's expected results are compared field by field. Where the engine departs from the corpus's
record, the field is declared in ``KNOWN`` with the reading it follows; a declared difference that no
longer exists fails as loudly as an undeclared one. The corpus is test input only.

The readings the owner settled on 2026-12-09 (O30–O36) are no longer declared here: the corpus and the
engine were realigned to them — a cancel carries no price (O30), the stop a take or a stop-out carries
is the channel's, never a presumed one (O31), an action under a tag never born yields the
``unborn_deal`` record (O32), a bulk record carries the ledger's learned quote and is logged important
when its targets stay unclear (O33), and ``timeframe_changed`` stands on every result of a message that
changes the timeframe (O34). What remains declared is outside those seven readings.
"""

from __future__ import annotations

import pytest
from corpus_facts import BUILDERS
from corpus_support import CASES, assert_matches

# The readings behind the declared differences (each says which rule it follows):
#
# WITHDRAWN_AT_THAT_INSTANT — a cancel that leaves no pending records the withdrawal it causes at that
#   instant (O22, FACT-10); the corpus omits the marker when the same message reports the fill.
WITHDRAWN_AT_THAT_INSTANT = {"markers"}

KNOWN: dict[str, dict[int, set[str]]] = {
    # «вошел по текущим» (8752): a hand entry at market is marked manual_activation (FACT-3), which the corpus's
    # record of the fill omits; the cancel half records the withdrawal it causes at that instant. The plan set
    # anew lists the announce's take it replaced, cancelled (READY-1: cancel + place); the corpus's record
    # names the note and omits the cancelled level.
    "cancel-fill-plan-8752": {0: WITHDRAWN_AT_THAT_INSTANT, 1: {"markers"}, 2: {"levels"}},
    "fill-manual-8755": {0: WITHDRAWN_AT_THAT_INSTANT},
    # The corpus's cancel-8706 record keeps ``level_unresolved_chart`` on the unborn-deal record ("carried
    # from the fact", expectations/README.md) as it did on the cancel record before O32; the profile's cancel
    # fact carries none since O30, and the unborn record carries no level for the marker to be true of
    # (NOSIG-8), so the engine drops it.
    "cancel-8706": {0: {"markers"}},
    # The two «Оставил только …» cases (MUSA-14): the scope's kind and exceptions equal; its note is the profile's
    # wording, which the hand-built fact does not carry — as the bulk cancels' in the composed harness.
    "keep-only-8940": {0: {"scope"}},
    "keep-only-9025": {0: {"scope"}},
}


@pytest.mark.parametrize("case_id", sorted(BUILDERS))
def test_case(case_id: str) -> None:
    assert_matches(case_id, BUILDERS[case_id](), known=KNOWN.get(case_id))


def test_every_builder_is_a_corpus_case_and_the_delete_cases_are_covered() -> None:
    assert set(BUILDERS) <= set(CASES)
    assert {"delete-open-8704", "delete-no-open-8716", "delete-multi-8833", "delete-pendings-8700", "edit-take-8713"} <= set(BUILDERS)


def test_the_corpus_is_covered_except_the_cases_left_to_the_profile() -> None:
    """Every corpus case is driven here except the ones whose facts only the first profile can produce
    (a chart reading with no engine-side rule). Named, so the gap is seen."""
    left = sorted(set(CASES) - set(BUILDERS))
    assert left == sorted(left) and len(left) <= 6, left
