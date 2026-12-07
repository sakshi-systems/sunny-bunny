## Plan Review Summary

**Files Reviewed:** 9. These are `table.py`, `reading.py`, `rows/pendings.py`, `rows/remarks.py`, `rows/announcements.py`, `gaps.py`, `domain/channel/facts.py`, `tests/test_profile_pendings.py` and `tests/profile_oracle.py`, plus the spec 0024, the contract line in `roadmaps/trickster77777.md` and the docs table rows.
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture:** OK. The profile imports only from the domain: `BulkReference` comes from `analyst.domain.channel`, which `table.py` already imports `FactStop` from. That matches the rule in ARCHITECTURE.md that a profile imports the domain, `ports` and the standard library only. No new boundary is crossed.
- **Rules:** OK. RULES.md sets no project-specific rules.
- **Roadmap:** OK. The plan carries out contract line 4.7 in `roadmaps/trickster77777.md`. That line is the first open task below the `[x]`/`[ ]` boundary, and its `Spec:` tag points to `specs/trickster77777/0024-interpret-pending-cancels.md`. The plan covers every point in the spec's **After** section (rows, tests, rulings O7/O17/O22/O23) and respects every **Contact** point:
  - «Кроме товарки» is a gap on `deal`, not a ticker exception.
  - `#link_l_11 - этот откупился` yields no fact.
  - The selector, tickers and direction of the bulk fact are asserted by hand.
- **Docs table:** OK. The six wordings in the plan match the rows of `docs/workloads/telegram-signals.md` (First channel text grammar, Add-ons and pendings) byte for byte. None of them cites an `export N` id, so `EXPECTED` needs no new entries, as the plan says.

### Verification performed
- **Current code matches the plan's description.** `_references_of` returns `()` for `"bulk"`, so a bulk action row would hit the `ValueError` in `_candidates` ("its reference has no reading"). The `_Span.references` comment does name "bulk" and needs the update the plan describes. `with_gap` and `DEAL_NOT_NAMED` already exist, and `BulkReference.selector` accepts `"all remaining pendings"`.
- **Scratch monkeypatch re-run.** I re-ran the plan's experiment against the sample export and the case files. All five messages (8716, 8706, 8803, 9001, 9046) give the facts the plan expects, `accounted` is `True` for each, and the oracle (`mismatches`) is empty.
  - 8716 replies to 8711, but the tag still wins.
  - 8803 gives `zec_l_10`, then `trx_l_9`, and nothing for `link_l_11`.
  - 9001 gets its `deal` gap from the separate qualifier-only line «* Kроме товарки», through the existing nearest-action-row logic.
  - 9046's «которые не откупились» is covered by its remark.
- **Full plan applied in a throwaway worktree.** I made all the source changes there, including the `Row.bulk` field, the `__post_init__` guard and the split `_references_of` arm. Results: `uv run pytest` 241 passed, `uv run pyright` 0 errors, `uv run ruff check .` clean. No existing test regresses (outcomes, cited, entries, oracle). I then removed the worktree.
- **Guard is consistent.** The guard "a bulk action row needs its selector, and only it" fits all existing rows: none of them uses reference `"bulk"`. The `()` fallback in the `"bulk"` arm can't be reached by an action row once the guard exists, so it does no harm.

### Critical Issues
None.

### Positive Notes
- **Bulk reference.** Putting the bulk selector on the row as optional data, checked in `Row.__post_init__`, keeps `read` unchanged. It also leaves a clean extension point for task 4.12 (`tickers by exception`), and the plan rightly leaves that task's work out of scope.
- **Deliberate gaps.** The plan states why the cancel rows list no `levels` gap: the case results carry no uncertainty. That avoids a silent mismatch with the oracle.
- **No duplicate remark.** Leaving «этот откупился» to its existing remark avoids a second row for it.
- **Test design.** The tests pin the bulk selector by hand because the oracle skips bulk references. That closes the one silent-failure surface this task adds.

PLAN_REVIEW_PASS