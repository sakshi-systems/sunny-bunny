## Plan Review Summary

**Files reviewed:** `reading.py`, `table.py`, `rows/announcements.py`, `rows/remarks.py`, `gaps.py`, `tests/test_profile_entries.py`, `tests/test_profile_cited.py`, `tests/profile_expectations.py`, `tests/profile_oracle.py` (`assert_matches` and the fact-matching helpers it calls), `tests/test_profile_outcomes.py`, task specs 0021 and 0022, the phase 4 note, and the docs sections *First channel text grammar* and *Interpreted facts*. I also checked the plan's claims against the saved export and the case set.
**Risk level:** 🟢 Low

### Context Gates
- **Roadmap:** OK. 4.5 is the first open line after 4.4 `[x]` in `.ai-factory/roadmaps/trickster77777.md`, and its `Spec:` tag points to `0022-interpret-market-entries-and-hedge-shorts.md`. The plan covers every item of the contract line and of the spec's **After**: both rows, the listed-tags reference, the list row and the list-line qualifier, and all eight case messages plus the three hand-built cases.
- **Governing spec:** OK. The row order in the plan matches the Announcements table: «С текущих», «Хэдж-шорт», the list row, the list line, then «на ⟨N⟩ СП». The gaps and execution kinds match the cells. The reading rules match the docs: the list row's 📌 line is its own wording, listed tags are tags alone on their lines or in one «|» row, and a fact's size comes from the list line that names its tag's ticker.
- **Architecture:** OK. All changes stay inside the profile package and add no imports outside the domain.
- **Rules:** `RULES.md` sets no project-specific rules. No violations found.

### Verification of the plan's assumptions
- **One-letter ticker.** `_TAG` uses `[0-9A-Za-z]+`, so `#h_l_1` reads as ticker `H`. Confirmed.
- **Remarks already listed.** All five remarks of 8720, 8722 and 8753 are in `rows/remarks.py`. Confirmed.
- **8833 has no pin.** `_pin_timeframe("📌 Открыл хэдж-шорты на 1D-ТФ:")` returns `None`. So `timeframe`, `pin_index` and `message_tag` are all `None`. The tags row `#btc_s_6 | #eth_s_5 | #xrp_s_2` passes `_is_lone_tag_line` and is skipped as a clause. Confirmed.
- **The new wordings match.** I compiled them with `compile_wording`:
  - «Открыл хэдж-шорты на ⟨TF⟩-ТФ:» matches the 📌 line with `TF='1D'`. The span covers the trailing `:`, so the clause stays whole and only the 📌 is left over.
  - «⟨k⟩) ⟨TICKER⟩ - на ⟨N⟩ СП» matches `1) BTC - на 3 СП` and `3) XRP - на 1 СП` with the expected slots. That span is longer than «на ⟨N⟩ СП», so `_accept` keeps it.
  - «Хэдж-шорт» does not match inside «хэдж-шорты» or «хэдж-шортов» (8833, 8940), because of `(?!\w)`.
- **8833 is fully accounted.** No clause of 8833 is left over, so `interpret` returns the facts.
- **No other test breaks.** I swept the export for «с текущих» and «хэдж»:
  - 9286 and 9174 have no pin and no tag, so they give no fact.
  - 8721 and 9294 have no tag or no valid pin.
  - 8712, 8803, 8811 and 8940 match no listed-tags row.
  - The outcome tests (9015, 9118, 9165) do not contain the new wordings.
  - `EXPECTED` in `profile_expectations.py` holds only the «по дневке» row, so `test_profile_cited.py` is unaffected.
- **Case set agrees.** For 8720, 8722, 8753, 8884, 8808 and 8833, the planned facts agree with the case data under `assert_matches`. That includes the 8833 sizes 3, 3 and 1, its deal order `btc_s_6`, `eth_s_5`, `xrp_s_2`, and kind `not stated` with the execution-kind gap. 9202 and 9286 are not in the case set, and the plan correctly asserts them by hand.
- **The reader redesign is sound.**
  - Keys stay deduplicated in `bases`, and facts keep insertion order, which is the tags row's order.
  - With `last_keys`, a qualifier line reaches every fact of a listed-tags row.
  - The ticker join compares against `TagReference.ticker`, which is already uppercase, using `slots["TICKER"].upper()`.
  - The guard for an action row without a reference still works with tuples.
  - `read` stays free of a veto.
- **`Elements.timeframe` is consistent with 0022.** Spec 0022 says the list row "builds … with `timeframe` the slot ⟨TF⟩". A build returns `Elements`, so the field has to live there. It is the last field and has a default, so every existing keyword construction stays valid.

### Critical Issues
None.

### Positive Notes
- The plan cites the exact authorities and checks its assumptions against the code before relying on them.
- The `(?!\w)` boundary and the longest-wording rule are used on purpose to settle the «Хэдж-шорт»/«хэдж-шорты» and list-line/«на ⟨N⟩ СП» overlaps, with no special cases.
- Generalising `_Span.reference` to a tuple of references gives the later listed-tags rows (4.7 «А вот эти ⟨N⟩ лимитки снял:», and 4.12) a mechanism they can reuse unchanged.
- The tests include both negative edges the spec asks for: the tag inside the bracket in 9202, and the tag whose ticker no list line names.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0021-interpret-deferred-entries.md` — The **Shared pins** › Row entry lists the fields of `Elements` as `action_class`, `execution_kind`, `levels`, `size`, `stop` and `gaps`, and says "the reader adds … `timeframe`". Once 4.5 lands, `Elements` also has an optional `timeframe` that a wording can state (the list row's ⟨TF⟩), and the reader falls back to the pin only when it is `None`. The later Phase 4 specs link to these shared pins. The pin's field list should be updated to name the stated timeframe and its fallback to the pin, so a later task does not take it as the complete set.

PLAN_REVIEW_PASS