# Architect buffer — 04

The standing entries of this buffer — the bold-led entries under `## Method` whose lead-in begins "Standing entry —" — come from the buffer template, `agent-architect`'s `templates/buffer-template.md`, and are brought to its text at every start that finds this folder. The headings below are filled over the session, not left as placeholder prose.

## Architect personality

Role: architect

<The question the user assigns this head, written as a question.>

## Team

The goal: build the product the repository `sakshi-systems/testlab-sakshi` describes — in `docs/`, `.ai-factory/ARCHITECTURE.md` and the product roadmap `.ai-factory/roadmaps/trickster77777.md` (phases only, no tasks yet). The lab's `.ai-factory/ROADMAP.md` is not this team's assignment. Channel data and the owner's answers lie in `reference/telegram-signals/`. The assignment is written in `/Users/Shared/lab-brief-05.md`, passed on 2026-12-07 by head 05 of `sakshi/testlab` (owner `trickster77777`), a head outside this team carrying the repository owner's words; the user of this session told me to read it and take it in.

The team, all in repository `testlab-sakshi`, owner `sakshi-lab`:

- folder 01 — builder; drives the work. I wait for its steps: it calls this head after decomposition and at a rescue.
- folder 02 — razor.
- folder 03 — navigator.
- folder 04 — architect, this head.

No head is above or below this one; the work from another repository reaches the team through head 05's brief and the builder.

## Where things stand

Founded 2026-12-07 in `testlab-sakshi`; the user assigned the role `architect` the same day through the question facility ("architect"). No question beyond the role skill's own is assigned, and this head keeps no hand. The brief is read and taken into `## Team` and `## Rulings in force`. The entry maps are read: ARCHITECTURE.md, the lab roadmap and the product roadmap `.ai-factory/roadmaps/trickster77777.md` — the one this team executes: eight phases, none decomposed. No engine code exists under `src/analyst` beyond the configuration boundary. Phases 1 to 3 are closed on branch `product/signal-engine`. Phase 4 (the first channel's text profile, 13 tasks) is in its orchestrator run with the builder (01): 4.1–4.8 landed (4.4 after rescue 0003); Phase 4 is closed at `776a3ee`. Phase 5 is decomposed at `bca0ec8` (the builder amended the pushed `6096869`) (5.1–5.10, specs 0032–0041; shared pins in 0034 and 0039); I read it and found it inside the architecture, with two small ARCHITECTURE edits, both checked in the file; the Phase 5 run is launched. 5.1–5.7 landed; 5.8 was rescued (report `skills/.ai-factory/rescue-reports/testlab-sakshi/0005-5-8-plan-review-exhausted.md`: strict-pyright typing of `cv2` results and unpinned test geometry in spec 0039), which I read and found wholly inside `adapters/ocr/`, so I raised no objection. 5.8 and 5.9 landed (`b0a2afb`, `43b3397`); the landed Phase 5 imports hold the Dependency Rules. 5.10's plan reviewer escalated (report `0006-5-10-plan-reviewer-escalated.md`): the oracle's definition of filled widens, and new task 5.9.1 (spec 0042) measures a stack on the drawn extent in `axis.py`. No objection; I asked that the finder's 1 px inset be one named constant in `tags.py` that `axis.py` imports. Next call expected: a Phase 5 rescue, or the Phase 6 decomposition.

## Rulings in force

**The owner's mode of work** — the owner's words, passed by head 05 of `sakshi/testlab` in `/Users/Shared/lab-brief-05.md`, 2026-12-07: «автоматический режим. пусть ответы ищут в том, что я уже отвечал.» As the brief states its extent: advance authority to this team (folders 01–04 of `testlab-sakshi`, owner `sakshi-lab`) for the whole product — passes over tasks in the owner's place, commits and pushes to `sakshi-systems/testlab-sakshi`, orchestrator runs, phase closures. The owner is not asked. Answers are sought in `reference/telegram-signals/owner-answers.md` and the repository's documents; where there is none, the team decides and records the decision in the documents. `main` stays the starting point; work goes in a branch and is pushed to origin. Held until the product's work ends or the owner changes it. My reading: for this head it means my turns go to the builder without waiting on the owner; this head still writes no shared artifact.

**The owner's models** — the owner's words, same source and date: «строитель - опус медиум, бритва - опус медиум, навигатор+архитектор-фабл медиум. Оркестратор - планер опус медиум, план ревьювер - опус хай, имплементер - соннет хай.» The brief adds: the code reviewer is not named and stays on the default Opus high; scenario settings are recorded in `.ai-factory/scenario-settings/sakshi-lab.json`.

## Method

<A mistake as the pattern behind it and the reason that pattern holds, never the episode that revealed it.>

**Ask what a stateful thing's identity is.** At a decomposition, for every record the code will hold over time, name its identity and check each thing keyed on something else (a tag, a name, insertion order). A key that can come to name two things is silent until a later task makes it happen, and then every consumer of the key has to be rediscovered one review round at a time. Noticing the key and reading it only for its nearest consequence is the miss.

**A turn names every surface that states the fact.** When a turn of mine moves a fact, the request lists each place that states it: the governing doc, the task spec, the contract line, the phase note, the tests the spec names. A two-tier task states its facts twice by design, and a turn that names the spec alone leaves the contract line saying the old thing, which a reviewer then finds as a contradiction.

**Before agreeing where a constant or rule lives, search for where it already lives.** A question "does X belong here or there" often hides a third answer: X exists already, and the proposal adds a second home.

**Standing entry — the counts rule.** It governs what is read later by someone who cannot ask back — a spec, a plan, a roadmap line, this buffer after a compact; in conversation a number or a position is fine, since a wrong one costs one reply. A count in a work-order is held to the same rule: the spec is composed from the order, and a count in it becomes a count in the spec. A number someone decided is written: it stays true however the tree grows. A measurement of the current tree is not written, dated or not — write what produces it, the rule or the search that gives it fresh each time. A spec least of all carries a number measuring the tree: tasks run one after another, and each one changes the tree the next was written against, so such a number in a queued spec is false before the orchestrator reaches it, and the orchestrator cannot execute a spec whose facts no longer hold. A number met in a spec, a plan or a report is read as an order of magnitude; one that has gone stale is not a defect to correct, count again or stop on. Two counts that disagree are not reconciled against each other; ask which member is missing.

**Standing entry — what a spec holds.** A spec states what is true now, what must be true after and what breaks on contact, and nothing else. It carries no check that the instruction was carried out: the orchestrator plans, builds and reviews on its own, and a check written into a spec comes back as plan steps and review rounds. It names no position in a file, only what the artifact must hold. It puts no fence around a neighbour; scope is what the task changes.

**Standing entry — a task's now.** The roadmap runs top to bottom, one task at a time, so a task's "what is true now" is the code as every open task above it leaves it, not the tree on the day of writing. It is built from their "after", under their names, and what one of them rewrites is never quoted into it.

**Standing entry — state the behaviour and stop.** A rule says what happens and ends there: no sentence for each case it excludes, no guard against its own misuse. A rule or a fix that needs guards against its own machinery is the wrong one.

**Standing entry — a task is not retold in the code.** A spec's reasons are for whoever plans, and the code keeps none of them. A task says what must be true and what to delete or link; it never asks for a comment carrying its reasoning, a skeleton's contract or its scope. A comment in code says only what a reader would get wrong from the code alone, where the reader meets it, in a line or three.

**Standing entry — the hand's window.** The hand's window is 1M. The floor is at 500k: the hand is not replaced before it. The soft mark is at 800k: aim to have replaced the hand by then, and do not treat it as a line to police. Between the two, replace it at a break in the work.

**Standing entry — the pair reads a judgment target.** A judgment target is a question of judgment put to the head, as distinct from a factual one. The head reads it itself to the end of the chain of its own question. Whether the target raises a hand is the head's judgment.

## Orientation

<Where the skills still lag the practice, and traps a reader would otherwise re-discover.>

## Ledger

- **`read` and `accounted` stay inside the profile package.** What: package-public for the tests; if the flow or an extraction adapter calls them, they are a second port. Trigger: Phase 5 and Phase 6 decompositions.
- **Shared table machinery has no home yet.** What: `table.py` and the clause reader are generic and sit in `profiles/traders_team/`; a second channel needs them outside a channel package, and the "no profile imports another" rule is amended then. The reader also imports each `rows/` module by name, so the rows must reach a shared reader as an argument. Trigger: a second channel profile.
- **The finder's inset has one home.** What: asked at rescue 5.10 that spec 0042 name the 1 px inset as a constant in `adapters/ocr/tags.py`, imported by `axis.py`. Trigger: the builder's next call; check spec 0042, then delete.
- **The Phase 6 flow depends on `ChartEvidenceProtocol`, never on `adapters/ocr`.** What: Phase 5 lands `RapidOcrChartReader(root).read(photo) -> ChartEvidence | None` with no Protocol; note 06 declares the port with the fetch. `None` is the one spelling of no evidence (no photo, unreadable photo). Trigger: Phase 6 decomposition.
- **`fill` in `profiles/traders_team/chart.py` dispatches by action class.** What: a second dispatch beside the row table; fine for one profile and four kinds. Trigger: a fifth kind, or a second profile that needs the fill.
- **The engine's equal split of unstated take shares is reachable by a profile.** What: `_split_takes` and `_move_takes` give unstated shares an equal part; only the first profile's count-match rule keeps a mismatched set away. Trigger: a second channel profile.
- **One engine per source; the flow reads only what `step` returns.** What: the ledger is keyed by tag and the record by message id; `DealEngine.ledger` is public and mutable. Trigger: Phase 6 decomposition.
- **The application flow is a per-observation step.** What: the Phase 6 flow must be driven by a thin loop over `SourceObservationProtocol`, never built around a whole export read, or the push-driven live relay (note 07, O28, MTProto userbot) forces a second flow. Why deferred: no flow exists before Phase 6. Trigger: Phase 6 decomposition.
- **One place tells observation kinds apart, and it is the flow.** What: `Observation` is one kind until Phase 7 widens it; a profile only ever sees a message, and the flow turns an edit or a delete into its `not processed` outcome. Trigger: Phase 6 decomposition; again at Phase 7.
- **A live photo's reference.** What: after Phase 5 the image adapter resolves a `Photo` against a root from composition; the live relay must supply its own root and a reference of the same meaning. Trigger: Phase 7 decomposition.
- **`adapters/telegram` package re-exports.** What: re-exporting both the export reader and the live adapter makes the reader's import pull the relay SDK. Trigger: Phase 7 decomposition.

## Candidates — not tasks

<Ideas not yet promoted to a task, each with the trigger that would promote it.>

## Current thread

<The architect's own read of an open question, a diagnosis still forming — as readable to the hand as everything else here.>
