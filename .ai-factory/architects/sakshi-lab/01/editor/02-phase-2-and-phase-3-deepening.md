Writer: `a5f4483c0fb93c476`, relieved 2026-12-07.

# Editor hand snapshot — Phase 2 docs, task and rescue; the Phase 3 deepening report

What lies in no file. Files hold the docs, the specs, the notes and the code; this holds how I reasoned, what I measured, what tripped the work, and what is still open. I was compacted once (after the rescue round), so early detail may be thinner than the later detail. My predecessor's snapshot is `01-phase-1-case-set.md` in this folder (its case-check method still stands).

## Who is who

The coordinator who sends my orders is the builder, head 01 (buffer `01/buffer.md`, which I read whole and never write). Heads in this repository: 01 builder, 02 razor, 03 navigator, 04 architect. Orders reach me as `APPLY-EDIT` or `REPORT-ONLY`; some arrive as "coordinator sent a message" notes inside a turn and carry the same authority as the turn. Commits are the coordinator's, never mine (hashes it told me: `2c8e1cf`, `882c9d2`, `fd0cd0b`, `9827657`, `2c9c588`, and later `954bf67` task 2.1, `bb93278` Phase 2 closure).

## Scratchpad (perishable)

`/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/`: `surv.py`, `surv2.py` (case value-set surveys), `ex1.py` to `ex4.py` (export surveys: class census, ids and gaps, reply forms, text entities, fixture ids), `edit1.py` to `edit11.py` (the applied edits, each with `assert count == 1`), `lines.py` (contract-line length). They are method only; the repo files are the truth. Run Python with `-I`. `sed -i` fails on macOS; edit with Python replacements that assert the match count.

## The sample export, what I measured (rules, not counts)

The markup the reader recognizes is written in spec `.ai-factory/specs/trickster77777/0008-read-the-saved-export.md` (Now). What is not in a file:

- Every message block has a `title` time with seconds and offset; on the sample its `HH:MM` text always equals the title's `HH:MM`, so a test cannot tell the visible clock from the title except by the seconds and the second-level values. The offset is `+06:00` throughout; no negative or half-hour offset occurs, so the `UTC-03:30` sign trap is covered only by a synthetic test.
- Ids ascend across both pages, times are monotone with ids, no id repeats; there are id gaps (not deletions); the first page of the slice has no Previous link and the last has no Next link. Page names here start at 8, so numeric order versus lexical order is invisible on the sample (a synthetic 9 and 10 test is needed).
- Photo trap: messages 8865 and 8866 share one full-image `href`; the file name carries 8865's time (`20:52:53`) while 8866's own time is `20:53:14`; 8866's thumbnail is named `..._thumb (1).jpg`, so a full path cannot be derived from a thumbnail name. Three more shared-path pairs exist (8896/8897, 8909/8910, 9008/9009).
- Reply targets outside the export: 8682, 8683, 8823 (a gap inside the range), and others; cross-page reply links name the other page (`messages8.html#go_to_message8898`) and every one names the page where the target lies.
- Text: line breaks come only from `<br>` (no real newline inside a text block); the only entity in the sample is `&quot;` inside attributes, so entity decoding is covered only synthetically; anchors are `ShowHashtag`, `ShowNotLoadedEmoji` (the anchor text is the emoji, e.g. 9175) and a few `https` links (9280, 9282, 9300); a double space follows the hashtag in 8752 and others (whitespace-collapse trap); `<u>` occurs once (9278); `<em>` is common.
- Textless messages: the two voice messages (8787, 9284). Poll 9285 carries a text as well. Pin notices have positive ids 9279 and 9290 (their `GoToMessage` link must not be read as a reply).
- Channel title is in `.page_header .text.bold`, the same on both pages, with a trailing space and newline around it. The HTML `<title>` is "Exported Data", not the channel.
- Page 1 naming: I pinned `messages.html` as page 1 from knowledge of Telegram Desktop exports, not from the sample. Unverified.

## The reader code

I wrote no product code; the orchestrator did (task 2.1, `954bf67`). I looked at `src/analyst/adapters/telegram/saved_export.py` only by grep (about 357 lines; `observations()` returns a tuple; a numeric sort of page names; `_Failure` wrapping; unknown child and unknown media branches). I have not read it whole, so I cannot vouch it matches spec 0008 beyond what the coordinator verified. The domain types in `domain/channel/observations.py` I did read: frozen slotted dataclasses, `Observation = MessageObservation`, an aware-time guard only, no id-order guard, no empty-text guard.

## Why Phase 2 went as it did

- **Docs step.** I applied the builder's ten decisions as § Observations in `docs/workloads/telegram-signals.md` (before Interpreted facts, anchor `#observations`). Later cuts: the Time clause listing "never the visible clock time ... image file name" and the id-gap sentence were dropped (razor), leaving the traps in the spec's Contact. The "Saved export" paragraph was bounded to kinds after the plan review (see below). I asked, and the builder kept, "no sender" in the observation.
- **One task, not two.** I proposed 2.1 (types and port) and 2.2 (reader), admitting 2.1 alone passes the atomicity gate only on "compiles, breaks nothing". The coordinator ruled one task, 2.1 "Read the saved export", spec `0008` (four-digit `note` width; the directory also holds two-digit phase notes 01 to 07). Eleven decisions of mine were accepted: sender dropped; poll answer texts only (vote counts dropped); file names, durations and sizes dropped; source is `str`; frozen stdlib dataclasses; an included payload for voice, video or file fails loudly; `messages.html` is page 1; the block named by its `id` in errors; eager read; composition passes `channel_id` at construction.
- **Cuts after razor/architect.** Edit and delete observation classes dropped from 2.1 (Phase 7 adds them and widens `Observation`; note 07 says so). The ascending-id guard dropped. `Content`'s empty-string guard dropped (the reader's "empty after trimming gives None" plus the 8787 test hold it). `Observation` has one kind; note 06 says the flow tells kinds apart in exactly one place so Phase 7 finds it.
- **The rescue (my own fault).** The plan review exhausted its three rounds on 2.1. Root cause: my spec Contact said "the check lies in every branch that classifies a block" and the doc said "nothing is silently dropped", an unbounded rule; each review round found a new malformed-HTML branch. The repair, applied: the doc's loud-failure rule bound to kinds (a block, media kind, time or reply link of an unknown kind), the spec's After list closed, class matching stated once (CSS-selector meaning), poll not validated beyond question and answers, Contact kept only concrete traps, synthetic failure tests shrunk to kinds. Warning to my successor: do not write an open-ended guard or an "every branch" sentence into a spec; state a closed list and stop.
- **Smaller things done on the way.** ARCHITECTURE: observation list in "Layer/Module Communication" replaced by a link to `#observations`; "No engine code exists yet" and "are not implemented yet" removed; the `tests/test_settings.py` sentence became a general test-suite clause; the project `CLAUDE.md` Commands line says "the test suite". Phase notes 05, 06, 07 gained the head-04 constraints (photo root and live photo reference; per-observation flow and the one place kinds are told apart; package exports when live joins `adapters/telegram/`).

## Run settings (ground truth beat the docs)

The orchestrator docs describe `.ai-factory/scenario-settings/<slug>.json`; the installed build (`/Users/sakshi-lab/.local/share/uv/tools/orchestrator/lib/python3.15/site-packages/orchestrator/config.py`, `RUN_KEYS`, `main.py _run_settings_slug`) reads `.ai-factory/run-settings/<slug>.json` with `claude_agents` (role names with underscores), `heads` and optional `roles`. The file `.ai-factory/run-settings/sakshi-lab.json` is in place (planner opus medium, plan_reviewer opus high, implementer sonnet high, code_reviewer opus high; heads `builder` folder 01, `razor` folder 02, which are the only head words `implement.yaml` names). I validated with the installed `load_config` and `_check_close_words`. The plan reviewer's session is hard-coded fresh (`session_id=None` in `agents.py`); the schema has no sessions key. The dead `scenario-settings` file was `git rm`ed. The `--roadmap` form the installed build accepts versus the docs was left for the coordinator to check. The docs' mismatch with the build is worth telling whoever owns the orchestrator docs.

## Phase 3 deepening report (REPORT-ONLY; nothing written; a successor applies it)

Shape: additive, no preparation of existing code; an incremental stateful engine (a step takes the facts of one observation and returns results; replay feeds earlier facts back; no store of emitted results); stdlib-only domain; fact module free choice in `domain/channel/`, results in `domain/signals/` (not yet existing). The engine must not re-sort: the reader yields page then block order with no id check, while § Observations (Time) says original order is message id order.

Note corrections in `03-resolve-the-common-temporal-deal-engine.md`: Gate ("needs neither Phase 2") and "Problem today" ("No domain code exists") are stale; the contract bullet "the ledger accumulates under the reused tag" contradicts § Deal meaning (Deal and position) (an add-on under the tag of a closed deal joins the open deal of the same ticker and direction, the position is the sum of steps under both tags); the edits-and-deletes bullet should say the engine never sees them (`Observation` has one kind; the flow produces that outcome until Phase 7).

The eight docs gaps (for the heads' docs step; the pass names, never writes `docs/`):

1. Outcomes without a signal: § Interpreted facts ("can yield none") versus § Result contract (Marks) ("names its message and a reason category") and the case fields `outcome` / `reason_category` (e.g. case 9280). Who produces them (profile, flow or engine) is unsaid.
2. Untagged messages and the reply target: § Deal meaning (Untagged messages) gives the rule to the engine; § Interpreted facts lists no reply target; `MessageObservation.reply_to` exists; only the engine's ledger knows how many deals the replied message concerned.
3. Bulk statements: a fact's deal identity cannot be a ticker set or an exception; § Deal meaning (Exits, Changes and cancels) says "each"; cases 9025 and 9001 expect one result with no `deal` (9001 with a `deal` uncertainty element).
4. Who marks wire support: § Contract readiness (profile and engine mark) versus ARCHITECTURE "Composition root" and "Layer/Module Communication" (the output adapter marks) versus § Result contract (Marks) and the cases (part of the result). Each cause is a function of the result's content, so the answer changes Phase 3's scope.
5. Redundant close annotation: § Deal meaning (Exits) "emitted and annotated"; § Result contract (Marks) has no annotation form; the case-set page's Coverage lists the emission as uncovered.
6. Action-class names: § Result contract describes classes in prose ("a plain entry with the kind explicit"); the cases write `entry`, `deferred entry`, `market entry`, `pending change`, `pending cancel`, `add-on`, `stop set`, `stop move to breakeven`, `breakeven suppression`, `stop-out`, `partial take`, `take-level change`, `final exit`, `bulk exit`. The case files are the only home of the exact strings.
7. Numeric forms: no doc; cases write prices as text with trailing zeros (`"0.19780"`), sizes as `"1"`, `"3"`, shares as fractions (`"4/5"`).
8. "The source messages" (plural) in § Result contract versus per-message results in the cases.

Also known: cases hold no fact-level input (case-set page, "A case holds no fact-level input"), so the engine's tests hand-build facts and cite rulings by `### O` heading; the case set applies at Phase 6. Uncertainty marks in cases carry only the element (the doc says element and reason).

## Warnings for my successor

- Re-read every file before acting; the coordinator amends commits and files move under you (the harness flags changes; take them as current).
- Counts-rule: no tree measurements in specs or notes; message ids named as fixtures are fine (a versioned reference).
- Contract lines: target about 600, range 400 to 1000; the current 2.1 line is long (722) by the coordinator's acceptance. Count with the engine's command (Unicode code points, newline excluded).
- Roadmap markers: `---STOP---` sits below the last created task, `---WON'T FIX---` is the file's last line (the roadmap had neither before 2.1). The orchestrator's artifacts for 2.1 were reset by me (plan, sidecar, three plan-reviews); empty untracked directories remain.
- Docs rules: present tense, behavior not code, no file trees, no line numbers, existing anchors survive; links by heading name. A link check script (relative paths plus heading slugs, skipping `tradeoxy` sibling paths) was my verification; rewrite it, it was inline.
- Judgment calls still open, unverified by anyone: `messages.html` as page 1; a missing middle page is not detected; the error class name `UnrecognizedExportInputError`; the reader's behaviour was verified by the coordinator and razor, not by me.
- Phase 2 note `02-read-saved-observations.md` ("Problem today" says no code exists) is stale now that Phase 2 is closed; I did not touch it after the landing.
