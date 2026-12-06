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

Hand: editor, handle `a56214f3b133559ba` (name `builder-01-editor`), spawned 2026-12-07.

## Where things stand

Product Phase 1 deepening: readings reconciled; editor is minting phase notes for all eight phases in `.ai-factory/specs/trickster77777/` and writing Phase 1's deepening into its note. Next: verify, call razor (02) on the deepening, then the docs step for Phase 1.

Decisions taken (builder, under the held choice): numbering left as is; expected results cite the owner ruling they rest on, team-decided ones marked and recorded in docs; tradeoxy unreachable → result contract from docs + owner-answers, wire mismatches marked (O25); original times carried, no interpolation.

## Rulings in force

**Owner's held choice (trickster77777, via head 05's brief, handed over by the user 2026-12-07).** Owner's words: «автоматический режим. пусть ответы ищут в том, что я уже отвечал.» Actors: this team (heads 01–04). Work extent: the whole product of `sakshi-systems/testlab-sakshi`. Covers in advance: task passes in the owner's place; commits and pushes to `sakshi-systems/testlab-sakshi`; orchestrator runs; phase closures. Do not ask the owner; answers come from `reference/telegram-signals/owner-answers.md` and the repository's docs; where none exists, the team decides and records the decision in the docs. `main` stays the starting point; work goes on a branch, pushed to origin. Delete when the product work ends or the owner changes it.

**Models (owner's words).** «строитель - опус медиум, бритва - опус медиум, навигатор+архитектор-фабл медиум. Оркестратор - планер опус медиум, план ревьювер - опус хай, имплементер - соннет хай.» Code reviewer unnamed — stays on the default Opus high. Scenario settings are written to `.ai-factory/scenario-settings/sakshi-lab.json`.

**Environment.** Orchestrator: `orchestrator` in `~/.local/bin`; scenario mode `orchestrator run implement <project> --roadmap roadmaps/trickster77777.md`. Project gates: `uv run pyright`, `uv run ruff check .`, `uv run pytest`.

## Method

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
- A hand's sandbox may lack network: `uv run` there can fail where it passes in the head's shell.

## Ledger

**caffeinate PID 63781** — this head's own `caffeinate -i`, started 2026-12-07 for the product pipeline. Release only this PID when the pipeline work stops, dropping this entry in the same act.

## Candidates — not tasks

## Current thread

Razor 02 replied on the deepening; all nine cuts taken (reply sent): Phase 1 = docs step by heads, no tasks/run; oracle message→result only, no fact-level inputs; case set = messages owner-answers cites, team cases only for uncovered classes; wire-snapshot sentence cut; edits/deletes → no signal + not-processed (O4); no stop settings; Phase 2 loses its CLI (CLI in Phase 6); Phase 8 folds into 6/7 closures; delete semantics one home in docs. Editor's aif-docs analysis reconciled (its catches taken: channel post 9280 as source authority, purpose.md "broker-compatible", ГП divergence, purple not exclusive; razor held over editor on fact-level inputs and edits/deletes). Docs + case-set page + roadmap intros (Phase 8 deleted) + notes landed and verified. R7 ruled (reply binds a deal only when the replied message has exactly one deal). Case-set curation order sent to editor. Local commit `766bcf9` (unpublished, amend the stretch). Phase 1 complete on disk: docs, case set (39 seed cases), razor's six cuts, my rulings (O14 sum rule, «С текущих», Contract readiness causes, 8936 market per O14, no non-price values in `price`). Local commit `6c921bd` (amended, unpushed). Razor 02 passes Phase 1 once its case cuts land — QUEUED for editor after the Phase 2 report: (1) case fields only Result-contract elements or authorities (drop ignored_chart_lines, ignored_parts, deal_state_after, levels_in_slice, fill_price_reading, note, levels[].scope; reasons → `basis`); (2) closed names: reason-category list in Result contract Marks (voice message, commentary, companion label, hedging remark, outside the vocabulary, edit, delete), wire causes by Contract readiness names, uncertainty elements by contract element names; case-set page says which fields are compared vs explain; (3) no `weak`: btc_l_22 8742/8768/8804 → O26; ada_l_18 → O15; aero_l_1 → Deal meaning team decision; 9025 → O7 (it is E15); (4) drop time/reply_to/images copies, chart readings keep image in authority `ref`; (5) `basis` only where the case adds something; (6) 9280 cites O10 alone; 8936 6 СП as size/share base. After applying: tell razor, wait for its mechanical read of the cases on disk, THEN push. Phase 2 deepening: editor report in (sharper than mine: two reply link forms incl. cross-page `messages8.html#go_to_message<N>`; positive-id pin service blocks 9279/9290; media also file/video/poll; id gaps ≠ deletes; page order numeric; reader takes path at construction, settings unchanged — taken over my settings-field idea; stdlib html.parser agreed). Razor's case cuts + note 02 fact corrections sent as APPLY-EDIT. Next for Phase 2: docs step closing editor's gaps 1–10 (observation section), then decomposition (editor proposed 6 tasks — likely fewer after razor). Hand at ~334k: replace at the break after Phase 2 docs. My rulings for the Phase 2 docs step (editor's gaps 1–10), to send after Phase 1 closes: (1) three observation kinds — message; edit (links the message it revises, carries its own event time and the replacement content); delete (names the deleted message(s), its own event time when known); (2) source identity = configured channel identity when set, otherwise the export's channel title; (3) time from the block's full timestamp with seconds and offset, never the visible HH:MM, page date or file name; original order = message id order; (4) text: plain text, line breaks kept, entities decoded, anchor text kept (tags as written), formatting dropped; textless → no text; (5) media kinds photo/voice/video/file/poll, photo = full file path relative to the export root (never the thumbnail, shared paths allowed), absent payload stated, poll keeps question and answers; reader does not open files; (6) reply target kept as given in both link forms, dangling allowed; (7) not observations: date separators, pin notices; an id gap is never a deletion; (8) whole export, pages in numeric order; (9) unrecognized input fails loudly naming page and block; (10) port = ordered iterable; live wraps its push source in Phase 7. Export path given to the reader at construction; settings unchanged in Phase 2. My own earlier reading: docs lack an observation section (identity = channel + message id; original time tz-aware from `title` "DD.MM.YYYY HH:MM:SS UTC+HH:MM"; sender; text preserving tags and line breaks; media list by kind — photo (full file path), voice (content absent), poll; reply target kept even when dangling; edit/delete relationship fields; service date separators are not observations); export is paginated (`messages8/9.html` of a larger export, `pagination` link) → reader reads every `messages*.html` page in page order; export location comes from a new setting (team decides name); stdlib `html.parser`, no new dependency. Split: (a) domain observation value types + `SourceObservationProtocol`, (b) export reader adapter + settings path + fidelity tests on the sample (silent: times, reply targets, joined sender inheritance, media paths).

Razor's second read: six cuts taken — (1) Exits: close only on stop, takes, or hand-exit post (9280 p6/p7); (2) mid-term БУ: follow O10 (auto-БУ uniform), state 9280 p4 divergence once like ГП; (3) case set links Result contract classes, adds only selection extras; (4) equal split + «без тейка» only in Deal meaning, chart grammar links; (5) general authority rule stays in experiments.md, case set keeps `###` citation + curator flag; (6) Phase 2 note file renamed with its pointer. Next: verify cases (second reading of chart levels), razor reads the docs step + cases, commit + push Phase 1, then Phase 2 deepening/docs/decomposition.

Phase 1 docs step — my own reading (before razor), held until editor's aif-docs analysis and razor 02's reply on the deepening arrive:
- Fact: deal key (ticker, side, tag n), action class, levels by role (entry/zone/take/stop) with price or unresolved, size in СП or share with its basis (original / remaining / split step), source message id + original time, evidence source (text/chart), uncertainty, not-processed mark.
- «половину остатка» → share of the remainder (literal wording).
- Stop: candle-close on the deal's announced timeframe (announcement header «X / USDT - 1D»); fixed only when said; no timeframe → unresolved.
- No stop: no settings in this slice → marked, never invented (O19).
- No signal (recognized commentary: voice, hedge talk, retrospective) vs not processed (non-standard instruction, O4/O7) — two distinct result kinds.
- Untagged: bind by reply link to the replied message's deal; bulk exits by ticker → latest state (O7); otherwise not processed.
- Edit: re-read; changed level → cancel+place; unchanged meaning → no signal.
- Delete: tombstone, no trading action invented, marked (team decision).
