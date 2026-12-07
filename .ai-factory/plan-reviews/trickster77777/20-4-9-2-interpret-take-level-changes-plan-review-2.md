## Plan review: 4.9.2 — Interpret take-level changes

**Files reviewed:** `rows/takes.py`, `table.py`, `reading.py`, `profile.py`, `gaps.py`, `tests/test_profile_takes.py` and `tests/profile_oracle.py`. I also checked the Takes table in `docs/workloads/telegram-signals.md`, spec `0026`, the case files, and the `O3`, `O8`, `O13` and `O13a` headings in `owner-answers.md`.

**Risk level:** 🟢 Low

### Context gates
- **Architecture: OK.** The change stays inside the profile package. Its only new imports are `gaps` and `table` from the same package, plus the domain. That fits the rule in ARCHITECTURE.md that a profile imports only the domain, the ports and the standard library.
- **Rules: OK.** `.ai-factory/RULES.md` sets no counter-default rules.
- **Roadmap: OK.** The plan matches contract line 4.9.2 in `.ai-factory/roadmaps/trickster77777.md`, and its `Spec:` is `0026-interpret-take-level-changes.md`. The contract line names only 8757, 8763, 8792, 8793 and 8948. The plan also covers 8702, 8936 and 9111, which the spec's **After → Tests** asks for, so the plan follows the spec.

### What I verified against the code
- **The plan's claims about the code all hold.**
  - `reading._ROWS` already includes `TAKE_ROWS`.
  - `_analyse` already carries the tag (4.9.1).
  - In `compile_wording`, `(` and `)` are separators, and `.` and `-` are matched literally.
  - The `⟨price⟩` slot already takes an optional `$`.
  - `_accept` keeps the longer span.
  - `_ABBREVIATION` protects the point of «см.».
  - The qualifiers `_at_price` and `_at_current_price` only act on a `partial take`.
  - `LEVELS_ON_CHART` exists, and `ShareBase` already holds `"divided take"`.
- **I simulated the plan in memory.** I added the seven rows to `reading._ROWS` in a single process, with no change to the tree.
  - Through `interpret`, 8757, 8763, 8792 and 8793 each give one `take-level change`, and 8948 gives `partial take` then `take-level change`. All five pass `assert_matches`.
  - Through `read`, 8702 gives a level at 103890 and 8936 one at 77690, both with share 1 on `remainder` and no gaps. 9111 gives a level with no price and the levels gap. All three pass `assert_matches` when filtered to partial takes plus take-level changes.
  - `interpret` still returns an `Outcome` for 8702, 8936 and 9111, because their stop lines belong to 4.10. Testing them at the `read` layer is therefore correct.
- **The «(см. скрин)» test can fail for the right reason.**
  - `row.pattern.fullmatch(wording)` succeeds for both docs wordings.
  - With the closing `)` missing, the hand-built negative gives only `['partial take']`. Matching happens line by line, so the trailing separator run has nothing to consume.
  - The positive case gives `partial take` and `take-level change` on `x_l_1`, and `interpret` returns a tuple.
  - The lookup by exact wording in `TAKE_ROWS` fails if a row's wording is shortened.
- **The ruling citations match the case files.**
  - `hype_l_8` and `xrp_l_16` cite O13a, and `rose_l_8` cites O13.
  - `sol_l_24` cites O3.
  - `aero_l_1` and `tia_l_4` cite O8 for the levels on the chart.
  - All four ruling headings exist in `owner-answers.md`.
- **No existing test breaks.** The current tests for 8702, 8936, 8948 and 9111 filter to partial takes. No outcome, cited or expectations test lists these message ids as not processed.

### Critical Issues
None.

### Positive Notes
- The plan takes in both fixes from the earlier plan review. The «(см. скрин)» proof is now a direct pattern check plus a negative case, and the ruling map is corrected.
- Each level states its share explicitly. This keeps the engine from applying the equal split, as the spec's **Contact** notes require.
- The plan separates the two bases, `divided take` and `position`, for the same two halves, and gives each its own comment.

PLAN_REVIEW_PASS