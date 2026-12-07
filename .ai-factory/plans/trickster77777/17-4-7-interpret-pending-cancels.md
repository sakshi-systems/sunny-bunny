# Plan: 4.7 — Interpret pending cancels

## Context
Lifted pendings yield no fact today. This task adds the pending-cancel rows to `rows/pendings.py`: the single-tag cancels, the listed-tag cancel and the two bulk "all remaining pendings" cancels, plus the «Кроме товарки» qualifier. It also gives the reading layer a way to state a `BulkReference` for rows with reference `"bulk"`. Today `_references_of` in `reading.py` returns `()` for `"bulk"`, so `_candidates` would raise `ValueError` on a bulk action row. The rows are governed by the docs table (`docs/workloads/telegram-signals.md`, First channel text grammar, the «снял отložку»…«Кроме товарки» rows) and by spec `.ai-factory/specs/trickster77777/0024-interpret-pending-cancels.md`.

I already tried this shape with a scratch monkeypatch: the planned rows plus a bulk reference that returns `(BulkReference("all remaining pendings", (), None),)`. Without any other change, it gives the expected facts for 8716, 8706, 8803 (`zec_l_10`, then `trx_l_9`; no fact for `link_l_11`), 9001 (gap on `deal`) and 9046. `accounted` is `True` for all five, because the remarks «этот откупился», the 8803 tail and «Которые не откупились» are already in `rows/remarks.py`. None of the new rows cites an `export N` message, so `tests/profile_expectations.py` / `EXPECTED` needs no new entries.

## Settings
- Testing: yes (the task names `tests/test_profile_pendings.py`)
- Logging: none
- Docs: no

## Tasks

### Bulk reference in the reading layer

- [ ] **Let a bulk action row state its selector**
  Files: `src/analyst/profiles/traders_team/table.py`, `src/analyst/profiles/traders_team/reading.py`
  - In `table.py`, add an optional field `bulk: BulkReference | None = None` to `Row`. Import `BulkReference` from `analyst.domain.channel`, next to the existing `FactStop` import. Comment the field: "The selector a row with reference "bulk" states."
  - Extend `Row.__post_init__`: an action row with reference `"bulk"` needs a `bulk`, and any other row has none. Raise `ValueError` in the style of the existing messages, e.g. `f"Row {self.wording!r}: a bulk action row needs its selector, and only it"`.
  - In `reading.py` `_references_of`, split the `case "bulk" | "none":` arm. `"bulk"` returns `(row.bulk,)` when `row.bulk` is set, else `()`. `"none"` still returns `()`.
  - Update the `_Span.references` comment: an empty tuple now means a row with reference `"none"`, or a non-action row.
  - Leave the rest of `read` alone. A bulk fact keys on `(BulkReference, "pending cancel")`, and the qualifier line logic already reaches it, since a line of qualifiers alone acts on the last action row before it.
  - Do not add ticker or slot-driven selectors. Task 4.12 (spec 0029) extends the bulk reference for `tickers by exception`.

### Pending cancel rows

- [ ] **Add the cancel rows and the «Кроме товарки» qualifier** (depends on Let a bulk action row state its selector)
  Files: `src/analyst/profiles/traders_team/rows/pendings.py`
  - Add `_pending_cancel(slots) -> Elements`: `action_class="pending cancel"`, `execution_kind="limit"`, `levels=()`, `size=None`, `stop=None`, `gaps=()`. Text names no level, so the fact states none and lists no levels gap (case results carry no uncertainty).
  - Add `_deal_not_named(elements, slots) -> Elements`, returning `with_gap(elements, Uncertainty("deal", DEAL_NOT_NAMED))`. Import `with_gap` from `..table` and `DEAL_NOT_NAMED` from `..gaps`; the constant already exists.
  - Add a module constant `_ALL_REMAINING_PENDINGS = BulkReference("all remaining pendings", (), None)`.
  - Append these rows to `PENDING_ROWS` after the existing rows, in the docs table's order, with each wording byte-for-byte as the table writes it:
    - `Row("снял отложку", role="action", reference="tag", build=_pending_cancel)`
    - `Row("снял эту отложку", role="action", reference="tag", build=_pending_cancel)`
    - `Row("А вот эти ⟨N⟩ лимитки снял:", role="action", reference="listed tags", build=_pending_cancel)`. The ⟨N⟩ slot states nothing, so the build ignores it.
    - `Row("ВСЕ оставшиеся отложки пока что снял", role="action", reference="bulk", build=_pending_cancel, bulk=_ALL_REMAINING_PENDINGS)`
    - `Row("Снял все оставшимся отложки", role="action", reference="bulk", build=_pending_cancel, bulk=_ALL_REMAINING_PENDINGS)`
    - `Row("Кроме товарки", role="qualifier", reference="none", effect=_deal_not_named)`. This follows the `reference="none"` convention of the qualifier rows in `rows/announcements.py`. It must not be read as a ticker exception (spec Contact).
  - Do not add a row for «этот откупился». It is already a remark in `rows/remarks.py`, so the `#link_l_11` line of 8803 yields no fact.

### Tests

- [ ] **Pin the cancels in `tests/test_profile_pendings.py`** (depends on Add the cancel rows and the «Кроме товарки» qualifier)
  Files: `tests/test_profile_pendings.py`
  Extend the existing module. Reuse its `sample`/`cases` fixtures, `only_fact` and `assert_matches`, and import `BulkReference` and `DEAL_NOT_NAMED`. Each test's leading comment cites the ruling it pins: `O17`, `O22`, `O23` or `O7`, as in the existing tests.
  - **8716 and 8706**, parametrized as `("dusk_l_4", "DUSK")` and `("wlfi_l_1", "WLFI")`, both long. Cite O22 and O17. Assert one fact with `TagReference(tag, ticker, "long")`, `action_class == "pending cancel"`, `execution_kind == "limit"`, `levels == ()`, `stop is None`, `size is None`, `timeframe is None`, `gaps == ()`, then `assert_matches`. In 8716 the tag wins over the reply link (reply_to 8711).
  - **8803**. Cite O22 and the several-deals cancel. Assert exactly two facts, both `pending cancel` with kind `limit` and no levels, with references `TagReference("zec_l_10", "ZEC", "long")` and then `TagReference("trx_l_9", "TRX", "long")` in that order. Assert that no fact names `link_l_11`, then `assert_matches` against `cases[8803]`.
  - **9001**. Cite O23 and O7. Assert one fact whose `reference == BulkReference("all remaining pendings", (), None)`, with `pending cancel`, `limit`, `levels == ()` and `gaps == (Uncertainty("deal", DEAL_NOT_NAMED),)`, asserted by hand. Also `assert_matches` against `cases[9001]`; the oracle does not compare bulk references, so the hand assertions carry the selector.
  - **9046**. Cite O23. Same as 9001 but `gaps == ()`, then `assert_matches` against `cases[9046]`. The «которые не откупились» clause is accounted by its remark.
  - Run `uv run pytest`, `uv run pyright` and `uv run ruff check .` to confirm the whole suite, including `test_profile_cited.py` and `test_profile_entries.py`, stays green.