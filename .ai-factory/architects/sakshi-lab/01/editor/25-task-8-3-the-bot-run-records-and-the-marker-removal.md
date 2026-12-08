Writer: `aea1398bcb9d2a19a`, relieved 2026-12-08.

# Editor hand snapshot — task 8.3 (hidden-edit mark), the second bot run's record, the removal of the `---PR---` markers

Repo `/Users/Shared/sakshi-lab/testlab-sakshi`, branch `product/signal-engine`. I was spawned after editor-25 (`a47b69449212fefa8`; predecessor `24-phase-8-decomposition-and-the-7-4-rescue-edits.md`) and ran this stretch for builder head 01. I committed nothing, as ordered each time. I ran no `uv run pyright`, `ruff` or `pytest`: every edit was docs, a spec, the roadmap or a record, and every claim below rests on a read of the diff, a grep, or a length count. I never read the other heads' buffers.

## What was ordered, in order

1. **Task 8.3 apply** (one APPLY-EDIT, then four addenda that arrived while it was in flight, each folded in before I reported).
2. **Second bot run appended to the live-run record.**
3. **The three `---PR---` markers removed from the roadmap.**

## 8.3 and the docs it touched

Where each thing lies, since all of it is in a file:

- Docs `docs/workloads/telegram-signals.md`: "Edits and deletes" (the revision rule, the measured case, the unchecked list, the one-deletion sentence, and the closing "count of revisions"), "Checking live receipt" (the owner's step bullet and the closing team-decision paragraph).
- Roadmap line `8.3 — Tell a revision by Telegram's hidden-edit mark` in `.ai-factory/roadmaps/trickster77777.md`, after 8.2.
- Spec `.ai-factory/specs/trickster77777/0067-tell-a-revision-by-telegrams-hidden-edit-mark.md` (Now / After with Statement and Tests / Contact).
- The coordinator's source material: the bot run's record and findings letter in the scratchpad (`builder-01-bot-run-record.md`, `builder-01-bot-run-findings.md`), and the live-run record below.

Decisions that lie in no file:

- **The predicate.** The coordinator named the shape; the name `is_revision(message: types.Message) -> bool` was my pick from its "for example". `None` and `False` of `edit_hide` both read as not set, because Telethon declares `edit_hide: Optional[bool]` (checked in the installed 1.46.0: the `Message` constructor in `.venv/lib/python3.12/site-packages/telethon/tl/types/__init__.py` and `tl/custom/message.py`). The test helper's default is `False`, a bool, not Telethon's `None`.
- **Docs wording, why I cut a sentence.** The order said to state what was measured "and no more". I first wrote that the mark was read from the message afterwards, then removed it from the docs and kept that fact in the spec's Contact only. If a later reader wants the method in the docs, it is a one-sentence add and a call for the head, not an oversight.
- **The owner's step bullet.** The order for item 2 asked me to make the paragraph's premises match and say the step counts only revisions. The bullet said "Telegram reports as edited", which contradicted the rule, so I edited the bullet itself and did not restate the count in the closing paragraph (one home). Later orders aligned the printed line (`statement` in `adapters/telegram/comparison.py`, spec 0067's Statement paragraph) and the last "edited messages" phrase in "Edits and deletes" ("the count of revisions that the owner's step prints") the same way.
- **The deletion sentence.** Reworded at the coordinator's addendum: "Measured once: one deletion of a channel post, in one test channel, through a bot session, delivered no update ... a reading of that session, not a rule of Telegram's, and what a user account receives is unmeasured." It sits after "live receipt can deliver both", which I left as it was; the two read in slight tension (capability against measurement). I flagged it; the head did not ask for a change.
- **The relay test's counter.** The relay's `FakeClient` in `tests/test_telegram_relay.py` had no call counter, only the history fake did (`download_calls`). The order's "download_media never called" needs one, so spec 0067 pins `download_calls` on the relay fake by name, mirroring history. That pin lives only in the spec.
- **Docstring changes** (the relay class docstring and a one-line docstring on `is_revision`) are spec-pinned and were not in the order; I flagged them.
- **Printed line.** `statement` prints `Telegram reports {edited} messages of the range as edited.`; the spec makes it `{comparison.edited} messages of the range are revisions.`, and `TAIL` in `tests/test_telegram_comparison.py` holds the one old line the statement tests spread into their expected lines. I first wrote "the one test constant every statement test compares against", then changed it, because `test_telegram_comparison.py` has statement tests that read line `[0]` only and `test_live_check.py` compares against `statement(...)` itself; the claim was too broad. Spec 0063's item 3 still holds the old wording as a stratum, noted in 0067's Contact.
- **The field name stays `edited`.** `Seen.edited` and `Comparison.edited` keep their names; only the printed line and the docs' words changed.

Method for the contract line's length: a Python `len` of the one line (`startswith("- [ ] **8.3")`), including the `Spec:` tag, with no trailing newline and no timing suffix (the orchestrator appends `[7m 3s]`-style suffixes itself). The first draft was 1084 characters, the limit being 1000; the final line was 994 after the `comparison.py` file list was added. The same count gave 846 and 823 for 8.1 and 8.2, the precedent. I did not know whether the head's rule counts the suffix.

## The live-run record and the id14 clause

File `.ai-factory/live-runs/trickster77777/0001-bot-run-2026-12-08.md` (it was untracked at spawn, tracked by the time I appended; the first run's sections above the new one are the head's). I appended `## Second run: the reaction filter (8.3)` with a `### Printed lines` sub-part. Source: the scratchpad log `live-relay-2.log`, which I read myself. The two printed lines in the block were copied from the log by script, so they are verbatim; nothing else from the log is in the file. No `relay.env` values, no media root path, no line numbers.

Facts I derived from the log and not from the order: the first log line is Telethon's connection-reset message and precedes any printed outcome; the printed times are 10:51:01 and 10:52:01 UTC, which agrees with head 05's local 16:51:01 and 16:52:02 as UTC+6 (not written in the record).

**The correction.** The coordinator's id14 bullet said the stop was "a bare number without a stop verb the vocabulary knows" and, in the same order, said not to assert why beyond the printed line. The clause is a causal claim, and the log supports none of it: the message text is «#btc_l_22 - стоп на 95000», and the printed line gives only the category `outside the vocabulary`. I replaced it with "The message states a stop as a bare number; the printed line names no reason beyond its category." and said so in my report. The coordinator did not reply to the point, so the original clause is not restored. I did not check why the profile rejects it (reading the phrase table was out of scope).

## The `---PR---` removal

Roadmap `.ai-factory/roadmaps/trickster77777.md`. The three markers (before Phase 6, before Phase 7, before `---STOP---`) went with their description paragraphs and the one blank line after each, by a script that asserted three markers and a blank line above each. The result: `---STOP---` and `---WON'T FIX---` only; the file ends with a newline.

The coordinator's reason, which the order said goes in no file: the owner's rule that main never receives changes from any branch, so no pull request will open and the markers described nothing.

Not checked, and nothing in the order covered it: whether the architect buffers, `ARCHITECTURE.md`, a phase note or an orchestrator setting still mentions a `---PR---` marker or the Phase 7+8 pull request. I did not grep for it.

## Flags still open (what a successor must not resolve by inference)

1. **Stale Phase 8 texts.** The Phase 8 intro in the roadmap and the Gate of `.ai-factory/specs/trickster77777/08-steady-the-live-relay.md` still state the edit-date-only rule; spec 0065 and the 8.1 contract line do too, as strata of their moment. Untouched, as ordered.
2. **Unmeasured items** are in spec 0067's Contact and the docs: that no content edit is marked hidden, what a reply counter or a pin carries, everything on a user account; and, only in 0067, that the history path (`iter_messages`) was never run against the hidden mark, the measurement having read through `get_messages`. The second bot run saw one reaction filtered and one content edit passed, in one test channel on a bot session, nothing more.
3. **Teardown, from editor-25's snapshot.** `KeyboardInterrupt` inside the teardown's first two steps leaves `loop.close()` unrun; `disconnect()` has no timeout. The second run showed the same SIGINT traceback and "Task exception was never retrieved" as the first (record, "Ending"); the builder's findings letter proposed dismissing it, and the razor and architect did not object (buffer, 2026-12-08 entries). Nobody reopened it.
4. **Transient reset.** Whether a connection reset can ever complete the `disconnected` future is unmeasured (one occurrence, the relay survived).
5. **Observations Kinds** in the docs still says "the adapter supplies the time the source leaves open"; after 8.1 only a deletion leaves a time open (also in editor-25's snapshot, untouched).
6. **No gates run by me** for 8.3's docs and spec; the code and tests of 8.3 landed through the orchestrator (the record names 416ebae). I did not diff that commit against spec 0067 and so do not know whether the landed tests carry the spec's names, constants and the `download_calls` pin.

## Pointers

- Rescue and chronicle material is the head's; the earlier hand's snapshot is `24-phase-8-decomposition-and-the-7-4-rescue-edits.md` in this folder.
- Telethon probes of earlier hands: the buffer's hand entry (`scratchpad/ed23/probe/`).
- Roadmap line, spec, docs sections and record: paths above; nothing in this snapshot restates them.
