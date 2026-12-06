# Architect buffer — 01

The standing entries of this buffer — the bold-led entries under `## Method` whose lead-in begins "Standing entry —" — come from the buffer template, `agent-architect`'s `templates/buffer-template.md`, and are brought to its text at every start that finds this folder. The headings below are filled over the session, not left as placeholder prose.

## Architect personality

Role: builder

What must exist for the user's intent to land?

## Team

Goal: build the product `sakshi-systems/testlab-sakshi` describes — governed by `docs/`, `.ai-factory/ARCHITECTURE.md` and the product roadmap `.ai-factory/roadmaps/trickster77777.md` (phases only at handover). The lab `.ai-factory/ROADMAP.md` is not this team's assignment. Source: owner's brief `/Users/Shared/lab-brief-05.md`, relayed by head 05 of `sakshi/testlab` (outside this team), handed to me by the user on 2026-12-07.

All heads in repository `testlab-sakshi`, owner `sakshi-lab`:
- 01 — builder, leads the work (this head).
- 02 — razor.
- 03 — navigator.
- 04 — architect.

No liaison above inside the team; this head drives.

Hand: editor, handle `a2f3db4a03abd407b` (editor-4), spawned 2026-12-07; predecessors relieved: `a624ba14a50a99149` (snapshot `01/editor/03-phase-3-docs-and-decomposition.md`), `a5f4483c0fb93c476` (`02-…`), `a56214f3b133559ba` (`01-…`).

## Where things stand

Product Phase 1 deepening: readings reconciled; editor is minting phase notes for all eight phases in `.ai-factory/specs/trickster77777/` and writing Phase 1's deepening into its note. Next: verify, call razor (02) on the deepening, then the docs step for Phase 1.

Decisions taken (builder, under the held choice): numbering left as is; expected results cite the owner ruling they rest on, team-decided ones marked and recorded in docs; tradeoxy unreachable → result contract from docs + owner-answers, wire mismatches marked (O25); original times carried, no interpolation.

## Rulings in force

**Owner's held choice (trickster77777, via head 05's brief, handed over by the user 2026-12-07).** Owner's words: «автоматический режим. пусть ответы ищут в том, что я уже отвечал.» Actors: this team (heads 01–04). Work extent: the whole product of `sakshi-systems/testlab-sakshi`. Covers in advance: task passes in the owner's place; commits and pushes to `sakshi-systems/testlab-sakshi`; orchestrator runs; phase closures. Do not ask the owner; answers come from `reference/telegram-signals/owner-answers.md` and the repository's docs; where none exists, the team decides and records the decision in the docs. `main` stays the starting point; work goes on a branch, pushed to origin. Delete when the product work ends or the owner changes it.

**Models (owner's words).** «строитель - опус медиум, бритва - опус медиум, навигатор+архитектор-фабл медиум. Оркестратор - планер опус медиум, план ревьювер - опус хай, имплементер - соннет хай.» Code reviewer unnamed — stays on the default Opus high. Scenario settings are written to `.ai-factory/scenario-settings/sakshi-lab.json`.

**Environment.** Orchestrator: `orchestrator` in `~/.local/bin`; scenario mode `orchestrator run implement <project> --roadmap roadmaps/trickster77777.md`. Project gates: `uv run pyright`, `uv run ruff check .`, `uv run pytest`.

## Method

**A loud-failure rule is a closed list of kinds.** "Fail loudly on anything unrecognized" / "nothing is silently dropped" / "a check in every branch" reads to a plan reviewer as an open enumeration of malformed inputs, and each round finds the next branch until the cycle is spent. Write the kinds that fail (unknown block kind, media kind, time, link form) and stop; the input's real producer bounds the rest.

**Standing entry — the counts rule.** It governs what is read later by someone who cannot ask back — a spec, a plan, a roadmap line, this buffer after a compact; in conversation a number or a position is fine, since a wrong one costs one reply. A count in a work-order is held to the same rule: the spec is composed from the order, and a count in it becomes a count in the spec. A number someone decided is written: it stays true however the tree grows. A measurement of the current tree is not written, dated or not — write what produces it, the rule or the search that gives it fresh each time. A spec least of all carries a number measuring the tree: tasks run one after another, and each one changes the tree the next was written against, so such a number in a queued spec is false before the orchestrator reaches it, and the orchestrator cannot execute a spec whose facts no longer hold. A number met in a spec, a plan or a report is read as an order of magnitude; one that has gone stale is not a defect to correct, count again or stop on. Two counts that disagree are not reconciled against each other; ask which member is missing.

**Standing entry — what a spec holds.** A spec states what is true now, what must be true after and what breaks on contact, and nothing else. It carries no check that the instruction was carried out: the orchestrator plans, builds and reviews on its own, and a check written into a spec comes back as plan steps and review rounds. It names no position in a file, only what the artifact must hold. It puts no fence around a neighbour; scope is what the task changes.

**Standing entry — a task's now.** The roadmap runs top to bottom, one task at a time, so a task's "what is true now" is the code as every open task above it leaves it, not the tree on the day of writing. It is built from their "after", under their names, and what one of them rewrites is never quoted into it.

**Standing entry — state the behaviour and stop.** A rule says what happens and ends there: no sentence for each case it excludes, no guard against its own misuse. A rule or a fix that needs guards against its own machinery is the wrong one.

**Standing entry — a task is not retold in the code.** A spec's reasons are for whoever plans, and the code keeps none of them. A task says what must be true and what to delete or link; it never asks for a comment carrying its reasoning, a skeleton's contract or its scope. A comment in code says only what a reader would get wrong from the code alone, where the reader meets it, in a line or three.

**Standing entry — the hand's window.** The hand's window is 1M. The floor is at 500k: the hand is not replaced before it. The soft mark is at 800k: aim to have replaced the hand by then, and do not treat it as a line to police. Between the two, replace it at a break in the work.

**Standing entry — the pair reads a judgment target.** A judgment target is a question of judgment put to the head, as distinct from a factual one. The head reads it itself to the end of the chain of its own question. Whether the target raises a hand is the head's judgment.

## Orientation

- The product roadmap was handed over without phase notes (outline Hook (a) never ran); notes live in `.ai-factory/specs/trickster77777/`.
- `../../../../tradeoxy/...` links in docs resolve to nothing on this machine and `gh` gets 404 on `mind-systems/tradeoxy_*` — the broker/core sources are not ground truth we can read.
- `owner-answers.md` O24 is cut off mid-sentence; the sample export holds no edits or deletes.
- `README.md` names origin `mind-systems/testlab`; actual origin is `sakshi-systems/testlab-sakshi`.
- Scenario settings (orchestrator `docs/scenario-engine/settings.md`): `.ai-factory/scenario-settings/sakshi-lab.json` with `roles` — planner {claude, opus, medium, task}, plan-reviewer {claude, opus, high, attempt}, implementer {claude, sonnet, high, task}, code-reviewer {claude, opus, high, task}, builder {head: repository /Users/Shared/sakshi-lab/testlab-sakshi, owner sakshi-lab, folder 01}, razor {head … folder 02}; `teams` — rescue [razor], close-phase [razor]. Each entry complete as written (claude roles need runtime/model/effort/session). `implement` calls `builder` for rescue and close-phase. `next-task` takes the first open task before `---STOP---`; a first task start needs a clean tree (memory repo included).
- The installed orchestrator's `run --roadmap` takes `my` or a SLUG (`layout.py` `_resolve_run_roadmap_relpath` → `roadmaps/<slug>.md`), not the path form its `docs/scenario-engine/reference.md` and the owner's brief give. Launch with `--roadmap trickster77777`. A docs/code divergence in the orchestrator repo, not ours to fix here.
- The installed orchestrator build reads `.ai-factory/run-settings/<slug>.json` (keys `RUN_KEYS` in its `config.py`: `claude_agents` {planner, plan_reviewer, implementer, code_reviewer: {model, effort}}, `heads` {word: {repository, owner, folder}}, `roles` {role: {runtime[, head|instance]}}, `planning`, `plan_review_iterations`, …), NOT the `scenario-settings` file its docs describe; `implement.yaml` names head words `builder` (close) and `razor` (peer). First launch refused on this. The brief's "settings go to scenario-settings" rests on those docs; the installed code wins.
- Settings file is resolved by the git identity's slug (`sakshi-lab`), not by the roadmap's owner slug — `sakshi-lab.json` is right.
- A hand doing long curation rounds (dozens of images, many files) burns context fast and can compact unannounced — watch the per-round token figure in its notification; a sharp drop means it compacted and lost pinned values; relieve it at the next break.
- A hand's sandbox may lack network: `uv run` there can fail where it passes in the head's shell.

## Ledger

**caffeinate PID 5421 (background task bujyoapfc)** — this head's own `caffeinate -i`, started 2026-12-07 for the product pipeline. Release only this PID when the pipeline work stops, dropping this entry in the same act.

## Candidates — not tasks

- Razor 02's code read of 2.1 against spec 0008: `_parse_media` keeps the media-count raise the rescue dropped; the channel title is checked on every page, not only the first. Both loud, no task. Trigger: any later task that touches the saved-export reader — fold in there.

- ARCHITECTURE.md "Layer/Module Communication" restates the observation's content; could link to `telegram-signals.md#observations`. Trigger: the Phase 2 prune or architect head 04's read of the decomposition — its zone, raise it there.

## Current thread

Phase 2 CLOSED (2026-12-07): 2.1 landed `954bf67` (review PASS, sidecar done, scenario done exit 0). Closure: one deferred entry (cross-page pin notice) dismissed — mine and razor 02's readings agreed independently; recorded via `orchestrator dispose`, answer deposited. Rescue report in skills repo stays uncommitted (not ours).
Next: commit+push closure (`.ai-factory/dispositions/`, buffers), then Phase 3 — deepening → docs → decomposition, razor after each step, architect 04 after decomposition. Decompose Phase 3 from the code as landed at `954bf67`.
Hand replaced 2026-12-07: editor-2 `a5f4483c0fb93c476` relieved (snapshot `01/editor/02-phase-2-and-phase-3-deepening.md`); editor-3 handle `a624ba14a50a99149`. Phase 3 deepening: editor-2 report taken whole (sharper: reused-tag bullet wrong, wire-support owner conflict, numeric forms, action-class names, redundant-close annotation, plural sources); APPLY-EDIT of note 03 sent to editor-3. Earlier: editor REPORT-ONLY sent (roadmap-outline-deep as analysis). My held reading: (1) note's "No domain code exists" false — domain/channel holds observations; engine lands in domain/channel, results in domain/signals; (2) no fact type and no result type exist — Phase 3 owns both (fact = engine input, result + no-signal/not-processed outcome); (3) docs divergence: § Interpreted facts says the profile assigns the deal, but § Deal meaning gives the engine untagged reply binding, bulk-by-ticker and cancel-all — the fact's deal reference must also take a reply target, ticker set or "all", resolved by the engine against prior context; (4) who emits "no signal"/"not processed" — the profile knows the reason (voice, vocabulary), the engine never sees the observation; settle the carrier (a fact-less outcome from the profile, or a fact kind); (5) case set is message→result, so Phase 3 tests run on hand-built facts citing owner-answers ### headings, not the case files.
Phase 3 note 03 deepened and verified (uncommitted); sent to razor 02. My held reading of the eight gaps (cases surveyed: action_class strings final exit/take-level change/deferred entry/partial take/pending cancel/market entry/stop move to breakeven/entry/pending change/stop-out/bulk exit/add-on/breakeven suppression/stop set; outcome signal/no signal/not processed; wire_support strings limit orders/candle-close stop/size override/single price slot/breakeven suppression/deal…; prices as decimal text, shares "1","1/2"): (1) profile yields facts or an outcome without signal (message + reason category); engine only facts; (2) fact deal ref = tag | reply-to message N, engine resolves via its message→deals context; (3) deal ref also = ticker set | all remaining, engine resolves to latest state; (4) wire support = function of result content, one home in output adapter (Phase 6), docs § Contract readiness fixed to that — not Phase 3; (5) redundant-close annotation: cut, emit plain close (O16, uncovered by cases); (6) Result contract lists the exact class strings the cases use; (7) prices Decimal from source text, shares Fraction, size Decimal; (8) one result cites one message.
Razor 02 on deepening, reconciled: cuts 4 (adapter marks, engine retains), 8 (one result one message), 7 (comparison rule on case-set page + types in task spec); decisions 1+2 (whoever finds the cause: profile grammar causes, engine only the unresolved untagged reply), 3 (bulk selector in fact, engine expands; bulk result names `deals`), 5 (mark `redundant close`, O16 — I conceded my cut); 6 action-class closed values; note bullet 4 → facts. Docs-step APPLY-EDIT sent to editor-3. Next: verify → razor reads docs step → commit+push → decomposition → architect 04.
Phase 3 docs step PASSED by razor 02; bulk `deals` field not added — 9025/9277 select deals announced before the export (sber_l_10, sol_l_23, bnb_l_19), the razor's own keep-condition; exception on case-set page stays. Committed "Phase 3 deepening and docs". Next: decomposition (REPORT-ONLY roadmap-decompose to editor-3 + my own reading), then razor, then architect 04.
Phase 3 decomposition: REPORT-ONLY to editor-3 sent. My held cut (4 tasks, behavior slices each observable through engine tests on hand-built facts): 3.1 fact+result types, engine step, entries/pendings (market, deferred, multi-level equal shares, add-on joins open deal by ticker+direction, sizes default 1 СП), stop set with kinds; 3.2 pending change/cancel incl. bulk selector over pendings, deal with all pendings cancelled not open; 3.3 takes (share bases, take-level change, divided take), auto-БУ after first take, breakeven suppression, stop-out; 3.4 exits — final exit, bulk exit by tickers/exception, redundant close mark, untagged reply resolution + `unresolved deal`. Risk to watch: closed lists, no "every" rules in specs (2.1 rescue lesson).
Phase 3 decomposition reconciled: editor-3's 8-task cut taken (sharper than my 4), 3.8 (tests-only replay/no-look-ahead) folded into 3.7 → tasks 3.1–3.7, specs 0009–0015. Editor-3 relieved (snapshot `01/editor/03-phase-3-docs-and-decomposition.md` holds its full report). My rulings for its guesses — docs (team decisions): R1 a tag reference states ticker and direction too; R2 bulk selector states direction as the message says; a named ticker selects its latest open deal (O7 «по последним состояниям»); exception = every open deal of the direction save the excepted; all remaining pendings = every deal with a live pending (O23); a selector finding nothing → result with no deals, a bulk exit then marked `redundant close` (O16); R3 the engine learns no fills — a pending stays a blueprint until changed or cancelled (O22, O23 question «the ledger tracks no pending fills»); R4 a tag the engine has not seen = a deal from before the export, prior state unknown: carried as the fact states, unknown elements uncertain, `redundant close` only on a deal the engine saw close; R6 under a closed tag with no open same ticker+direction: an entry opens a new deal; a closing action (partial take, final exit, stop-out) is emitted with `redundant close`; any other action → not processed `unresolved deal`. Spec pins (editor's): 5 «закрыл вручную» = partial take market no share → next ledger take; 7 take carries size only where the fact states it; 8 reused-tag result names the message's own tag; 9 profile states gaps, engine adds only what it derives; 10 stop-out's stop from the ledger; 11 entry under an open deal's tag adds its steps like an add-on; 12 one uncertainty per element, first reason kept. Case fixes: 8701 new level role `placed entry`; 8779 add-on stop matches 8804 (kind `none` + uncertainty).

Editor-4 APPLY-EDIT sent: A docs rulings R1–R6, B case fixes 8701/8779, C roadmap 3.1–3.7 + specs 0009–0015, STOP below 3.7. Next: verify → razor → architect 04 → my pass → commit+push → run.
Editor-4 applied A/B/C (verified: tasks 3.1–3.7 above STOP, specs 0009–0015 ~42k chars, 0009 bounded). Its 12 residual guesses are in its report (staging via NotImplementedError; type surface; take consumption; auto-БУ at step end; join any class under closed tag; etc.) — accepted unless razor/architect object; open: 8779 wire_support lacks `deal without a stop` that 8804 has; 8774 vs 8768 stop-uncertainty inconsistency. Sent to razor 02 and architect 04 in parallel.
Razor 02 on decomposition: pass after (1) docs "Tags with no open deal" "each element it cannot know, such as…" → closed list (cancel/change with no known pendings→levels; size from unknown position→size; hand-closed take with no known takes→levels; stop-out/add-on with no known stop→stop; derived missing stop + timeframe) "and nothing else"; (2) 0010 pending change keeps ledger takes/stop unless the fact states them (no wipe on silence); nit takes_made int→bool. All taken; waiting for architect 04 before one APPLY-EDIT.
Architect 04 on decomposition: holds; turn 1 stop kind БУ→`breakeven` (docs, case-set, cases, 0009/0012/0013); turn 2 deal owns its transitions (0009 pin, other specs say "closes the deal"); back: ARCHITECTURE "relates observations"→facts; forward → notes 04 (profile home, call 04), 05 (extraction→fact in profile), 06 (one engine per source; flow reads only step output). All taken with razor cuts in one APPLY-EDIT to editor-4. Next: verify → tell razor+architect → my pass → commit+push → run Phase 3.
Phase 3 decomposition committed `1156668` + razor buffer, pushed; gates green. caffeinate PID 63781 had died; restarted as 5421 (background task bujyoapfc). RUN LAUNCHED on Phase 3 (log scratchpad/run-3.log). On end: judge by artifacts, close Phase 3 (deferred obs with razor), send razor outcome+diff.
