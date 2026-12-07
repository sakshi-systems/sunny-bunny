"""Regenerate the test copies of the representative cases from ``cases.json``.

Usage: ``uv run python scripts/regenerate_case_fixtures.py [--cases PATH]``

Three test modules copy the task setter's cases so the gates run without the reference
directory: ``tests/case_expectations.py`` (every case's ``results`` as JSON text),
``tests/case_fact_expectations.py`` (every case's ``facts`` as JSON text) and
``tests/case_facts.py`` (every case driven on the export's history, with the case's note).
This script rewrites them from the reference file, so an amendment of the cases is carried
into the gates by one command instead of by hand. It amends nothing: a case the product
disagrees with still fails in the gates, visibly.

``tests/case_facts.py`` is regenerated in full except its fixed head (the ``Case`` type, the
builders the rule scenarios lean on and the aliases later tests import), which is kept as the
script writes it; the few cases whose messages have no ledger effect (a voice message, the
pinned rules, a comment on the market) keep their hand-built facts, listed in ``OWN_FACTS``.
"""

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "reference" / "telegram-signals" / "expectations" / "cases.json"
EXPECTED = ROOT / "tests" / "case_expectations.py"
FACT_EXPECTATIONS = ROOT / "tests" / "case_fact_expectations.py"
FACTS = ROOT / "tests" / "case_facts.py"

SECTIONS: dict[str, str] = {
    "A": "announcements",
    "B": "level changes, cancels, activations, add-ons",
    "E": "exits",
    "T": "take structure",
    "K": "bulk facts",
    "X": "corrections and non-signals",
}
"""How ``tests/case_facts.py`` groups the cases, by the letter of their id."""

OWN_FACTS: dict[str, str] = {
    "X05": 'facts=(no_signal(None, 8787, "voice_message"),)',
    "X06": 'facts=(no_signal(None, 9284, "voice_message"),)',
    "X07": 'facts=(no_signal(None, 9280, "pinned_rules"),)',
    "X08": 'facts=(no_signal(None, 9015, "commentary"),)',
    "X10": 'facts=(no_signal(None, 8810, "commentary"),)',
    "X11": 'facts=(no_signal(None, 8805, "commentary"),)',
}
"""The case messages with no ledger effect: their facts are built here, since the history does not carry them."""

FACTS_HEAD = '''"""The representative cases as engine input: the facts of each case and the ledger the export places before it.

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
'''


def copy_text(value: object) -> str:
    """A case's results as the JSON text :mod:`tests.case_expectations` keeps."""
    return json.dumps(value, indent=2, ensure_ascii=False)


def facts_text(value: object) -> str:
    """A case's facts as the JSON text :mod:`tests.case_fact_expectations` keeps."""
    return json.dumps(value, indent=1, ensure_ascii=False)


def write_expected(cases: list[dict[str, Any]]) -> None:
    lines = [
        '"""The representative cases\' expected results, copied verbatim from the reference expectations.',
        "",
        "Each value is the JSON of one case's ``results`` as the reference records them, kept as text so the copy",
        "stays byte-faithful; the case tests load it and compare the engine's ``to_dict()`` output field by field",
        "(unspecified fields are not compared, no field is exempt). The reference directory itself is never read",
        "from the tests. The facts beside them live in :mod:`tests.case_facts`. Both copies are rewritten from",
        "``reference/telegram-signals/expectations/cases.json`` by ``scripts/regenerate_case_fixtures.py``.",
        "",
        "The cases are copied as the reference states them, so a case the export-built ledger disagrees with",
        "fails on it rather than on a reading of our own.",
        '"""',
        "",
        "EXPECTED: dict[str, str] = {",
    ]
    for case in cases:
        lines.append(f'    "{case["id"]}": """{copy_text(case["results"])}""",')
    lines.append("}")
    EXPECTED.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_fact_expectations(cases: list[dict[str, Any]]) -> None:
    lines = [
        '"""The representative cases\' expected facts, copied verbatim from the reference expectations.',
        "",
        "Each value is the JSON of one case's ``facts`` as the reference records them, kept as text so the copy",
        "stays byte-faithful; the profile tests load it and compare the profile's facts field by field on the",
        "fields each case lists. The reference directory itself is never read from the tests. The messages",
        "beside them live in :mod:`tests.profile_messages`. This copy is rewritten from",
        "``reference/telegram-signals/expectations/cases.json`` by ``scripts/regenerate_case_fixtures.py``.",
        '"""',
        "",
        "FACTS: dict[str, str] = {",
    ]
    for case in cases:
        lines.append(f'    {case["id"]!r}: """{facts_text(case["facts"])}""",')
    lines.append("}")
    FACT_EXPECTATIONS.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_facts(cases: list[dict[str, Any]]) -> None:
    lines = [FACTS_HEAD.rstrip("\n")]
    seen: set[str] = set()
    for case in cases:
        letter = str(case["id"])[0]
        if letter not in seen:
            seen.add(letter)
            title = SECTIONS[letter]
            lines.append(f"    # -- {title} {'-' * (104 - len(title))}")
        messages = ", ".join(str(mid) for mid in case["messages"])
        if case["id"] in OWN_FACTS:
            lines.append(f'    case("{case["id"]}", {messages}, {OWN_FACTS[case["id"]]}),')
            continue
        note = case.get("note") or ""
        if note:
            lines.append(f'    case("{case["id"]}", {messages}, note={note!r}),')
        else:
            lines.append(f'    case("{case["id"]}", {messages}),')
    lines.append(")")
    FACTS.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cases", type=Path, default=CASES, help="the reference cases.json to copy from")
    args = parser.parse_args()
    cases = json.loads(args.cases.read_text(encoding="utf-8"))["cases"]
    write_expected(cases)
    write_fact_expectations(cases)
    write_facts(cases)
    print(f"rewrote {EXPECTED.name}, {FACT_EXPECTATIONS.name} and {FACTS.name} from {args.cases} ({len(cases)} cases)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
