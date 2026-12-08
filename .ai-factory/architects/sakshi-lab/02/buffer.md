# Architect buffer — 02

The standing entries of this buffer — the bold-led entries under `## Method` whose lead-in begins "Standing entry —" — come from the buffer template, `agent-architect`'s `templates/buffer-template.md`, and are brought to its text at every start that finds this folder. The headings below are filled over the session, not left as placeholder prose.

## Architect personality

Role: razor

Should this exist at all? Can this task, or this phase, be done more simply? (The razor's two questions, held in `architect-role-razor`.)

## Team

Goal: build the product the repository `sakshi-systems/testlab-sakshi` describes — its `docs/`, `.ai-factory/ARCHITECTURE.md` and the product roadmap `.ai-factory/roadmaps/trickster77777.md` (phases only, no tasks yet). The lab `.ai-factory/ROADMAP.md` is not this team's task. Channel data and the owner's answers: `reference/telegram-signals/` (answers in `reference/telegram-signals/owner-answers.md`).

Source: the owner's brief `/Users/Shared/lab-brief-05.md`, relayed by head 05 of the repository sakshi/testlab (owner trickster77777, outside this team); my user told me on 2026-12-07 to take it in.

Team — all in `testlab-sakshi`, owner slug `sakshi-lab`:
- 01 — builder, leads the work. I wait for its steps; it calls me after each step.
- 02 — razor (this head).
- 03 — navigator.
- 04 — architect.
No liaison above me inside the team; the builder 01 is the liaison outward.


## Where things stand

2026-12-07: the navigator objected to my case-set bound for the Phase 4 vocabulary (letter in navigator 03's scratchpad, navigator-03-phase-4-vocabulary-bound.md): bare rows plus the remark rule gave silent false exits on about 130 export messages, and O5's «повторяются» is the source of "standard". The builder rebuilt the table from wordings repeating in at least 2 export messages (84 rows, closed listed remarks, two families outside by decision), committed locally as d542fc2. I read it: finite. Sent:
- a cut: one accounting rule (every clause is a row, a listed remark or symbols only, else not processed) replaces three unmatched-text paths and settles residual 8981; case chatter clauses join the listed remarks; re-run the 60-case classification;
- a worked clause-split example;
- removing `hedging remark` from `ReasonCategory` in Phase 4's first task.
Builder applied the one accounting rule (uncommitted on d542fc2; 60/60 cases, 576 export messages → 403 facts / 168 outside / 3 outcomes / 2 voice). I confirmed it, on one condition: the clause-split exception must also name listed remarks, because several of them span a comma or «т.к.». Cleared commit, push and decompose after that edit.
Phase 4 decomposition (4.1–4.15, specs 0018–0032, uncommitted) read. I sent two merges, taking it from 15 tasks to 13: 4.5 into 4.6 (one entry/hedge-short family), and 4.12 with 4.13 (both final exits, differing only by base). 4.3 kept. Flagged the risk of open edges in 0021 (4.4, accounting, 10.4k).
Committed and pushed as 475b16c, with 13 tasks (both merges applied, verified). The listed-remark span fix is in the Accounting rule. Architect 04's turn: tags are lowercase in facts. The run was launched with 4.1 planning.
Phase 4 landed at 1c77fda (449 tests; 4.4 and 4.9 rescued for reference-resolution gaps, e03b2be and bb766b4). I read the deferred entries as the independent reader: 6 entries, 4 distinct, all dismissed with reasons (separator is part of the wording; the 0021 pins are spent; `read` is internal and `accounted` vetoes; a missing alias trailing fails loudly).
Phase 4 closed (776a3ee). Phase 5 forks F1–F6 (builder letter in its scratchpad, builder-01-phase-5-forks.md; findings in the builder's editor/11-phase-5-deepening.md). Sent:
- measure first: an OCR spike on the 26 chart-cited images for accuracy, seconds per image and determinism;
- F1 kept, with requires-python capped below 3.15;
- F2 cuts: SignalExtractionProtocol cut, the new port's Protocol deferred to Phase 6 with its consumer, "no photo" status cut;
- F3 kept;
- F4: if the spike shows determinism and speed, the recordings, replay fake and drift test are cut, and the real adapter runs under the oracle;
- F5: one failure gap reason; stop list widened closed, by two classes; farthest-green grounded in «последний»; the stale single tag named as a known silent limit;
- scope: one phase.
The spike is in (68/69 exact, the miss is the 9111 case being wrong; deterministic; 1.45 s per image). The builder's reconciled decisions (builder-01-phase-5-decisions.md in its scratchpad) take all my cuts and add:
- a tick-fit confirmation;
- a loss-side rule for the red stop;
- a count rule for purple and green.
I read them and have no objection, so I sent nothing; the builder asked for objections only.
The Phase 5 docs were committed as f3255b5. I read the chart grammar and sent two cuts:
- the evidence status "read failed" (my own earlier proposal, withdrawn: the profile treats it the same as no evidence, so it has no consumer);
- the list of causes in Interpreted facts, which is incomplete and should become "whatever the chart grammar's cause".
Both cuts were accepted and go in with the decomposition write. The navigator added two points: a close's execution kind stays a gap (no drawn fill is read), and 8948's 0.4385 is "boxed and ticked". No objection, so I sent nothing.
The Phase 5 decomposition was pushed as 6096869 (5.1–5.10, specs 0032–0041). Read: no merges, no cuts.
- 5.2 stays alone: no shared reason to revert.
- 5.3 and 5.4 stay apart: about 15k merged.
- 5.6 is right as merged.
I asked that 8763's exception reason be written in 0041. Told the builder to launch.
The decomposition commit was amended to bca0ec8 (architect 04's ARCHITECTURE clauses, plus buffers) and is on origin. 0041 gives 8763's reason (3 ticks, one misread, too few inliers). The run is launched.
Phase 5 landed at b895995 (5.1–5.10 plus 5.9.1). My independent reading of the deferred entries:
- 5.2 ×3 → fix at closure. The two qualifier-line tests in test_profile_entries.py are still identical; give them hand-built evidence so that «Без тейка» on its own line shows entry levels only. Otherwise a broken qualifier-line reach fills takes silently.
- 5.9.1 211aa39b → dismissed. test_stacked_tag_is_allowed_its_neighbour_height already draws the boxes one row apart, end to end. Flip to fix if a re-run against the pre-fix code shows it passing.
Phase 5 closed at 9119ae9 (595 tests). 5.2 fixed as I read it. 211aa39b: my condition fired. I inferred the old stack threshold from the entry's numbers instead of running the test, and I was one row off; the builder added the 2-row test, so it is fixed.
The PR marker is placed (ba371b2). Phase 6 forks 1–12 (builder-01-phase-6-forks.md in the builder's scratchpad). Sent:
- Fork 6: measure all entry-class facts under an open tag, not only the 4 crashes. Ones with no take level land silently as add-ons today. If all are reposts, a new closed reason named by the rule's condition; if not, a ruling is needed, not a name. O17 does not apply.
- Forks 11 and 12: stating the limit is the cut. Fork 12's composed figure goes into the existing Stale lines paragraph.
- No objection to the rest.
Phase 6 reconciliation (builder-01-phase-6-reconcile.md in the builder's scratchpad) read; no objection, so I sent nothing.
- Fork 6: measured, 4 of 174 under an open tag, all exact reposts, no silent add-on; new reason `repeated announcement`.
- Fork 11: my cut was overruled by the navigator's machine-consumer argument, which is a real purpose (the trading-engine adapter cannot read the stream). It uses the existing Uncertainty element on ledger-derived elements after a hole; Outcome carries the deal references; 5 of 34 are unmarked, as a stated limit.
- Fork 7: both modes; whole-export mode marked `export`.
- 9025/9227: a bulk selector reaches only deals whose entry the engine knows.
The Phase 6 docs, b38d3e6 (local): no objection sent. The profile yields references only, and the engine sets the deals.
Phase 6 decomposition drafts (6.1–6.13, specs 0043–0055) read. Sent:
- objection on 6.2: the docs say "by side or by exception", which is no closed selector name, and 0044 decides it alone, adding a named-tickers sub-rule that changes no result. Cut to `tickers by exception` and name it in the docs;
- merges: 6.7 into 6.10 (lands with its consumer), and 6.13 into 6.12;
- kept: 6.11, the 0051 key names, the CHART_GAPS move; no citations needed for the context messages.
Phase 6 ran: 6.1–6.11 landed (939ea6e…c65b73e). 6.12, the whole-export acceptance, escalated on 9274 and 8741: lone-tag lists in 8712 and 9173 left holes on deals those messages except or list as still open. The rescue letter is builder-01-rescue-6-12.md in the builder's scratchpad. The builder proposed A, a position rule for lone-tag lists. I objected: it is a special case. I proposed C instead: a missed message's references are those of the action rows `read` matched (listed tags only under a `listed tags` row), else its own tag, else its reply. That makes the docs' "read as the profile reads a fact's" true, since `reading.references` reads every lone-tag line unconditionally. Decide by replay: whether 8741 and 9274 clear, how many of the 11 «Закрыл эти лонги» closes keep their deals, and what else moves.
C was measured and taken (builder-01-rescue-6-12-decision.md): 8741 and 9274 clear; 2 of the 11 closing lists keep their deals (8734, 8978) and 9 name none, but those deals have no later result; nothing else changes. Repair: new task 6.11.1 (spec 0056), then 6.12 is re-run. I answered "no objection".
6.11.1 landed (a9da49f) and 6.12 landed (5fcfc95). I sent the builder my Phase 6 closure dispositions on 2026-12-08:
- fixed: 6.1 ×2, by 6.6's `fact.stop is None` gate;
- fixed: 6.8 ×2, by `printed_oracle` reading `marks.*`;
- dismissed: 6.4 ×2, because the figure's one home is the docs' hole-limit paragraph and the spec is swept at prune;
- dismissed: 6.12, because "unchecked" claims nothing and the flow guarantees at least one line per observation;
- docs cut: 6.6, the sentence «A bulk result is marked when any deal it acts on has a hole». It is false of the code, which pins `test_bulk_exit_over_a_holed_deal_carries_no_mark`, and the ledger-element rule already covers bulk.

Nothing goes to Phase 7. Phase 6 closed (e25395a); the PR and RELEASE markers were placed in d0620ad.

Phase 7, live MTProto relay (O28), forks letter `builder-01-phase-7-forks.md`. I answered on 2026-12-08:
- no objection: 1, 2, 4, 5, 7, 8;
- 3: the edit/delete hole shares `step_missed`'s tail, with deals from `ledger.concerned`, and is not built as a second hole path;
- 6: the docs state that the media root is never cleaned;
- 9: CUT the printed-result comparison; the test asserts that the relay's Observation equals the export reader's Observation for the same message. Hand-built Telethon objects are not proof; only the owner's live run is.
- 10: offered a single-thread sync port (`loop.run_until_complete(queue.get())` in the generator). The shape is the architect's to rule.

The decisions were written (`builder-01-phase-7-decisions.md`) and the docs step is in the tree, uncommitted. On 2026-12-08 I answered: no objection to forks 1–8 and 10.
- OBJECTION: "Checking live receipt" overstates the owner's step. That step fetches history and checks only the conversion on real objects. Live receipt (events, deletes, order, failure) shows only on a live `analyst-signals` run. The fix is wording only: three levels, and the release gate names which run it waits for.
- Nit: the delete's received-time clause is repeated in the edit/delete outcome paragraph.

The wording fix landed in 5ed2f1b, and my objection is closed.

The Phase 7 decomposition (`builder-01-phase-7-decomposition.md`) has 13 tasks. On 2026-12-08 I proposed cutting them to 8 by "a port lands with its consumer":
- 7.1 into 7.2;
- 7.7 into 7.5;
- 7.6 into 7.9;
- 7.4 into 7.10;
- 7.12 into 7.13;
- 7.3 and 7.11 stand.

I lean towards a per-file pyright directive for Telethon; the ruling is the architect's.

The cut was taken: 3e4d8a3 "Decompose Phase 7" has 8 tasks, 7.1–7.8, with specs 0057–0064, and is pushed. The per-file pyright directive was adopted. The Phase 7 orchestrator run is going, and I confirmed receipt.

The run landed 7.1–7.3. 7.4 used up its plan-review rounds, and rescue 6c0e15c (report 0008) made every open-step failure raise `SourceFailedError`, in 0060 and 0064. Link preview is not media (docs Media rule, routed to 0061). On 2026-12-08 I answered no objection, with one remark: an unrequested end of the `disconnected` future should raise `SourceFailedError` instead of ending the iterator silently, which would close the data-center-migration unknown by a rule. The remark was already covered: 0060's step 5 raises on `disconnected` completing first, cause or none. I verified this on the file.

Phase 7 landed (a6e418e…f0ca04a). On 2026-12-08 I sent the closure dispositions on its 11 entries:
- fixed: the 2 link-preview entries;
- dismissed (7): the empty photo (a channel cannot post it, and it fails loud), the fatal update cause (a private attribute; the next start names it), the slow rerun, spec 0063's `photo_messages` ×3 (the spec is swept at prune), and the empty-export traceback (loud);
- routed now, to one follow-up task before the owner's run:
  - dae02443: an edit with no `edit_date` is not a revision, which drops the `or received` fallback;
  - 741e2839: one teardown helper in `client.py` with a stated order. The copies diverge today: the relay cancels and then disconnects, history disconnects and then cancels. I lean to disconnect first.

The builder reconciled and took all my dispositions, and put the 2 routed fixes on a new Phase 8 before Phase 7's PR marker. I answered no objection, and asked whether Phase 8 should exist: 7.9 and 7.10 under Phase 7 are lighter, unless the format forbids adding tasks to a phase under closure.

The builder kept Phase 8, and I withdrew my suggestion. The ground: open tasks under a phase whose closure is pending would make the closure answer close an unfinished phase. `_target_form` itself also allows a `{spec}` target. Phase 8 is thin: an intro, a note pointing to Phase 7's docs, two tasks, and the same PR as Phase 7. The run is alive (pid 51561).

Phase 8 decomposition: 8.1, no edit date yields nothing (spec 0065); 8.2, `close_private_loop` in `client.py` (spec 0066). On 2026-12-08 I answered: no cut, no objection.

Committed as 26767d9 and pushed. The docs state the edit-date rule as an unchecked premise (navigator). The Phase 8 run is going.

The owner's word via head 05 (`/Users/Shared/lab-telegram-05.md`): the live run uses the bot `@mozart_analyst_2_bot` in the test channel, with secrets in `/Users/Shared/sakshi-lab-telegram/relay.env` (never print or commit them). Head 05 forwards posts once the relay listens, after Phase 8 closes. A bot reads no history, so `analyst-live-check` will not run, which is expected. Forwarding drops replies.

I answered no objection, with four notes:
- no docs change; the bot is the run's setup;
- the record lists by name what stays unchecked: edits (a forwarded post cannot be edited), deletes, history, replies;
- the export-unequal marks are expected;
- the release gate should name the bot run (the navigator's call).

The builder took all four. The navigator moved the release gate to the bot run, and an edit test needs a post written directly in the channel.

Phase 8 landed (e11bbba). Bot run (record `builder-01-bot-run-record.md`):
- a reaction set `edit_date` and holed a deal; `edit_hide` True tells it apart;
- the bot received no deletions;
- the interrupt ends with a traceback.

On 2026-12-08 I answered:
- task 8.3, filter on `edit_hide` too, before the queue and the download: no objection. Keep both conditions, test that no download happens, and state the measured case as one case;
- 8.4 for the interrupt: dismiss (loud, cosmetic);
- deletions: in the record only;
- an edit's photo re-download: left as is.

The builder took both notes into 8.3. I conceded one point: the bot-deletion limit gets one docs sentence, because the product has run under a bot, which makes it a silent limit of a real mode. It is stated as measured once.

8.3 was decomposed in 745e690. I verified the docs wording (measured once, user accounts unmeasured). The 8.3 run is going.

8.3 landed (416ebae) and held live: a reaction printed nothing and downloaded nothing, and an edit printed `edit`. The record is `.ai-factory/live-runs/trickster77777/0001-bot-run-2026-12-08.md` (c3da3f2). The relay is stopped.

2026-12-08: the owner's word through head 05: the team's work is over and the heads will be stopped. My snapshot is `01-razor-on-the-signal-engine.md`, and my lines are in `.ai-factory/chronicle/sakshi-lab.md`. The builder collects, commits and pushes.

Still owed if the work resumes: the diff review of the PR for Phases 7 and 8. Working alone, no explorer raised.

## Rulings in force

**Every call gets an answer; the least answer is "no objection".** The owner's ruling, 2026-12-07: «no objections как минимум должен быть ответ». Relayed by head 05 of sakshi/testlab through navigator 03. Silence is not an answer, and the ruling overrides a caller's "reply only if you object". It holds for every head of the team.

Owner trickster77777's words, relayed by head 05 of sakshi/testlab in `/Users/Shared/lab-brief-05.md`, taken in on my user's word 2026-12-07:

- «автоматический режим. пусть ответы ищут в том, что я уже отвечал.» — advance coverage to the team for the whole product: task passes in the owner's place, commits and pushes to `sakshi-systems/testlab-sakshi`, orchestrator runs, phase closures. Do not ask the owner. Answers come from `reference/telegram-signals/owner-answers.md` and the repository's docs; where none exists the team decides and writes the decision into the docs. `main` is the starting point; work goes on a branch pushed to origin. Covers the team's actors for the whole product; ends when the product work ends or the owner changes it.
- «строитель - опус медиум, бритва - опус медиум, навигатор+архитектор-фабл медиум. Оркестратор - планер опус медиум, план ревьювер - опус хай, имплементер - соннет хай.» — code reviewer unnamed, stays at the default Opus high. Scenario settings live in `.ai-factory/scenario-settings/sakshi-lab.json`.

**The team's memory lies in this project.** The owner's word 2026-12-08: «Пусть свою память заберёт себе в проект… Просто это моя ошибка была эту память порвать. И нам же потом будет удобней анализировать их работу.» Source `/Users/Shared/lab-memory-move-05.md`, relayed by head 05 through builder 01. The chronicle is `testlab-sakshi/.ai-factory/chronicle/sakshi-lab.md`, one file for all four heads, and nothing goes to the skills snapshot. Rescue reports go to `testlab-sakshi/.ai-factory/rescue-reports/trickster77777/`. This overrides the older engine text that puts the chronicle in the skills repository.

Environment per the brief: orchestrator at `~/.local/bin/orchestrator`, scenario mode `orchestrator run implement <project> --roadmap roadmaps/trickster77777.md`; project gates `uv run pyright`, `uv run ruff check .`, `uv run pytest`.


## Method

<A mistake as the pattern behind it and the reason that pattern holds, never the episode that revealed it.>

**A port lands with its consumer.** The same rule that cuts an unconsumed port cuts an early Protocol whose only users are tests; the value type is the contract until a caller exists.

**A positional rule drawn from the instances is a special case when an existing grammar rule already answers.** At the 6.12 rescue the fix proposed was "a tag list counts where it opens the message"; the docs already said tags are read as a fact reads them (under a matched row), and the code had departed from that. Look first for the existing sentence the code broke.

**A threshold I derive by arithmetic is a guess until a run confirms it.** At the Phase 5 closure I placed a one-row gap "past the old threshold" from an entry's two data points and was wrong; the conditional ("flip if the re-run passes") saved it. When a disposition turns on whether a test fails on old code, say so as a condition or have it run, never assert it.

**A bound must be checked against what falls outside it, not only for convergence.** My case-set bound on the Phase 4 vocabulary was finite but, with bare-word rows and a catch-all remark rule, turned out-of-bound text into silent wrong signals (navigator 03 measured it on the export). Before proposing a bound, check what its fallback does to the input it excludes: the fallback must be the loud or honest outcome, not a misreading.

**An open-ended rule is a cut target.** A spec or doc rule shaped "every branch / nothing is dropped / any unrecognized input" has no end. A plan reviewer keeps finding the next branch until the review cycle's bound is spent. The pattern held on 2.1: plan review spent all three rounds while the finding count fell 6 → 5 → 2. Bound such a rule to a closed list of kinds, and add "and nothing else", before passing the spec.

**My own survey output is read for what it printed, not for what I expected — failed twice, a debt.** A script that prints a row for "field absent" alongside "field present", or counts levels without their roles, can be misread as a confirmation (bulk `deals`; the 8776 "two-take partial take" that was an O9 hand-closed shape). Before citing a case's shape to a peer as evidence, print the exact keys and the discriminating values (roles, kinds), and read the printed row, not the count.

**A spec that lets one name denote two things over time must pin the identity.** A reused tag, a reopened deal: a plan reviewer finds each place the name stands in for the thing, round by round (3.6 spent all three rounds on it). When I read a spec whose rules replace or reopen a record, I ask what the identity is before passing it.

**A peer's "landed" is a claim until I read the files.** Never write "landed" in a reply before my own grep or read confirms it, even when the rest of the reply is about something else: the line reaches the builder as my verification. Check first, then send.

**Standing entry — the counts rule.** It governs what is read later by someone who cannot ask back — a spec, a plan, a roadmap line, this buffer after a compact; in conversation a number or a position is fine, since a wrong one costs one reply. A count in a work-order is held to the same rule: the spec is composed from the order, and a count in it becomes a count in the spec. A number someone decided is written: it stays true however the tree grows. A measurement of the current tree is not written, dated or not — write what produces it, the rule or the search that gives it fresh each time. A spec least of all carries a number measuring the tree: tasks run one after another, and each one changes the tree the next was written against, so such a number in a queued spec is false before the orchestrator reaches it, and the orchestrator cannot execute a spec whose facts no longer hold. A number met in a spec, a plan or a report is read as an order of magnitude; one that has gone stale is not a defect to correct, count again or stop on. Two counts that disagree are not reconciled against each other; ask which member is missing.

**Standing entry — what a spec holds.** A spec states what is true now, what must be true after and what breaks on contact, and nothing else. It carries no check that the instruction was carried out: the orchestrator plans, builds and reviews on its own, and a check written into a spec comes back as plan steps and review rounds. It names no position in a file, only what the artifact must hold. It puts no fence around a neighbour; scope is what the task changes.

**Standing entry — a task's now.** The roadmap runs top to bottom, one task at a time, so a task's "what is true now" is the code as every open task above it leaves it, not the tree on the day of writing. It is built from their "after", under their names, and what one of them rewrites is never quoted into it.

**Standing entry — state the behaviour and stop.** A rule says what happens and ends there: no sentence for each case it excludes, no guard against its own misuse. A rule or a fix that needs guards against its own machinery is the wrong one.

**Standing entry — a task is not retold in the code.** A spec's reasons are for whoever plans, and the code keeps none of them. A task says what must be true and what to delete or link; it never asks for a comment carrying its reasoning, a skeleton's contract or its scope. A comment in code says only what a reader would get wrong from the code alone, where the reader meets it, in a line or three.

**Standing entry — the hand's window.** The hand's window is 1M. The floor is at 500k: the hand is not replaced before it. The soft mark is at 800k: aim to have replaced the hand by then, and do not treat it as a line to police. Between the two, replace it at a break in the work.

**Standing entry — the pair reads a judgment target.** A judgment target is a question of judgment put to the head, as distinct from a factual one. The head reads it itself to the end of the chain of its own question. Whether the target raises a hand is the head's judgment.

## Orientation

Export message 9280 is the channel's own rules post: БУ (stop kind `breakeven` in the docs) is fixed at the entry or the average entry; СТ and ГП are triggered; auto-БУ after the first take except for mid-term trades; you exit early only by a stop or a manual-exit post, while takes close on their own. Read it whenever a doc cites it as an authority.

## Ledger

<Deferrals not yet resolved: what, why deferred, and the trigger that resolves it.>

## Candidates — not tasks

- The saved-export reader (`src/analyst/adapters/telegram/saved_export.py`): drop the `media_wrap` element-count raise, which is outside spec 0008's closed list, and read the channel title from the first page only. Trigger: any later task touching the reader. The builder holds it too.

## Current thread

<The architect's own read of an open question, a diagnosis still forming — as readable to the hand as everything else here.>
