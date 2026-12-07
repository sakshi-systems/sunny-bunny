# Plan: Carry a line's tag to the tagless lines below it

## Context
In `_analyse` of `src/analyst/profiles/traders_team/reading.py`, a line that opens with no tag gets no tag unless the message opens with a pin. A row with reference `"tag"` on such a line therefore takes no part. This is why the take wordings of 8947 («Закрыл еще половину остатка по текущей цене») and 9113 («Закрыл 1/3 позы») yield no fact today; `read` returns `()` for both. This task adds the carried tag.

The governing rule is in three places:
- the task spec `.ai-factory/specs/trickster77777/0031-carry-a-lines-tag-to-the-tagless-lines-below-it.md`;
- the **Shared pins** Tag bullet of `0021-interpret-deferred-entries.md`;
- `docs/workloads/telegram-signals.md` (Reading the table, the tag reference).

How the code stands now (`bb766b4`):
- `read` over 8803 already yields two `pending cancel` facts, for `zec_l_10` and `trx_l_9`.
- `read` over 9119 yields `()`.
- The take rows in `rows/takes.py` already hold «закрыл половину остатка» and «закрыл ⟨N⟩/⟨M⟩ позы». `compile_wording` treats «е» and «ё» as equal and ignores case. So once these lines carry the tag, 8947 matches a half-of-remainder take and 9113 matches a 1/3-of-position take.
- «по текущей цене» and «Без БУ пока» belong to rows of later tasks (4.11 and 4.10), so they add nothing here.

## Settings
- Testing: yes (the task names `tests/test_profile_carried_tag.py`)
- Logging: minimal
- Docs: no

## Tasks

### Baseline

- [ ] **Record the export verdicts before any edit**
  Files: none (no committed artifact)
  Do this before the first edit to `reading.py`. At that point the working tree's `reading.py` is still the `bb766b4` version.
  - Run an uncommitted script, kept outside the repository (e.g. under a temp directory). It calls `TradersTeamProfile().interpret` on every observation of `reference/telegram-signals/ChatExport_2026-11-02_sample` and writes each message's verdict to a temp file: its facts, or its outcome's category and reason.
  - Do not use `git stash` or any other command that rewrites the working tree. The tree holds uncommitted changes to tracked files this task does not own (`.ai-factory/architects/...`), and live sessions write to them.
  - If `reading.py` has already been edited, take the baseline from a separate `git worktree` at `bb766b4` instead.

### Reading

- [ ] **Keep the carried tag in `_analyse`** (depends on Record the export verdicts before any edit)
  Files: `src/analyst/profiles/traders_team/reading.py`
  In `_analyse`, keep a local `carried: TagReference | None = None` while the existing `for index, line in enumerate(raw)` loop walks the lines in order. Inside the loop:
  - **Pin line and lone tag lines:** they stay skipped by the existing `continue` (`index == pin_index or _is_lone_tag_line(line)`). A lone tag line therefore never sets the carried tag and never takes it.
  - **Line that opens with a tag:** when `opening = _TAG.match(line.lstrip())` is not `None`, the line's tag is `_tag_reference(opening)`, as now. Also set `carried` to that tag. Only lines that are not lone tag lines reach this point, so "opens with a tag and holds more than tags" already holds here.
  - **Line that opens with no tag, in a pinned message** (`pin_index is not None`): the line takes `message_tag`. This is the existing last-lone-tag-line rule, unchanged. Do not read `carried` here.
  - **Line that opens with no tag, in an unpinned message:** the line takes `carried`. Blank lines do not touch `carried`, so blank lines between the tagged line and the tagless line make no difference.
  - **Line above every tag-setting line:** `carried` is still `None`. `_references_of` already returns `None` for a `"tag"` row when the tag is `None`, so such a row takes no part.

  Leave unchanged: `listed`, `strip_tags`, `_candidates`, `read`, `accounted` and the merge logic. If the module docstring or a comment describes which tag a line takes, update it to the carried-tag rule. Comments must not cite the roadmap, a task number or `.ai-factory/` paths.

### Tests

- [ ] **Add `tests/test_profile_carried_tag.py`** (depends on Keep the carried tag in `_analyse`)
  Files: `tests/test_profile_carried_tag.py`
  Follow the pattern of `tests/test_profile_takes.py`:
  - a module-scoped `sample` fixture over `SavedExportReader(SAMPLE)`;
  - a `hand_built(text)` helper that builds a `MessageObservation` with `reply_to=None`;
  - assertions on `read(...)` from `analyst.profiles.traders_team.reading`;
  - a `# O2 — Shares` or `# O22 — …` comment on each test naming the ruling it pins. Both rulings are headings in `reference/telegram-signals/owner-answers.md`.

  Cases:
  - **8947:** `read` yields exactly one `partial take`. Its `TagReference.tag` is `"chr_l_5"`, and it has one take level with share `Fraction(1, 2)` on base `remainder` (O2).
  - **9113:** `read` yields exactly one `partial take` for `"xag_l_3"`, with one take level of share `Fraction(1, 3)` on base `position` (O2).
  - **8803:** `read` yields exactly two facts, both `pending cancel`: `zec_l_10` first, then `trx_l_9`. No fact has the reference `link_l_11` (O22). This pins that a `"tag"` row on «А вот эти 2 лимитки снял:» or on the closing paragraph adds no cancel under the carried `link_l_11`.
  - **Hand-built, wording above a tagged line:** «закрыл половину» on the first line, then a line that opens with a deal tag and carries text no row matches (e.g. `#btc_l_1 - смотрю дальше`). `read` yields `()`.
  - **Hand-built, wording above a lone tag line:** «закрыл половину» followed by the lone tag line `#btc_l_1`. `read` yields `()`.
  - **9119:** `read` yields `()`.
  - **Hand-built, three lone tag lines:** three lone tag lines followed by the line «закрыл половину». `read` yields `()`.

  Optionally also check a hand-built unpinned message where a blank line separates the tagged first line from «закрыл половину». It yields one take for that tag.

### Verification

- [ ] **Run the gates and confirm no export verdict changed** (depends on Add `tests/test_profile_carried_tag.py`)
  Files: none (no committed artifact)
  - Run `uv run pytest`, `uv run pyright` and `uv run ruff check .`. Every landed test must stay green.
  - Run the baseline script again on the edited tree and diff its output against the recorded baseline. This checks the requirement in the task spec's Contact section that the `interpret` verdict on each export message stays the same at the landed rows.
  - New facts in `read` do not change a verdict. 8947 and 9113 must stay `not processed` / `outside the vocabulary`, because the first line of each is unaccounted.
  - If any message's verdict changes, stop and report it rather than adjusting rows.
  - Delete the temp script and its output files afterwards. If a `git worktree` was used, remove it with `git worktree remove`.