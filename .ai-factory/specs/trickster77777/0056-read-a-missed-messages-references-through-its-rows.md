# Read a missed message's references through its rows

## Now

`references` in `src/analyst/profiles/traders_team/reading.py` reads a not-processed message's deals from its raw lines: the tag each line opens with and every tag of each line that holds nothing but tags, whether or not any row gives that list meaning. `TradersTeamProfile.interpret` calls it for a message outside the vocabulary and wraps its result in a `MissedMessage` when it is not empty. A fact reads a list of tags differently: `read` gives a list of lone tags to a row only when the row's reference is listed tags.

[A message the profile does not process](../../../docs/workloads/telegram-signals.md#interpreted-facts) states which references such a message names: the references of the action rows the profile's reading matched in it, a list of tags standing alone on their lines only under a row whose reference is listed tags ([Reading the table](../../../docs/workloads/telegram-signals.md#first-channel-text-grammar)); where it matched none, the message's own deal tag by the tag reference rule, the tag a line opens with or a pin's tag; and where it has neither, the message it replies to. A tag list is read one way for a fact and for a missed message alike.

## After

**Reading.** `references(observation)` returns, by the first of these that yields any:

- the `reference` of each fact `read(observation)` returns, each once, in the order of the facts; a `TagReference` and a `ReplyReference` are carried, and a bulk reference names no deal tag and is not;
- the message's own deal tag by the tag reference rule: the tag that opens each line carrying more than tags, each once in line order, and, for a message that opens with a pin, the tag that ends it; a list of tags standing alone on their lines names nothing here;
- the one `ReplyReference(observation.reply_to)` where `reply_to` is set;
- the empty tuple.

The module docstring and the docstring of `references` state this reading in place of the one they carry.

**Boundary.** Only `reading.py` and tests change. `MissedMessage`, `ChannelProfileProtocol`, the branching of `TradersTeamProfile.interpret`, `DealEngine.step_missed` and the rest of the engine are as they are: the engine resolves what the profile names and knows nothing of how the profile read it, so a plan that reaches into the engine to cover a reference the profile did not name has gone wrong.

**Tests.** `tests/test_profile_outcomes.py`, silent-failure surface (a reference read from a list that no row gives meaning leaves a hole on a deal the message does not mean, with no signal), on export messages by id:

- 8712 (a bulk exit by exception followed by a list of tags) and 9173 (commentary ending in a list of tags) yield the bare `Outcome`;
- 8734 (a list of four tags, then «Закрыл эти лонги») yields its four `TagReference`s in order, through its row of listed tags;
- 8984, a pinned announcement outside the vocabulary, yields the one `TagReference` of the tag that ends it;
- 8957 and 8811, lists of tags closed under no row, yield the bare `Outcome`, the second with its tags in one row separated by «|»;
- 9171, such a list as a reply, yields the one `ReplyReference(9164)` and no tag.

`test_lone_tag_line_adds_its_tags_after_the_opening_one` expects the opening tag alone, since the lone tag line stands under no row. The other tests of the previous reading keep their expectations.

## Contact

- Measured at c65b73e on the whole saved export through the landed composition with the cached chart evidence, applying this reading to every message outside the vocabulary: 164 messages, 114 name a reference (39 through the facts `read` yields, 57 by their own tag, 18 by their reply) and 50 name none, where the landed reading names 129. Every fact reference of those 39 is a `TagReference`.
- The printed output differs from the landed output in the uncertainty of two results, 8741 and 9274, which print none, and in the `deals` of eleven not-processed outcomes: 8712 and 9173 name none, and nine closing lists under no row (8760, 8785, 8811, 8957, 8958, 9023, 9119, 9130, 9171) name none. 8734 names its four deals; 8978, whose row yields three references, names the two the engine knows.
- A list of tags under no row holes no deal, and no printed result other than those two differs from the landed reading's, so the results that follow those lists carry no element a hole marks.
- [A hole in a deal's chain](../../../docs/workloads/telegram-signals.md#deal-meaning) states the limit that a not-processed message naming no deal leaves no mark, with its measured size.
