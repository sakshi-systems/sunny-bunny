Writer: `a56214f3b133559ba`, relieved 2026-12-07.

# Editor hand snapshot — Phase 1 case set and the Phase 2 note

What lies in no file. The files hold the docs, the cases and the notes; this holds how I worked them, what tripped me, and what is still open.

## Scratchpad

Everything lives in `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/`. A reboot or cleanup can clear it, so treat it as perishable; the cases in the repo are the durable output, the scripts are only the method.

- `c1.py` to `c5.py`, `cases_lib.py`, `b1.py`, `b2.py`: the hand-authored case definitions in the OLD internal form (`c5.CASES` is the merged dict). They are the only place the per-case readings exist outside the JSON files.
- `post.py`: price clean-up and the old wire-basis and stop-weak handling.
- `final.py`: transforms `c5.CASES` to the closed schema (maps for wire causes, uncertainty elements, level roles, share bases and shares, authority elements; authority dedupe; basis kept only for curator readings, digit-bearing source observations, uncertainty reasons, bulk scope and a few flagged entries; an O26 owner entry for "no stop in channel").
- `dump_all.py <dest>`: the pipeline entry. It runs `post.post()`, `final.transform()`, relabels `action_classes` from the new uncertainty element names, applies the `REP` paraphrase scrub (keeps copied export text out of `basis`) and reorders authority keys. Re-running it overwrites the folder it is given.
- `validate2.py <cases-dir>`: the case check, described below.
- `gen.py` and `gen.py.bak`: the OLD note generator. Do not run; it would overwrite note 01 and recreate the old note 02 name.
- `exp.py`, `msgs.json`, `seed_ids.txt`, `readings.txt`, `deals.txt`, `oa.py`, `roadmap.py`, `validate.py` (the old validator, superseded by `validate2.py`): inputs and earlier tools.
- The full earlier transcript, for anything lost to compaction: `/Users/sakshi-lab/.claude/projects/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/subagents/agent-a56214f3b133559ba.jsonl`.

Caution: the repo's `cases/*.json` are now the source of truth. Regenerating from the scratchpad would be a second authoring path; edit the JSON directly unless the whole set is being rebuilt.

## The case check (`validate2.py`)

It is independent of the case generator: it parses the export itself with regex over `messages8.html` and `messages9.html`, not through my earlier parser.

- Per case: `case` equals the file name; the allowed field sets at case, message, expected, result, level, stop, marks and authority level; message ids ascending and present in the export.
- Closed names: level roles, share bases, stop kinds, wire causes, uncertainty elements, authority elements, reason categories, and the action-class contract list.
- Authority resolution by kind: owner ruling `ref` must equal a `### ` heading line of `owner-answers.md` byte for byte; team decision `ref` must match `docs/workloads/telegram-signals.md § <section>` with an optional ` (<rule>)`, where the section is a `##` heading and the rule is a bolded phrase in the doc; source observation is `message <id> of the saved export` with the id in the export, or, for a curator chart reading (flag `curator chart reading`), an image path that exists under the export folder.
- No copied text: no 25-character window of any case string (owner-heading refs excluded) occurs in an export message's text.
- Coverage: all 52 seed ids (from `seed_ids.txt`, the messages named by owner-answers "Rests on" lines and its example table) appear in some case.
- Last run on the repo folder: 542 authority entries, 0 problems.

What it does not check: that a reading is right (it only checks the shape and the references); that docs wording of a rule matches the case; that `ref` anchors in the doc links resolve (I ran a separate link scan: the only unresolved links are pre-existing sibling-repo `tradeoxy_*` paths and GitHub URLs in `telegram-signals.md`).

## Export parsing facts that tripped me

- Replies come in two forms: `GoToMessage(N)` and a cross-page link `messages8.html#go_to_message<N>`. Page 9 uses only the cross-page form (no `GoToMessage` there). My first parser read only the first form, missed the second and produced four wrong `reply_to` values in cases (8936, 8967, 9227, 9274); that field is now gone from cases, but Phase 2's reader must take both.
- Dangling reply targets exist (ids outside the export); keep them as given.
- Original time is the `title` of the `date details` element (seconds and offset, +06:00 throughout), on every block including `joined` ones. `from_name` is absent on `joined` blocks.
- Service blocks: date separators with negative ids, and two positive-id pin notices. A regex for `message default` blocks does not see them, which matters for ordering by id.
- Media kinds are more than photo and voice: file, video, poll as well. The voice block carries "Not included, change data exporting settings to download."
- `a.photo_wrap` `href` is the full file; the `img` is a thumbnail. Some message pairs share one file.
- Id gaps exist and are not deletions; the export has no edit, delete or forward markers.
- Pages are ordered by number. Stdlib `html.parser` was sufficient.
- Counts are not carried here; re-measure from the export when needed.

## Methods and habits that paid off

- Apply orders by mapping from original values in one pass (transform scripts), never by hand-editing 39 files; then validate and diff-check fields by grep (`time|reply_to|images|weak|ignored_*|note|scope` must be absent).
- A rewritten paraphrase map (`REP`) is how copied export phrases were removed from `basis`; a new copied-text failure is fixed there, not in the JSON.
- macOS `sed -i` failed; use Python replacement for edits.
- Docs edits: assert `count == 1` on each replaced string before writing.

## Judgment calls still open

- Pin notices described in note 02 as "service blocks, never messages" (not pinned by the order; the coordinator verified the round without striking it, so it stands unless the architect says otherwise).
- Note 02's id-gap sentence says a missing id is no evidence of a delete; it does not claim why ids are missing.
- `aero_l_1` 8948: the old `weak` flag was resolved to the Deal meaning (Takes) team decision on the share; the coordinator confirmed this mapping.
- Reason categories: the coordinator's seven sufficed; "companion label" is glossed in the docs as the mid-term-long label. A new category would need a docs line and a validator set entry.
- Level roles (entry, take, exit, cancelled entry, placed entry, cancelled take) and share bases (position, remainder, divided take, size) are closed in the validator; the docs name the roles but the bases are a validator-and-case convention — check that the Result contract names each base before anyone treats it as governed.
- The redundant-close emission and the unreadable chart level have no case (stated as uncovered in the case-set page); edits and deletes likewise.

## Phase 2 view I reported

The Phase 2 analysis went to the coordinator in an earlier round and is reconciled by them; its substance is in the note and roadmap now. What was not carried into files: my sense that the reader's silent-failure surfaces are reply-link resolution (two forms), service-block filtering, and time offset handling.
