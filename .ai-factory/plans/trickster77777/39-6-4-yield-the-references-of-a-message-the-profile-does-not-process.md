# Plan: 6.4 — Yield the references of a message the profile does not process

## Context
A message outside the profile's vocabulary currently yields a bare `Outcome`, so the engine never learns which deal it concerned. This task adds a frozen `MissedMessage(outcome, references)` value. The profile returns it instead of the bare outcome whenever the message names a reference. The port's return type, the oracle and the existing tests widen to the three-way union. The rule comes from `docs/workloads/telegram-signals.md` § Interpreted facts, "A message the profile does not process". The task spec is `.ai-factory/specs/trickster77777/0046-yield-the-references-of-a-message-the-profile-does-not-process.md`.

**Which tags count.** The spec says tags are read "as the profile reads a fact's". In `_analyse` in `reading.py`, a fact's tag comes from only three places:
- **Opening tag:** the tag a line opens with, `_TAG.match(line.lstrip())`, which is then carried to the lines below.
- **Lone-tag lines:** every tag of a lone-tag line (`listed`).
- **Pinned message:** the tag of its last lone-tag line (`message_tag`), which the lone-tag rule already covers.

A tag inside a line is removed by `strip_tags` and never becomes a reference. The references are therefore:
- the opening tag of each non-pin line, and every tag of each lone-tag line;
- in line order, each tag once;
- and only when no tag was read, `ReplyReference(observation.reply_to)` if it is set.

Effects on sample messages:
- 9202 yields `(ltc_l_8,)`.
- 8920 and 8921 yield `(ReplyReference(8915),)`.
- 8940 yields a bare `Outcome`.
- A message with neither a tag nor a reply keeps the bare `Outcome`.

## Settings
- Testing: yes. The task requires `tests/test_profile_outcomes.py`, and existing tests must follow the new return shape.
- Logging: none
- Docs: no

## Tasks

### Domain value and port

- [ ] **Add `MissedMessage` to the channel domain**
  Files: `src/analyst/domain/channel/facts.py`, `src/analyst/domain/channel/__init__.py`
  - Add `Outcome` to the existing single `from analyst.domain.signals import (...)` in `facts.py`, so `facts.py` keeps one import of `analyst.domain.signals`.
  - Declare it like the other values in `facts.py`: `@dataclass(frozen=True, slots=True) class MissedMessage` with `outcome: Outcome` and `references: tuple[TagReference | ReplyReference, ...]`, placed after `ReplyReference`.
  - Export it from `analyst.domain.channel/__init__.py` with the existing `from .facts import X as X` style.
  - No validation logic and no deal fields.

- [ ] **Widen the profile port** (depends on Add `MissedMessage`)
  Files: `src/analyst/ports/profile.py`
  - `ChannelProfileProtocol.interpret` returns `tuple[Fact, ...] | Outcome | MissedMessage`.
  - Import `MissedMessage` from `analyst.domain.channel`.

### Profile

- [ ] **Read a message's references** (depends on Add `MissedMessage`)
  Files: `src/analyst/profiles/traders_team/reading.py`
  Add a public `references(observation: MessageObservation) -> tuple[TagReference | ReplyReference, ...]` beside `read_tag`. It uses only the observation's text and holds no state.
  - Treat text `None` as no lines; otherwise work on `raw = text.splitlines()`.
  - Find the pin line the same way `_analyse` does: the first non-blank line, when `_pin_timeframe` reads it. Skip that line.
  - For a line where `_is_lone_tag_line(line)` holds, take every `_TAG.finditer(line)` match.
  - For any other line, take only `_TAG.match(line.lstrip())`, the opening tag, if there is one. A tag inside a line is never read.
  - Normalize each match with `_tag_reference`. Keep a reference only if its `tag` has not been seen, preserving the order of first appearance.
  - If no tag was read and `observation.reply_to is not None`, return `(ReplyReference(observation.reply_to),)`. Otherwise return the tag tuple, which may be empty.
  - Factor the pin-index lookup out of `_analyse` into a small private helper, so both functions read the pin the same way.
  - Mention `references` in the module docstring in one sentence.

- [ ] **Return `MissedMessage` from `TradersTeamProfile.interpret`** (depends on Widen the profile port, Read a message's references)
  Files: `src/analyst/profiles/traders_team/profile.py`
  - Change the return annotation to `tuple[Fact, ...] | Outcome | MissedMessage`.
  - Add a helper `_not_processed(observation) -> Outcome | MissedMessage`. It builds `_outcome(observation, "not processed", "outside the vocabulary")`, calls `references(observation)`, and returns `MissedMessage(outcome, refs)` when refs are non-empty, else the bare outcome.
  - Use it for the three `"outside the vocabulary"` returns: a text-less non-voice message, facts that fail `accounted`, and text that no outcome row matches.
  - Voice, commentary and companion-label outcomes stay `_outcome(...)` and are never wrapped.

### Tests and oracle

- [ ] **Widen the oracle to the union** (depends on Return `MissedMessage`)
  Files: `tests/profile_oracle.py`, `tests/test_profile_oracle.py`
  - In `mismatches`, `assert_matches` and `fill_mismatches`, type `interpreted`, `text_only` and `filled` as `tuple[Fact, ...] | Outcome | MissedMessage`.
  - `mismatches` unwraps a `MissedMessage` to its `.outcome` before the existing `isinstance(interpreted, Outcome)` branch, so its outcome is compared by `_outcome_mismatches`.
  - `fill_mismatches` reports "a reading is an outcome, not facts" when either reading is not a `tuple`.
  - In `test_profile_oracle.py`, narrow `text_only_fact` with `assert isinstance(reading, tuple)`.

- [ ] **Keep the existing tests passing on the union** (depends on Widen the oracle to the union)
  Files: `tests/test_profile_vocabulary.py`, `tests/test_profile_entries.py`, `tests/test_profile_outcomes.py`, `tests/test_profile_chart_takes.py`, `tests/test_profile_chart_entries.py`, `tests/test_profile_chart_changes.py`, `tests/test_profile_chart_colours.py`, `tests/test_profile_pendings.py`, `tests/test_chart_cases.py`
  - In every helper typed `result: tuple[Fact, ...] | Outcome`, widen the type to the three-way union and narrow with `assert isinstance(result, tuple)`. The helpers are `only_fact` in several files, `take_change` and `_suppression`. Do the same in the inline checks in `test_profile_entries.py` and `test_profile_chart_changes.py`.
  - In `test_chart_cases.py`, replace `assert not isinstance(..., Outcome)` with `assert isinstance(..., tuple)`, so the fill checks take facts only.
  - Not-processed outcomes for tagged or replying messages now arrive wrapped. Unwrap them, `outcome = r.outcome if isinstance(r, MissedMessage) else r`, before the existing `Outcome` asserts:
    - `test_profile_vocabulary.py`: `outcome_of` and the non-signal branch of `test_every_case_message_matches_the_oracle`.
    - `test_profile_entries.py`: 8723, 8712, 9202, and the hand-built `pinned(...)` vetoes that carry `#vet_l_5`.
    - `test_profile_outcomes.py`: `test_absent_vocabulary_is_not_processed`, because 9165 replies to 9164.
  - Do not weaken any assert on kind or reason.

- [ ] **Pin the references of a missed message** (depends on Return `MissedMessage`)
  Files: `tests/test_profile_outcomes.py`
  Add silent-failure tests using the existing `hand_built` and `sample` fixtures. Widen `hand_built` with an optional `reply_to: int | None = None`.
  - A hand-built message opening with a tag, outside the vocabulary, yields `MissedMessage(Outcome("not processed", "outside the vocabulary", ...), (TagReference(...),))`.
  - A pinned message (pin, an unaccounted body, a lone `#vet_l_5` line) yields that tag exactly once.
  - A message whose first line opens with a tag, followed by tagless lines, yields the carried tag once. A second, different tag that opens a later line, or sits on a lone-tag line, follows it in order. A repeated tag is not duplicated.
  - A tag inside a line is not a reference:
    - a hand-built tagless-opening line such as `по #btc_l_1 посмотрим` yields a bare `Outcome`;
    - with `reply_to=42`, it yields `(ReplyReference(42),)`;
    - sample 8920 yields `(ReplyReference(8915),)`;
    - sample 9202 yields `(TagReference("ltc_l_8", "LTC", "long"),)` only.
  - A tagless message with `reply_to=42` yields `(ReplyReference(42),)`. A message opening with a tag that also replies yields the tag only.
  - A message with neither yields a bare `Outcome`, not a `MissedMessage`.
  - Voice and commentary messages stay a bare `Outcome` even when tagged, for example 8806 or a hand-built tagged commentary line.
  - Sample 8918 yields `(TagReference("aero_l_1", "AERO", "long"),)` and 9077 yields `(TagReference("dusk_l_7", "DUSK", "long"),)`.
  - Interpreting the same observation twice gives equal results, which shows the profile holds no state.
  - Finish by running `uv run pyright`, `uv run ruff check .` and `uv run pytest`.