The previous plan review raised two issues, and this plan fixes both. I'm finishing the review now.

## Code Review Summary

**Files Reviewed:** I read `pyproject.toml` and `tests/test_case_acceptance.py`, the two files the plan changes. I also read `tests/printed_oracle.py` (`parse_lines`, `compare_printed`), `compose` in `src/analyst/app/composition.py`, spec 0055, the 6.12 contract line, the case-set doc's "Applying the set" section, the previous plan review and the 6.12 escalation trace.
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture:** OK. The change stays in `tests/` and the pytest configuration, and nothing in `src/` changes.
- **Rules:** OK. `.ai-factory/RULES.md` sets no conventions this plan breaks.
- **Roadmap:** OK. The plan matches the 6.12 contract line in `.ai-factory/roadmaps/trickster77777.md` and the "After" and "Contact" sections of spec 0055:
  - the marker text and the `addopts` value match exactly;
  - a bare run leaves the export tests out, and `-m export` runs them alone.

  The plan depends on 6.11.1, which is `[x]` and is HEAD (`a9da49f`).
- **Tree state:** OK. Only the untracked plan and plan-review files are present, so nothing is left over from the earlier attempt.

### Critical Issues
None. Both issues from the previous plan review are fixed:
- **No mark on the fixture.** The plan now makes `export_printed` a plain module-scoped fixture and says clearly that pytest 9 refuses marks on fixtures. Only the two test functions get the `export` mark. pytest builds a fixture only when a selected test asks for it, so a bare run never reads the whole export.
- **The refactored slice test is now run.** Verification step 1 runs bare `uv run pytest -q`, which runs the slice tests through the new helper and shows the export items as deselected.

I checked the plan's assumptions against the code:
- `parse_lines(Iterable[str]) -> dict[int, list[dict[str, object]]]` takes the `Iterator[str]` that `compose` returns, so the fixture's type matches.
- The plan's asserted fact that every case message prints at least one line in the whole export also holds. Under `compare_printed`, every compared outcome (`signal`, `no signal`, `not processed`) needs at least one printed line. So asserting `message_id in export_printed` first only adds a clearer failure message. It cannot reject a message that would otherwise pass.
- The marks combine as the plan says. The module's `pytestmark = pytest.mark.slow` adds to the per-test `export` mark, so `-m "not slow"` and the default `addopts` both leave the export tests out, and `-m export` selects them. The plan correctly warns that `-m slow` alone also pulls them in.
- The expected export result (55 compared, 50 pass, five declared misses differing only in their declared fields, 11 skipped) comes from the third "Contact" bullet in spec 0055. That is why the plan expects 8741 and 9274, the two failures in the escalation trace, to pass now that 6.11.1 has landed. If they still fail, the plan says to report the difference and not to change cases, `DECLARED_FIELDS` or `src/`. That stays within the task's authority, as the case-set doc requires.

### Positive Notes
- One shared helper, `_assert_matches_case`, holds the declared-miss rule for both modes instead of copying the 6.11 assertions. The slice test still passes `.get(message_id, [])`, so it compares exactly what it compares today.
- In export mode the test first checks that the message printed a line at all. Otherwise the `.get(..., [])` fallback would show a missing message only as a generic difference in its outcome.
- An unchecked message is skipped without comparing it, and its skip message names the mode, so it is never counted as passed.
- The fixture is module-scoped and reuses the module's `reader` fixture, so under `-m export` the export goes through one engine, once, in original order. That is the mode the case-set doc defines.
- The verification allows enough time for the long export run and requires waiting for it to finish.

PLAN_REVIEW_PASS