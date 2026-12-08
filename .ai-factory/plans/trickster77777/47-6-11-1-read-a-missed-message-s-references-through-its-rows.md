# Plan: 6.11.1 — Read a missed message's references through its rows

## Context
`reading.references` currently reads every tag on any line that holds only tags. As a result, 8712 (an exception list) and 9173 (a status list), along with closing lists that sit under no row (8957, 8811, 9171), hole deals their text does not mean. Per the task spec (`.ai-factory/specs/trickster77777/0056-read-a-missed-messages-references-through-its-rows.md`) and the governing spec's "A message the profile does not process" (`docs/workloads/telegram-signals.md#interpreted-facts`), `references` must read a list of tags the way a fact does. It takes references from the facts `read` yields, falls back to the message's own deal tag, and falls back again to its reply.

I ran a probe at 320d865 against the sample export:
- `read` yields no facts for 8712, 9173, 8957, 8811 and 9171.
- 8734 yields four facts referencing `zen_l_1`, `dash_l_5`, `h_l_1` and `at_l_1`, through its listed-tags row.
- 8978 yields three facts.
- 8984 and 9202 each yield one fact for their pin's ending tag.
- 9077 yields two facts on `dusk_l_7`, so de-duplication is needed.
- 9171's `reply_to` is 9164.

## Settings
- Testing: yes (the task names its tests)
- Logging: minimal
- Docs: no (the docstrings in `reading.py` change as part of the code task)

## Tasks

### Reading

- [ ] **Rewrite `references` to read through the facts**
  Files: `src/analyst/profiles/traders_team/reading.py`
  Replace the body of `references(observation) -> tuple[TagReference | ReplyReference, ...]`. Keep the signature, because `profile.py::_not_processed` and `MissedMessage.references` stay as they are. It returns the first of these that yields anything:
  1. **Fact references.** Collect the `reference` of each fact in `read(observation)` (no evidence, since the chart fill does not affect references). Keep each reference once, in the order the facts come. Keep `TagReference` and `ReplyReference`, and skip `BulkReference` because it names no deal. Frozen dataclass equality is enough for de-duplication: use an insertion-ordered dict keyed by the reference, or a list with a membership check.
  2. **The message's own deal tag (tag reference rule).** Walk the raw lines in order:
     - Skip the pin line.
     - For a line that is not a lone-tag line (`_is_lone_tag_line` is false), take the tag it opens with (`_TAG.match(line.lstrip())`).
     - For a message that opens with a pin, also take the tag that ends it: the last non-blank line when it is a lone-tag line, read with `read_tag`. `_analyse` computes this `message_tag` today.
     - Do not read any other lone-tag line.
     - Keep each tag once, in line order, using the same `found: dict[str, TagReference]` keyed by `tag` that the current code uses.

     To avoid a second home for the pin-tag rule, move the pin's ending-tag computation out of `_analyse` into a small private helper, for example `_pin_tag(raw, pin_index) -> TagReference | None`, and call it from both `_analyse` and `references`. `_analyse` must behave the same afterwards.
  3. **The reply.** Return `(ReplyReference(observation.reply_to),)` when `reply_to` is set.
  4. **Nothing.** Otherwise return `()`.

  Update the docstring of `references`, and the sentence about `references` in the module docstring, to describe this reading: references come through the facts' rows, else from the tag reference rule, else from the reply. A list of tags standing alone on its lines names nothing unless a row gives it meaning. Leave `read`, `_analyse`'s reading, `accounted`, `profile.py`, `domain/channel/facts.py`, the engine and `app/` untouched. If a change seems needed outside `reading.py` and tests, the plan has gone wrong (spec, "Boundary").

### Tests

- [ ] **Pin the new reading on export messages** (depends on Rewrite `references`)
  Files: `tests/test_profile_outcomes.py`
  Add tests on the `sample` fixture, reusing the existing `missed()` and `OUTSIDE` helpers. Bare outcomes are built the same way `test_message_naming_nothing_stays_a_bare_outcome` builds them.
  - 8712 and 9173 (one parametrized test): `PROFILE.interpret(obs)` equals the bare `Outcome("not processed", OUTSIDE, …)`.
  - 8734: `missed(obs, …)` with `TagReference`s `zen_l_1`/ZEN, `dash_l_5`/DASH, `h_l_1`/H and `at_l_1`/AT, all long, in that order.
  - 8984: `missed(obs, TagReference("flow_l_3", "FLOW", "long"))`.
  - 8957 and 8811 (parametrized): the bare `Outcome`. The 8811 case covers tags on one line separated by «|».
  - 9171: `missed(obs, ReplyReference(9164))`, with no tag.

  Change `test_lone_tag_line_adds_its_tags_after_the_opening_one` so it expects `missed(obs, VET)` only, because the lone `#ada_s_2` line stands under no row. Rename it to match, for example `test_lone_tag_line_under_no_row_adds_no_tag`. Every other existing test keeps its expectation:
  - The carried-once test still yields VET and ADA from their opening lines.
  - The pinned test still yields VET through the pin's ending tag.
  - 8920, 9202, 8918 and 9077 are unchanged.

- [ ] **Run the gates** (depends on Pin the new reading on export messages)
  Files: none
  Run `uv run pytest` (slow tests included by default), `uv run pyright` and `uv run ruff check .`. `test_profile_entries.py::test_message_of_listed_tags_and_no_row_yields_no_fact` and `test_profile_vocabulary.py::test_multi_tag_layout_is_outside_the_vocabulary` accept either a `MissedMessage` or an `Outcome`, so they should still pass. Fix any failure inside `reading.py` or the tests only.