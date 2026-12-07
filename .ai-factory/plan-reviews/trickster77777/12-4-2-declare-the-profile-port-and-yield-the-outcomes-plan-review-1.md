## Plan Review Summary

**Plan:** 4.2 — Declare the profile port and yield the outcomes
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture — OK.** `ports/profile.py` and `profiles/traders_team/` fit the module template (`ports/` holds the Protocols; `profiles/` has one package per channel). The import limits match § "Dependency Rules": a profile imports the domain, `ports` and the standard library, and nothing in `domain/`, `ports/` or `adapters/` imports a profile.
- **Rules — OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap — OK.** The plan matches the contract line for 4.2 in `.ai-factory/roadmaps/` and its spec `0019-declare-the-profile-port-and-yield-the-outcomes.md`. Task 4.1 is committed (`29e3222`), so 4.2 is the next task.
- **Spec tree — OK.** I read the **Shared pins**, Outcome rows, Interpret, Tests and Rulings sections of spec 0019. I also read the docs sections § "First channel text grammar" (Reading the table, Outcomes without a fact) and § "Result contract" (Marks). The headings `### O4`, `O5`, `O10` and `O11` exist in `reference/telegram-signals/owner-answers.md`.

### What I checked against the code
- `MessageObservation`, `Content`, `AbsentMedia(kind: Literal["voice message","video","file"])`, `Photo` and `Poll` match how the plan uses them. `Outcome(kind, reason, source, message_id, time)` takes its arguments in the order the plan's whole-value comparison assumes, and `ReasonCategory` is exported from `analyst.domain.signals`.
- `ports/__init__.py` uses the `X as X` style. `.profile` sorts before `.source`, so Ruff's import order is easy to keep.
- I checked the sample through `read_sample()`. 8787 and 9284 have no text and `AbsentMedia("voice message")`, and they are the only text-less messages in the sample. 8941 has text and a photo, so it goes down the text branch. 9015, 9118 and 9165 match no row.
  - **9280 contains the word twice.** The first, «cреднесрочных лонгов», starts with a **Latin** `c`. The second, «среднесрочных сделок», is all Cyrillic, so the row still matches. The plan's claim is correct, but only because of the second occurrence.
- I built a quick prototype of the planned compiler: separator class, `[её]`, `re.IGNORECASE` and `(?<!\w)…(?!\w)`. Over the whole sample it matches the outcome rows in exactly 9280, 8806 and 8941.
- The planned `Row` shape works: a frozen, slotted dataclass whose `pattern` field has `init=False` and no default, set in `__post_init__` through `object.__setattr__`. Equality and hashing work.
- No wording in the docs repeats a slot name, so named groups never clash in `re`.
- The baseline is clean: `pyright` reports 0 errors, `ruff` passes and `pytest` passes 150 tests.

### Critical Issues
None.

### Issues (small; fix in the plan before implementation)

1. **An unknown slot fails without an error (`table.py`, `compile_wording`).** The plan lists seven known slots and sends "every other character" through `re.escape`. It does not say what happens to a `⟨…⟩` token that is not one of those seven, such as a Cyrillic `⟨Р⟩` typed for `⟨P⟩`, or `⟨n⟩`.
   - Such a token would be escaped as literal text and simply never match any message, with no error.
   - Later Phase 4 tasks copy many slotted wordings byte for byte, so this would be easy to hit.
   - **Fix:** add a step saying `compile_wording` raises `ValueError` on any `⟨…⟩` token outside {N, M, P, price, TICKER, TF, k}. Rows are compiled at import, so a mistake like this would then fail as soon as the module loads.

2. **The `⟨price⟩` group is ambiguous about `$`.** The plan says "a number with an optional `$` before or after it" and expects the group to be `"2.5"`. It does not say whether the `$` is inside or outside the named group.
   - Writing `(?P<price>\$?\d+(?:[.,]\d+)?\$?)` would pass this task's test.
   - Later tasks would then get `"82837$"` (8806) and fail when they build a `Decimal` from it.
   - **Fix:** state that the group holds only the number, `\$?(?P<price>\d+(?:[.,]\d+)?)\$?`, and add `«по 82837$»` → `"82837"` to the `compile_wording` test.

3. **The import list leaves out the package's own modules (`profile.py`).** "Imports are limited to `analyst.domain.channel`, `analyst.domain.signals`, `analyst.ports` (only if used) and the standard library."
   - Read literally, this forbids `from .rows.outcomes import OUTCOME_ROWS`, which `interpret` needs.
   - **Fix:** add "plus the profile package's own modules (`.table`, `.rows.*`)".

### Positive Notes
- The `Protocol` parameter is `MessageObservation` and not the `Observation` alias, as the **Shared pins** require. The plan also states the reason, so it survives a later widening of the alias.
- `pattern` is derived from `wording` in `__post_init__`, so the two cannot drift apart, and `compare=False` keeps equality based on the wording.
- The plan says rows match with `search` but take no part in the accounting. That keeps this task inside its scope and avoids building the clause accounting early.
- The tests cover the right things: the voice outcome is compared as a whole value (source, id and time); there are negative checks for a different word ending and a mixed-case positive check; and the Protocol assignment is checked by Pyright, which already covers `tests`.
- Test comments cite owner-answer headings, not phases or plan paths, which follows the documentation rule.