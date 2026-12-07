## Plan Review Summary

**Files reviewed:** 6 — `src/analyst/profiles/traders_team/reading.py`, `tests/test_profile_takes.py`, task spec `0031-carry-a-lines-tag-to-the-tagless-lines-below-it.md`, the Tag bullet of `0021-interpret-deferred-entries.md`, `docs/workloads/telegram-signals.md` (Reading the table), and the O2 and O22 headings in `reference/telegram-signals/owner-answers.md`.
**Risk level:** 🟢 Low

### Context gates
- **Architecture:** OK. The change stays inside `_analyse` in the profile's reading module. No module boundary moves.
- **Rules:** OK. I found no rule that this plan breaks.
- **Roadmap:** OK. The plan matches the 4.9.1 contract line in `.ai-factory/roadmaps/trickster77777.md` and its task spec 0031. The rule is already written in the docs. Reading the table says a tagless line "takes the tag of the nearest line above it … that opens with a tag and carries more than tags". The 0021 Tag bullet says the same, so "Docs: no" is correct.
- **Previous plan review:** Its one issue was the baseline taken with `git stash`. This plan fixes it: the baseline is recorded before the first edit, or taken from a separate `git worktree` at `bb766b4`, and the stash ban is stated explicitly.

### Checking the plan against the code
I applied the `_analyse` change exactly as planned in a temporary detached `git worktree` at `bb766b4`, then removed the worktree. The run's tree and HEAD were not touched.
- **Gates:** `uv run pytest` gives 275 passed. `uv run pyright` gives 0 errors. `uv run ruff check .` passes. No landed test relies on the old behaviour where a tagless line had no tag.
- **8947:** one `partial take` for `chr_l_5`, share `1/2` on `remainder`. `accounted` is False, so the verdict stays `outside the vocabulary`. ✔
- **9113:** one `partial take` for `xag_l_3`, share `1/3` on `position`. `accounted` is False. ✔
- **8803:** two `pending cancel` facts, `zec_l_10` then `trx_l_9`, and none for `link_l_11`. `accounted` stays True. ✔
- **9119:** `()`. ✔
- **Hand-built cases:**
  - wording above a tagged line: `()` ✔
  - wording above a lone tag line: `()` ✔
  - three lone tag lines, then «закрыл половину»: `()` ✔
  - the optional case with a blank line between the tagged line and the wording: one `partial take` for `btc_l_1`. ✔
- **Plan's notes on the code:** All accurate.
  - The existing `continue` skips the pin line and lone tag lines. Setting `carried` after it therefore gives "opens with a tag and is not a lone tag line" with no new predicate.
  - `_references_of` returns `None` for a `"tag"` row with no tag.
  - The pinned branch keeps `message_tag` and does not read `carried`.
- **Test conventions:** The planned assertions use fields that exist (`Level.share`, `Level.share_base`). The `# O2 — Shares` comment form matches `tests/test_profile_takes.py`. Both ruling headings exist in `owner-answers.md`.

### Critical Issues
None.

### Positive Notes
- Each branch of the plan's `_analyse` change maps one-to-one to a bullet of the spec's After section. Those bullets are: a line's own tag sets the carried tag, a lone tag line is excluded, a pinned message keeps its rule, a tagless line in an unpinned message takes the carried tag, and a line above every tagged line takes none.
- The 8803 and 9119 cases directly pin the Contact risks: a carried `link_l_11` must not become a cancel, and lone tag lines must never set the carried tag.
- Comparing the `interpret` verdict of every export message before and after the change is the right guard for the spec's requirement that verdicts stay the same. Stopping and reporting on any change, instead of adjusting rows, is the right response.

PLAN_REVIEW_PASS