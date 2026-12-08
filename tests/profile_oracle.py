"""The independent oracle of the first channel's profile.

It reads the case files and the docs table's citations into typed values and
compares the facts a profile yields with the case results by the gap-aware rule:
an element the fact states must agree with the case, and an element on which the
fact lists a gap is skipped.
"""

import json
import re
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import Literal, cast, get_args

from analyst.domain.channel import (
    BulkReference,
    Fact,
    MessageObservation,
    MissedMessage,
    ReplyReference,
    TagReference,
)
from analyst.domain.signals import (
    ActionClass,
    ExecutionKind,
    Level,
    LevelRole,
    Outcome,
    ReasonCategory,
    ShareBase,
    Stop,
    StopKind,
    UncertaintyElement,
)

CASES = Path(__file__).parents[1] / "reference/telegram-signals/cases"
DOCS = Path(__file__).parents[1] / "docs/workloads/telegram-signals.md"

CaseOutcome = Literal["signal", "no signal", "not processed"]

# A case result's levels the comparison never reads: the cancelled ones are what
# the engine derives from a cancelling text, not what a fact states.
_UNCOMPARED_ROLES: frozenset[LevelRole] = frozenset(
    {"cancelled entry", "cancelled take"}
)


@dataclass(frozen=True, slots=True)
class CaseResult:
    action_class: ActionClass
    deal: str | None
    levels: tuple[Level, ...]
    execution_kind: ExecutionKind | None
    stop: Stop | None
    size: Decimal | None
    uncertainty: tuple[UncertaintyElement, ...]
    # The elements the case cites a curator chart reading of a photo for.
    chart_elements: frozenset[UncertaintyElement]


@dataclass(frozen=True, slots=True)
class CaseMessage:
    case: str
    message_id: int
    outcome: CaseOutcome
    reason: ReasonCategory | None
    results: tuple[CaseResult, ...]


@dataclass(frozen=True, slots=True)
class TableRow:
    section: str
    wording: str
    case_ids: tuple[int, ...]
    export_ids: tuple[int, ...]


# ---------------------------------------------------------------------------
# Case reader
# ---------------------------------------------------------------------------


def _obj(value: object, where: str) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError(f"{where}: expected an object")
    return cast("dict[str, object]", value)


def _items(value: object, where: str) -> list[object]:
    if not isinstance(value, list):
        raise ValueError(f"{where}: expected a list")
    return cast("list[object]", value)


def _text(value: object, where: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{where}: expected a string")
    return value


def _optional_text(entry: dict[str, object], key: str, where: str) -> str | None:
    if key not in entry:
        return None
    return _text(entry[key], f"{where}.{key}")


def _check(value: str, closed: object, name: str, where: str) -> str:
    if value not in get_args(closed):
        raise ValueError(f"{where}: {value!r} is not a {name} of the closed set")
    return value


def _action_class(value: str, where: str) -> ActionClass:
    return cast("ActionClass", _check(value, ActionClass, "action class", where))


def _level_role(value: str, where: str) -> LevelRole:
    return cast("LevelRole", _check(value, LevelRole, "level role", where))


def _share_base(value: str, where: str) -> ShareBase:
    return cast("ShareBase", _check(value, ShareBase, "share base", where))


def _execution_kind(value: str, where: str) -> ExecutionKind:
    return cast("ExecutionKind", _check(value, ExecutionKind, "execution kind", where))


def _stop_kind(value: str, where: str) -> StopKind:
    return cast("StopKind", _check(value, StopKind, "stop kind", where))


def _element(value: str, where: str) -> UncertaintyElement:
    return cast(
        "UncertaintyElement",
        _check(value, UncertaintyElement, "uncertainty element", where),
    )


def _reason(value: str, where: str) -> ReasonCategory:
    return cast("ReasonCategory", _check(value, ReasonCategory, "reason category", where))


def _case_outcome(value: str, where: str) -> CaseOutcome:
    return cast("CaseOutcome", _check(value, CaseOutcome, "outcome", where))


def _decimal(value: str | None, where: str) -> Decimal | None:
    if value is None:
        return None
    try:
        return Decimal(value)
    except ArithmeticError as error:
        raise ValueError(f"{where}: {value!r} is not a number") from error


def _fraction(value: str | None, where: str) -> Fraction | None:
    if value is None:
        return None
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as error:
        raise ValueError(f"{where}: {value!r} is not a fraction") from error


def _read_level(raw: object, where: str) -> Level:
    entry = _obj(raw, where)
    role = _optional_text(entry, "role", where)
    if role is None:
        raise ValueError(f"{where}: a level has no role")
    share_base = _optional_text(entry, "share_base", where)
    return Level(
        _level_role(role, where),
        _decimal(_optional_text(entry, "price", where), f"{where}.price"),
        _fraction(_optional_text(entry, "share", where), f"{where}.share"),
        None if share_base is None else _share_base(share_base, where),
    )


def _read_stop(raw: object, where: str) -> Stop:
    entry = _obj(raw, where)
    kind = _optional_text(entry, "kind", where)
    if kind is None:
        raise ValueError(f"{where}: a stop has no kind")
    return Stop(
        _stop_kind(kind, where),
        _optional_text(entry, "timeframe", where),
        _decimal(_optional_text(entry, "level", where), f"{where}.level"),
    )


def _read_result(raw: object, where: str) -> CaseResult:
    entry = _obj(raw, where)
    action_class = _optional_text(entry, "action_class", where)
    if action_class is None:
        raise ValueError(f"{where}: a result has no action class")
    execution_kind = _optional_text(entry, "execution_kind", where)
    levels = tuple(
        _read_level(level, f"{where}.levels[{index}]")
        for index, level in enumerate(_items(entry.get("levels", []), f"{where}.levels"))
    )
    stop = _read_stop(entry["stop"], f"{where}.stop") if "stop" in entry else None
    marks = _obj(entry.get("marks", {}), f"{where}.marks")
    uncertainty: tuple[UncertaintyElement, ...] = tuple(
        _element(
            _text(
                _obj(mark, f"{where}.marks.uncertainty[{index}]").get("element"),
                f"{where}.marks.uncertainty[{index}].element",
            ),
            where,
        )
        for index, mark in enumerate(
            _items(marks.get("uncertainty", []), f"{where}.marks.uncertainty")
        )
    )
    chart_elements: set[UncertaintyElement] = set()
    for index, raw_authority in enumerate(
        _items(entry.get("authority", []), f"{where}.authority")
    ):
        authority = _obj(raw_authority, f"{where}.authority[{index}]")
        ref = _optional_text(authority, "ref", f"{where}.authority[{index}]")
        flag = _optional_text(authority, "flag", f"{where}.authority[{index}]")
        if ref is None or not ref.startswith("photos/"):
            continue
        if flag != "curator chart reading":
            continue
        element = _element(
            _text(authority.get("element"), f"{where}.authority[{index}].element"),
            where,
        )
        if element in ("levels", "stop"):
            chart_elements.add(element)
    return CaseResult(
        _action_class(action_class, where),
        _optional_text(entry, "deal", where),
        levels,
        None if execution_kind is None else _execution_kind(execution_kind, where),
        stop,
        _decimal(_optional_text(entry, "size", where), f"{where}.size"),
        uncertainty,
        frozenset(chart_elements),
    )


def _read_message(raw: object, case: str, file: str) -> CaseMessage:
    entry = _obj(raw, f"{file}: message")
    identifier = entry.get("id")
    if not isinstance(identifier, int):
        raise ValueError(f"{file}: a message has no integer id")
    where = f"{file}, message {identifier}"
    expected = _obj(entry.get("expected"), where)
    outcome = _case_outcome(_text(expected.get("outcome"), f"{where}.outcome"), where)
    reason_text = _optional_text(expected, "reason_category", where)
    reason = None if reason_text is None else _reason(reason_text, where)
    results = tuple(
        _read_result(result, f"{where}, result {index}")
        for index, result in enumerate(_items(expected.get("results", []), where))
    )
    if outcome == "signal" and not results:
        raise ValueError(f"{where}: a signal message has no results")
    if outcome != "signal" and reason is None:
        raise ValueError(f"{where}: a {outcome} message has no reason category")
    # Not read: a fact carries no wire support, and `unchecked` marks the
    # message, not a fact.
    return CaseMessage(case, identifier, outcome, reason, results)


def read_cases() -> dict[int, CaseMessage]:
    """Read every case file into messages keyed by message id."""
    messages: dict[int, CaseMessage] = {}
    for path in sorted(CASES.glob("*.json")):
        document = _obj(json.loads(path.read_text(encoding="utf-8")), path.name)
        case = _text(document.get("case"), f"{path.name}.case")
        for raw in _items(document.get("messages"), f"{path.name}.messages"):
            message = _read_message(raw, case, path.name)
            if message.message_id in messages:
                raise ValueError(
                    f"{path.name}, message {message.message_id}: the id appears twice"
                )
            messages[message.message_id] = message
    return messages


# ---------------------------------------------------------------------------
# Pairing and gap-aware comparison
# ---------------------------------------------------------------------------


def mismatches(
    observation: MessageObservation,
    interpreted: tuple[Fact, ...] | Outcome | MissedMessage,
    case: CaseMessage,
) -> tuple[str, ...]:
    """One readable line per disagreement between the profile and the case."""
    where = f"message {case.message_id}"
    # Identity: the observation is the case's message.
    if observation.message_id != case.message_id:
        return (
            f"{where}: the observation is message {observation.message_id}, "
            "not the case's message",
        )
    if isinstance(interpreted, MissedMessage):
        interpreted = interpreted.outcome
    if isinstance(interpreted, Outcome):
        return _outcome_mismatches(observation, interpreted, case, where)
    if not interpreted:
        if case.outcome == "signal":
            return (f"{where}: no fact where the case has a signal",)
        return (f"{where}: no outcome where the case has one",)
    if case.outcome != "signal":
        return (f"{where}: facts where the case has {case.outcome}",)
    return _fact_mismatches(observation, interpreted, case, where)


def assert_matches(
    observation: MessageObservation,
    interpreted: tuple[Fact, ...] | Outcome | MissedMessage,
    case: CaseMessage,
) -> None:
    found = mismatches(observation, interpreted, case)
    assert not found, "\n".join(found)


def _outcome_mismatches(
    observation: MessageObservation,
    outcome: Outcome,
    case: CaseMessage,
    where: str,
) -> tuple[str, ...]:
    # Outcome vs signal: a kind disagreement is one mismatch and ends the check.
    if case.outcome == "signal":
        return (f"{where}: an outcome where the case has a signal",)
    if outcome.kind != case.outcome:
        return (f"{where}: kind {outcome.kind!r}, the case has {case.outcome!r}",)
    found: list[str] = []
    if outcome.reason != case.reason:
        found.append(f"{where}: reason {outcome.reason!r}, the case has {case.reason!r}")
    if outcome.source != observation.source:
        found.append(f"{where}: outcome source {outcome.source!r} is not the observation's")
    if outcome.message_id != observation.message_id:
        found.append(f"{where}: outcome message id {outcome.message_id} is not the observation's")
    if outcome.time != observation.time:
        found.append(f"{where}: outcome time {outcome.time} is not the observation's")
    return tuple(found)


def _fact_mismatches(
    observation: MessageObservation,
    facts: tuple[Fact, ...],
    case: CaseMessage,
    where: str,
) -> tuple[str, ...]:
    found: list[str] = []
    seen: dict[ActionClass, int] = {}
    for fact in facts:
        # Identity: every fact carries the observation's message id.
        if fact.message_id != observation.message_id:
            found.append(
                f"{where}: a {fact.action_class} fact carries message id {fact.message_id}"
            )
        # Pairing: the k-th fact of a class pairs with the k-th result of that class.
        position = seen.get(fact.action_class, 0)
        seen[fact.action_class] = position + 1
        partners = [r for r in case.results if r.action_class == fact.action_class]
        label = f"{where}, {fact.action_class} #{position + 1}"
        if position >= len(partners):
            found.append(f"{label}: no result of the case pairs with this fact")
            continue
        found.extend(_pair_mismatches(observation, fact, partners[position], label))
    return tuple(found)


def _pair_mismatches(
    observation: MessageObservation,
    fact: Fact,
    result: CaseResult,
    label: str,
) -> list[str]:
    found: list[str] = []
    gaps: set[UncertaintyElement] = {gap.element for gap in fact.gaps}
    # Reference: a tag equals the deal, a reply the observation's reply, a bulk is not compared.
    reference = fact.reference
    if isinstance(reference, TagReference):
        if reference.tag != result.deal:
            found.append(f"{label}: tag {reference.tag!r}, the case has deal {result.deal!r}")
    elif isinstance(reference, ReplyReference):
        if reference.message_id != observation.reply_to:
            found.append(
                f"{label}: reply to {reference.message_id}, "
                f"the observation replies to {observation.reply_to}"
            )
    else:
        assert isinstance(reference, BulkReference)
    # Execution kind: equal, a missing value being None, unless the fact lists a gap on it.
    if "execution kind" not in gaps and fact.execution_kind != result.execution_kind:
        found.append(
            f"{label}: execution kind {fact.execution_kind!r}, "
            f"the case has {result.execution_kind!r}"
        )
    # Size: compared only where the fact states one.
    if fact.size is not None and fact.size != result.size:
        found.append(f"{label}: size {fact.size}, the case has {result.size}")
    found.extend(_level_mismatches(fact, result, label))
    found.extend(_stop_mismatches(fact, result, gaps, label))
    return found


def _partner_role(action_class: ActionClass, role: LevelRole) -> LevelRole:
    # A pending change's `entry` is the case's `placed entry`; every other role
    # pairs with its own.
    if action_class == "pending change" and role == "entry":
        return "placed entry"
    return role


def _level_mismatches(fact: Fact, result: CaseResult, label: str) -> list[str]:
    found: list[str] = []
    # Levels: the result's cancelled roles are never compared; within a role the
    # fact's levels pair in order with the result's, and a stated price, share and
    # base are compared.
    kept = [level for level in result.levels if level.role not in _UNCOMPARED_ROLES]
    used: dict[LevelRole, int] = {}
    for level in fact.levels:
        position = used.get(level.role, 0)
        used[level.role] = position + 1
        partner_role = _partner_role(fact.action_class, level.role)
        partners = [other for other in kept if other.role == partner_role]
        name = f"{label}, {level.role} level #{position + 1}"
        if position >= len(partners):
            found.append(f"{name}: no level of the case pairs with this one")
            continue
        partner = partners[position]
        if level.price is not None and level.price != partner.price:
            found.append(f"{name}: price {level.price}, the case has {partner.price}")
        if level.share is not None:
            if level.share != partner.share:
                found.append(f"{name}: share {level.share}, the case has {partner.share}")
            if level.share_base != partner.share_base:
                found.append(
                    f"{name}: share base {level.share_base!r}, "
                    f"the case has {partner.share_base!r}"
                )
    return found


def _stop_mismatches(
    fact: Fact, result: CaseResult, gaps: set[UncertaintyElement], label: str
) -> list[str]:
    # Stop: compared where the fact states one and lists no gap on it.
    if fact.stop is None or "stop" in gaps:
        return []
    if result.stop is None:
        return [f"{label}: stop {fact.stop.kind!r}, the case has no stop"]
    found: list[str] = []
    if fact.stop.kind != result.stop.kind:
        found.append(
            f"{label}: stop kind {fact.stop.kind!r}, the case has {result.stop.kind!r}"
        )
    if fact.stop.level is not None and fact.stop.level != result.stop.level:
        found.append(
            f"{label}: stop level {fact.stop.level}, the case has {result.stop.level}"
        )
    return found


# ---------------------------------------------------------------------------
# Chart fill check
# ---------------------------------------------------------------------------

_CHART_ELEMENTS: tuple[UncertaintyElement, ...] = ("levels", "stop")
_FILLED_ROLES: tuple[LevelRole, ...] = ("entry", "take")
_SHARED_ATTRIBUTES = (
    "reference",
    "source",
    "message_id",
    "time",
    "size",
    "execution_kind",
    "timeframe",
)


def _states(fact: Fact, element: UncertaintyElement) -> bool:
    if element == "levels":
        return bool(fact.levels)
    return fact.stop is not None


def _lists_gap(fact: Fact, element: UncertaintyElement) -> bool:
    return any(gap.element == element for gap in fact.gaps)


def filled_elements(text_only_fact: Fact, filled_fact: Fact) -> frozenset[UncertaintyElement]:
    """The chart elements the chart filled in the facts of one message pair.

    An element is filled where the text-only fact lists a gap on it and the filled
    fact does not, or where the text-only fact neither states it nor lists a gap on
    it and the filled fact states it.
    """
    filled: set[UncertaintyElement] = set()
    for element in _CHART_ELEMENTS:
        if _lists_gap(text_only_fact, element):
            if not _lists_gap(filled_fact, element):
                filled.add(element)
        elif not _states(text_only_fact, element) and _states(filled_fact, element):
            filled.add(element)
    return frozenset(filled)


def _aligned(
    text_only: tuple[Fact, ...], filled: tuple[Fact, ...]
) -> list[tuple[Fact, Fact]]:
    # The pairs of two readings of the same length whose action classes agree; a
    # pair of different classes takes no part in the comparison or the pairing.
    return [
        (before, after)
        for before, after in zip(text_only, filled, strict=True)
        if before.action_class == after.action_class
    ]


def _case_pairs(
    pairs: list[tuple[Fact, Fact]], case: CaseMessage
) -> list[tuple[str, int | None, Fact, Fact]]:
    # The k-th filled fact of a class pairs with the k-th case result of that class;
    # a pair with no partner carries no result index.
    seen: dict[ActionClass, int] = {}
    paired: list[tuple[str, int | None, Fact, Fact]] = []
    for before, after in pairs:
        position = seen.get(after.action_class, 0)
        seen[after.action_class] = position + 1
        indices = [
            index
            for index, result in enumerate(case.results)
            if result.action_class == after.action_class
        ]
        label = f"message {case.message_id}, {after.action_class} #{position + 1}"
        index = indices[position] if position < len(indices) else None
        paired.append((label, index, before, after))
    return paired


def filled_by_result(
    text_only: tuple[Fact, ...],
    filled: tuple[Fact, ...],
    case: CaseMessage,
) -> dict[int, frozenset[UncertaintyElement]]:
    """The elements filled on each case result, by result index.

    A result no pair of facts reaches has no entry.
    """
    if len(text_only) != len(filled):
        return {}
    return {
        index: filled_elements(before, after)
        for _, index, before, after in _case_pairs(_aligned(text_only, filled), case)
        if index is not None
    }


def fill_mismatches(
    observation: MessageObservation,
    text_only: tuple[Fact, ...] | Outcome | MissedMessage,
    filled: tuple[Fact, ...] | Outcome | MissedMessage,
    case: CaseMessage,
) -> tuple[str, ...]:
    """One readable line per disagreement between the two readings and the case."""
    where = f"message {case.message_id}"
    if observation.message_id != case.message_id:
        return (
            f"{where}: the observation is message {observation.message_id}, "
            "not the case's message",
        )
    if not isinstance(text_only, tuple) or not isinstance(filled, tuple):
        return (f"{where}: a reading is an outcome, not facts",)
    if len(text_only) != len(filled):
        return (
            f"{where}: the text-only reading holds {len(text_only)} facts, "
            f"the filled reading {len(filled)}",
        )
    found: list[str] = []
    pairs: list[tuple[Fact, Fact]] = []
    for position, (before, after) in enumerate(zip(text_only, filled, strict=True)):
        if before.action_class != after.action_class:
            found.append(
                f"{where}, fact {position + 1}: the text-only reading is a "
                f"{before.action_class} and the filled reading a {after.action_class}"
            )
            continue
        pairs.append((before, after))
        for name in _SHARED_ATTRIBUTES:
            if getattr(before, name) != getattr(after, name):
                found.append(
                    f"{where}, {after.action_class} fact {position + 1}: {name} "
                    f"{getattr(after, name)!r} differs from the text-only "
                    f"{getattr(before, name)!r}"
                )
    for label, index, before, after in _case_pairs(pairs, case):
        if index is None:
            found.append(f"{label}: no result of the case pairs with this fact")
            continue
        result = case.results[index]
        elements = filled_elements(before, after)
        listed = {gap.element for gap in after.gaps}
        if "levels" in elements and "levels" not in listed:
            found.extend(_filled_level_mismatches(after, result, label))
        if "stop" in elements and "stop" not in listed:
            found.extend(_filled_stop_mismatches(after, result, label))
    return tuple(found)


def _filled_level_mismatches(fact: Fact, result: CaseResult, label: str) -> list[str]:
    found: list[str] = []
    kept = [level for level in result.levels if level.role not in _UNCOMPARED_ROLES]
    for role in _FILLED_ROLES:
        partner_role = _partner_role(fact.action_class, role)
        stated = [level for level in fact.levels if level.role == role]
        partners = [level for level in kept if level.role == partner_role]
        if len(stated) < len(partners):
            found.append(
                f"{label}: {len(stated)} {role} levels filled, "
                f"the case has {len(partners)} {partner_role} levels"
            )
        for position, level in enumerate(stated):
            name = f"{label}, {role} level #{position + 1}"
            if position >= len(partners):
                found.append(f"{name}: no level of the case pairs with this one")
            elif level.price is not None and level.price != partners[position].price:
                found.append(
                    f"{name}: price {level.price}, the case has {partners[position].price}"
                )
    return found


def _filled_stop_mismatches(fact: Fact, result: CaseResult, label: str) -> list[str]:
    if fact.stop is None:
        return [f"{label}: the stop is filled but the fact states none"]
    if result.stop is None:
        return [f"{label}: stop {fact.stop.kind!r}, the case has no stop"]
    found: list[str] = []
    if fact.stop.kind != "triggered":
        found.append(f"{label}: filled stop kind {fact.stop.kind!r}, not 'triggered'")
    if fact.stop.level != result.stop.level:
        found.append(
            f"{label}: filled stop level {fact.stop.level}, the case has {result.stop.level}"
        )
    return found


# ---------------------------------------------------------------------------
# Docs table reader
# ---------------------------------------------------------------------------

_GRAMMAR_HEADING = "## First channel text grammar"
_SECTIONS = (
    "Announcements",
    "Add-ons and pendings",
    "Takes",
    "Stops",
    "Exits",
    "Outcomes without a fact",
)
_SECTION_LINE = re.compile(r"\*\*([^*]+)\*\*")
_QUOTED = re.compile(r"«(.*)»")


def read_table(path: Path = DOCS) -> tuple[TableRow, ...]:
    """Read the quoted rows of the first channel's text-grammar table."""
    lines = path.read_text(encoding="utf-8").splitlines()
    try:
        start = lines.index(_GRAMMAR_HEADING) + 1
    except ValueError as error:
        raise ValueError(f"{path.name}: no {_GRAMMAR_HEADING!r} heading") from error
    rows: list[TableRow] = []
    section: str | None = None
    for line in lines[start:]:
        if line.startswith("## "):
            break
        if line.startswith("**"):
            named = _SECTION_LINE.match(line)
            if named is not None and named.group(1) in _SECTIONS:
                section = named.group(1)
            continue
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        quoted = _QUOTED.fullmatch(cells[0])
        if quoted is None:
            continue
        wording = quoted.group(1)
        if section is None:
            raise ValueError(f"{path.name}: the row «{wording}» comes before any section")
        before, _, after = cells[-1].partition("export")
        case_ids = tuple(int(item) for item in re.findall(r"\d+", before))
        export_ids = tuple(int(item) for item in re.findall(r"\d+", after))
        if not case_ids and not export_ids:
            raise ValueError(f"{path.name}: the row «{wording}» cites no message")
        rows.append(TableRow(section, wording, case_ids, export_ids))
    for name in _SECTIONS:
        if not any(row.section == name for row in rows):
            raise ValueError(f"{path.name}: the section {name!r} yields no row")
    return tuple(rows)
