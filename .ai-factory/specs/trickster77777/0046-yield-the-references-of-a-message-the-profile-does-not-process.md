# Yield the references of a message the profile does not process

## Now

`TradersTeamProfile.interpret` in `src/analyst/profiles/traders_team/profile.py` returns `tuple[Fact, ...] | Outcome`, and `ChannelProfileProtocol` in `src/analyst/ports/profile.py` declares the same. A message that is not processed as outside the vocabulary yields an `Outcome` and the engine never learns which deal it concerned.

[A message the profile does not process](../../../docs/workloads/telegram-signals.md#interpreted-facts) states the rule: where the message names at least one deal reference, the profile yields the outcome together with the references the message names, and nothing more: the deal tags it carries, read as the profile reads a fact's, and, for a message that carries no tag, the message it replies to; a message that names none yields the outcome alone; the profile never names a deal.

## After

**Value.** `MissedMessage` in `src/analyst/domain/channel/facts.py`, exported from `analyst.domain.channel`: frozen slotted, `outcome: Outcome`, `references: tuple[TagReference | ReplyReference, ...]`.

**Port.** `ChannelProfileProtocol.interpret` returns `tuple[Fact, ...] | Outcome | MissedMessage`, and so does `TradersTeamProfile.interpret`.

**Profile.** Exactly the outcomes whose reason is `outside the vocabulary` and whose message names a reference become a `MissedMessage` (the voice, commentary and companion-label outcomes, and an outcome with no reference, stay an `Outcome`). The references are read from the message's raw lines in the order the tags first appear, each tag once, by the reading helpers `reading.py` already uses for a fact's reference (`read_tag`, the pin line and its lone-tag line, the carried tag of a tag line, the tag of a line under a pin); where no tag is read and `observation.reply_to` is set, the one `ReplyReference(observation.reply_to)`. `interpret` builds the references from the observation text only and holds no deal state.

**Tests.** `tests/test_profile_outcomes.py`, silent-failure surface (a wrong or missing reference leaves a hole unrecorded with no signal): a tagged message outside the vocabulary yields its `TagReference`; a pinned message yields the tag of its lone tag line once; a tag-carrying line yields the carried tag for the tagless lines below it; a message with no tag and a reply yields the `ReplyReference`; a message with neither yields the bare `Outcome`; messages 8918 and 9077 (case messages after the case set's context additions) yield their tag. `tests/profile_oracle.py` and `tests/test_profile_oracle.py` widen their `interpreted` parameter and checks to the three-way union, an outcome compared by its `outcome` for a `MissedMessage`.

## Contact

- Every caller of `interpret` sees a third return shape; the flow branches on it (the flow task of this phase), the oracle unwraps it, and `tests/test_chart_cases.py`'s fill checks take facts only.
- `MissedMessage` is a channel-domain value, not an interface, because the engine consumes it; it lives beside the references it holds so `facts.py` keeps its one import of `analyst.domain.signals`.
- Measured at ca3741e on the saved export: 164 messages are not processed as outside the vocabulary, 112 of them name a deal reference and 52 name none; a scratch re-derivation of this rule with the reading helpers resolves 89 of the 112 to a known deal.
