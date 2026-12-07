Writer: `acb72f464ad6e8761`, relieved 2026-12-07.

# Editor hand snapshot — rescues 5.8 and 5.10, the Phase 5 closure tests, the Phase 6 deepening and its five-item follow-up

Repo `/Users/Shared/sakshi-lab/testlab-sakshi`, branch `product/signal-engine`, HEAD `ba371b2` ("Mark Phases 1 to 5 as one pull request"). I was relieved by the coordinator after the context compacted during the last round. The only modified file in the tree at relief is `.ai-factory/architects/sakshi-lab/03/buffer.md`, which is another head's and which I never touched. Everything I edited in `tests/` and `.ai-factory/` in the earlier rounds is committed (HEAD contains `b895995` 5.10, `9119ae9` Phase 5 closure). I committed nothing. Predecessor: `14-phase-5-decomposition.md` (the Phase 5 decomposition, the contract lines 5.1 to 5.10 as drafted). Snapshot number 15 does not exist in `editor/`; this file takes 16 because the coordinator named it so.

How this snapshot was written, and what the compact cost. The compact removed my working context, not the record. I rebuilt every report below from the transcript `/Users/sakshi-lab/.claude/projects/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/subagents/agent-acb72f464ad6e8761.jsonl` (865 lines; assistant rows 77, 84, 96, 192, 275, 322, 386, 399, 420, 675, 853 hold the reports). Both Phase 6 reports are carried whole from rows 675 and 853. What I lost and could not rebuild: the exact diffs of the spec and plan edits (they live in the files and in the commits), the intermediate script outputs I did not keep (only `ed16/probe/*.jsonl`, `*.out` survive), the exact wording of the coordinators' work-orders (the summary kept their content, not their words), and any reasoning I held that never reached a report or a file. Treat the figures below as recorded at the time of each report; none was re-run after the compact, except the read-only checks of the follow-up round, which I re-ran against the files.

## Where things stand

- Open: nothing is mid-edit. The last order (APPLY-EDIT: this snapshot) is the only one outstanding; the follow-up's five-item answer is already delivered (reproduced whole below).
- The paths in the scratchpad (`/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/`) are session-bound and may be cleared by a reboot. All scripts and outputs named below live under `ed16/` and `ocr/` there. Where a figure matters beyond the session it needs a re-run from the script named beside it.
- What slips first: the Phase 6 counts (they are measurements at HEAD `ba371b2` over one OCR run; the OCR run is not deterministic to the last digit), the scratchpad paths, the `ed16/old/` copy of the pre-5.9.1 source.
- Not resolved by inference, left to the architect: the whole of Phase 6's forks F1 to F12 (below), and for the follow-up the three docs gaps it exposed (add-on on a before-export deal: `none` or absent stop; an entry under an open deal's tag; a bulk exit's reach over a before-export deal).

## Round 1 — rescue 0005 (task 5.8, plan-review exhausted)

Order: APPLY-EDIT per report `/Users/Shared/sakshi-lab/skills/.ai-factory/rescue-reports/testlab-sakshi/0005-5-8-plan-review-exhausted.md`. Three follow-ups in the same thread (rewrite of the plan Context typing bullet; record it in the report).

What the report found: the three plan reviews of 5.8 failed on two causes, both in the pins and not in the plan: the Typing pin ("calls to cv2, numpy and Pillow pass strict pyright") was false under strict pyright, and the test geometry of 0039 left the centre-within-1px check undetermined.

What I did, all under `.ai-factory/` of the testlab repo:
- Spec 0039 (`specs/trickster77777/0039-find-the-price-tags-of-a-chart-image.md`): the Typing pin rewritten as a four-part rule (a cv2 result keeps its inferred `MatLike` and is never annotated `NDArray`; it goes through `np.asarray` or a numpy function such as `np.hypot` before any arithmetic or comparison; only numpy-built arrays are annotated `NDArray`; one `cast` narrows the RapidOCR result). The Drawn images pin states the box as `ImageDraw.rectangle([x, top, x + 69, top + 20])`. The Tests paragraph holds the 640x400 canvas, the single column at x = 500, the centre within 1 px, the original-versus-blurred rule, the background case worded "merges with the background and is not found", and the `# N1 — the OCR provider:` comment opener. Finding boxes step 1 says the blurred image only decides flatness and the fill colour and text share read the original.
- Spec 0040: one Typing line pointing to 0039's Typing pin.
- Plan `plans/trickster77777/32-5-8-find-the-price-tags-of-a-chart-image.md`: `find_boxes` step 2 (`np.hypot`, then `np.asarray` before other arithmetic), the Gates pyright bullet (remedy for an Unknown-type error from arithmetic on a cv2 result), and later the Context typing bullet (rewritten to the four-part rule).
- Rollback: the three plan reviews deleted by `rm -f --`; the sidecar `.json` set to `step: "planned:1"` (it held no `implementer` or `escalation`; 2-space indent kept).
- Report 0005 got a `## 2026-12-07` section; after the Context bullet edit I amended it to name the plan's three changed places.

Method of the typing verification: a throwaway strict-pyright probe, not run against `src/`. `ed16/ok/probe_ok.py` with `ed16/ok/pyrightconfig.json` (strict, pointing at the repo `.venv`) uses `cv2.medianBlur`, `cv2.Sobel` with `np.hypot`, a comparison mask, `findContours`/`drawContours`, `morphologyEx`, `connectedComponentsWithStats`, `np.asarray` before arithmetic and one `cast(RapidOCROutput, ...)`; `uv run pyright -p` gave 0 errors. The negative control `ed16/bad/probe_bad.py` gave 2 errors (the `MatLike` assignability and the partly-Unknown argument), the ones the reviews described.

Judgment calls I flagged: the 640x400 canvas and x = 500 went into 0039's Tests paragraph, not the shared Drawn images pin (0040's tests have two axis columns and other geometry; only the inclusive-end rectangle form is shared); the "original, not blurred" rule went into Finding boxes step 1; I left `cv2.typing.MatLike` out as an annotation form because the report did not name it and my probe did not test it. I flagged the stale Context bullet and the coordinator ordered it fixed.

## Round 2 — the stack measurement (REPORT-ONLY pair behind rescue 0006)

Context: the 5.10 plan review's Critical issue 2 said the real reader would not confirm the stacked case tags 8720 (purple 0.20220) and 8779 (cyan 706.70). Two reports followed; both are carried below in the form I sent them (the second is the candidate-fix measurement).

### Report A — why the real reader leaves 8720 and 8779 unconfirmed (row 192)

The real reader leaves each of the two tags unconfirmed for a geometry reason: the boxes it finds are a little smaller than the ones the spike measured, so the stack rule no longer fires. 8779 is a gap problem alone. 8720 has a second cause, the allowance, so loosening the gap rule alone would not fix it.

I wrote nothing outside `ed16/`, and there are no tracked changes in the repo. My scripts are in `ed16/probe/`: `detail.py`, `profile.py`, `all26.py`, `all26.out`, `gaps.py`, `sim.py` and `real.py`. They rebuild the reader's steps (boxes, columns, ticks, fit, stack allowances) from the repo's own functions and the OCR engine. `real.py` ran `RapidOcrChartReader.read` itself on the two photos and agrees with them: the same tags come out unconfirmed.

**8720** (`photos/photo_5773@19-01-2026_17-27-42.jpg`)
- **Boxes found:**

  | Tag | Top | Height | Text |
  |---|---|---|---|
  | green | 55 | 19 | 0.27730 |
  | current-price green | 213 | 34 | 0.20222 |
  | purple | 251 | 20 | 0.20220 |
  | red | 372 | 20 | 0.12699 |

- **Stack grouping:** the gap between the current-price box and the purple box is 251 − (213 + 34) = 4. The stack rule allows at most 3, so no stack forms and the purple tag's allowance is 0.
- **Fit:** it is linear with 6 ticks, all inliers, slope −2100.82 and offset 646.85. The ticks are 0.30, 0.26, 0.24, 0.22, 0.16 and 0.14, with residuals up to 0.17 px.
- **Residual:** the purple tag sits at y = 261.0 and the fit puts 0.20220 at y = 222.06, a deviation of −38.94 against a tolerance of 4.
- **What the spike had:** its boxes were current-price top 212, height 36, and purple top 250, height 19. That gives gap 2, a stack of two, a purple deviation of −37.08 and a tolerance of 4 + 36 = 40, so it confirmed the tag.
- **Pixel check:** the true boxes touch, with the current-price box on rows 212–247 and the purple box from about 249 to 269. The real finder's boxes are about 1 px smaller on the inside, which opens the gap.
- **Even with a stack, the tag stays unconfirmed:** I simulated stack gaps up to 4 and 5. The allowance becomes 34, the tolerance 38, and 38.94 still exceeds it. The spike's 40 against 37.08 passed because its current-price box was 2 px taller (36 against 34) and its purple centre was 1.5 px higher (259.5 against 261.0).
- **Not case-cited:** the current-price tag 0.20222 is also unconfirmed, at −7.98. The reader uses the box centre, y = 230.0, but the price is on the first line of a two-line box. The spike used top + 0.27 × height = 221.7.

**8779** (`photos/photo_5825@31-01-2026_23-06-07.jpg`)
- **Boxes found:**

  | Tag | Top | Height |
  |---|---|---|
  | purple | 99 | 34 |
  | current-price salmon | 363 | 66 |
  | red | 498 | 32 |
  | cyan 706.70 | 534 | 34 |
  | cyan 510.80 | 841 | 35 |

- **Stack grouping:** the red-to-cyan gap is 534 − (498 + 32) = 4, so again no stack and an allowance of 0. The spike had red top 498, height 33 and cyan top 533, height 33, gap 2, a stack with allowance 33, tolerance 37 and deviation −21.93.
- **Fit:** it is linear with 9 ticks, all inliers, slope −1.69 and offset 1721.56, with residuals up to 1.08 px. The cyan tag is at y = 551.0 and the fit puts 706.70 at 527.2, a deviation of −23.76.
- **A gap of 4 would be enough here:** the allowance becomes 32, the tolerance 36, and 23.76 passes. The current-price salmon tag 793.85 is also unconfirmed (−16.05), for the same two-line reason.

**The divergence:**
- **Geometry:** the spike's boxes came from per-colour masks and include the edge pixels. The real finder's flat region leaves out the edge gradient, and its boxes are inset by about 1 px on each side.
- **Gap:** abutting boxes that were 1 to 2 px apart in the spike are 3 to 4 px apart in the real finder. The threshold of 3 sits on that edge.
- **Gaps on the case images:**
  - Gap 1 in the spike became 3 in the real finder, and stays a stack, in 8701, 8719, 8722, 8757, 8793 and 8936.
  - Gap 2 became 4, and no stack forms, in 8720, 8779 and 9227.
  - 8753 and 8884 keep gap 2, and 8808 went from 2 to 3.
- **8720 only:** the shrunken boxes also make the allowance smaller, so loosening the gap rule is not enough.
- **Not the cause:** the tick set (8720 reads 6 ticks against the spike's 7) and the fit move the predicted y by 0.36 px, and the 4 px tolerance is not the issue.
- **Spike script, for the record:** `mark_stacks` in `chartread.py` uses the same gap-3 rule on its colour boxes, and its tolerance is the other tags' heights plus 4, as in `axis.py`.

**All 26 selected images:** a case-cited price is one on a level or stop the case's authority marks as a curator chart reading, skipping cancelled entries. Three messages leave a cited tag unconfirmed:

| Message | Tag | Why |
|---|---|---|
| 8720 | purple 0.20220 | as above |
| 8779 | cyan 706.70 | as above |
| 8763 | green 0.02449 and green 0.02287 | the fit is `None` with 3 ticks; this is the 8763 entry in `CHART_GAPS` |

Every other cited price is on an axis and confirmed, and none is missing. The two reader failures that matter for 5.10 are 8720 and 8779. 8763 is already declared as a gap.

**Unconfirmed but not case-cited:**
- Current-price tags with two-line boxes: 8700, 8948, 8779, 9227, 8742, 8768, 8804, 8720, 8749, 8790, 8748, 8769, 9111 and 8792, with deviations of −8 to −17 px.
- In 9227 the cyan tag 706.70 under the red 715.10 is also unconfirmed (−15.49, allowance 0, same gap of 4). The case cites only the red stop, so it is not blocking.
- 8763 also has the 0.02046, 0.01871 and 0.01299 tags unconfirmed, for the same no-fit reason.

### Report B — the candidate fix measured (row 275)

The candidate rule confirms both stacked case tags: 8720's purple 0.20220 with a margin of 1.06 px and 8779's cyan 706.70 with a margin of 14.24 px. It loses no tag anywhere. On the whole export it moves 38 tags from doubtful to confirmed, and none of them reads differently from the spike. Only one of the spike's seven real misreads shows up in the real reader, and that one stays unconfirmed.

I wrote nothing outside `ed16/` and made no tracked change in the repo. The scripts are `ed16/probe/run_export.py`, `analyse.py`, `partners.py` and `cls.py`. Their outputs are `export.jsonl` (one line per image, from running the real reader's steps), `analyse.out` and `newly.json`.

**The rule as measured.** Each box is grown to top − 1 and height + 2. A stack still forms at gap ≤ 3 and the tolerance is still 4 + allowance, but the gap and the summed heights of the other boxes both use the grown boxes. In effect the real gap must be ≤ 5, and each other box adds 2 px to the allowance. The tag's y stays the found box's centre.

**26 selected images** (margin = tolerance − |deviation|, current rule / fix):

| Tag | Current | Fix | Deviation | Tolerance | Margin |
|---|---|---|---|---|---|
| 8720 purple 0.20220 | doubtful | confirmed | −38.94 | 4 / 40 | −34.94 / **1.06** |
| 8779 cyan 706.70 | doubtful | confirmed | −23.76 | 4 / 38 | −19.76 / **14.24** |
| 9227 cyan 706.70 (not case-cited) | doubtful | confirmed | −15.49 | 4 / 39 | −19.49 / 23.51 |
| 9227 red 715.10 | confirmed | confirmed | −0.56 | 4 / 38 | 3.44 / 37.44 |

- **Cited tags still unconfirmed:** only 8763's green 0.02449 and 0.02287, which have no fit (3 ticks) and are already in `CHART_GAPS`.
- **Every other cited tag** is confirmed under both rules, and none is missing from the axis tags.
- **Stacked cited tags** gain 2 to 3 px of margin, because each tag's allowance grows by 2 per other box. For example, 8722 0.17370 goes from 0.70 to 2.70, 8833 2,045.00 from 0.80 to 2.80, and 8753 0.16770 from 3.57 to 5.57.
- **Smallest margin among confirmed cited tags under the fix:** 0.748 px, for 8936's 64,330.0. It is an isolated tag at −3.25 deviation, so the fix does not touch it.
- **Smallest among stacked cited tags under the fix:** 1.06 px, for 8720.
- **Smallest under the current rule:** 0.70 px, for 8722's 0.17370.

**Whole export:** all 466 chart images ran with no errors, and 1761 tags stand on an axis column.

| | Confirmed | Doubtful |
|---|---|---|
| Current reader | 1419 | 342 |
| With the fix | 1457 | 304 |

- **What the doubtful ones are:** under the fix, 9 have no fit, 1 does not parse, and 294 are beyond tolerance. None of those 294 has an allowance, so no stacked tag remains doubtful.
- **Who gains an allowance:** 45 tags go from allowance 0 to more than 0. 38 of them become confirmed, and the other 7 were already confirmed isolated tags, such as 9227's red 715.10.
- **Lost:** no tag loses its confirmation.
- **The 294 still doubtful:** 284 are within 20 px of the fit, and 198 of them are boxes at least 50 px high, the two-line current-price boxes with y at the centre. One is beyond 100 px.

**The spike's 7 real misreads.** The real reader reproduces only one of them:
- 6152's `00.666` (true 999.00) has a deviation of about 1097 px and stays unconfirmed under both rules.
- The other six are read correctly by the real reader, so the check cannot be run on them. They read 0.3997, 0.3939, 0.0899, 0.4829, 0.20100 and 0.30177, and they are confirmed under both rules with no change.
- The spike's stack-aware doubtful 5961 purple "0.5590" is read as 0.3590 and is confirmed under the current rule already.

**The 38 newly confirmed tags:**
- Every one has the same text as the spike's tag at the same box, so none disagrees with the spike's read.
- The spike's stack-aware rule also confirmed all 38.
- 19 are current-price tags (11 salmon, 8 green), confirmed through a stack allowance rather than a good y.
- The other 19 are 12 purple, 4 green and 3 cyan. 14 of these have a stack partner whose price differs by at most 0.3% from the tag's, and the stack partners of the rest differ by 1% to 12%.
- The tightest margins among the 38 are 8720's 0.20220 at 1.06 px, 6066's 1.615 at 1.51, 6022's 3.604 at 1.78, 6120's 0.4595 at 2.42, 6171's 0.001590 at 3.45 and 5865's 0.1731 at 3.89.
- Beyond the equal text and equal spike status, I found no sign of a misread among them. Two things would make a wrong digit pass:
  - The allowance reaches 55 to 73 px in stacks of three or more, for example 6147's cyan 706.70 at tolerance 75.
  - 12 of the 19 non-current-price tags have a current-price partner within a few thousandths of their own price, so a last-digit error would pass the same way it does for isolated tags.

### The method, in one place

- The real finder's steps were rebuilt from the repo's own functions (`find_boxes`, `new_engine`, `read_tag_text`, `axis` helpers) so a figure is the reader's, not the spike's. `ed16/probe/detail.py` prints boxes, stacks, ticks, fit and residuals for named photos; `real.py` runs `RapidOcrChartReader.read` itself on 8720 and 8779 and agrees; `profile.py` prints raw pixel rows (to see where the true box edges lie: 8720's current-price box rows 212-247, the purple box from about 249); `sim.py` simulates stack gaps up to 4 and 5 on the found boxes; `gaps.py` compares consecutive-box gaps (<= 8 px) of the real finder against the spike's class pass (`ocr/c2.json`; the first run used `run2.json`, which lacks `top`, a KeyError that I fixed by switching the file); `all26.py` runs the reader over the 26 selected case images and lists case-cited tags that are unconfirmed or missing (a case-cited price is one on a level or stop whose authority is a curator chart reading, cancelled entries skipped); `run_export.py <out>` runs the same steps over every distinct chart photo of the export (466 images, no errors, 1761 axis tags) and writes `export.jsonl`, one line per image with every axis tag; `analyse.py` applies a candidate stack rule to those lines and compares with the spike (`ocr/all2.jsonl`) and writes `analyse.out` and `newly.json`; `partners.py` lists each newly confirmed tag's stack partners and their price difference; `cls.py` classifies the 38 against the spike.
- The candidate rule as measured: grow each box to `top - 1` and `height + 2`, stack at grown gap <= 3, tolerance 4 + the other boxes' grown heights, tag y stays the found box's centre. In effect real gap <= 5 and +2 px allowance per other box. The inset is one pixel because the finder's blur and opening shrink a box by about 1 px each side (`BOX_INSET = 1`).
- Spike reference, in the session scratchpad `ocr/`: `chartread.py` (`mark_stacks`, the same gap-3 rule on colour boxes), `all2.jsonl` (the spike's per-image tags), `c2.json`, `evaluate.py`, `stale.py`. The spike's seven real misreads are in `12-ocr-spike.md`.
- Pre-5.9.1 code for comparisons: `ed16/old/` (scratch copy of the tree with `axis.py` and `tags.py` from commit 43b3397, `ed16/old/measure.py` draws two boxes at tops 360 and `top_b` and prints allowances). First run of it used `python -I`, which ignores `PYTHONPATH` and so ran the repo's code; rerun without `-I` gave the old-rule numbers.

Figures to remember (full tables in the reports above): 8720 purple margin under the fix 1.06 px (deviation -38.94, tolerance 40), 8779 cyan 14.24 px; whole export 1419 confirmed / 342 doubtful today, 1457 / 304 with the fix; 38 newly confirmed, none lost, none reads differently from the spike; smallest margin among confirmed case-cited tags under the fix 0.748 px (8936's 64,330.0, isolated); current rule's smallest 0.70 px (8722's 0.17370). Honest limit: 12 of the 19 non-current-price newly confirmed tags have a current-price partner within a few thousandths of their own price, so a wrong last digit would pass like it does for isolated tags; the allowance reaches 55-73 px in stacks of 3+ (6147's cyan 706.70 at tolerance 75).

## Round 3 — rescue 0006 (task 5.10, plan reviewer escalated)

Order: APPLY-EDIT per `/Users/Shared/sakshi-lab/skills/.ai-factory/rescue-reports/testlab-sakshi/0006-5-10-plan-reviewer-escalated.md`, plus two folded add-ons (the `BOX_INSET` constant; the reworded stale-comment line).

The root cause the repair names: 5.10 cannot pass because the reader does not confirm the two stacked case tags; the reader's stack rule measures stacks on the found (inset) extent and not on the drawn one. A new task 5.9.1 fixes the reader first.

What I did (all `.ai-factory/` of the testlab repo; anchors):
- Spec 0041 (`specs/trickster77777/0041-check-the-chart-fill-on-the-case-images.md`): Now names 0042 as landed; the Fill check bullet is Decision A's single widened "filled" definition; the slow-case sentence says "filled as the Fill check defines"; the Contact replay bullet says the real reader confirms 8720's and 8779's stacked tags only once 0042 lands, so 5.10 depends on 5.9.1.
- New spec 0042 (`specs/trickster77777/0042-measure-a-stack-on-the-drawn-extent-of-its-boxes.md`), in 0040's style (Now, After, Contact, Rulings, Typing line, Tests): `BOX_INSET = 1` public in `tags.py` beside `find_boxes`, imported by `axis.py` (no literal 1 in `stack_allowances`); each found box grows to top - `BOX_INSET` and height + 2 x `BOX_INSET`; gap limit 3, tolerance 4 and y at the found box's centre unchanged; docstring update stated; two tests in `tests/test_ocr_reader.py` (touching drawn boxes form a stack and each is allowed 21; boxes drawn 6 px apart form none), each comment opening `# N1 — the OCR provider:`; Contact carries the `BOX_INSET` reason (a kernel change moves the inset and the stack rule follows), the export figures, the scripts `run_export.py` and `analyse.py` and the 73 px allowance note; the added line rewording the comment of 0040's `test_stacked_tag_is_allowed_its_neighbour_height` to state the rule on the drawn extent (no longer "measured pixels").
- Roadmap `.ai-factory/roadmaps/trickster77777.md`: task 5.9.1 inserted between 5.9 and 5.10 (~650 characters, names `axis.py` and `tags.py`, ends with the 0042 `Spec:` tag); 5.10 line unchanged.
- Full reset of 5.10 by `rm -f --`: the plan `.md`, its `.json` sidecar and `plan-reviews/trickster77777/34-5-10-check-the-chart-fill-on-the-case-images-plan-review-1.md`.
- Report 0006 got a `## 2026-12-07` section (applied, rollback state, deleted/kept).

Judgment calls flagged: no separate axis test file exists, so the two tests are named in `tests/test_ocr_reader.py`; the order said 0039's tests pin the 1 px inset, but 0039 pins only the centre within 1 px of the drawn centre, so 0042's Now states the inset as a property of the finder's blur and opening and cites 0039 only for the centre; the Contact names `ed16/probe/` as the method and says it is session-bound. Flag (later closed by the folded order): the existing test's comment said "measured pixels".

## Round 4 — the Phase 5 closure tests

Two APPLY-EDITs at HEAD `b895995`; both landed in the Phase 5 closure commit.

1. Qualifier-line tests in `tests/test_profile_entries.py` (the only file changed). Both run through `PROFILE.interpret(obs, evidence)` with hand-built evidence, shared helpers imported from `test_profile_chart_colours` (`GREEN`, `PURPLE`, `RED`, `chart`, `entry`, `tag`), module constant `QUALIFIER_CHART = chart(tag(PURPLE, "0.006244"), tag(GREEN, "0.008815"), tag(RED, "0.003720"))`. `test_qualifier_line_acts_on_the_row_before_it` asserts `fact.levels == (entry("0.006244"),)` (no take), `fact.stop == FactStop("triggered", Decimal("0.003720"))` and `fact.gaps == ()`; it keeps its `# O3 — БУ and negation scope` comment. `test_qualifier_line_before_any_row_acts_on_nothing` asserts `Level("take", Decimal("0.008815"), None, None) in fact.levels`. Results at HEAD: 42 passed. Mutation check: with `_without_take` in `announcements.py` returning its elements unchanged, the row-before test fails (1 failed, 41 passed, extra take level 0.008815); I restored the file from `ed16/announcements.py.bak` and `git status` showed no `src/` diff.
2. Report-only part of the same order: does the existing `test_stacked_tag_is_allowed_its_neighbour_height` fail on the pre-5.9.1 code? No. Its boxes are drawn at tops 360 and 382 (drawn gap 1); found boxes `(361, 19)` and `(383, 19)` have a found gap of 3, a stack under the old rule too (allowance 19; displacement 21 < tolerance 23). Old and new rules differ only at found gap 4 or 5 (drawn gap 2 or 3): tops 360/383 and 360/384 fail old and pass new; 360/385 forms no stack under either. So that test does not discriminate.
3. Follow-up order: add `test_boxes_drawn_two_rows_apart_form_a_stack_on_their_drawn_extent` to `tests/test_ocr_reader.py`, right after the touching-boxes test and before the six-pixels-apart test: lime box at top 100, muted-green at top 123, real `find_boxes`, asserts two boxes and `stack_allowances(found).values() == [HEIGHT, HEIGHT]` (21 each), same helpers and `# N1 — the OCR provider:` comment. On `ed16/old/` it fails with `[0, 0] == [21, 21]` (and the touching-boxes test fails there too: `[19, 19]`); at HEAD three tests pass. Gates after: `uv run pyright` 0 errors, `uv run ruff check .` clean, `uv run pytest -m "not slow"` 569 passed, 26 deselected (568 before the new test).
4. PR marker (APPLY-EDIT, roadmap only): `---PR---` and a two-sentence description placed under Phase 5's last task, above `---STOP---`, blank lines per the builder skill's "Pull requests" section; merge facts (pull request number, target, date) left unwritten. Text: "Phases 1 to 5 go out together because they build the offline signal engine from the saved export: observations read, the deal engine, the first channel's text and its chart evidence, each checked against the case set. Phase 6 then joins them into the local message-to-result path."

## Round 5 — the Phase 6 deepening (REPORT-ONLY, `roadmap-outline-deep` run as analysis)

Order: read and run `/Users/Shared/sakshi-lab/skills/src/skills/roadmap-outline-deep/SKILL.md` as analysis on Phase 6 at HEAD `ba371b2`; the phase note is `.ai-factory/specs/trickster77777/06-complete-the-local-message-to-result-path.md` (Gate, Problem today, Contracts, Carried points, owner words O25 and O27). Write nothing; scratch scripts only.

### What the probe scripts compute (all in `ed16/probe/`; outputs beside them)

- `compose.py` — the scratch composition of Phases 2-5 at HEAD: `SavedExportReader` -> `RapidOcrChartReader` (photo observations) -> `TradersTeamProfile.interpret(observation, evidence)` -> one `DealEngine.step(facts)` over the whole export in original order. Writes `compose.jsonl`, one line per observation: id, evidence (tags with colour, text, y, axis, confirmed), facts, results/outcomes in plain form, `engine_error` when the engine raised (the line keeps going). Whole run: 576 observations, 470 photo observations over 466 distinct photos, OCR 698 s.
- `slices.py` — per-case replay: a fresh engine per case file over exactly the case's messages, evidence taken from `compose.jsonl`. Writes `slices.jsonl`.
- `compare.py` — compares `compose.jsonl` (or `slices.jsonl`) with the case set on action class, deal, levels, execution kind, stop, size and uncertainty elements; numbers by value, shares as exact fractions; wire support is not compared (the engine's `Result` has none). Counts: 51/60 case messages and 31/39 files whole; 50/60 and 30/39 slices.
- `wire.py` — derives, from the case set alone, the wire-support content rule (limit -> limit orders; triggered stop -> candle-close stop; stop none -> deal without a stop; size > 1 -> size override; breakeven suppression; limit with more than one entry or placed-entry level -> single price slot) and checks it against all 78 expected results: 77 of 78 match, the exception 8779. Cause counts: limit orders 18, candle-close stop 16, size override 8, single price slot 5, deal without a stop 3, breakeven suppression 2 (28 non-empty, 50 empty).
- `chain.py <tag...>` — prints, for a deal tag, every message whose text carries it and its direct replies, with the whole-run result of each. `chains.py` — measures not-processed chains: of 576 observations, 164 are "outside the vocabulary" and 119 of those carry a tag or pin header; 125 of 190 tags have such a message; 26 tags have results after it (46 later messages); 17 tags have their first message not processed.
- `ledger.py` — replays the whole run's evidence through a fresh engine and prints ledger states (used for the 8-message mixed-result and stop-out chain checks). `show.py` — prints, per message id, whole result, slice result and the case's expectation side by side.
- Stack-measurement scripts of Round 2 (`run_export.py`, `analyse.py`, `partners.py`, `cls.py`, `detail.py`, `real.py`, `profile.py`, `sim.py`, `gaps.py`, `all26.py`) belong to Round 2; they are not Phase 6 scripts.
- Follow-up round reads were made with inline Python, not saved: the case JSON of 8779, 8804, 9001, 9025, 9227, 8706 and `dusk_l_4`; the export HTML for the eight repost messages and 8712, 8779, 9001, 9025, 9190, 9227; `compose.jsonl` for the whole-run results.

### The Phase 6 report, whole (row 675)

Phase 6's composed path runs end to end at HEAD ba371b2, but several pieces are missing and the case set exposes divergences on 9 of 60 case messages. I wrote nothing except scripts and outputs under `ed16/`. Counts below are measurements from those runs and are order-of-magnitude.

#### 1. What diverges now between docs and code

1. **Nothing is composed.**
   - ARCHITECTURE "Folder Structure" names `app/`, `adapters/output/` and `adapters/cli/`; none exists, and there is no `__main__` and no `[project.scripts]` in `pyproject.toml`.
   - `ports/__init__.py` exports only `ChannelProfileProtocol` and `SourceObservationProtocol`. `ChartEvidenceProtocol` (ARCHITECTURE "What varies") is not declared. `RapidOcrChartReader.read(Photo) -> ChartEvidence | None` has the right shape. It returns `None` only for a file Pillow cannot decode and raises `FileNotFoundError` for a missing file.
   - `AnalystSettings` holds only `source_mode` and `channel_id`. The docs say the export's location is a constructor argument, so it is not a setting.
2. **Observation kinds.**
   - Docs "Observations" (Kinds): a message, an edit or a delete.
   - Code, `domain/channel/observations.py`: `Observation = MessageObservation`, a plain alias with no edit or delete type.
   - `ReasonCategory` already holds `edit` and `delete`.
   - `Outcome` has one `message_id` and a required tz-aware `time`. The docs' delete "names the deleted message or messages and carries its own event time when known", and an edit carries "its own event time", with no id of its own stated.
3. **Wire support has no home in code.**
   - Docs "Result contract" (Marks) and "Contract readiness" name six causes. `Result` in `domain/signals/results.py` has no wire-support field.
   - `tests/profile_oracle.py`, in `_read_message`, states "Not read: a fact carries no wire support, and `unchecked` marks the message".
   - All 78 case results carry `marks.wire_support`: 50 empty and 28 non-empty. Counts by cause: limit orders 18, candle-close stop 16, size override 8, single price slot 5, deal without a stop 3, breakeven suppression 2.
   - A content rule in the output adapter reproduces 77 of the 78 expected sets. The rules are:
     - `execution_kind == limit` gives limit orders;
     - `stop.kind == triggered` gives candle-close stop;
     - `stop.kind == none` gives deal without a stop;
     - `size > 1` gives size override;
     - `action_class == breakeven suppression` gives breakeven suppression;
     - limit with more than one `entry` or `placed entry` level gives single price slot.
   - The one exception is 8779's add-on, whose stop is `none` but whose expected set lacks `deal without a stop`. Its sibling 8804 (an add-on, stop `none`) has the cause. No doc states the cause-to-content rule.
4. **Profile selection.**
   - Docs: the profile is "selected by configured channel identity".
   - Code: `channel_id` is `int | None`, with `None` by default in export mode. The export reader then sets `source` to the channel title, "Traders team by Mozart". No registry maps an identity to a profile, and the repo does not hold the channel's numeric id.
5. **The phase note against the case-set doc.** The note says each expected element "with its authority" is checked. The case-set doc (What a case records) says authorities are explaining fields "never compared".
6. **Carried points.** Both are open; they are measured in section 3.

#### 2. Does the code have the shape for one change?

**Pieces that exist:**
- The saved-export reader, the first profile, `DealEngine.step(facts) -> tuple[Result | Outcome, ...]`, and the OCR reader.
- Phase 3's per-message handling of one message's facts, and an `Outcome` for `unresolved deal`.
- The reader returns a tuple, but the port is `Iterable[Observation]`, so a per-observation loop fits.

**Pieces the phase must add:** the chart-evidence port, the flow, the output adapter, the CLI, composition with profile selection, edit/delete observation types, and a result oracle.

**Preparation with unchanged behaviour:** `Observation` becomes a union of message, edit and delete, so the flow's one kind-test can be exhaustive. This is knowable in advance, but the edit and delete shapes depend on fork F3 below.

**Oracle extension in tests:** `CaseResult` in `profile_oracle.py` lacks wire support and the `unchecked` marker, and the oracle compares facts, not results.

**Question for the architect:** ARCHITECTURE "Dependency Rules" does not say whether `adapters/cli` may import `app`.

#### 3. Forks the docs leave open, with measurements

- **F1 — Wire-support rule.** Settle the 8779 inconsistency first (case or docs). Then add a team-decision sentence beside Contract readiness giving the cause for each kind of result content. Applied to the engine's own output, the rule differs from the case set only at 8779 and at messages that already fail for other reasons: 8768, 8774 and 8833 (known chart gaps), and 9090 and 9274 (the stop-out breakeven fork, F8).
- **F2 — Printed form.** Nothing is specified. The acceptance reads "the printed result", so the form must keep decimals as text, shares as exact fractions, `deals` for bulk results, the outcome reason, redundant close and wire support.
  - A single message can yield a `Result` and an `Outcome` together: 8 messages in the whole run do (the one partial take with `unresolved deal` pattern; see F6).
  - JSON lines versus an array is open.
- **F3 — Edit and delete shapes and outcome identity.** Which `message_id` the outcome names, since a delete names several; what `time` it carries when the delete's time is unknown; and one outcome per observation versus per deleted id.
- **F4 — Profile selection key when export mode has no channel identity.** Options: a default, a flag, or the title.
- **F5 — Eager evidence.**
  - Measured on the whole export: 470 photo observations over 466 distinct photos, 698 s of OCR (about 1.5 s each), and all photos were read (none returned `None`).
  - 98 of the 470 give only an outcome, so about 21% of that OCR time serves messages the profile does not read.
  - The case messages hold 34 photos, about 50 s.
- **F6 — Engine failure in the flow.**
  - **Crashes:** four export messages raise `NotImplementedError("level role 'take' is not handled on an add-on")` in `engine._add_on`: 8866, 8897, 8910 and 9009. Each is an immediate duplicate repost of an announcement (8865/8866, 8896/8897, 8909/8910, 9008/9009). An entry under an open deal's tag goes through the add-on path, and the chart-filled entry carries a take level. No case holds one. Docs "Deal meaning" states the add-on rule and the closed-tag rule but not an entry under an open deal's tag. A flow that lets this propagate stops the CLI at 8866.
  - **No reason category fits:** the closed `ReasonCategory` has none for a crash, so converting the error into an outcome is not available either.
  - **Mixed results:** 8 whole-run messages (9003, 9054, 9055, 9063, 9071, 9084, 9204 and 9227) each yield a redundant-close partial take followed by `unresolved deal` for their stop fact. In all 8, an earlier bulk statement (9001 or 9025) had closed the deal.
  - **Redundant closes:** 11 results in the whole run carry the `redundant close` mark, which no case expects.
- **F7 — Acceptance mode.** Whole export versus each case's own message list. The case-set doc says each case lists "every earlier message the deal's context needs". The two modes differ (section 4).
- **F8 — Stop-out at breakeven.** Cases 9274 and 9090 expect a stop of kind `breakeven`.
  - **What the engine gives:** it reads the stop from the ledger. The whole run reports `triggered` with the announced level, because the ledger missed the take: 9274's chain has only a take-level change, and 9077's «Стоп в БУ» is not processed. A slice run gives `none` plus a stop uncertainty.
  - **Docs:** "Deal meaning" (Stops) says a position that «вышла в ноль» was stopped out at БУ (O15). Phase 3's rule for the stop-out's stop is the ledger. Neither profile fact states a stop.
- **F9 — Cancel with unknown pendings.** Case 8706 expects no uncertainty on `levels`, but docs "Tags with no open deal" mark `levels` uncertain for a cancel with no known pendings. The slice mode also hits 8716 and 8803 for the same reason. The whole run passes those two.
- **F10 — Declared misses.** The acceptance needs a declared set, like 5.10's `CHART_GAPS`.
  - The five messages are 8763, 8768, 8774, 8833 and 8936.
  - The note names only 8936's `market` kind as not met; the other four are silent.
  - Unchecked messages: 11 in the set, and all 11 match the composed output in both modes, so skipping or reporting them is open.
- **F11 — Carried 1: after a not-processed message in a deal's chain.**
  - **Measurements:** 164 of 576 observations are not processed as outside the vocabulary. 119 carry a tag or pin header, so they sit in a deal's chain. 125 of 190 tags have such a message (many through bulk lists such as 8712). 26 tags have results after it (46 later messages). 17 tags have their first message not processed. Concrete harm: the ada_l_18 and dusk_l_7 stop-outs of F8.
  - **Forks:**
    - Mark later results. This needs a new element or mark, because none of the closed six fits "history incomplete". It also needs an `Outcome` deal reference, which the profile would have to supply, since `Outcome` carries none today. Cases 9274 and 9090, which expect no marks, would also change.
    - State the limit in the docs, as with stale lines.
    - Widen the vocabulary, which is outside this phase.
- **F12 — Carried 2: stale chart level.**
  - The docs measured 6 of 513 confirmed tags repeating an earlier tag (0.9%), none stale by eye.
  - In the composed run, 1 of 162 filled entry results repeats an earlier deal's entry level (message 9146, 1.615, repeating near_l_6 from 9089).
  - A fact carries no provenance, so the engine cannot tell chart-filled levels from stated ones, and the profile holds no deal state.
  - Options: state the limit; add provenance to a level; or give the profile deal state, which breaks the profile's statelessness.

#### 4. The local acceptance in concrete terms

Scripts are in `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/ed16/probe/`. They are:
- `compose.py`, the scratch composition;
- `slices.py`, the per-case replay;
- `compare.py`, the comparison;
- `wire.py`, the wire-support check;
- `chains.py`.

Their outputs are `compose.jsonl` and `slices.jsonl`. The comparison covers the action class, deal, levels, execution kind, stop, size and uncertainty elements. Wire support is not in the engine's `Result`; its status is under F1.

| Composed mode | Case messages passing (of 60) | Case files fully passing (of 39) |
|---|---|---|
| Whole export, one engine | 51 | 31 |
| Each case's own messages, fresh engine | 50 | 30 |

**Failing messages, with what each needs:**

| Message | Mode | What it needs |
|---|---|---|
| 8763 | both | A declared gap: the axis reads 3 ticks, so no fit. |
| 8768, 8774 | both | A declared gap: the text names no colour and the chart holds cyan, so the placed-entry levels are missing. |
| 8833 | both | A declared gap: several charts in one image. |
| 8936 | both | A declared gap: the `market` kind is not met. |
| 9274, 9090 | both | A ruling on the breakeven stop-out (F8). |
| 8706 | both | A ruling on the cancel-with-unknown-pendings uncertainty (F9). |
| 9227 | whole only | Bulk exits 9001 and 9025 close bnb_l_19 before the case's own context. |
| 8716, 8803 | slice only | A ruling on the cancel-with-unknown-pendings uncertainty (F9). |

**Open at HEAD, but not in the case set:** the 4 engine crashes, the 8 mixed-result messages, and the 11 redundant closes of F6.

### The forks F1 to F12, as an index (the full wording is in the report above)

- F1 wire-support rule (no home in code; content rule matches 77 of 78; settle 8779 first; engine output differs from the case set only at 8779 and at messages that already fail: 8768, 8774, 8833, 9090, 9274).
- F2 printed form (decimals as text, exact fractions, `deals`, outcome reason, redundant close, wire support; JSON lines versus array).
- F3 edit and delete shapes and `Outcome` identity (`Observation = MessageObservation` only; `message_id` of a delete naming several; `time` when unknown).
- F4 profile selection key in export mode (no channel identity; `channel_id` is `int | None`; the reader falls back to the title "Traders team by Mozart").
- F5 eager evidence (698 s over 470 photo observations; 98 yield only an outcome, about 21 percent of OCR time; the case messages hold 34 photos, about 50 s).
- F6 engine failure inside the flow (4 crashes, no reason category for a crash, 8 mixed-result messages, 11 redundant closes no case expects).
- F7 acceptance mode, whole export versus per-case slices (51/60 and 31/39 against 50/60 and 30/39).
- F8 stop-out at breakeven (9274, 9090; ledger lacks the take; 9077's «Стоп в БУ» is not processed).
- F9 cancel with unknown pendings (8706 in both modes; 8716 and 8803 in slices only).
- F10 declared misses (8763, 8768, 8774, 8833, 8936) and the 11 unchecked messages (all 11 match the composed output in both modes).
- F11 carried point 1, after a not-processed message in a deal's chain (the 164/119/125/26/17 counts).
- F12 carried point 2, stale chart level (1 of 162 filled entry results, message 9146 repeating near_l_6 from 9089; the docs' own figure is 6 of 513 tags).

## Round 6 — the follow-up on the Phase 6 report (REPORT-ONLY, "Write nothing")

The coordinator asked, per item, for facts with quotes and anchors: the case file's own fields and their `basis`, the docs sentence that governs it and the owner answer if one exists. Items, with where each leaves the forks:

1. 8779's add-on lacks `deal without a stop` while 8804's has it (feeds F1).
2. The four crashes 8866, 8897, 8910, 9009 (feeds F6): texts, owner and docs rulings on a repeated announcement under an open tag, the docs' add-on rule.
3. 9227 in whole-export mode (feeds F6 and F7): what 9001 and 9025 close.
4. 8706 (feeds F9).
5. Channel identity in the export (feeds F4).

What the round established that the first report did not say (all anchors are in the answer below):
- Item 1: `bnb_l_19`'s announcement lies before the export (8674, the message 8779 replies to, is absent; the case's own 9227 stop basis says so). So the engine has no stop for it. Stops and Closed values make `none` the engine's "no stop in channel" with the wire mark, while Changes and cancels says a before-export deal has "no stop ... whose stop is unknown". The docs never say whether an add-on on a before-export deal carries `none` or an absent stop. My reading, flagged as an analogy and not a docs sentence: the docs-consistent 8779 is stop absent plus uncertainty and no mark. The case pairs `none` with no mark, which contradicts its own docs.
- Item 2: each pair is an exact duplicate (same text, same photo file; two pairs share the second). No owner ruling and no docs sentence on an entry under an open tag; the docs' only add-on rule covers a closed tag. The crash is the dispatch in `engine._route`/`_dispatch` (an open deal sends entry classes to `_add_on`). No case holds the eight messages.
- Item 3: only 9025 closes `bnb_l_19` (Bulk selectors: every open deal of the side except the excepted tickers); 9001 cancels the add-on's live pendings but never closes a before-export deal (Changes and cancels). 9227 then yields a redundant-close partial take plus `unresolved deal` for the breakeven suppression, as the docs say; the case expects neither. The case lists `[8779, 9227]` while the case-set doc requires "every earlier message the deal's context needs". The same shape occurs in `dusk_l_4` (case `[8716]`, announced at 8711), whose whole-run result is clean only because the export supplies the context. Classification: not an engine defect; a case defect plus a docs gap (whether a bulk exit reaches a before-export deal known only from an add-on).
- Item 4: case `wlfi_l_1` (`[8706]`) expects uncertainty `[]`; Tags with no open deal marks `levels` uncertain on a cancel with no known pendings (a team decision with its reason); no owner ruling covers it (O24 says a text cancel implies a blueprint exists and that text outweighs the picture, but 8706 names no level); the engine follows the docs. The case's `[]` is the defect, on the docs' own hierarchy.
- Item 5: the sample export has no `result.json` (folder: `css`, `images`, `js`, `messages8.html`, `messages9.html`, `photos`); the repository mentions none; the only channel identity in the HTML is `<div class="text bold">Traders team by Mozart</div>` in `page_header`; `SavedExportReader` uses a configured `channel_id` else that title and raises `UnrecognizedExportInputError` without one (Observations, Source identity).

Judgment calls in the follow-up: the item 1 analogy above; the engine behaviour for items 1 to 4 is quoted from `compose.jsonl` (taken at `ba371b2` before the follow-up, not re-run).

### The follow-up answer, whole (row 853)

**Summary:** Items 1 and 3 turn up two points that hold under the docs as written. The engine matches the docs on item 2. Item 4 is a case-versus-docs conflict, and item 5 has no `result.json` at all. I wrote nothing.

#### 1. 8779 add-on, `deal without a stop`

**The two results.** Both are quoted from the case files.

| | 8779 (`cases/bnb_l_19.json`) | 8804 (`cases/btc_l_22__btc_l_23.json`) |
|---|---|---|
| stop | `{"kind":"none"}` | `{"kind":"none"}` |
| uncertainty | `[{"element":"stop"}]` | `[{"element":"stop"}]` |
| wire_support | `["limit orders","single price slot","size override"]` | the same three, plus `"deal without a stop"` |
| stop authority | team decision, `§ Result contract (Marks)` | owner ruling, `### O26 — deals whose stop arrives after the placement (2026-11-30, Q19)` |
| stop basis | "the red line 715.10 lies above both added levels, so it cannot be their stop, and the message gives no stop" | "no stop in channel as of this message" |

- **No stated reason for the difference.** Neither case's wire-support authorities carry a `basis`. 8779's cite O25 and `§ Contract readiness`, and 8804's cites `§ Contract readiness`.
- **8779's levels basis.** It says 715.10 is "the deal's stop as drawn".
- **Does the deal hold a stop at 8779's time?** Not by the channel.
  - Message 8674, the one 8779 replies to, is not in the export.
  - Within the export, `#bnb_l_19` first appears at 8712 («Вышел из всех лонгов, кроме: … #bnb_l_19 …»). That is an exception list, and the engine returns `not processed/outside the vocabulary` for it.
  - The case's own 9227 stop basis says "the announcement of bnb_l_19 lies before the first message of the saved export".
  - The chart draws a red 715.10. The docs let a stop come from the chart only for a pending change and a breakeven suppression (Interpreted facts), not for an add-on.
- **What the engine returns at 8779 in the whole run.** `stop.kind = none` with the uncertainty reason "the channel gave no stop".
- **Why 8804 differs.** `btc_l_22` is a deal the engine saw close at 8741 (final exit). The add-on under its reused tag is a deal the channel gave no stop. That is exactly the docs' Stops sentence: "A deal for which the channel gives no stop passes through stating 'no stop in channel' with the wire mark of Contract readiness". Closed values says `none` is "its 'no stop in channel'".
- **The conflict.**
  - As written, the 8779 case pairs `none` with no wire mark, which contradicts Stops and Closed values.
  - Changes and cancels, for a pending change on a before-export deal, says "no stop for a deal from before the export, whose stop is unknown".
  - Tags with no open deal says only that the `stop` of an add-on with no known stop is uncertain.
  - By analogy, the docs-consistent 8779 would be stop absent plus uncertainty, still without the mark. That is my reading, not a docs sentence.
- **Classification.** Docs gap plus a case inconsistency. The docs never say whether an add-on on a before-export deal carries `none` or an absent stop. The case picked `none` but dropped the mark that `none` carries elsewhere. No owner ruling touches it. O26 is about later-stop deals, and O19 says "в тг канале есть сделки, где стопа вообще нет".

#### 2. The four crashes 8866, 8897, 8910, 9009

**The texts.** Each pair is an exact duplicate, with the same text and the same photo file. It is not a corrected repost.

| Pair | Time | Text |
|---|---|---|
| 8865 / 8866 | 20:52:53 / 20:53:14 | `📌 TON / USDT - 4H\n\nОтложка\n\n#ton_l_9` |
| 8896 / 8897 | 00:28:26 / 00:28:26 | `📌 ALGO / USDT - 4H\n\nС текущих\n\n#algo_l_8` |
| 8909 / 8910 | 19:25:42 / 19:25:42 | `📌 COMP / USDT - 4H\n\nОтложка\n\n#comp_l_3` |
| 9008 / 9009 | 22:10:21 / 22:10:42 | `📌 SEI / USDT - 4H\n\nС текущих\n\n#sei_l_12` |

- **Photos.** They are `photo_5877@11-04-2026_20-52-53.jpg` for both ton messages, and likewise `photo_5905`, `photo_5918` and `photo_6006`.
- **Owner answers.** `owner-answers.md` has no ruling on a repeated or corrected announcement under an open tag. A search for repost, дубл, повтор, исправ, duplicate, repeat and corrected found nothing relevant. The only hits are the unrelated «Парсим стандартные сообщения, которые повторяются», O17's «entry_resend» and O13a's «снова поменял отложку». The "reuse" hits (O14, line 325, and Q19) concern a closed tag.
- **Docs.** The docs have no sentence about an entry-class fact under the tag of an open deal. The only add-on rule is in Deal and position: "An add-on posted under the tag of a closed deal joins the open deal of the same ticker and direction". Result contract lists "add-on, including under a reused tag". Neither covers an announcement under an open tag. No case holds any of the eight messages.
- **Code.** `_route` finds the deal open and calls `_dispatch`. Entry classes go to `_add_on`, which raises `NotImplementedError("level role 'take' is not handled on an add-on")`, because an announcement carries a take level.
- **Classification.** A docs gap that surfaces as an engine crash. The crash comes from the dispatch, not from a rule.

#### 3. 9227 in whole-export mode

**What closes `bnb_l_19`.** Only 9025 does. The `bnb_l_19` case lists neither 9001 nor 9025.

| Msg | Wording | Whole-run result |
|---|---|---|
| 9001 | «⚠️ ВСЕ оставшиеся отложки пока что снял\n\n* Кроме товарки» | `pending cancel` (bulk); `bnb_l_19` is in `deals`, because 8779's pendings are live |
| 9025 | «из последних лонгов оставил только ICP» | `bulk exit`; `bnb_l_19` is in `deals` |

- **9001 does not close the deal.** Changes and cancels says a deal from before the export never closes by cancel.
- **9025 closes it.** Bulk selectors says tickers by exception "select every open deal of the side".
- **Then 9227 follows the docs.** The result is `partial take` with `redundant_close: true` (O16, Tags with no open deal), plus `not processed/unresolved deal` for the breakeven suppression. The case expects a partial take with no `redundant close`, and a `breakeven suppression` result.
- **Why the case omits them.** Its messages are `[8779, 9227]`. Case-set "What a case records" says to include "every earlier message the deal's context needs", and 9001 and 9025 are such messages.
- **Whether the owner meant that.** The channel wording at 9227 («Тоже еще из старых лонгов») says the deal is still open. Time forbids using it for an earlier message. O7 says only «по последним состояниям».
- **Classification.** Not an engine defect, since the engine follows Bulk selectors. It is a case defect (incomplete context, or expected results written for the shorter slice) and a docs gap. Nothing says whether a bulk exit reaches a before-export deal that the engine knows only from an add-on.
- **Same pattern elsewhere.** The `dusk_l_4` case is `[8716]` only, but the deal is announced at 8711. The whole-run result for 8716 is clean only because the full export supplies that context.

#### 4. 8706

- **Case.** `cases/wlfi_l_1.json` has messages `[8706]`. Its uncertainty is `[]` and its wire support is `["limit orders"]`. The authority entries carry no `basis`: `deal` cites message 8706, O24 and O17, and the other entries cite O17 and `§ Contract readiness`.
- **Text.** 8706 is «#wlfi_l_1 - снял эту отложку». `wlfi_l_1` appears nowhere else in the export, so the deal is unknown.
- **Docs, Tags with no open deal.** "The engine carries the fact as the fact states it and marks as uncertain only these three, and nothing else: the `levels` of a cancel or a change with no known pendings, the `size` taken from an unknown position, and the `stop` of a stop-out or an add-on with no known stop". The docs mark it as a team decision with a reason: "the engine's input can begin mid-deal and a fact asserts nothing its source does not settle".
- **Engine.** In the whole run it returns `pending cancel` with uncertainty `levels`, "the deal holds no known pending to cancel". That matches the docs.
- **Owner answers.** No owner ruling covers a cancel with no known pendings.
  - O24 is the nearest: «Когда текст говорит "эти уровни отменил" значит как минимум блюпринт уже есть… текст обычно говорит - что конкретно отменяется… Следует найти, о каких уровнях говорится и отменить их».
  - It supports "a blueprint exists". It does not supply levels. 8706 names no level («эту»), so the result has no levels. That is the "levels with no known pendings" case.
- **Which is right.** The docs sentence, since it is the only text that addresses the case and no owner ruling overrides it. The case's `[]` is the defect. The case set has no stated authority for it.

#### 5. Channel identity in the export

- **No `result.json`.** The folder `reference/telegram-signals/ChatExport_2026-11-02_sample` holds `css/`, `images/`, `js/`, `messages8.html`, `messages9.html` and `photos/`. A search of `reference/` for `result*.json` found nothing outside `cases/`, and the repository's docs, source and tests never mention it. So there is no top-level `id` or `type` key.
- **HTML signals.** The pages and `js/script.js` have no `public_channel`, `"type"` or `channel_id`, and no `data-*` attributes.
- **What identity the export carries.** Only the title in `page_header`, `<div class="text bold">Traders team by Mozart</div>`, plus `<title>Exported Data</title>`.
- **Reader.** `SavedExportReader` uses a configured `channel_id` if given, else that header title, and raises `UnrecognizedExportInputError` if the page has none. This matches Observations, Source identity: "the configured channel identity when one is set, and otherwise the channel title of the saved export".

#### Judgment calls

- Item 1's "docs-consistent" reading (stop absent on a before-export add-on) is my analogy from the pending-change sentence. It is not a docs sentence.
- I attributed the engine behaviour in items 1 to 4 to the composed-run output in `compose.jsonl`, taken at HEAD `ba371b2` before the follow-up. I did not re-run it.

The scratch outputs are in `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/ed16/probe/` (`compose.jsonl`, `chain.py`).

## What the next hand needs, and what must not be resolved by inference

- The forks F1 to F12 are the architect's; none was decided in my rounds. Where two sources disagree (case versus docs at 8779, 9227, 8706) the report states which reading the docs support and says it is a defect to reconcile; the repair direction is docs, then roadmap, then code, and the case set is "a different reference" when changed (case-set doc, first paragraph), so a case edit is a decision, not a fix.
- A hand picking up Phase 6 measurements should re-run `ed16/probe/compose.py` (about 12 minutes of OCR; start it with the Bash tool's `run_in_background`, not `nohup`, which fails with "can't detach from console") and then `slices.py`, `compare.py`, `wire.py`. Do not kill a compose run by `pkill -f` unless restarting on purpose; I did once, deliberately, to restart with an evidence dump.
- The strict-pyright cv2/numpy rule is the standing one for any scratch or product code: cv2 results stay `MatLike`, `np.asarray` or `np.hypot` before arithmetic, `NDArray` only on numpy-built arrays, one `cast` for the RapidOCR output.
- Standing hygiene I kept: scratch only under `ed16/`; probe backups of `src/` files outside the scratchpad were a slip once (a `/tmp` copy removed within a second) and `src/` was verified clean after every probe; `git status` at the end of each apply round.
- Errors met and fixed in my own work (for the method record): `nohup` backgrounding failed; `gaps.py` read `run2.json` (no `top`) instead of `c2.json`; `measure.py` first ran under `-I` and measured the repo, not the old copy.
- Not committed: I committed nothing in any round. The commits `b895995`, `9119ae9`, `ba371b2` are the coordinator's.
