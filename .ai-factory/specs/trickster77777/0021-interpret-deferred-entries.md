# Interpret deferred entries

## Now

*Project the case set and the table's citations into checks* has landed ([0020](0020-project-the-case-set-and-the-tables-citations-into-checks.md)) on top of *Declare the profile port and yield the outcomes* ([0019](0019-declare-the-profile-port-and-yield-the-outcomes.md), **Shared pins**). `TradersTeamProfile.interpret` yields an `Outcome` for every message, and `Row` holds `wording`, `pattern`, `role`, `reference` and `reason`. No row of role `action`, `qualifier` or `remark` exists, no code reads a pin, a deal tag or a clause, and no fact is built.

[First channel text grammar](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) states the rows and how a message is read: Reading the table (the matching, Accounting, the references, the qualifier rows) and Announcements, and Repeating wordings with no row states the listed remarks. [Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) states the fact, its gaps, the ticker's form and the order of facts, and [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) (Marks) what an unaccounted clause makes of the message.

## After

**Shared pins.** The specs of the later Phase 4 tasks link here for the reading.

- **Surface.** `src/analyst/profiles/traders_team/reading.py` holds `read(observation: MessageObservation) -> tuple[Fact, ...]`, the facts of every matched action row with the qualifiers applied and no accounting applied, and `accounted(observation: MessageObservation) -> bool`, whether every clause of every line is accounted for as Accounting states. Both are public inside the package and are not part of the Protocol.
- **Interpret.** `interpret` returns `read(observation)` when it is not empty and `accounted(observation)` holds. When `read` is not empty and `accounted` fails, it returns `not processed` with `outside the vocabulary`, whatever an outcome row finds in the message. When `read` is empty it returns the outcome of [0019](0019-declare-the-profile-port-and-yield-the-outcomes.md).
- **Row.** `Row` gains `build` (for an action row: the slot values of the match to an `Elements`), `effect` (for a qualifier row: the `Elements` so far and the slot values to the changed `Elements`), `requires_pin` (`bool`) and `aliases` (pairs of a wording and the slot values the alias states). `Elements`, in `table.py`, is a frozen, slotted dataclass of `action_class`, `execution_kind`, `levels`, `size`, `stop` and `gaps`, the elements a wording states; the reader adds the reference, `source`, `message_id`, `time` and `timeframe`.
- **Lines.** A message is read line by line. A pin line and a lone tag line are not clauses and are accounted. A deal tag is removed from its line before the wording is matched, so a tag beside a row or a remark is no word left over. A clause ends at `.` `!` `?` `;` and at `,` `:` `(` `)` unless the wording of one row or one remark spans the mark; a `.` or a `,` between two digits is inside the number, and «см.» and «т.к.» are abbreviations whose point is no mark.
- **Tag.** A deal tag is `#` then the ticker, `l` or `s`, and the serial number, the letters in either case. `TagReference.tag` is the tag in lowercase without its `#`, `ticker` is the tag's ticker in uppercase and `direction` is `long` for `l` and `short` for `s`. A mark after the tag, as in `#vet_l_5,`, is not part of it. A row with reference `"tag"` takes the tag that opens its own line and, in a message that opens with a pin, the tag of the message's last non-empty line, only when that line is a lone tag line; an earlier lone tag line is never searched for. A lone tag line is a line which, with its tags removed, holds no letter or digit, so a line `#vet_l_5,` is one. In a message that opens with no pin, a row on a line that opens with no tag of its own takes the carried tag: the tag that opens the nearest line above it in the same message that opens with a tag and is not a lone tag line. A line above every such line has no carried tag, and a row of reference `"tag"` on it takes no part. A row with reference `"reply"` is present when the observation has a `reply_to`, and a row with reference `"bulk"` or `"none"` is always present. A row whose reference is absent takes no part.
- **Pin.** A pin is the line «📌 ⟨TICKER⟩ / USDT - ⟨TF⟩» or one of the commodity pins the docs name, and the timeframe is ⟨TF⟩ as written. The pin's ticker is not read: the fact's ticker is the tag's. A row with `requires_pin` yields no fact in a message that has no pin, and a pin of any other wording is no pin. A fact of an entry class takes the pin's timeframe as its `timeframe`, and a fact of any other class has none.
- **Facts.** A fact takes `source`, `message_id` and `time` from the observation. Its `levels` hold only what the message states, a price or a share, and its `gaps` hold one gap per element. A qualifier on the line of an action row acts on it, and a qualifier line acts on the nearest action row before it in the message; a qualifier that names no class of the row it reaches changes nothing. Facts follow the order in which the message first mentions their rows.
- **Merge of same-class rows.** Rows of one action class for one reference yield one fact, and facts are keyed by the reference and the action class. The build of the first-mentioned row is the base of the fact, and the qualifiers of every merged row's line and of the qualifier lines that reach one of the merged rows apply to it in message order.
- **Entry classes.** The classes `entry`, `market entry` and `deferred entry` are the one constant `ENTRY_CLASSES` of `analyst.domain.signals` (the domain move below); the profile imports it from there, and no profile module restates the classes.
- **Overlap ties.** Where two wordings overlap in a clause the longer applies; of equal length the earlier start applies, then the earlier in table order, the rows of the docs' tables in their order and the listed remarks after them.
- **Gaps.** `gaps.py` holds one constant per reason: `LEVELS_ON_CHART`, `ENTRY_LEVELS_ON_CHART`, `COLOUR_LINES_ON_CHART`, `STOP_ON_CHART`, `ACTION_CLASS_NOT_STATED`, `EXECUTION_KIND_NOT_STATED` and `DEAL_NOT_NAMED`. Their texts are "the levels are on the chart", "the entry levels are on the chart", "the number and the prices of the coloured lines are on the chart", "the level of the stop is on the chart", "the message does not state the action class", "the message does not state the execution kind" and "the exception names no deal tag". A qualifier that gives an element another reason replaces the row's gap on that element.
- **Remarks.** `rows/remarks.py` holds the listed remarks of the docs, both groups, as rows of role `remark` and reference `"none"`, each wording byte for byte. A remark states no fact and accounts for its clause.
- **Outcome rows.** An outcome row takes no part in the accounting.

**Rows.** `rows/announcements.py` holds the rows «Отложка», «Новая отложка», «Здесь поставил новую отложку» and «Поставил новую отложку по дневке», each an action row with reference `"tag"` and `requires_pin`, and the qualifier rows «на ⟨N⟩ СП», «без тейка», «по голубым линиям» and «по желтым линиям».

- A deferred row builds `deferred entry`, execution kind `limit`, no levels, no size, no stop, and gaps on `levels` (`LEVELS_ON_CHART`) and `stop` (`STOP_ON_CHART`). «по дневке» adds nothing to the fact.
- «на ⟨N⟩ СП» gives the size `Decimal(N)` to an entry class, an add-on or a pending change; its alias «на всю малину» states the size 1 (O12).
- «без тейка» gives the entry classes the `levels` gap `ENTRY_LEVELS_ON_CHART`.
- The colour rows give the entry classes the `levels` gap `COLOUR_LINES_ON_CHART`, and give an add-on the execution kind `limit`. Where «без тейка» and a colour row meet on one fact, the colour row's reason stays.

**Domain move.** The constant `ENTRY_CLASSES = ("entry", "market entry", "deferred entry")` moves from `src/analyst/domain/channel/engine.py` to `src/analyst/domain/signals/results.py`, beside `ActionClass`, and `src/analyst/domain/signals/__init__.py` re-exports it the way it re-exports its neighbours. The engine imports it from `analyst.domain.signals` and drops its own definition; its behavior is unchanged. The entry classes are deal meaning, which the engine already uses, not channel grammar.

**Tests.** `tests/test_profile_entries.py`, each citing the ruling it pins, and `tests/test_profile_cited.py`, which checks each wording of `EXPECTED` at each export message the table cites, as a fact the message's `read` holds or an id the entry lists as giving no fact. The cases of `test_profile_entries.py`:

- 8700, 8719, 8748, 8749 and 8790 yield through `interpret` one `deferred entry` fact each: kind `limit`, the tag in lowercase, ticker in uppercase, direction, the pin's timeframe, no levels, no size, no stop and the two gaps; 8790's remark is ignored;
- 8742 states size 3, asserted by hand, with the `levels` gap reason `COLOUR_LINES_ON_CHART`, and 8769 states size 2, asserted by hand, with the `levels` gap reason `ENTRY_LEVELS_ON_CHART`;
- 8767 yields its fact through the row «Поставил новую отложку по дневке», and 8723, which has no pin, yields no fact from `read` and `not processed` with `outside the vocabulary` from `interpret`;
- a hand-built pin of another wording yields no fact, and a hand-built commodity pin gives its timeframe;
- a hand-built «на всю малину» gives size 1, and a hand-built «Без тейка» line after the row acts on it;
- a hand-built message with a clause no row, remark or symbols account for keeps its fact in `read`, fails `accounted` and is `outside the vocabulary` through `interpret`;
- a hand-built message with the outcome wording «можно было и подождать» beside a deferred row is `outside the vocabulary`;
- a line of emoji, numbers, tickers and tags is accounted, the remark «Так BTC может и до 100.5 падать» is accounted, and the remark with «т.к.» of 9277 is accounted;
- a hand-built tag `#vet_l_5,` reads as `vet_l_5` and a hand-built `#BTC_L_9` as `btc_l_9` with ticker `BTC` and direction `long`;
- 8712, a message of listed tags and no row, yields no fact from `read` and `outside the vocabulary` from `interpret`;
- the fact's `source`, `message_id` and `time` equal the observation's.

`tests/profile_expectations.py` gains the literal of the row «Поставил новую отложку по дневке», with 8723 as the id that gives no fact.

**Rulings.**

- `### O3 — БУ and negation scope`
- `### O4 — Vocabulary absent from the sample`
- `### O5 — Hedge semantics`
- `### O12 — «на всю малину» (2026-11-29, Q12)`
- `### O17 — entry resends and execution_type (2026-11-30, point 5)`
- `### O18 — the blue zone of message 8779 (2026-11-30, point 6)`
- `### O22 — cancel of a pending that never activated (2026-11-30, Q15)`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- `read` carries no veto. A veto inside it hides a row's fact from the row-level check of a cited message that holds another unaccounted clause.
- A `.` between digits that splits a clause turns a price remark into words no row accounts for, and a message with a listed remark becomes `outside the vocabulary`.
- A deal tag left in the line is a word left over for every row beside it.
- The engine's routing of facts by class is the thing the domain move touches: the tests of `tests/test_deal_engine_*.py` route facts by class and guard that the engine's behavior is unchanged by it.
- The engine compares tickers by spelling and keys a deal by the tag string, so a ticker in lowercase breaks the join of a reused tag and a bulk selection, and a tag spelled in another case in one message would split its deal; the profile states the tag in lowercase.
- A deferred entry fact with no levels opens a deal with no pending, so a later cancel closes nothing and the deal stays open; a text-only run does not reproduce the case set's deal lifecycle.
- A fact that states `Decimal(1)` for a silent size breaks the engine's default of 1 СП, which the stated «на всю малину» also gives.
- A gap reason written as a literal in a row forks the one constant of `gaps.py`.
