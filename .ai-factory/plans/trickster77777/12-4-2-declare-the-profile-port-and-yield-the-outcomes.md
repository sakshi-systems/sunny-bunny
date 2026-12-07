# Plan: 4.2 — Declare the profile port and yield the outcomes

## Context
This task declares `ChannelProfileProtocol` in `ports/` and adds the first channel profile, `TradersTeamProfile`, as a new package under `profiles/traders_team/`. The profile returns an `Outcome` for every message. Here that means voice messages, the three outcome rows and the `not processed`/`outside the vocabulary` default. The task also lays down `Row` and `compile_wording`, which the later Phase 4 tasks build on.

The task spec `.ai-factory/specs/trickster77777/0019-declare-the-profile-port-and-yield-the-outcomes.md` is authoritative, and its **Shared pins** are mandatory. The matching rules come from `docs/workloads/telegram-signals.md` § "First channel text grammar" (Reading the table, Outcomes without a fact) and § "Result contract" (Marks).

I checked the sample export through `SavedExportReader`:
- 8787 and 9284 have no text and `AbsentMedia("voice message")`, and they are the only text-less messages in the sample.
- 9280 contains «среднесрочных» twice. The first occurrence starts with a Latin `c`; the second, «среднесрочных сделок», is all Cyrillic and is the one that matches.
- 8806 contains «средняя ТВХ» in the middle of a line.
- 8941 contains «можно было и подождать» between commas.
- 9015, 9118 and 9165 match no row.

Outcome rows match **anywhere inside a line** (`search`, not `fullmatch`) but only on whole words. They take no part in clause accounting, which belongs to a later task.

## Settings
- Testing: yes (the task names `tests/test_profile_outcomes.py`)
- Logging: none
- Docs: no

## Tasks

### Port

- [ ] **Declare `ChannelProfileProtocol`**
  Files: `src/analyst/ports/profile.py` (new), `src/analyst/ports/__init__.py`
  - Follow the shape of `ports/source.py`: `class ChannelProfileProtocol(Protocol)` with the single method `def interpret(self, observation: MessageObservation) -> tuple[Fact, ...] | Outcome: ...`.
  - Import `Fact` and `MessageObservation` from `analyst.domain.channel` and `Outcome` from `analyst.domain.signals`.
  - Type the parameter as `MessageObservation`, never the `Observation` alias, so a later widening of the alias never hands a profile an edit or a delete.
  - Re-export it from `ports/__init__.py` as `from .profile import ChannelProfileProtocol as ChannelProfileProtocol`. It goes before the existing `.source` line to keep Ruff's import order.
  - The method is the Protocol's only member. `read` and the accounting predicate are not part of it.

### Profile package

- [ ] **Row type and wording compiler** (depends on Declare `ChannelProfileProtocol`)
  Files: `src/analyst/profiles/__init__.py` (new, empty), `src/analyst/profiles/traders_team/table.py` (new)

  **`Row`**
  - In `table.py`, define the aliases `RowRole = Literal["action", "qualifier", "outcome", "remark"]` and `RowReference = Literal["tag", "listed tags", "reply", "bulk", "none"]`.
  - `Row` is `@dataclass(frozen=True, slots=True)` with these fields:
    - `wording: str` — the docs' wording byte for byte, with slots written `⟨N⟩`.
    - `pattern: re.Pattern[str]`
    - `role: RowRole`
    - `reference: RowReference`
    - `reason: ReasonCategory | None`, with `ReasonCategory` imported from `analyst.domain.signals`. It is set only on outcome rows.
  - Derive `pattern` from `wording` so the two cannot fork: declare it `field(init=False, repr=False, compare=False)` with no default, and set it in `__post_init__` through `object.__setattr__(self, "pattern", compile_wording(self.wording))`.

  **`compile_wording(wording: str) -> re.Pattern[str]`** tokenizes the wording into separators, slots and literal characters:
  - **Separators.** A run of separators becomes one regex token matching one or more separators in the text. Separators are whitespace, `,`, `:`, `(`, `)`, `~`, `«`, `»`, `"`, `*`, `•` and emoji. Do not treat `.` or `,` as a separator inside a number.
    - Define the emoji coverage as a module-level character class with these ranges:
      - `\U0001F000-\U0001FAFF` and `\u2600-\u27BF`
      - arrows `\u2190-\u21FF`
      - `\u2300-\u23FF` (⌛ ⏰)
      - `\u2B00-\u2BFF` (⬆ ⬇ ⭐ ⬛; 9173 opens with «⬆️»)
      - `\u203C` and `\u2049` (‼ ⁉)
      - the keycap mark `\u20E3`, the variation selector `\uFE0F` and the zero-width joiner `\u200D`
  - **Slots.** Each slot becomes a named group named after the slot. The group captures only the slot's value and never a surrounding symbol.
    - ⟨N⟩, ⟨M⟩ and ⟨P⟩ are whole numbers `\d+`.
    - ⟨price⟩ compiles to `\$?(?P<price>\d+(?:[.,]\d+)?)\$?`. The optional `$` before or after the number stays outside the group, so 8806's `82837$` gives `"82837"`. `2.5` and `2,5` are each one number.
    - ⟨TICKER⟩ is an alphanumeric ticker.
    - ⟨TF⟩ is a timeframe in the pin header's form, digits plus a letter unit such as `4H` or `1D`.
    - ⟨k⟩ is the whole number of a list line.
  - **Unknown slots.** Any `⟨…⟩` token whose name is not one of `N`, `M`, `P`, `price`, `TICKER`, `TF` or `k` raises `ValueError` naming the token and the wording. This catches typos such as a Cyrillic `⟨Р⟩` or `⟨n⟩`. Rows compile at import, so the error surfaces when the module loads instead of the row silently never matching.
  - **Literal characters.** Every other character goes through `re.escape`, except the four letters `е`, `ё`, `Е` and `Ё`. Each of these, lowercase or capital, becomes `[её]`, so «ВСЕ» in a wording matches «всё» and «ВСЁ».
  - **Flags and word boundaries.** Compile with `re.IGNORECASE`, which covers the capitals of every letter, including the `[её]` class. Wrap the whole pattern in `(?<!\w)` … `(?!\w)` so whole words only match: «среднесрочных» does not match «среднесрочные», and «закрыл» does not match inside «закрылся».
  - Imports are the standard library (`re`, `dataclasses`, `typing`) plus `analyst.domain.signals`.

- [ ] **Outcome rows** (depends on Row type and wording compiler)
  Files: `src/analyst/profiles/traders_team/rows/__init__.py` (new, empty), `src/analyst/profiles/traders_team/rows/outcomes.py` (new)
  - Add the module constant `OUTCOME_ROWS: tuple[Row, ...]` holding the docs table's three outcome rows in table order. Each has `role="outcome"` and `reference="none"`:
    1. «среднесрочных» with reason `"companion label"`
    2. «средняя ТВХ» with reason `"commentary"`
    3. «можно было и подождать» with reason `"commentary"`
  - Copy the wordings byte for byte from the docs. The voice message is not a wording row; `interpret` handles it from the media kind.
  - The `reason` field is the only place a category is written for these rows.

- [ ] **`TradersTeamProfile.interpret`** (depends on Outcome rows)
  Files: `src/analyst/profiles/traders_team/profile.py` (new), `src/analyst/profiles/traders_team/__init__.py` (new)
  - Add `class TradersTeamProfile` with no state and no constructor arguments.
  - `interpret(self, observation: MessageObservation) -> tuple[Fact, ...] | Outcome` always returns an `Outcome` in this task. The `Outcome` takes `source`, `message_id` and `time` from the observation. Use a small private helper `_outcome(observation, kind, reason)`.
  - **No text** (`content.text is None`):
    - If the media is `AbsentMedia` with kind `"voice message"`, return `no signal` / `voice message`.
    - Otherwise (video, file, poll, photo or no media), return `not processed` / `outside the vocabulary`.
  - **With text:** split it with `splitlines()`. Loop over `OUTCOME_ROWS` in order, and inside that over the lines. The first row whose `pattern.search(line)` hits returns `no signal` with `row.reason`.
  - **Otherwise** return `not processed` / `outside the vocabulary`.
  - **Imports:**
    - `analyst.domain.channel`, `analyst.domain.signals`, `analyst.ports` (only if used), the standard library, and the profile package's own modules (`.table`, `.rows.outcomes`).
    - No adapter, config, app or third-party import.
  - In `traders_team/__init__.py`, add `from .profile import TradersTeamProfile as TradersTeamProfile`.
  - Nothing in `domain/`, `ports/` or `adapters/` imports `profiles`.

### Tests

- [ ] **Profile outcome tests** (depends on `TradersTeamProfile.interpret`)
  Files: `tests/test_profile_outcomes.py` (new)
  - **Fixture.** Use a module-scoped fixture that reads the sample export through `SavedExportReader`, following `read_sample` / `SAMPLE` in `tests/test_saved_export_reader.py`.
  - **Rulings.** Each test cites the ruling it pins in a short comment by its owner-answers heading (O4, O5, O10, O11). Never cite a phase, plan or `.ai-factory` path.
  - **Profile cases:**
    - 8787 and 9284 → `Outcome("no signal", "voice message", obs.source, obs.message_id, obs.time)`, compared as a whole value so source, id and time are pinned (O11).
    - 9280 → `no signal` / `companion label` (O10).
    - 8806 and 8941 → `no signal` / `commentary` (O5).
    - 9015, 9118 and 9165 → `not processed` / `outside the vocabulary` (O4).
    - Hand-built text-less `MessageObservation`s with aware UTC time, parametrized over `AbsentMedia("video")`, `AbsentMedia("file")`, `Poll("q", ("a",))` and `Photo("p.jpg")` → `not processed` / `outside the vocabulary`.
    - A hand-built line «среднесрочные» → not `companion label`, so `not processed`. «Можно было и ПОДОЖДАТЬ» → `commentary`.
    - `profile: ChannelProfileProtocol = TradersTeamProfile()` type-checks, and two `interpret` calls on one observation return equal results.
  - **`compile_wording` cases:**
    - `compile_wording("средняя ТВХ")` matches «срёдняя твх», an «ё» written where the wording has «е».
    - `compile_wording("ВСЕ")` matches «всё», with a capital «Е» in the wording.
    - `compile_wording("по ⟨price⟩")` gives the `price` group `"2.5"` on «по 2.5» and `"82837"` on «по 82837$».
    - `compile_wording` raises `ValueError` on a wording with an unknown slot, such as «по ⟨n⟩».

- [ ] **Run the gates** (depends on Profile outcome tests)
  Files: none
  Run `uv run pyright`, `uv run ruff check .` and `uv run pytest` from the repository root. Fix any strict-typing issues, especially `re.Match` group access and the Protocol's union return, until all three pass.