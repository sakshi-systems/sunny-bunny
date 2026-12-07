## Plan Review Summary

**Plan:** 4.2 — Declare the profile port and yield the outcomes
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture: OK.** The module template in `.ai-factory/ARCHITECTURE.md` already lists `ports/` for the Protocols and `profiles/` as "one package per channel". The import limits in the plan match § "Dependency Rules": a profile imports the domain, `ports` and the standard library, and nothing in `domain/`, `ports/` or `adapters/` imports a profile.
- **Rules: OK.** `.ai-factory/RULES.md` sets no project-specific rules.
- **Roadmap: OK.** In `.ai-factory/roadmaps/trickster77777.md`, 4.1 is `[x]` and 4.2 is the first `[ ]` line, so this is the next task. The plan matches that contract line and its spec `0019-declare-the-profile-port-and-yield-the-outcomes.md`.
- **Spec tree: OK.** I read the spec's **Shared pins**, Outcome rows, Interpret, Tests, Rulings and Contact sections. I also read the docs § "Result contract" (Marks) and § "First channel text grammar" (Reading the table, Outcomes without a fact). The headings `### O4`, `### O5`, `### O10` and `### O11` exist in `reference/telegram-signals/owner-answers.md`.

### What I checked against the code
- **Domain types.**
  - `MessageObservation`, `Content`, `AbsentMedia(kind: Literal["voice message","video","file"])`, `Photo(path)` and `Poll(question, answers)` all match how the plan uses them.
  - `Outcome` is a frozen dataclass with fields in the order `(kind, reason, source, message_id, time)`, so the plan's whole-value comparison is valid.
  - `Fact` is exported from `analyst.domain.channel`, and `Outcome` and `ReasonCategory` from `analyst.domain.signals`.
- **Ports.**
  - `ports/__init__.py` uses the `X as X` style, and `.profile` sorts before `.source`.
  - The plan types the parameter as `MessageObservation` and never as the `Observation` alias, as the pins require.
- **Pyright.** `[tool.pyright]` has `include = ["src/analyst", "tests"]`, so the test that assigns the profile to a `ChannelProfileProtocol` variable is type-checked.
- **Sample, read through `read_sample()`.**
  - 8787 and 9284 are `Content(text=None, media=AbsentMedia("voice message"))`.
  - The pin headers use `1D` and `4H`, which fits the plan's ⟨TF⟩ form.
- **Prototype of the planned compiler.** I built the separator class, `[её]`, `re.IGNORECASE` and `(?<!\w)…(?!\w)`. Over the whole sample, the three outcome rows match exactly 9280, 8806 and 8941.
- **Earlier review.** The plan now includes the three fixes from plan-review-1: the `ValueError` on an unknown slot, `$` kept outside the `price` group, and the package's own modules allowed as imports.

### Critical Issues
None.

### Issues (small; fix in the plan before implementation)

1. **«е»/«ё» are not equal when the wording has a capital letter (`table.py`, `compile_wording`).**
   - **What the plan says:** "Every other character goes through `re.escape`, except «е»/«ё», which become `[её]`", and `re.IGNORECASE` "covers Е/Ё".
   - **Why that isn't enough:** `re.IGNORECASE` only covers capitals when the wording letter is a lowercase `е`/`ё` turned into `[её]`. A capital `Е` that goes through `re.escape` matches `е`/`Е` but never `ё`/`Ё`.
   - **I confirmed it:** a prototype of `compile_wording("ВСЕ")` does not match «всё», while `compile_wording("все")` matches «ВСЁ».
   - **Why it matters:** the docs state "the letters «е» and «ё» compare equal" with case ignored. Later Phase 4 tasks copy wordings with capital `Е` byte for byte, for example «ВСЕ оставшиеся отложки пока что снял» and «Закрыл все оставшиеся лонги, КРОМЕ:». A message written with «Ё» would then miss its row with no error.
   - **Fix:**
     - Map all four letters `е`, `ё`, `Е` and `Ё` to `[её]`; `re.IGNORECASE` then covers the capitals.
     - Add a `compile_wording` test with a capital in the wording, for example `compile_wording("ВСЕ")` matches «всё».

2. **The emoji separator class misses common emoji blocks (`table.py`, `compile_wording`).**
   - **What the plan defines:** emoji as `\U0001F000-\U0001FAFF`, `\u2600-\u27BF`, `\uFE0F` and `\u200D`.
   - **What it leaves out:** the docs count every emoji as a separator. Emoji this misses include arrows `\u2190-\u21FF`, `\u2B00-\u2BFF` (⬆ ⬇ ⭐ ⬛), `\u2300-\u23FF` (⌛ ⏰), `\u203C` and `\u2049` (‼ ⁉), and the keycap mark `\u20E3` (as in «1️⃣»).
   - **Evidence in the sample:** 9173 opens with «⬆️». The `\uFE0F` after the arrow is in the class, but U+2B06 itself is not.
   - **Why fix it now:** this does not change any result in this task. But the class is a shared pin that later rows and the clause accounting build on, so it is cheap to complete here.
   - **Fix:** add these ranges to the module-level emoji class.

### Positive Notes
- `pattern` is derived from `wording` in `__post_init__` with `init=False, compare=False`, so the two cannot drift apart. Equality and hashing stay based on the wording.
- The `price` slot keeps `$` outside its named group, and the test pins «по 82837$» → `"82837"`. This protects later `Decimal` construction.
- An unknown slot raises `ValueError` when the module loads, so a typo such as `⟨Р⟩` or `⟨n⟩` fails loudly instead of the row never matching.
- Outcome rows use `search` and take no part in the accounting, which leaves the clause accounting to the reading task.
- The voice-message test compares the whole `Outcome` value, so source, message id and time are all pinned.
- The negative case «среднесрочные» and the mixed-case case «Можно было и ПОДОЖДАТЬ» test the whole-word and case rules directly.
- Test comments cite owner-answer headings rather than phases or `.ai-factory` paths, as the documentation rule requires.