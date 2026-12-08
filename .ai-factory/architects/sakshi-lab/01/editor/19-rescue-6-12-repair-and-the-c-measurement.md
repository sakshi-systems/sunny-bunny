Writer: `ac6a8b7d69bbfcbe5`, relieved 2026-12-08.

# Editor hand snapshot — the repair of rescue 0007 (6.12) and the measurement of rule C

Repo `/Users/Shared/sakshi-lab/testlab-sakshi`, branch `product/signal-engine`. I (editor-20) committed nothing. Predecessors: `18-phase-6-amendments-and-the-6-12-trace.md` (editor-19) holds the trace of the 6.12 escalation and the ed17 scripts. Where my round ended: HEAD was c65b73e; the coordinator reports the apply landed as 320d865 (Rescue 6.12), and the run then took 6.11.1 (a9da49f) and 6.12 (5fcfc95). The scratch folder is session-bound and may vanish: `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/` (`ed20/`, `r7/`, `ed16/probe/compose.jsonl`, `ed17/` below are under it).

## The order and what I applied

Source: rescue report `/Users/Shared/sakshi-lab/skills/.ai-factory/rescue-reports/testlab-sakshi/0007-6-12-implementer-escalated.md` (its proposal A) and the team's decision `scratchpad/builder-01-rescue-6-12-decision.md` (the razor's option C, agreed by razor, navigator and architect, replacing A). Rule C: a not-processed message names the references of the action rows `read` matched in it (a list of lone tags only under a row whose reference is listed tags); else its own deal tag by the tag reference rule (the tag a line opens with, or a pin's tag); else the message it replies to.

Applied, all verified at the time:

1. `docs/workloads/telegram-signals.md` § Interpreted facts, "A message the profile does not process": C stated, linking First channel text grammar "Reading the table" for the listed-tags reading; a second "Team decision" sentence gives the reason (a list under no row names nothing, so the rule errs on the silent side).
2. Same file, § Deal meaning, "A hole in a deal's chain": the limit sentence kept (its 26 of 190 / 34 / 5 hold on C, see below) plus a sentence on 8712 and one on the 9 lists.
3. Same file, "Repeating wordings with no row": one bullet for the closing statements after a list of tags (9 messages).
4. Roadmap `.ai-factory/roadmaps/trickster77777.md`: task 6.11.1 between 6.11 and 6.12 (736 characters); spec `.ai-factory/specs/trickster77777/0056-read-a-missed-messages-references-through-its-rows.md` (the highest existing number was 0055).
5. Spec 0055 Contact: one bullet, "that measurement holds once 0056 lands", with 50 of 55 pinned.
6. Rollback of 6.12: the four plan/plan-review/review files deleted with `rm -f --`; `pyproject.toml` and `tests/test_case_acceptance.py` restored with `git restore`. The rescue report names a sidecar; none exists inside the repo. An empty untracked `whole.jsonl` at the repo root (made 10:40, not mine) was left, as it was not on the delete list.

Gates after the round: `uv run pyright` 0 errors, `uv run ruff check .` clean, `uv run pytest -m "not slow"` 661 passed, 97 deselected, 24 s.

## Method — scripts in `ed20/`

All of them replay the whole saved export through the landed `analyst.app.compose` with the cached chart evidence of `ed16/probe/compose.jsonl` (no OCR; valid because the src diff ca3741e..c65b73e touches no OCR file). My landed run is byte-identical to the builder's `r7/whole.jsonl`. Run with `uv run python <script> ...` from the repo root.

- `run.py landed|c` writes `whole_<mode>.jsonl`. Mode `c` monkeypatches `reading.references` and `profile.references` (the profile imports the name, so both must be patched): references = the `reference` of each fact `read(observation)` returns, each once in order, only `TagReference` and `ReplyReference`; if none, the own deal tag (iterate lines; skip the pin line; a lone-tag line counts only when the message is pinned and it is the last non-blank line; a non-lone line counts by `_TAG.match(line.lstrip())`); if none, `ReplyReference(reply_to)`. It also writes `c_log.json`: per not-processed message the fact references (kind, tag, class), the source arm (`facts`, `own`, `reply`, `none`) and the references. `run_x.py x` is C plus 8712 forced to name its 5 unlisted longs (the what-if for 8712).
- `diff.py` compares the two printed outputs line by line.
- `chains.py`, `chains2.py`, `chains3.py` re-measure the limit sentence by the ed17 definition (fork11a/e): the chain of a tag is every export message whose text mentions it (regex `#[a-z0-9]+_[ls]_\d+`, lowercased); a deal is affected when a not-processed outside-the-vocabulary message of its chain is followed by a message that printed a result; the "such messages" are the distinct not-processed messages in the chains of the affected deals; "names no deal" = the message's references (by tag, or a reply the engine resolved, i.e. printed `deals`) contain none of the affected deals of its chains.
- `m8712.py` replays up to 8712 with `ObservationFlow` and lists the open longs not among the tags of 8712's text; then the later printed results naming them, with the facts' stop state (`prof.interpret` on each later message).
- `nine.py`, `final.py`, `final2.py` follow the tags of the 9 lists: later messages by text, ledger state at the end, and the state history around the list. `clauses.py` counts, per closing clause of the 9, the export messages with that exact clause (digits normalized).
- `accept.py landed c` compares the case messages with `printed_oracle.compare_printed` exactly as the tests do (declared fields of `DECLARED_FIELDS` of the HEAD test).
- `cplugin.py` is a pytest plugin patching C in; `PYTHONPATH=…/ed20 uv run pytest -p cplugin -m "not slow"` runs the suite under C (it was run with the implementer's modified pyproject still in the tree, hence 12 minutes and 715 tests; the one failure below is the only one).
- `pinfind.py` lists the valid-pin not-processed messages and how C reaches their tag.

## Numbers and how each was got

- 164 messages outside the vocabulary. Landed reading: 129 name a reference (count of `MissedMessage` from `TradersTeamProfile.interpret`). C: 114 (39 through facts, 57 own tag, 18 reply), 50 none (`c_log.json` sources). All 52 fact references among the 39 are `TagReference`; none bulk, none reply.
- C against landed printed output (`diff.py`): two result lines differ, 8741 and 9274, which print no uncertainty (9274 still prints `redundant_close`); the `deals` of 11 outcomes differ: 8712, 9173 and the 9 lists (8760, 8785, 8811, 8957, 8958, 9023, 9119, 9130, 9171) name none. 8734 names its four deals (zen_l_1, dash_l_5, h_l_1, at_l_1).
- Case set (`accept.py`): 66 case messages, 11 unchecked, 55 compared. C: 50 pass, 5 declared differ within their declared fields, 0 other. Landed: 48 pass, 5 declared, and 9274 and 8741 fail. None of the 13 lists (8712, 8734, 8760, 8785, 8811, 8957, 8958, 8978, 9023, 9119, 9130, 9171, 9173) is a case message (66 case ids read from the case files).
- Limit sentence on C and on landed alike (`chains2.py`): 26 of 190 deals, 34 messages; names no deal (`chains3.py` union rule): 5 — 8712, 9173, and three announcements under a pin of another wording (8893, 9294, 9295). The figures and kinds of the old sentence stand on C; my doc edit kept that clause verbatim. By printed `deals` alone the count is 9, because 8984, 9041, 9202 and 9224 name their deal by tag but the engine holds no deal yet (the chain's first message was missed); I kept the ed17 definition (by reading).
- 8712: its text lists 7 tags; 9 longs are open before it, 4 of them listed; 5 unlisted: 1000pepe_l_25, wlfi_l_1, chz_l_4, axs_l_2, dusk_l_4. 4 of those print 7 later results: pending changes 8714, 8715, 8729, 8739; cancels 8716, 8783 and the bulk 9001. None has levels with a remainder base; none is a redundant close.

## The two figures where I corrected the order

1. 8729 reads the deal's held stop. The order's claim "none reading the remainder, the stop or a redundant close" is false for one result: 8729 (axs_l_2) is a pending change whose fact states no stop, and it prints the ledger's stop 0.830. The what-if run (`run_x.py`, 8712 naming the 5) changes exactly one printed result against C: 8729 gains `{stop, "an earlier message of this deal was not processed"}` beside its existing `levels` reason; `HOLE_STOP_CLASSES` is `stop-out` and `pending change`. The doc says "none reading the remainder or a redundant close, and one of them, a pending change that states no stop, reading the deal's held stop".
2. The 9 lists' deals do not stay open to the end of the export. The order's wording for the new bullet said they do. Of the 35 tags in the 9 lists, 21 are open at the list, 13 closed already (tia_l_3 and the 12 of 9171), 1 has no deal (xtz_l_4). Of the 21 open, 19 are closed later by bulk messages 9001, 9025 and 9277; only 8811's hype_s_1 and xrp_s_1 are open at the end. The bullet says "a deal of such a list that the ledger holds open stays open until a later message closes it".

Also differing from the order and the decision letter: 8978 has three references (ilv_l_5, chr_l_6, zeta_l_1) but prints two deals (zeta_l_1 resolves to none), where the order said "its 3". And the decision letter's "the deals they close have no later result" holds only for results under their own tag; 19 of those tags appear in later bulk results (9001, 9025, 9277), which carry no levels and no stop and so earn no mark (the printed output equals the landed one except for the two results above).

## Judgment calls

- Spec 0056 tests: I added 9171 (a list under no row with a reply: names only `ReplyReference(9164)`, which the engine resolves to none) beside the ordered ones. For "a pinned message's lone last tag still names its deal" I pinned 8984: every valid-pin not-processed message in the export (8721, 8795, 8934, 8984, 9041, 9202, 9224) reaches its tag through a matched row, so the own-tag pin arm is exercised only by the hand-built test already in `test_profile_outcomes.py`.
- Spec 0056 says a bulk reference "names no deal tag and is not" carried (no export message has one; `MissedMessage.references` is typed tag-or-reply).
- Spec 0056's Contact carries the measurements dated c65b73e, following spec 0046's precedent although the buffer's counts rule says a tree measurement is not written; the order asked for them.
- In "Repeating wordings with no row" I put the omission bullet in that section after the check of three candidates (that section, the "Unusual wording" pointer paragraph in Deal meaning, the vocabulary-criterion paragraph in the grammar intro); I did not stop to report the candidates first.
- The new bullet names examples «Эти лонги закрыл» (8760) and «Закрыл все эти позы с небольшим убытком» (9130).

## The wording C made false

- `reading.py` module docstring ("`references` lists the deals a message … names by tag, or its reply when it names none") and the `references` docstring ("each once in line order", "every tag of a line that holds nothing else"): 6.11.1 (a9da49f) rewrote both. I read the landed text after the apply: the module docstring now says "through the facts its rows yield, else by its own deal tag, else by its reply. A list of tags standing alone on its lines names nothing unless a row gives it meaning", and the function docstring says the facts' references come first, a bulk reference is left out, then the own tag (the one a line opens with, the one that ends a pinned message), then the reply. So the docstrings are fixed.
- Spec 0046, left unedited as history: Now ("read as the profile reads a fact's", the old docs rule); Profile ("read from the message's raw lines in the order the tags first appear, each tag once, by the reading helpers … the pin line and its lone-tag line, the carried tag of a tag line, the tag of a line under a pin"); Contact (112 of 164 name a reference, 89 resolved — stale; C gives 114 of 164, landed reading 129).
- The existing 6.4 test `test_lone_tag_line_adds_its_tags_after_the_opening_one` (message "#vet_l_5 посмотрим\n\n#ada_s_2" expecting VET and ADA) is the only one of the suite that breaks under C (full non-slow run under `cplugin`: 1 failed, 715 passed, 11 skipped); spec 0056 states it expects the opening tag alone. I did not see how 6.11.1 changed it.
- Phase note 06 and ARCHITECTURE mention the references only by pointer to the docs; nothing to change there.

## What lies in no file

- I have not seen the landed code of 6.11.1 and 6.12 beyond the docstrings, nor the run's diff, nor whether the 6.12 export test passed on the real OCR reader at 5fcfc95; the replay (cached evidence) and the case comparison are the evidence behind "50 of 55".
- The non-slow suite is 24 s on a clean tree; the 12-minute run was an artifact of the implementer's modified `pyproject.toml` and test file in the tree during my C run.
- Open for the heads, not decided by me: 8984, 9041, 9202 and 9224 name a deal by tag that the engine has not seen (the chain's first message was missed), so their holes are not recorded; the docs' limit sentence counts by reading, not by what the engine holds.
- My context at relief: moderate, no compact.
