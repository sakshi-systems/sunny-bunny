# 5.10 — the plan reviewer escalated

**Project:** testlab-sakshi
**Date:** 2026-12-07
**HEAD:** 43b33979123430cbacc704acfe942564d83dfef0
**Stopped at:** escalated — the plan reviewer of round 1 escalated
**Elapsed before the rescue:** 66
**Sessions:** planner: 6f3c743e-c67a-4368-9dc2-8c0b955728a3, plan-reviewer-1: bdb016c8-b5a4-4764-9e1f-56d66d3f3549

Task 5.10 of the product roadmap `roadmaps/trickster77777.md` closes the chart-evidence phase. It adds a fill check to `tests/profile_oracle.py` and a slow test, `tests/test_chart_cases.py`. The slow test runs the real `RapidOcrChartReader` and `TradersTeamProfile` over every case message whose results cite a curator chart reading, and requires each such message to fill every cited element, except the five messages declared in `CHART_GAPS`. It is specified in `.ai-factory/specs/trickster77777/0041-check-the-chart-fill-on-the-case-images.md` and governed by `docs/workloads/telegram-signals.md` § First channel chart grammar. Tasks 5.8 and 5.9 landed in the same run, as b0a2afb and 43b3397, after rescue 0005.

In round 1 the planner wrote a plan faithful to the spec. The reviewer ran the real reader with the profile over all 26 selected messages under the plan's rules and found that 22 pass and four fail, none of the four in `CHART_GAPS`. It escalated with two decisions that only the spec, the roadmap or `src/` could take.

The first decision is a definition. The spec counts an element as filled only where the text-only fact lists a gap on it and the filled fact does not. But the profile gives a pending change (8701) and a breakeven suppression (9227) a stop without ever listing a stop gap. This follows the docs' § The stop and specs 0037 and 0038: a failed red tag leaves no stop stated there. So the chart fills both stops correctly, `triggered 0.003475` and `triggered 715.10`, as the case says, and the check still reports them unfilled.

The second decision is in the reader. The purple entry tag 0.20220 of 8720, stacked under the current-price tag, and the cyan 706.70 of 8779, stacked under the red 715.10, come out unconfirmed. The spec's replay had used the spike's tags, "not the real reader", and the spike confirmed both. The reviewer named this cause: "Both are stacked tags that the stack check in 5.9's `axis.py` does not confirm." It also noted that the plan could neither edit `src/` nor extend `CHART_GAPS`, so every cycle would fail the same way. It added a minor point: step 4's wording of the filled rule reads two ways.

The builder's hand then traced the second decision to the code. The box finder of 5.8 reports a box's flat interior, which is inset about 1 px on every side of the drawn box, as 0039's own tests pin. Two boxes that touch, about 2 px apart as drawn, therefore measure 4 px apart. `stack_allowances` in `axis.py` groups a stack only at a gap of 3 or less, so these tags form no stack and get no allowance. In 8720 the shrunken heights alone would also leave the purple tag outside its tolerance: a deviation of −38.94 against 38. The docs' rule is behavioral: a tag whose box abuts a neighbour gains its neighbours' heights. So the code measures abutment on the wrong extent, a defect of 5.9 against the docs.

The hand then measured the drawn-extent rule: each found box is grown by 1 px on every side, and gap and heights are both taken on the grown boxes. Under it, 8720's purple confirms with a margin of 1.06 px and 8779's cyan with 14.24 px, and every other cited tag stays confirmed. On the whole saved export, confirmed tags rise from 1419 to 1457 and doubtful fall from 342 to 304. No tag loses its confirmation, and all 38 newly confirmed tags read as the spike read them and were confirmed by the spike's stack-aware rule. The one spike misread that the real reader reproduces, 6152's `00.666`, stays unconfirmed. The measurement's scripts and outputs are in the builder's scratchpad `ed16/probe/`.

Of the five questions:
- The finding is new; there was one round.
- The spec left the planner nothing to decide that caused this.
- What the spec says is false of the code twice. Its definition of filled does not match how the profile states the stop of a pending change and a breakeven suppression. And its contact section reports a replay on the spike's tags as if the real reader would match it.
- The task should exist as written, but the system is not ready: the reader's stack rule must first match the docs.
- No open task below carries the gap; 5.10 is the last task of Phase 5.

## Intended repair

**Decision A — the definition.** In spec 0041, take the first option the reviewer named. A cited element is filled where the text-only fact lists a gap on it and the filled fact does not. It is also filled where the text-only fact neither states nor gaps it and the filled fact states it. Otherwise the element is unfilled. This one sentence replaces the two-way wording the reviewer flagged as minor. The stop and levels checks then apply to a stop filled this way. The contract line stays as it is.

**Decision B — the stack rule.** Take the reviewer's first option. Insert task 5.9.1, "Measure a stack on the drawn extent of its boxes", before 5.10, with a new spec 0042. In `src/analyst/adapters/ocr/axis.py`, `stack_allowances` measures each found box on its drawn extent, the found box grown by 1 px on every side, for both the gap and the summed heights. The gap limit of 3, the tolerance of 4 and the tag's y as the found box's centre are unchanged. Its tests pin two drawn boxes that touch forming a stack, through the real finder, and the 8720 and 8779 cases are covered by 5.10's slow test. The docs' rule already says abutting; no docs change. In spec 0041, the contact section's replay note gains the fact that the real reader confirms the stacked tags only once 5.9.1 lands. `CHART_GAPS` stays at five.

**Rollback:** full reset of 5.10. The plan, the plan review and the sidecar are deleted, since the plan was built on the old definition; no implementer result exists. The new task 5.9.1 starts from nothing.

## 2026-12-07

**Applied.** The intended repair, in the testlab-sakshi tree at HEAD 43b3397, nothing committed:

- Spec 0041: the Fill check's definition of filled is one sentence (a cited element is filled where the text-only fact lists a gap on it and the filled fact does not, or where the text-only fact neither states nor lists a gap on it and the filled fact states it; otherwise unfilled); the slow-case sentence refers to that definition; the Contact replay bullet says the real reader confirms 8720's and 8779's stacked tags only once spec 0042 lands, so 5.10 depends on 5.9.1; the Now section names 0042 as landed.
- New spec 0042, `0042-measure-a-stack-on-the-drawn-extent-of-its-boxes.md`: `stack_allowances` takes each found box grown by the finder's inset on every side for the gap and the summed heights; the inset is declared once as the public `BOX_INSET` beside `find_boxes` in `tags.py` and imported by `axis.py`, so a change to the finder's kernels moves the stack rule with it; the gap limit 3, the tolerance 4 and y at the found box's centre stay; two tests in `tests/test_ocr_reader.py` (touching drawn boxes form a stack and each is allowed 21; boxes drawn 6 px apart form none), each comment opening `# N1 — the OCR provider:`; Typing points to 0039's Typing pin; Contact carries the export measurement (1419 to 1457 confirmed, 342 to 304 doubtful, no tag lost, the 38 newly confirmed agreeing with the spike, margins 1.06 for 8720 and 14.24 for 8779) and the scripts `run_export.py` and `analyse.py` in the builder's scratchpad `ed16/probe/`.
- Roadmap `roadmaps/trickster77777.md`: task 5.9.1 inserted between 5.9 and 5.10, its contract line naming `axis.py` and `tags.py` and ending with the 0042 `Spec:` tag; the 5.10 line is unchanged.

**Rollback state.** Full reset of 5.10: no plan, no sidecar and no plan review remain, so the orchestrator plans 5.10 from nothing after 5.9.1 lands. 5.9.1 starts from nothing. `CHART_GAPS` stays at five. No file under `src/` or `tests/` changed.

**Deleted.** `plans/trickster77777/34-5-10-check-the-chart-fill-on-the-case-images.md`, its `.json` sidecar and `plan-reviews/trickster77777/34-5-10-check-the-chart-fill-on-the-case-images-plan-review-1.md`. Nothing was kept of the 5.10 run.
