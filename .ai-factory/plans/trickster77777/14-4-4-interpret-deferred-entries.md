# Plan: 4.4 — Interpret deferred entries

## Context
Right now `TradersTeamProfile.interpret` returns only an `Outcome`, and no message produces a fact. This task adds the profile's reading layer: `read` returns the facts of every action row that matches, and `accounted` vetoes them when a clause is left unaccounted. It also adds the first action rows, the four deferred-entry announcements with their qualifiers, and the listed remarks. A pinned announcement then becomes a `deferred entry` `Fact` that the engine can consume, with the tag in lowercase and the ticker in uppercase.

What governs this:
- The task spec `.ai-factory/specs/trickster77777/0021-interpret-deferred-entries.md`. Its **Shared pins** are also relied on by the later Phase 4 tasks. Its **Tag** pin gives the lowercase tag, and its **Tests** give 8742 `COLOUR_LINES_ON_CHART` and 8769 `ENTRY_LEVELS_ON_CHART`.
- The 4.2 task spec 0019 (**Shared pins**).
- `docs/workloads/telegram-signals.md` § "First channel text grammar" (Reading the table, Accounting, Announcements, Repeating wordings with no row, Aliases) and § "Interpreted facts".

Assumptions where the spec is silent:
- Qualifier rows take reference `"none"`.
- In a clause with no row or remark match, a ticker that counts as a symbol is an uppercase Latin-and-digit token.
- An action row that needs the pin, in a message without one, takes no part in the accounting, the same as a row whose reference is absent.
- A tag "stands alone on its line" when the line, with its tags removed, holds no letter or digit. A trailing mark such as `,` or « - » is allowed.

## Settings
- Testing: yes (the task names `tests/test_profile_entries.py` and `tests/test_profile_cited.py`)
- Logging: minimal
- Docs: no

## Tasks

### Row model and gap reasons

- [ ] **Gap reason constants**
  Files: `src/analyst/profiles/traders_team/gaps.py`
  - Add seven module-level `str` constants with the exact texts the spec's **Gaps** pin gives:
    - `LEVELS_ON_CHART` = "the levels are on the chart"
    - `ENTRY_LEVELS_ON_CHART` = "the entry levels are on the chart"
    - `COLOUR_LINES_ON_CHART` = "the number and the prices of the coloured lines are on the chart"
    - `STOP_ON_CHART` = "the level of the stop is on the chart"
    - `ACTION_CLASS_NOT_STATED` = "the message does not state the action class"
    - `EXECUTION_KIND_NOT_STATED` = "the message does not state the execution kind"
    - `DEAL_NOT_NAMED` = "the exception names no deal tag"
  - No row ever writes a reason text as a literal.

- [ ] **`Elements`, `ENTRY_CLASSES` and the extended `Row`** (depends on Gap reason constants)
  Files: `src/analyst/profiles/traders_team/table.py`, `src/analyst/domain/signals/results.py`, `src/analyst/domain/signals/__init__.py`, `src/analyst/domain/channel/engine.py`
  - Add `Elements` to `table.py`, a frozen, slotted dataclass with these fields:
    - `action_class: ActionClass`
    - `execution_kind: ExecutionKind | None`
    - `levels: tuple[Level, ...]`
    - `size: Decimal | None`
    - `stop: FactStop | None`
    - `gaps: tuple[Uncertainty, ...]`
  - Move `ENTRY_CLASSES` out of the engine:
    - Move the definition from `src/analyst/domain/channel/engine.py` to `src/analyst/domain/signals/results.py`, beside `ActionClass`, keeping its value and type exactly.
    - Re-export it from `src/analyst/domain/signals/__init__.py` as `ENTRY_CLASSES as ENTRY_CLASSES`.
    - The engine imports it from `analyst.domain.signals` and drops its own definition. Its behavior is unchanged.
    - The qualifier effects and `read`'s timeframe rule import it from `analyst.domain.signals`. No profile module writes the classes out again.
  - Add a helper to `table.py`, `with_gap(elements, gap: Uncertainty) -> Elements`. It replaces any existing gap on the same element, or appends the gap if there is none.
  - Extend `Row` with new fields that all have defaults, so the existing `Row(...)` calls in `rows/outcomes.py` and `tests/test_profile_outcomes.py` keep working:
    - `build: Callable[[Mapping[str, str]], Elements] | None = None`
    - `effect: Callable[[Elements, Mapping[str, str]], Elements] | None = None`
    - `requires_pin: bool = False`
    - `aliases: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = ()` — pairs of an alias wording and the slot values it states, kept hashable.
  - Add a non-init field `alias_patterns: tuple[re.Pattern[str], ...]`, with `compare=False` and `repr=False`, compiled with `compile_wording` in `__post_init__`.
  - Order of checks in `__post_init__`:
    1. The existing reason check runs **first**, unchanged, so that `tests/test_profile_outcomes.py::test_non_outcome_row_rejects_a_reason` still gets a `ValueError` whose message mentions "reason".
    2. Then the new checks: an action row needs `build` and no `effect`; a qualifier row needs `effect` and no `build`; outcome and remark rows have neither. Each check raises `ValueError` naming the row's wording.
  - The profile modules import only `analyst.domain.channel`, `analyst.domain.signals` and the stdlib, per ARCHITECTURE § Dependency Rules.

### Rows

- [ ] **Listed remarks** (depends on `Elements`, `ENTRY_CLASSES` and the extended `Row`)
  Files: `src/analyst/profiles/traders_team/rows/remarks.py`
  - Add `REMARK_ROWS: tuple[Row, ...]`, holding every listed remark of the docs' "Repeating wordings with no row".
  - Include both groups: the repeating ones («Сделка закрыта» … «см. скрин») and the case-message ones («Но это рисковая сделка» … «Плюс будет гораздо больше свободной ликвидности на откуп в случае более сильной коррекции»).
  - Each wording is copied byte for byte from the docs file, slots included (⟨P⟩, ⟨N⟩, ⟨price⟩), with role `"remark"` and reference `"none"`.

- [ ] **Announcement and qualifier rows** (depends on `Elements`, `ENTRY_CLASSES` and the extended `Row`)
  Files: `src/analyst/profiles/traders_team/rows/announcements.py`
  - Add `ANNOUNCEMENT_ROWS: tuple[Row, ...]`. Its order is the docs table's order, which the matcher uses as the final tie-break.
  - Action rows «Отложка», «Новая отложка», «Здесь поставил новую отложку» and «Поставил новую отложку по дневке»:
    - role `"action"`, reference `"tag"`, `requires_pin=True`;
    - one shared `build`: `deferred entry`, kind `limit`, `levels=()`, `size=None`, `stop=None`, gaps `levels` (`LEVELS_ON_CHART`) and `stop` (`STOP_ON_CHART`);
    - «по дневке» adds nothing.
  - Qualifier rows (role `"qualifier"`, reference `"none"`):
    - «на ⟨N⟩ СП»: sets `size=Decimal(N)` on `ENTRY_CLASSES`, `add-on` and `pending change`. Its alias is `("на всю малину", (("N", "1"),))` (O12).
    - «без тейка»: on `ENTRY_CLASSES`, sets the `levels` gap to `ENTRY_LEVELS_ON_CHART`, unless the current `levels` gap is already `COLOUR_LINES_ON_CHART`.
    - «по голубым линиям» and «по желтым линиям»: on `ENTRY_CLASSES`, set the `levels` gap to `COLOUR_LINES_ON_CHART`; on `add-on`, set the execution kind to `limit` (O17).
  - Any class a qualifier does not name passes through unchanged.
  - Because colour always replaces the reason and «без тейка» never replaces the colour reason, the colour reason wins whatever the order.

### Reading

- [ ] **Pin and tag readers** (depends on Announcement and qualifier rows)
  Files: `src/analyst/profiles/traders_team/reading.py`
  - Pin:
    - The wordings are «📌 ⟨TICKER⟩ / USDT - ⟨TF⟩», «📌 Серебро (XAG) - ⟨TF⟩» and «📌 Золото (XAUT) - ⟨TF⟩».
    - `compile_wording` treats `📌` as an ordinary separator, so it cannot be relied on for the marker. A stripped line is a pin only when it starts with the literal `📌` and the text after that single `📌` (stripped) `fullmatch`es one of the three wordings with the leading `📌 ` removed: «⟨TICKER⟩ / USDT - ⟨TF⟩», «Серебро (XAG) - ⟨TF⟩» and «Золото (XAUT) - ⟨TF⟩», each compiled with `compile_wording`.
    - So `⚠️ BTC / USDT - 1D`, `• BTC / USDT - 1D` and `📌📌 BTC / USDT - 1D` are no pin.
    - The message has a pin when its first non-empty line is one.
    - The timeframe is the `TF` group as written. The pin's ticker is never read.
  - Tag regex: `_TAG = #(?P<ticker>[0-9A-Za-z]+)_(?P<side>[lLsS])_(?P<serial>\d+)(?![0-9A-Za-z_])`.
  - `read_tag(text: str) -> TagReference | None`, public inside the package:
    - returns the first tag in `text`;
    - `tag` is the tag lowercased, without `#`; `ticker` is uppercased; `direction` is `"long"` for l/L and `"short"` for s/S;
    - a trailing mark is not part of the tag (`#vet_l_5,` gives `vet_l_5`), and `#info` does not match.
  - `strip_tags(line: str) -> str` removes every tag from a line before any wording is matched.
  - A tag **stands alone on its line** when `strip_tags(line)` contains no letter or digit.
  - Resolve a `"tag"` row's reference this way:
    1. If the row's own line opens with a tag (with or without « - » after it), that tag.
    2. Otherwise, if the message opens with a pin, the reference is the tag of the message's last non-empty line. It counts only when that line is a lone tag line. An earlier lone tag is never searched for.
    3. Otherwise the reference is absent.
  - `"reply"` is present when `reply_to` is set; `"bulk"` and `"none"` are always present.

- [ ] **`read`** (depends on Pin and tag readers, Listed remarks)
  Files: `src/analyst/profiles/traders_team/reading.py`
  - Signature: `read(observation: MessageObservation) -> tuple[Fact, ...]`. It returns `()` when there is no text.
  - Shared matcher, used by both `read` and `accounted`:
    - Work line by line. Skip the pin line and the lines where tags stand alone. Strip tags from each line.
    - Collect the match spans of the rows that take part, in this candidate order: `ANNOUNCEMENT_ROWS` (table order), then `REMARK_ROWS`. The rows that take part are:
      - action rows whose reference is present and, when `requires_pin`, whose message has a pin;
      - qualifier rows;
      - remarks.
    - Each row matches through its `pattern` and its `alias_patterns`. An alias match contributes the alias's stated slot values; a pattern match contributes its named groups.
    - Resolve overlaps deterministically: sort the candidates by span length descending, then by earlier start, then by candidate order. Accept each candidate that does not overlap an accepted one.
  - Facts:
    1. Each accepted action span names a key `(reference, action_class)`, where `action_class` comes from its row's `build`.
    2. Keys are ordered by their first mention in the message.
    3. For each key, the base `Elements` is the `build(slots)` of the first-mentioned span with that key.
    4. Then the qualifiers of every span with that key are applied in message order: the qualifiers on each span's own line, and each later line made only of qualifiers that reaches that span as the nearest action row before it.
    5. A qualifier line before any action row acts on nothing.
  - Build each `Fact` as follows:
    - `reference` comes from the key;
    - `source`, `message_id` and `time` come from the observation;
    - `timeframe` is the pin's timeframe when `action_class in ENTRY_CLASSES`, `None` otherwise;
    - `action_class`, `execution_kind`, `levels`, `size`, `stop` and `gaps` come from the final `Elements`.
  - `read` applies no accounting veto (spec § Contact).

- [ ] **`accounted`** (depends on `read`)
  Files: `src/analyst/profiles/traders_team/reading.py`
  - Signature: `accounted(observation: MessageObservation) -> bool`.
  - The pin line and the lines where tags stand alone count as accounted.
  - For each other line, take the tags-removed text and the accepted spans from the shared matcher. Split it into clauses at `.` `!` `?` `;` `,` `:` `(` `)`. Do not split:
    - inside an accepted span (a wording that spans the mark);
    - at a `.` or `,` between two digits;
    - at the point of «см.» or «т.к.».
  - A clause is accounted in one of two ways:
    - it holds an accepted span and the rest of it contains no letter (no word left beside the wording);
    - it holds no span and is symbols only: emoji, punctuation, numbers, uppercase Latin ticker tokens and tags.
  - Outcome rows take no part, so «можно было и подождать» beside a deferred row fails.

- [ ] **Wire `interpret`** (depends on `accounted`)
  Files: `src/analyst/profiles/traders_team/profile.py`
  - When the message has text and `read` is non-empty:
    - return the facts if `accounted` holds;
    - otherwise return `_outcome(observation, "not processed", "outside the vocabulary")`, whatever an outcome row finds.
  - When `read` is empty, the existing outcome logic runs unchanged.
  - `TradersTeamProfile` stays stateless.

### Tests

- [ ] **Literal expectation for the cited row** (depends on `Elements`, `ENTRY_CLASSES` and the extended `Row`)
  Files: `tests/profile_expectations.py`
  - Add to `EXPECTED` the key «Поставил новую отложку по дневке», with:
    - `ExpectedFact(action_class="deferred entry", execution_kind="limit", size=None, levels=(), stop=None, gaps=("levels", "stop"))`;
    - `no_fact_at=(8723,)`.
  - Write it as a literal from the docs table.

- [ ] **`tests/test_profile_cited.py`** (depends on Wire `interpret`, Literal expectation)
  Files: `tests/test_profile_cited.py`
  - For each wording in `EXPECTED`:
    - find its row in `profile_oracle.read_table()`, failing loudly if the wording is missing;
    - for every cited id (case ids and export ids), read the sample export message with `read`;
    - for an id in `no_fact_at`, assert that no fact of `read` agrees with the expectation;
    - for any other id, assert that some fact agrees.
  - A fact agrees with an expectation when all of these are equal: action class, execution kind, size, levels (role, price, share, base), stop kind and level, and the set of gap elements.
  - Use the sample fixture pattern of `tests/test_profile_outcomes.py`.

- [ ] **`tests/test_profile_entries.py`** (depends on Wire `interpret`)
  Files: `tests/test_profile_entries.py`
  - Each test cites only the ruling it pins (O3, O4, O5, O12, O17, O18, O22) in a docstring or comment. No comment mentions a spec, plan, roadmap or `.ai-factory/` path.
  - Use the sample fixture and a `hand_built` helper like the one in `test_profile_outcomes.py`.
  - Cases:
    - 8700, 8719, 8748, 8749 and 8790 through `interpret`: one `deferred entry` fact each, with:
      - kind `limit`;
      - lowercase tag, uppercase ticker, direction `long`;
      - the pin's timeframe (`1D`, or `4H` for 8749);
      - no levels, no size, no stop;
      - gaps `LEVELS_ON_CHART` and `STOP_ON_CHART`.

      8790's remark is ignored. Also check each against `profile_oracle.assert_matches` where a case exists.
    - 8742: size `Decimal(3)` asserted by hand. Its `levels` gap reason is `COLOUR_LINES_ON_CHART`, because «по голубым линиям» and «без тейка» meet and the colour reason stays (O18).
    - 8769: size `Decimal(2)` asserted by hand. Its `levels` gap reason is `ENTRY_LEVELS_ON_CHART`, because «без тейка» applies and there is no colour row (O3).
    - 8767 yields its fact through «Поставил новую отложку по дневке».
    - 8723 (no pin): `read` gives `()`, and `interpret` gives `not processed` / `outside the vocabulary`.
    - Pins:
      - a hand-built pin of another wording yields no fact;
      - a hand-built `⚠️ BTC / USDT - 1D` line in place of the pin, above «Отложка» and a lone tag, yields no fact (only the literal `📌` opens a pin);
      - a hand-built «📌 Серебро (XAG) - 4H» gives timeframe `4H`.
    - Qualifiers:
      - a hand-built «Отложка на всю малину» gives size `Decimal(1)` (O12);
      - a hand-built «Без тейка» line after «Отложка» acts on it.
    - Accounting:
      - a hand-built message with an extra Cyrillic clause: `read` keeps the fact, `accounted` is `False`, and `interpret` gives `outside the vocabulary` (O4);
      - a hand-built deferred row beside «можно было и подождать»: `outside the vocabulary`.
    - These all pass `accounted` in a hand-built deferred message (O5):
      - a line of emoji, numbers, uppercase tickers and tags;
      - «Так BTC может и до 100.5 падать»;
      - 9277's remark «Перечислять здесь досконально не буду, т.к. большого влияния на портфель нет».
    - Tags, through `read_tag`:
      - `read_tag("#vet_l_5,")` gives tag `vet_l_5`;
      - `read_tag("#BTC_L_9")` gives tag `btc_l_9`, ticker `BTC` and direction `long`.
    - Tags, through `read`:
      - a hand-built «📌 VET / USDT - 4H\n\nОтложка\n\n#vet_l_5,» yields a fact whose reference is `vet_l_5` (a trailing mark still stands alone);
      - a hand-built pinned message whose «Отложка» line is followed by a lone tag line and then a closing text line, with no tag in that text, yields no fact from `read`. The reference comes only from the message's last non-empty line, and here that line is text.
    - 8712: `read` gives `()`, and `interpret` gives `outside the vocabulary`.
    - The fact's `source`, `message_id` and `time` equal the observation's.

- [ ] **Run the gates** (depends on all above)
  - Run `uv run pyright`, `uv run ruff check .` and `uv run pytest` until all pass.
  - The existing `tests/test_profile_outcomes.py`, `tests/test_profile_oracle.py` and `tests/test_deal_engine_*.py` must stay green. The engine tests cover the `ENTRY_CLASSES` move.