# Telegram signals case set

## What the case set is

The case set is the bounded group of cases against which the Telegram signal product is accepted. It is the independent oracle of the [Telegram signals](telegram-signals.md) workload: the implementer of the product does not write it, and it records no internal format of the engine. Each case is one JSON file under `reference/telegram-signals/cases/`, beside the saved export and the owner's answers. A change to a case, to an expected element or to its authority is a different reference under [Experiments](../experiments.md#reference-inputs-and-expectations).

## What a case records

A case is a deal slice: an ordered run of messages of the [saved export](../../reference/telegram-signals/ChatExport_2026-11-02_sample/). It records:

- **Message-level input.** The message ids in original order, with every earlier message the deal's context needs. The export is the one home of message text, times, reply links and images, so a case copies none of them. A curator's reading of a chart names the chart's image by its path in the export, in the `ref` of its authority.
- **The expected result per message.** A signal, no signal or not processed, with the marks the [Result contract](telegram-signals.md#result-contract) defines: uncertainty, wire support and, for the outcomes without a signal, the reason category.
- **The authority of each expected element,** by the rule of [Experiments](../experiments.md#reference-inputs-and-expectations). A case cites an owner ruling by its `###` heading in [owner-answers](../../reference/telegram-signals/owner-answers.md) and a team decision by the section of the docs that states it; a curator's reading of a chart level is a source observation that the case flags as a curator reading.
- **The action classes it covers.**

A case's fields are of two kinds. The compared fields are what a run's output is checked against:

- the outcome of each message and, for an outcome without a signal, its reason category and, for a not-processed outcome, the deals the engine resolved for its message, in the case's `deals` list, an absent list meaning none;
- per result, the action class, the deal, the levels (role, price, share and share base), the execution kind, the stop (kind, timeframe and level) and the size;
- the marks: the elements of an uncertainty and the causes of wire support, each named by the [Result contract](telegram-signals.md#result-contract);
- the unchecked marker.

Text values compare by numeric value, so `"706.70"` equals `706.7`, and a share compares as an exact fraction. A bulk result carries no deal field: the deals it acts on are the engine's reckoning at that message, and a case names them only in the basis of an authority.

The closed values of action classes, level roles, stop kinds, share bases and execution kinds are those of the [Result contract](telegram-signals.md#result-contract) (Closed values). The explaining fields are never compared: the case's name, its origin, the action classes it covers, and each authority with its element, kind, `ref`, flag and `basis`. A `basis` is written only where the case adds something, such as a curator's chart reading, the quoted phrase a rule hinges on or a choice between readings; where an element simply applies a rule, its `ref` alone is the authority.

A case holds no fact-level input. The engine's regression checks build their own facts from the [Interpreted facts](telegram-signals.md#interpreted-facts) contract, so the oracle stays independent of the format the engine uses inside.

A reading the owner accepted for checking later on live deals or a backtest is marked unchecked in its case.

## Applying the set

The set is applied in two modes, each through the product's own path from observation to printed result. In the first, each case's own messages go through a fresh engine in the case's order, and every printed result is compared with the case's compared fields; the message list is what makes this mode self-contained, since it carries every earlier message the deal's context needs: the message that makes the deal known and every not-processed message that leaves a hole in its chain ([Deal meaning](telegram-signals.md#deal-meaning), A hole in a deal's chain), whose later results carry its uncertainty. In the second, the whole saved export goes through one engine in original order, and the results of the case messages are compared in the same way; this mode shows what the export's own context does to a case message, and it reads every chart of the export. A case message the product does not meet in a mode is declared with the rule that leaves it so, and a case changes only on its own ground, as a visible reference change ([Experiments](../experiments.md#reference-inputs-and-expectations)), never to match a run's output.

## Selection

The set starts from the messages the owner's rulings rest on: those named by the "Rests on" lines of owner-answers and by its table of example observations cited by the questions, each with the deal context it needs added. A case seeded from them takes the owner's ruling as its authority.

For each action class the seed leaves uncovered, the set adds one case, the earliest clean occurrence in original order, and marks it team-curated. An occurrence is clean when its message and, for an image case, its chart settle the class without conflicting readings.

The action classes are those of the [Result contract](telegram-signals.md#result-contract), and the set adds what selection needs beyond them:

- no signal and not processed;
- explicit uncertainty, such as an unreadable level, an absent timeframe, an unstated execution kind or a deal with no stop in the channel;
- the share rules of a partial take: a fraction of the position, a share of the remainder, a divided take and equal shares;
- the qualifications of a class: a deferred entry with one level and with several, a pending cancel named, bulk and across several deals, an add-on under a reused tag;
- redundant close, as an annotation on a close of an already closed position.

## Coverage

The saved export carries no edit and no delete. Edits and deletes are uncovered; they yield the outcome [Edits and deletes](telegram-signals.md#edits-and-deletes) states, and no case asserts more.

Two further classes have no case, because the export holds no clean occurrence of either that a reading of its messages and charts finds: the emission of a redundant close, and an unreadable chart level. The retrospective statement of a closure that is already complete is covered, as commentary.
