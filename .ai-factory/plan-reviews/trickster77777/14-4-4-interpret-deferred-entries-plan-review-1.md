## Plan Review Summary

**Files reviewed:** the plan, task spec 0021 (as amended by rescue commit `e03b2be`), 0019 and 0020's shared pins, `docs/workloads/telegram-signals.md` (Interpreted facts, First channel text grammar, Repeating wordings with no row, Aliases), `table.py`, `profile.py`, `rows/outcomes.py`, `domain/channel/{facts,engine}.py`, `domain/signals/{results,__init__}.py`, `tests/profile_oracle.py`, `tests/profile_expectations.py`, `tests/test_profile_outcomes.py`, and the sample export texts of every message the plan cites.
**Risk level:** 🟢 Low

### Context Gates
- **Architecture — OK.** `Elements` and the readers import only `analyst.domain.channel`, `analyst.domain.signals` and the stdlib, which matches ARCHITECTURE § Dependency Rules. Moving `ENTRY_CLASSES` into `domain/signals` keeps the dependency direction correct, because the engine already imports from `analyst.domain.signals`.
- **Rules — OK.** `RULES.md` sets no project-specific rules.
- **Roadmap — OK.** The plan matches contract line 4.4 in `.ai-factory/roadmaps/trickster77777.md` and its `Spec:` 0021. Every case the spec's **Tests** lists appears in the plan's test task.
- **Baseline.** The gates pass today: `pytest` 188 passed, `pyright` reports 0 errors, `ruff` is clean.

### Ground truth checked
- **Sample texts.** 8700, 8719, 8748, 8749, 8767 and 8790 each open with a USDT pin and end on a lone tag line. 8742 is «Новая отложка на 3 СП по голубым линиям, без тейка». 8769 is «Отложка на 2 СП, без тейка». 8723 has no pin. 8712 holds listed tags and no row. The plan's expected facts match these texts.
- **Case results.** The cases for 8700, 8719, 8748, 8749 and 8790 are each one `deferred entry` result. Each has kind `limit`, a lowercase `deal` equal to the tag, and levels the gap-aware oracle skips. So `assert_matches` will pass on the facts as planned.
- **Pins.** The commodity pins (8821, 8822, 8892, 8929, 9095) match the plan's three pin wordings. 8893 «📌 Медь (XCUUSD) - 4H» and 8946 «📌 Нефть (UKO) - 24H» correctly do not, so their «Отложка» gives no fact.
- **`Row` extension.** The new fields have defaults and come after `reason`, and the reason check still runs first, so the existing `Row(...)` calls and `test_non_outcome_row_rejects_a_reason` keep working.
- **Clause accounting.** It handles 8790 correctly: the remark «Готов снова купить, но только если даст ниже» spans the comma and beats the shorter remark «Если даст». It also handles 9277's «т.к.» and the «100.5» remark.

### Critical Issues
None.

### Issues

1. **Pin detection accepts other pin wordings** (task "Pin and tag readers"). The plan builds the pin patterns with `compile_wording`. That function treats `📌` as a generic separator run, not as a literal character. I checked against the real compiler, and these lines all `fullmatch` the «📌 ⟨TICKER⟩ / USDT - ⟨TF⟩» pattern:
   - `⚠️ BTC / USDT - 1D`
   - `• BTC / USDT - 1D`
   - `📌📌 BTC / USDT - 1D`
   - `⚠️ Серебро XAG - 4H` matches the silver pin the same way.

   The spec says "a pin of any other wording is no pin" (**Pin**), and the docs say the same in First channel text grammar. The channel already starts lines with `⚠️` (9001). So a line like that would silently produce a `deferred entry` fact with a timeframe. That is a silent failure, and the planned hand-built "pin of another wording" test only catches it if the implementer happens to vary the emoji.

   **Fix:** require the literal `📌` at the start of the stripped line, then match the rest with the compiled wording. For example, `line.startswith("📌")` combined with `compile_wording` of the wording after `📌 `. Add one hand-built case where another emoji replaces `📌` (e.g. `⚠️ BTC / USDT - 1D`) and assert it yields no fact.

2. **The "Where sources disagree" section is out of date.** Rescue commit `e03b2be` already reconciled both disagreements it describes:
   - Contract line 4.4 now says "the tag in lowercase", not "the tag as written".
   - Spec 0021 **Tests** now gives 8769 "the `levels` gap reason `ENTRY_LEVELS_ON_CHART`" and gives `COLOUR_LINES_ON_CHART` only to 8742.

   The plan presents both as live conflicts it resolves on its own. An implementer or reviewer reading that will log `DEVIATION:` lines against a spec that already agrees. **Fix:** drop the section, or restate both points as plain spec pins (**Tag**; the 8742/8769 test bullet).

### Positive Notes
- **Rescue fix is pinned.** The tag resolution comes only from the message's last non-empty line. A dedicated test (lone tag line followed by a text line) holds that rule, which was the cause of the rescue.
- **Check ordering.** The reason check stays first in `__post_init__`, so the existing outcome-row test keeps its message.
- **Colour versus «без тейка».** The colour reason wins whatever the order: colour always replaces the reason, and «без тейка» never overwrites the colour reason. 8742 checks this on real data.
- **Cited check.** `test_profile_cited.py` asserts "no fact agrees" at a `no_fact_at` id rather than "no fact at all". That stays correct when a later task adds a row for 8723's «выбил остатки в БУ».
- **Gap reasons.** They live in one module and no row writes a reason as a literal, as the spec's Contact asks.