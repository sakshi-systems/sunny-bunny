## Code Review Summary

**Files Reviewed:** 16 (5 source, 11 test). I read `reading.py` and `profile.py` in full and read every test change in the diff.
**Risk Level:** 🟢 Low

The change does what the task asks. In a separate worktree at `d3dd63cb`, `uv run pyright`, `uv run ruff check .` and `uv run pytest` all pass: 0 type errors, lint clean, 627 tests passed.

### Context Gates
- **Architecture: OK.** The new `MissedMessage` is a plain value in `domain/channel` and imports only from `analyst.domain.signals`. The profile still imports only the domain, so it stays inside the boundary `ARCHITECTURE.md` sets for profiles. The only other caller of `interpret` in `src/` is the port declaration, so no runtime caller is left on the old return shape.
- **Rules: OK.** `RULES.md` sets no project-specific rules.
- **Roadmap: OK.** Task 6.4 is in `.ai-factory/roadmaps/trickster77777.md` and links to its spec, `0046-…`. I read the spec and the governing section, `docs/workloads/telegram-signals.md` § Interpreted facts ("A message the profile does not process"), and the change matches both:
  - Tags are read the way the profile reads a fact's.
  - A message's reply is used only when it carries no tag.
  - A message that names nothing gets a bare `Outcome`.
  - The profile keeps no deal state.

### Critical Issues
None.

### Checks
- **Pin-line refactor (`_pin_index`):** behaves exactly as before. The pin is still the first non-blank line, and only when it reads as a pin. In `_analyse`, `message_tag` is still set only for a pinned message. A found pin means at least one non-blank line exists, so taking the last one (`[...][-1]`) can't hit an empty list.
- **`references` matches `_analyse`:** it reads the same three sources of a fact's tag:
  - the opening tag of each line other than the pin, via `_TAG.match(line.lstrip())`;
  - every tag of a lone-tag line, as `listed` does;
  - in a pinned message, the tag on the last line. It is always a lone-tag line, so the rule above already includes it.

  Tags are keyed on the lowercase `tag`, so different capitalisations of one tag count once. `setdefault` keeps the order in which tags first appear.
- **Which outcomes get wrapped:** all three "outside the vocabulary" returns now go through `_not_processed`. The voice, commentary and companion-label outcomes stay bare `Outcome`s.
- **Tests:** none of the kind or reason assertions was weakened. Unwrapping a `MissedMessage` still leaves its `kind` asserted, so a commentary outcome wrongly wrapped would still fail. Checks that now use `isinstance(..., tuple)` are stricter than the old `not isinstance(..., Outcome)`.
- **The two DEVIATIONs:** both match the files. One limits the unwrapping to the `interpret` outcome checks in `test_profile_entries.py`. The other removes the `Outcome` import that became unused in `test_chart_cases.py`.

### Positive Notes
- Moving the pin lookup into `_pin_index` makes both functions find the pin with the same code, so they can't drift apart.
- The new tests target failures that would otherwise go unnoticed:
  - a tag inside a line, on its own and next to a reply (hand-built messages and samples 8920 and 9202);
  - a tag taking precedence over a reply;
  - no duplicate tags, in first-seen order;
  - samples 8918 and 9077;
  - tagged commentary and voice messages with a reply set, which stay bare outcomes.
- The docstrings describe behaviour and don't mention the plan.

REVIEW_PASS