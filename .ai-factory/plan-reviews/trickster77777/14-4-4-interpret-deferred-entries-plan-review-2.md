## Plan Review Summary

**Files reviewed:** the plan; task spec 0021 at rescue commit `e03b2be`; the previous plan review (`…-plan-review-1.md`); `docs/workloads/telegram-signals.md` (§ Interpreted facts, § Result contract Marks, § First channel text grammar including Reading the table, Accounting, Announcements, Repeating wordings with no row and Aliases); `table.py`, `profile.py`, `rows/outcomes.py`, `domain/channel/{facts,engine,__init__}.py`, `domain/signals/{results,__init__}.py`; `tests/profile_oracle.py`, `tests/profile_expectations.py`, `tests/test_profile_outcomes.py`, `tests/test_profile_oracle.py`; owner rulings O3 and O22; and the sample export texts of every message the plan cites.
**Risk level:** 🟢 Low

### Context Gates
- **Architecture: OK.** The profile modules import only `analyst.domain.channel`, `analyst.domain.signals` and the stdlib, which ARCHITECTURE § Dependency Rules allows. Moving `ENTRY_CLASSES` into `domain/signals/results.py` keeps the dependency direction, since the engine already imports `analyst.domain.signals`. It also cannot create an import cycle, because `signals` imports nothing from `channel`.
- **Rules: OK.** `RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The plan matches contract line 4.4 in `.ai-factory/roadmaps/trickster77777.md` and its `Spec:` 0021. Every case in the spec's **Tests** list appears in the plan's test tasks.

### Ground truth checked
- **Previous review's issues are fixed.**
  - Pin detection now needs a literal leading `📌`, then a `fullmatch` of the rest of the wording. Stripping one `📌` and then fullmatching a pattern that starts with the `TICKER` slot correctly rejects `📌📌 …`, `⚠️ …` and `• …`. A hand-built `⚠️` test pins this.
  - The out-of-date "Where sources disagree" section is gone. The Context now points at the spec's **Tag** pin and its **Tests** for 8742 and 8769.
- **Sample texts match the plan's expectations.**
  - 8700, 8719, 8748, 8749, 8767 and 8790 each open with a USDT pin and end on a lone, lowercase tag line. 8749's pin gives `4H`.
  - 8742 is «Новая отложка на 3 СП по голубым линиям, без тейка». The longer «Новая отложка» wins the overlap with «Отложка». The clause split at `,` leaves two fully accounted clauses, and the colour reason stays.
  - 8769 is «Отложка на 2 СП, без тейка», which gives `ENTRY_LEVELS_ON_CHART`.
  - 8790's remark «Готов снова купить, но только если даст ниже» spans the comma and beats the shorter remark «Если даст».
  - 8723 has no pin, so `read` gives `()`. No outcome row matches it, so it is `outside the vocabulary`.
  - 8712 has no action row, so the existing outcome path gives `outside the vocabulary`.
- **Tag regex.** Run over the whole sample export, every `#…` token except 9280's `#info` matches the planned `_TAG`.
- **Pins.** The commodity pins (8821, 8822, 8892) fit the two planned wordings. «Медь (XCUUSD)» (8893) and «Нефть (UKO)» (8946) correctly fit neither.
- **No regression in existing tests.**
  - The outcome tests run `interpret` on 8806, 8941, 9015, 9118 and 9165. None of these has a pin or a deferred row, so `read` stays empty and they keep their current outcomes.
  - `test_profile_oracle.py` never calls `interpret`.
  - The `Row` extension adds defaulted fields after `reason`, plus a non-init `alias_patterns`. Dataclasses only check default ordering among init fields, so this is fine. The reason check stays first, so `test_non_outcome_row_rejects_a_reason` still passes.
- **Cases.** 8790's case gives deal `trx_l_9`, `deferred entry`, `limit`, size `1`, and concrete levels and stop. The planned fact states no size, no levels and no stop, so `assert_matches` skips those elements and passes.
- **Cited check.** «Поставил новую отложку по дневке» cites `export 8767, 8723`, so `read_table` gives the ids `()` and `(8767, 8723)`. The planned `no_fact_at=(8723,)` and the rule "no fact agrees" are correct, and stay correct once a later row covers 8723's first line.

### Critical Issues
None.

### Positive Notes
- **Single matcher.** `read` and `accounted` share one matcher, so spans, overlap tie-breaks and clause boundaries cannot disagree between producing a fact and vetoing it. `read` carries no veto, as the spec's Contact requires.
- **Gap merge is order-proof.** Colour always replaces the reason, and «без тейка» never replaces the colour reason. So the colour reason wins in any order, and 8742's real text checks this.
- **Rescue cause is guarded.** The tag comes only from the last non-empty line, and a dedicated test (lone tag line followed by a text line) holds that rule.
- **Assumptions are stated.** The rules for qualifier references, uppercase-only ticker symbols, and pin-required rows taking no part in a pinless message are written out where the spec is silent. Each one agrees with the docs' rule that a row whose reference is absent takes no part.
- **Gap reasons.** All gap reasons live as constants in `gaps.py`, and no row writes a reason as a literal.

PLAN_REVIEW_PASS