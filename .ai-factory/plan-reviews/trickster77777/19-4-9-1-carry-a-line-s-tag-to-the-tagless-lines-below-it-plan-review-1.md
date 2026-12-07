## Plan Review Summary

**Files reviewed:** `src/analyst/profiles/traders_team/reading.py`, `tests/test_profile_takes.py`, task spec `0031-carry-a-lines-tag-to-the-tagless-lines-below-it.md`, the Tag bullet of `0021-interpret-deferred-entries.md`, `docs/workloads/telegram-signals.md` (Reading the table), `reference/telegram-signals/owner-answers.md`, roadmap line 4.9.1
**Risk level:** 🟢 Low

### Context gates
- **Architecture:** OK. The change stays inside `_analyse` in the profile's reading module. No boundary moves.
- **Rules:** OK. `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap:** OK. The plan matches the contract line for 4.9.1 in `.ai-factory/roadmaps/trickster77777.md` and its task spec 0031. The governing rule is already in the docs (Reading the table, the tag reference: "takes the tag of the nearest line above it … that opens with a tag and carries more than tags"). It is also in the 0021 Tag bullet. So "Docs: no" is correct.

### Checking the plan against the code
I applied the planned `_analyse` change in memory and ran it against the sample export at `bb766b4`. The working tree was not changed.
- **8947:** one `partial take` for `chr_l_5`, with level share `1/2` on base `remainder`. `accounted` = False. ✔
- **9113:** one `partial take` for `xag_l_3`, with share `1/3` on base `position`. `accounted` = False. ✔
- **8803:** two `pending cancel` facts, `zec_l_10` then `trx_l_9`, and none for `link_l_11`. `accounted` still True. ✔
- **9119:** `()`. ✔
- **Hand-built cases:**
  - wording above a tagged line: `()`
  - wording above a lone tag line: `()`
  - three lone tag lines then «закрыл половину»: `()`
  - the optional blank-line case: one take for `btc_l_1`. ✔
- **Export verdicts:** `TradersTeamProfile().interpret` over all 576 export observations gives no verdict change before vs. after. This confirms the Contact section's claim.
- The `# O2 — Shares` comment convention matches `tests/test_profile_takes.py`. Both ruling headings exist in `owner-answers.md`.
- The plan's notes on the current code are accurate: the `continue` skips the pin line and lone tag lines, `_references_of` returns `None` for a `"tag"` row with no tag, and the pinned branch keeps `message_tag`.

### Critical Issues
None.

### Issues
1. **Verification step: don't use `git stash` for the baseline.** The step suggests `git stash` to get the pre-change verdicts. The run's tree has uncommitted changes to tracked files that this task does not own: `.ai-factory/architects/sakshi-lab/01/buffer.md`, `04/address.json` and `04/buffer.md`, which live architect sessions are writing to. A `git stash` / `git stash pop` cycle would temporarily remove those files' changes. If a head writes to them in between, the pop can conflict.
   **Fix:** record the baseline before the first edit to `reading.py`, since the tree is already at `bb766b4` for that file. Alternatively, run the baseline from a separate `git worktree` at `bb766b4`. Either way, the run's tree is never stashed.

### Positive notes
- The plan sets `carried` only after the lone-tag-line `continue`. That correctly gives "opens with a tag and holds more than tags" without a new predicate.
- The pinned branch explicitly does not read `carried`, which keeps the last-lone-tag-line rule unchanged as the spec requires.
- The 8803 case pins the Contact risk directly: the carried `link_l_11` must not become a cancel.
- Diffing the `interpret` verdicts over the whole export before and after the change is the right guard for the spec's "unchanged at the landed rows" requirement.