## Code Review Summary

**Files Reviewed:** 9 (7 source and test files, plus the empty `profiles/__init__.py` and `rows/__init__.py`)
**Risk Level:** 🟢 Low

I ran `uv run pyright`, `uv run ruff check .` and `uv run pytest` in a separate worktree at `c0e4c5f`. Pyright reported 0 errors, Ruff passed, and all 171 tests passed. I also ran the profile over the whole sample export. Exactly five messages come out as `no signal`: 8787 and 9284 as voice messages, 8806 and 8941 as commentary, and 9280 as a companion label. The other 571 are `not processed` / `outside the vocabulary`. This matches the plan and the docs table § "Outcomes without a fact".

### Context Gates
- **Architecture — OK.** `ports/profile.py` and `profiles/traders_team/` fit the module template. The profile imports only `analyst.domain.*` and its own package modules. `adapters/`, `domain/` and `ports/` do not import `profiles`, as § "Dependency Rules" requires.
- **Rules — OK.** `RULES.md` sets no project-specific rules.
- **Roadmap — OK.** The task is line 4.2 in `.ai-factory/roadmaps/trickster77777.md`, and its `Spec:` tag points to spec 0019. The diff meets the spec's **Shared pins**:
  - Package and class layout.
  - The Protocol, typed on `MessageObservation`.
  - `Row` fields.
  - The wording rules.
  - Outcome fields taken from the observation.
  - The text-less message rule.
  - Each test cites its ruling by the owner-answers heading.
- **Deviations — both accepted.**
  - The `SAMPLE` path is defined inside the test file. This is correct, because `tests/` is not an importable package.
  - `reason` now defaults to `None`. That is reasonable on its own, but it causes the first issue below.

### Critical Issues

None of these break current behaviour. Both are inside this task's files, so they count as findings.

1. **An outcome row with no `reason` is accepted and then silently never fires.** This is in `src/analyst/profiles/traders_team/table.py` (`Row.__post_init__`) and `src/analyst/profiles/traders_team/profile.py` (the `if row.reason is None: continue` guard).
   - **Why it matters:** the spec pins `reason` as "a `ReasonCategory` on an outcome row, else `None`". Because `reason` now defaults to `None`, `Row("…", role="outcome", reference="none")` builds without complaint; I confirmed this by running it. `interpret` then skips that row with `continue`. A forgotten `reason=` means the row never matches and nothing reports it.
   - **Inconsistency:** the module already fails at import on an unknown slot. The same approach should apply here.
   - **Fix:** enforce the rule in `Row.__post_init__`:
     ```python
     if (self.role == "outcome") != (self.reason is not None):
         raise ValueError(f"Row {self.wording!r}: reason is required on an outcome row and only there")
     ```
     - Keep the `continue` in `interpret` only to narrow the type for Pyright, or replace it with an `assert`. Once the constructor enforces the rule, the branch cannot be reached.
     - A one-line test using `pytest.raises(ValueError)` pins the check.

2. **Invisible characters are written literally in `_EMOJI` in `src/analyst/profiles/traders_team/table.py`.**
   - **What I found:** the line `"⃣️‍"` holds raw U+20E3 (keycap), U+FE0F (variation selector) and U+200D (zero-width joiner); I checked with `od -c`. The neighbouring ranges `☀-➿`, `←-⇿`, `⌀-⏿`, `⬀-⯿` and `‼⁉` are also raw characters. The plan gave all of these as `\uXXXX` escapes.
   - **Why it matters:** a reader or reviewer cannot see the last line's contents. An editor, formatter or copy-paste can drop or normalize these characters without any visible change in the diff. The keycap and joiner are what make `1️⃣`-style and joined emoji count as separators, so losing one silently changes how wordings match.
   - **Fix:** write the class with escapes, as the plan specified:
     ```python
     _EMOJI = (
         "\U0001f000-\U0001faff"
         "\u2600-\u27bf"
         "\u2190-\u21ff"
         "\u2300-\u23ff"
         "\u2b00-\u2bff"
         "\u203c\u2049"
         "\u20e3\ufe0f\u200d"
     )
     ```

### Positive Notes
- `pattern` is an `init=False` field set in `__post_init__`, so a row's pattern cannot drift from its wording.
- Rows compile when the module imports, and an unknown slot raises `ValueError` that names the slot and the wording. A typo such as `⟨n⟩` or a Cyrillic `⟨Р⟩` fails at load.
- `_between_digits` keeps a decimal comma inside a number in the wording. The `⟨price⟩` group leaves `$` outside the value, so `82837$` gives `"82837"` and `$2,5` gives `"2,5"`.
- `(?<!\w)…(?!\w)` together with `re.IGNORECASE` and the `[её]` class does what § "Reading the table" asks. I confirmed a non-breaking space and `•` count as separators, and `средняя ТВХ82` does not match.
- The voice-message tests compare the whole `Outcome`, so `source`, `message_id` and `time` are pinned. The implementer also added a `2,5` price case beyond the plan.

## Deferred observations
- Affects: the later Phase 4 tasks that add rows whose wording ends in a separator (for example «Закрыл все оставшиеся лонги, КРОМЕ:» and «Открыл хэдж-шорты на ⟨TF⟩-ТФ:») — `compile_wording` turns a separator run at either end of a wording into `[…]+`, so the text must contain at least one separator there. I confirmed that `compile_wording("КРОМЕ:")` does not match a line that ends in «КРОМЕ» without the colon. This follows the plan's "one or more" and no current row is affected, so changing it now would contradict the plan. The task that first adds such a row should decide whether a separator at the start or end of a wording may be absent at a line boundary. § "Reading the table" says separators count "in the wording and in the text alike" and does not settle this.