## Plan review: 4.9.2 — Interpret take-level changes

**Verdict:** Approve after two small test-side fixes. The rows part of the plan is correct, and its claims about the code all hold.

### What I checked against the code
- **Rows file and imports.** `rows/takes.py` has the shape the plan describes. `Uncertainty`, `Level`, `ShareBase`, `price` and `Elements` are already imported, and `LEVELS_ON_CHART` exists in `gaps.py`.
- **No changes needed elsewhere.** `reading._ROWS` already includes `TAKE_ROWS`. 4.9.1's carried tag is in place in `_analyse`. `profile.py` needs no change.
- **Wording matching.** In `compile_wording`, `(` and `)` are separators, and `.` and `-` are matched as literal characters. «тейк - ⟨price⟩» matches `тейк - 77690$`, and the `⟨price⟩` slot takes the `$`. The span of «…(см. скрин)» covers the closing bracket, so the take-level change wins over the remark «см. скрин» because `_accept` keeps the longer span.
- **Case files.** The take-level change results for 8702, 8757, 8763, 8792, 8793, 8936, 8948 and 9111 carry no `execution_kind` and no stop. The level shares and bases match the plan. Under the oracle's gap-aware rule, a level with no price is not compared.
- **Simulation.** In a throwaway worktree (now removed; the run's HEAD was not touched) I added the seven rows as the plan specifies:
  - All 283 existing tests pass, including `test_profile_carried_tag`, `test_profile_cited`, `test_profile_oracle` and `test_profile_outcomes`.
  - For 8757, 8763, 8792, 8793 and 8948, `interpret` returns facts that pass `assert_matches`. 8948 returns `partial take` then `take-level change`.
  - For 8702, 8936 and 9111, `read` filtered to partial takes plus take-level changes passes `assert_matches`. `interpret` still returns `not processed` because the stop lines belong to 4.10, so the plan is right to test these at the `read` layer.
  - Both hand-built «(см. скрин)» messages return facts through `interpret`.

### Context gates
- **Architecture (OK):** The change stays inside the profile package (`profiles/traders_team/rows`). It adds no new imports across boundaries.
- **Rules (OK):** `.ai-factory/RULES.md` sets no counter-default rules.
- **Roadmap (OK):** The plan matches line 4.9.2 of `.ai-factory/roadmaps/trickster77777.md` and its spec `0026-interpret-take-level-changes.md`. The plan also adds 8702, 8936 and 9111, which the spec lists under **After → Tests**.

### Critical Issues
None.

### Issues to fix

1. **The hand-built «(см. скрин)» test can't fail for the reason it gives.** The plan says that `interpret` returning facts "shows the bracket and the point are inside the wording's span, with no leftover «скрин)» word". I tried the row with the shorter wording «Последний ТП поднял повыше», without «(см. скрин)». The same hand-built message still returned `['partial take', 'take-level change']` through `interpret`. Two things cover the tail anyway: the listed remark «см. скрин», and `_ABBREVIATION`, which keeps the point of «см.» from ending a clause. So this test does not pin what the spec asks for (the spec's Tests list: "matched with its bracket and its point"). If the row's wording drifted from the docs table, nothing would notice. Replace it with an assertion that fails when the bracket is missing. Either of these works:
   - Look up the row in `TAKE_ROWS` by the exact docs wording, then assert `row.pattern.fullmatch("Последний ТП поднял повыше (см. скрин)")` is not `None`. Do the same for «На остаток поднял тейк повыше (см. скрин)». The lookup fails if the wording was shortened, and `fullmatch` fails if the span stops before `)`.
   - Or add a negative hand-built case with the closing bracket missing, «…поднял повыше (см. скрин». `read` must give no `take-level change` for it. I checked: with the full wording it gives none, and with the shortened wording it would give one.
   
   Keep the plan's positive `read` and `interpret` checks as well. They show the bracketed line matches and is accounted, but they can't be the proof of the span.

2. **Some test comments cite the wrong ruling.** The spec asks that each test cite "the ruling it pins". The plan's first line limits citations to O3, O8, O13 and O13a, but then:
   - **8948** is tagged "O2/O13 order". O2 governs the partial take's share, and O13 is about «выставил 2 равных тейка». Neither governs this take-level change. Its case file cites `### O8 — Prices` for the levels on the chart, which is the levels gap this test checks.
   - **9111** is tagged "O3 scope / O8". O3 here is about БУ and negation scope (stops, which belong to 4.10), and it rests on 8793, not 9111. The 9111 case file cites only O8 for the take-level change.
   - **8763 and 8793** both get O13. That is fine, but O3 is the ruling that rests on 8793, and the 8793 case file cites O3 for both share and levels. Cite O3 (and O13 if you like) on the 8793 test.
   
   Suggested map:
   - 8757 and 8792 → O13a
   - 8763 → O13
   - 8793 → O3 and O13
   - 8702 and 8936 → O8
   - 8948 and 9111 → O8

### Minor notes (non-blocking, no change required)
- The 8763 and 8793 test is described as "the same checks". It needs its own expected tags, `rose_l_8` and `sol_l_24`, parametrized the same way as 8757 and 8792.

### Positive Notes
- The plan relies on facts about the code that it verified, and each one checks out: separators, `_accept` choosing the longer span, the qualifiers only acting on `partial take`, and how `assert_matches` treats gaps. It also correctly decides that no `profile_expectations.py` entries are needed.
- Testing 8702, 8936 and 9111 at the `read` layer is the right boundary, because their stop lines belong to 4.10.
- Building each level with its share stated explicitly (rather than leaving it to the engine's equal split) follows the spec's **Contact** notes.