## Plan Review Summary

**Plan:** 4.6 — Interpret add-ons and pending changes
**Risk Level:** 🟢 Low

### Context Gates
- **Roadmap:** OK. The plan matches the 4.6 contract line in `.ai-factory/roadmaps/trickster77777.md` and its task spec `0023-interpret-add-ons-and-pending-changes.md`, including its Rows, Tests, Rulings and Contact sections. 4.7 will add its rows to the same `rows/pendings.py`, so creating the file now is right.
- **Governing spec:** OK. The five wordings and their facts match the «Add-ons and pendings» table in `docs/workloads/telegram-signals.md`. The tie-break order (announcements, then add-ons and pendings, then listed remarks) matches the «Overlap ties» pin in 0021 Shared pins.
- **Architecture:** OK. The new rows module sits beside `announcements.py` and `remarks.py` in `profiles/traders_team/rows/`. No engine or domain change is needed.
- **Rules:** OK. `.ai-factory/RULES.md` sets no counter-default rules.
- **Rulings:** OK. O17, O18 and O24 all exist under those headings in `reference/telegram-signals/owner-answers.md`.

### Verification against the codebase
I checked the plan against the code without changing the repository. I built the five planned rows in a scratch module outside the repo, patched them into `reading._ROWS` in the planned order, and ran these checks:
- **Cited messages:** I read the export messages directly. None of 8779, 8804, 8701, 8768, 8774, 8974, 8975 or 9123 has a pin, and each line that carries an action opens with its deal tag. So `reference="tag"` with no `requires_pin` resolves correctly, as the plan assumed.
- **Facts on the cited messages:** `TradersTeamProfile.interpret` gives exactly the facts the plan's tests assert:
  - 8779: one `add-on` on `bnb_l_19`, kind `limit`, size 2, timeframe None, levels gap only. The «Без тейка» line reaches it and leaves it unchanged.
  - 8804: one `add-on` on `btc_l_22`, kind `limit`, size 3. Every remark line is accounted for, so the result is a tuple and not an `Outcome`.
  - 8701 and 8768: one `pending change` each, kind `limit`, no stop, no size, levels gap only.
  - 8774: as 8701 and 8768, but with size 3.
  - 8974, 8975 and 9123: as 8701 and 8768. «снова поменял отложку» wins the overlap.
- **Case oracle:** `mismatches()` from `profile_oracle` returns nothing for 8779, 8804, 8701, 8768 and 8774.
- **Hand-built message:** `#btc_l_22 - доберу ETH еще` gives one `add-on` on `TagReference("btc_l_22", "BTC", "long")` with kind `None`. The line is accounted for.
- **Expectation entry:** `read_table()` parses «снова поменял отложку» with export ids (8974, 8975, 9123) and no case ids. So the planned `EXPECTED` entry is picked up by `test_profile_cited.py` with no edit to that file.
- **Full suite:** with the patched rows, all 232 existing tests pass.
- **Whole-export sweep:** about 95 «поменял отложку» messages and the cited add-ons change from an outcome to facts. No other message changes, so there is no collateral effect.
- **Plan's claims about existing code:** all hold.
  - `_size` covers `add-on` and `pending change`.
  - `_by_colour` sets `limit` only on an add-on.
  - `_without_take` leaves non-entry classes unchanged.
  - `_timeframe` gives non-entry classes no timeframe.
  - The `Row.__post_init__` checks accept action rows with a build, no effect and `requires_pin=False`.

### Critical Issues
None.

### Positive Notes
- The plan names the real helpers (`Elements`, `Row`, `replace`, the gap constants) and follows the existing style of `announcements.py`.
- It leaves the add-on's kind as `None` without a colour qualifier, as the Contact section of the task spec requires. It gives a pending change no stop and no stop gap, so the engine reports the held stop.
- The expectation literal is written from the docs table and not from the code, which matches the rule in the header of `profile_expectations.py`.
- The hand-built test with another ticker pins the case that could otherwise fail silently: the ⟨TICKER⟩ slot must not rename the deal.

PLAN_REVIEW_PASS