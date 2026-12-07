# Declare the profile port and yield the outcomes

## Now

*Report the held stop and drop the hedging remark* has landed ([0018](0018-report-the-held-stop-and-drop-the-hedging-remark.md)) on top of the engine tasks ([0009](0009-open-deals-from-entry-facts.md), **Shared pins**). `src/analyst/ports/` holds `SourceObservationProtocol` in `source.py`, re-exported from `__init__.py` as `X as X`. `ChannelProfileProtocol` is named by [ARCHITECTURE](../../ARCHITECTURE.md) (What varies) and is not declared, and `src/analyst/profiles/` does not exist. `MessageObservation` carries `source`, `message_id`, an aware `time`, `content` (`text`, `media`) and `reply_to`; `Outcome` carries `kind`, `reason`, `source`, `message_id` and `time`.

[Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) states the fact a profile yields, [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) (Marks) the outcomes without a signal and which of them the profile produces, [Edits and deletes](../../../docs/workloads/telegram-signals.md#edits-and-deletes) the outcomes the observation flow produces, and [First channel text grammar](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) (Reading the table, Outcomes without a fact) how a text is read. [The phase note](04-interpret-the-first-channels-text.md) states the shape the phase needs.

## After

**Shared pins.** The specs of the Phase 4 tasks link here for what binds all of them.

- **Package and class.** The first profile is `TradersTeamProfile` in the package `src/analyst/profiles/traders_team/`, exported from its `__init__.py` as `X as X`; `src/analyst/profiles/__init__.py` is empty. `profile.py` holds the class, `table.py` the row type and the wording compiler, and the package `rows/` one module per table section of the docs: outcomes, announcements, pendings, takes, stops and exits, and later the listed remarks.
- **Imports.** The profile imports `analyst.domain.channel`, `analyst.domain.signals`, `analyst.ports` and the standard library. Nothing in `domain/`, `ports/` or `adapters/` imports `profiles/` ([ARCHITECTURE](../../ARCHITECTURE.md), Dependency Rules).
- **Protocol.** `ChannelProfileProtocol` lives in `src/analyst/ports/profile.py`, re-exported from `ports/__init__.py` as `X as X`. Its one method is `interpret(self, observation: MessageObservation) -> tuple[Fact, ...] | Outcome`. The tuple is never empty; a message that yields no fact returns the `Outcome` itself. The parameter is `MessageObservation` and not the `Observation` alias, so that a later widening of the alias never hands a profile an edit or a delete. `read` and the accounting predicate of the reading task are public inside the profile package and are not part of the Protocol.
- **Stateless.** `interpret` holds no state between calls and reads no deal state: one observation gives the same result every time.
- **Row.** `Row` in `table.py` is a frozen, slotted dataclass with `wording` (the docs' wording byte for byte, slots written `⟨N⟩`), `pattern` (the compiled wording), `role` (`"action"`, `"qualifier"`, `"outcome"` or `"remark"`), `reference` (`"tag"`, `"listed tags"`, `"reply"`, `"bulk"` or `"none"`) and `reason` (a `ReasonCategory` on an outcome row, else `None`). Each later task names the fields it adds.
- **Wording.** `compile_wording(wording) -> re.Pattern[str]` compiles a docs wording and a text is matched against it as [Reading the table](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar) states: letter case ignored, «е» and «ё» equal, whole words only. A run of spaces, the marks `,` `:` `(` `)` and the symbols `~` `«` `»` `"` `*` `•` and emoji count as one separator in the wording and in the text alike. The slots are ⟨N⟩, ⟨M⟩ and ⟨P⟩ whole numbers, ⟨price⟩ a number with or without «$», ⟨TICKER⟩ a ticker, ⟨TF⟩ a timeframe as the pin header writes it and ⟨k⟩ the number of a list line; each slot's value is a named group. A `.` or a `,` between two digits stays inside the number.
- **Numbers.** Prices, stop levels and sizes are `Decimal` and shares are `Fraction`, built from the text the message states as the **Shared pins** of [0009](0009-open-deals-from-entry-facts.md) pin; a `,` between digits reads as the decimal point.
- **Stop kind.** The profile never emits a `FactStop` of kind `none`, though the type allows it: a message that states no stop yields a fact whose `stop` is `None`.
- **Gap reasons.** A gap's reason text is a module constant, one constant per reason, and no row writes a reason as a literal.
- **A slot a tag names.** A ⟨TICKER⟩ slot states no ticker where a deal tag or a list line already names the deal: the fact's ticker is the tag's.
- **Outcomes.** An `Outcome` takes `source`, `message_id` and `time` from the observation. The profile builds `no signal` with `voice message`, `commentary` or `companion label` and `not processed` with `outside the vocabulary`; the categories `edit`, `delete` and `unresolved deal` are the flow's and the engine's.
- **Text-less messages.** A message with no text and the media kind `voice message` is `no signal` with `voice message` ([O11](../../../reference/telegram-signals/owner-answers.md)). Any other message with no text, a video, a file, a poll or a photo, is `not processed` with `outside the vocabulary`.
- **Checks of the profile.** The rules the family tasks' tests share:
  - A test asserts a whole message through `interpret` only where the rows landed so far account for every clause of the message; the other messages of a family are asserted at the reading layer, from the reading task on. The closing task of the phase is the gate for the whole set.
  - The oracle is gap-aware: an element the fact states must agree with the case, and an element on which the fact lists a gap is skipped.
  - A size is compared only where the fact states one, and each stated size is asserted by hand in the test of its row.
  - A multi-tag message is read by the tag rule of the reading task and tested on 8803, 8712 and 9202.

**Outcome rows.** `rows/outcomes.py` holds the outcome rows of the docs: «среднесрочных» with `companion label`, «средняя ТВХ» and «можно было и подождать» with `commentary`, each with reference `"none"`.

**Interpret.** `TradersTeamProfile.interpret` yields an `Outcome` for every message: the voice or text-less rule above for a message with no text; for a message with text, the outcome of the first outcome row that matches one of its lines, in the table's order; else `not processed` with `outside the vocabulary`.

**Tests.** `tests/test_profile_outcomes.py`, each citing the ruling it pins. The cases:

- 8787 and 9284 are `no signal` with `voice message`, with the observation's `source`, `message_id` and `time`;
- 9280 is `no signal` with `companion label`;
- 8806 and 8941 are `no signal` with `commentary`;
- 9015, 9118 and 9165 are `not processed` with `outside the vocabulary`;
- a hand-built message with no text and a video, a file, a poll or a photo is `not processed` with `outside the vocabulary`;
- a hand-built line «среднесрочные» does not match the row «среднесрочных», and a line «Можно было и ПОДОЖДАТЬ» matches its row;
- `compile_wording` matches a text with «ё» where the wording has «е», and a number `2.5` inside a ⟨price⟩ slot as one number;
- the profile assigned to a variable typed `ChannelProfileProtocol`, and two calls on one observation return equal results.

**Rulings.**

- `### O4 — Vocabulary absent from the sample`
- `### O5 — Hedge semantics`
- `### O10 — «среднесрочные лонги»`
- `### O11 — Voice messages`

All in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- A message that yields no fact is returned as the `Outcome`; a one-element tuple holding an outcome breaks the Protocol's union.
- `Outcome` raises on a naive `time`; the observation's `time` is aware.
- A wording matches whole words, so «закрыл» does not match inside «закрылся», and «среднесрочных» does not match «среднесрочные».
- The Protocol's parameter is `MessageObservation`; typed on the `Observation` alias it passes an edit or a delete to a profile once the alias widens.
- The `reason` field of an outcome row is the one place a row names a category, and a profile that writes the category beside the row forks it.
