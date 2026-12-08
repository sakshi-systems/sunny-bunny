# Telegram signal extraction

## Product boundary

The workload is the Analyst's Telegram signal-producer face: captured message text and images pass through genuine OCR/extraction and product logic to an intelligible broker-shaped signal/result or no signal. The result covers the channel's entries, changes, cancellations, stops and takes by starting from current broker signal forms and extending fields or variants where needed. Input includes edits and deletes, whose meaning [Edits and deletes](#edits-and-deletes) governs; [Contract readiness](#contract-readiness) governs the unresolved wire contact. [Observations](#observations) states what saved and live input carries.

This slice inherits the relevant frozen Python stack and ports-and-adapters conventions from the Analyst's [project context](../../../../tradeoxy/tradeoxy_analyst/CLAUDE.md#stack) and [architecture](../../../../tradeoxy/tradeoxy_analyst/.ai-factory/ARCHITECTURE.md). The lab controller's stack is independent. The first channel's [chart grammar](#first-channel-chart-grammar) is defined below. The provider is selected: RapidOCR reads the chart's price tags in the product's own process, offline, with its recognition models bundled in the library. The owner's constraint that OCR runs fully in Python inside the service (N1 of [owner-answers](../../reference/telegram-signals/owner-answers.md)) is read as an in-process library with a bundled model, native code under Python included. No extraction prompt or model takes part: the profile's grammar reads the text. The canonical corpus is the saved export named under [Corpus preparation](#corpus-preparation).

The broker governs signal behavior and core owns the current wire definition. A thin local CLI reads the saved export through the engine and prints structured results, in the [printed form](#result-contract) of the result contract, for inspection and end-to-end checks. Live Telegram receipt uses the same engine and output boundary. The future Analyst transport is broker-hosted internal service-key gRPC `SignalIngressService.PushSignals`; core defines that proto and is not a live relay. Forming and validating local output needs no running core or broker and does not require every result to fit today's proto. Broker gRPC transport, live platform rollout, provisioning, backtest initiation and trading-history analysis remain separate work. A future Core window pull can reconstruct results from source observations; this slice builds no reader API or Core clock.

## Observations

An observation is one thing the source delivered, kept as the source gave it and before any profile reads it. It is the engine's raw input; the [interpreted fact](#interpreted-facts) is what a profile makes of it.

**Kinds.** An observation is a message, an edit or a delete. A message is one post of the channel. An edit links the message it revises and carries its own event time and the replacement content. A delete names the deleted message or messages and carries its own event time when known. [Edits and deletes](#edits-and-deletes) states what an edit and a delete yield.

**Source identity.** The source is the configured channel identity when one is set, and otherwise the channel title of the saved export. The profile that reads a source's messages is the one registered under that identity; the first channel's profile is registered under the title of its saved export, and a source whose identity has no profile registered stops the run, naming the identity.

**Time.** A message's time is its full original timestamp, with seconds and the UTC offset, as the export's block for the message carries it. Original order is message id order.

**Text.** Text is plain: line breaks are kept, entities are decoded and formatting is dropped. Link and hashtag text stays as written, so a deal tag is text. A message without text has no text, not empty text.

**Media.** Media is of one of the kinds photo, voice message, video, file and poll. A photo is the path of the full image relative to the export root, never its thumbnail, and two messages can share one path. A kind whose payload the export does not include states that it is absent. A poll keeps its question and its answers. The reader does not open media files. A photo's reference is opaque to the flow and to the profile: neither opens, joins nor interprets it, and the flow passes it through unread. The image adapter resolves it against a root that composition supplies, the export root for the saved export; a live photo's reference is whatever live receipt supplies, resolved by the adapter against the root composition supplies for that source.

**Relationships.** A reply keeps its target message id as given, whichever link form the export uses and including a target outside the export.

**Not observations.** Date separators and pin notices are not observations.

**Saved export.** A saved export is read whole, its pages in page-number order. The saved-export reader receives the export's location when it is constructed; the settings do not change for it. A block, a media kind, a time or a reply link of a kind the reader does not know fails loudly, naming the page and the block. The reader recognizes the export's structure and does not validate malformed HTML.

**Intake.** Intake yields observations as an ordered sequence, and live receipt supplies the same shape.

## Interpreted facts

The common engine's input is the interpreted fact: a channel-independent statement that a channel profile makes about one observation and one deal reference. A fact states:

- the deal reference it concerns, one of three: the deal tag, with the ticker and the direction stated beside it; the deal of a reply target, named by its message id; or a bulk selector, which states its direction as the message says and is named tickers, tickers by exception, or all remaining pendings;
- the kind of action, one of the classes of the [Result contract](#result-contract);
- the source message identity and its original time as the [observation](#observations) gives them, never interpolated;
- the values the message or image supplies: levels, shares with their stated base, size in standard positions, execution kind, stop kind and timeframe;
- each explicit gap, with the reason it is unsettled.

The level roles a fact carries follow its action: an entry class carries entry and take levels, an add-on entry levels, a pending change entry and take levels, a pending cancel entry levels, a partial take and a take-level change take levels, and a final exit and a stop-out exit levels; the stop classes carry none. The engine reads a `placed entry` level of a pending change and a `cancelled entry` level of a pending cancel as an entry level. A fact never carries the stop kind `none`: silence is the absence of a stop, and `none` is the engine's own derived statement of "no stop in channel" ([Result contract](#result-contract), Closed values).

A take-level change states the deal's live takes after the change, each with the share the message states, and the engine replaces the deal's takes with them; a take level that states no share takes the equal split of the takes ([Deal meaning](#deal-meaning), Takes).

A fact built from the text alone leaves to the chart these elements, and no others, and states each the message does not settle as an explicit gap: the prices of its entry levels and take levels, and their number where the message points at coloured lines (O18); the level of the stop an entry announces; and the execution kind of a close that only a fill drawn on the chart settles (8936), which the chart evidence does not carry, so that gap stays. A pending change and a breakeven suppression state no stop, and take one from the chart where the stop rule of the [chart grammar](#first-channel-chart-grammar) is met. The profile fills a gap from the chart evidence of the message's photo, by that grammar. Every gap of levels or of a stop carries one reason, that the chart does not settle it, whatever the chart grammar's cause. A level exists in a fact only where the message states its price or its share or the chart supplies it, and a stop only where the message states it or the chart supplies it by the stop rule; a gap is never filled with a stand-in.

A fact states a ticker in one form, uppercase, the form the pin headers and the bulk lists write; the ticker a deal tag carries is read case-insensitively and stated in that form, so the engine compares one spelling. A fact states a deal tag in one form too, lowercase, because the engine keys a deal by the tag string; the observation keeps the text as written, and only the fact's reference is normalized.

Team decision on the deal reference: a tag reference states its ticker and direction beside the tag, because the engine resolves a reused tag and a bulk selection by ticker and direction and the tag's grammar is the profile's, never the engine's; a bulk selector states the side its message names («из всех лонгов») because the engine selects by it. [Deal meaning](#deal-meaning) (Bulk selectors) states what the engine selects.

One observation yields one fact per deal reference and action, in the order the message mentions them, and can yield none, in which case the profile produces an [outcome without a signal](#result-contract) (Marks). A fact carries no channel vocabulary, chart color, OCR confidence or provider name, and asserts nothing its source does not settle. The profile owns the grammar from message to fact and holds no deal state; the engine owns meaning from facts onward. It resolves a deal reference from its own deal context, which records the deals each processed message concerned. That record is deal context, not a history of emitted signals. This contract governs the engine's input only: the acceptance oracle never records facts ([case set](telegram-signals-case-set.md#what-a-case-records)).

**A message the profile does not process.** The profile yields the not-processed outcome ([Result contract](#result-contract), Marks). Where the message names at least one deal reference, the profile yields the outcome together with the references the message names, and nothing more: the references of the action rows the profile's reading matched in it, a list of tags standing alone on their lines only under a row whose reference is listed tags ([First channel text grammar](#first-channel-text-grammar), Reading the table); where it matched none, the message's own deal tag by the tag reference rule of that section, the tag a line opens with or a pin's tag; and where it has neither, the message it replies to. A tag list is read one way for a fact and for a missed message alike. A message that names no reference yields the outcome alone. The profile never names a deal. The engine resolves those references as it resolves a fact's ([Deal meaning](#deal-meaning), Untagged messages and Tags with no open deal), records the hole the message leaves in each known deal it finds ([Deal meaning](#deal-meaning), A hole in a deal's chain), and returns the outcome naming the deals it resolved, none where it resolves none; only the engine sets those deals. Team decision: the profile holds no deal state, so only the engine can tell which deal a reference reaches. Team decision on which references a missed message names: the profile reads a tag list only through the row that gives it meaning, so a list under no matched row names nothing, and the rule errs on the silent side, since such a message leaves no hole rather than a hole on a deal it may not mean.

## Deal meaning

The engine owns what a fact does to a deal. Owner rulings are cited as O followed by a number, the numbered entries of [owner-answers](../../reference/telegram-signals/owner-answers.md). The channel's own rules post, message 9280 of the saved export, is a source observation. A rule that rests on neither is a team decision and says so with its reason.

**Deal and position.** A deal is the channel's tag; its direction marker says long or short (O5). An add-on posted under the tag of a closed deal joins the open deal of the same ticker and direction, and that deal's position is the sum of its steps under both tags; a share stated against the position is taken from that sum (O14: «80% от всей позиции. Сумма сп = 6.»). One message can concern several deals, and each deal named by tag gets its own fact; a bulk selector is one fact, as [Interpreted facts](#interpreted-facts) states. The unit of size is the standard position, СП. A stated size is taken as stated and, with none, the size is 1 СП (O12, O18). Several entry levels split the size equally.

**Tags with no open deal.** A tag the engine has not seen names a deal from before the export, and its earlier state is unknown. The engine carries the fact as the fact states it and marks as uncertain only these three, and nothing else: the `levels` of a cancel or a change with no known pendings, the `size` taken from an unknown position, and the `stop` of an add-on, or of a stop-out whose fact states none, with no known stop. A take closed by hand follows its own rule in [Takes](#deal-meaning). The [`redundant close`](#result-contract) mark applies only to a deal the engine saw close. A tag whose deal is closed, with no open deal of the same ticker and direction, reads by its action: an entry opens a new deal; a closing action, a partial take, a final exit or a stop-out, is emitted with the `redundant close` mark (O16); any other action is not processed, with the reason category `unresolved deal`. Team decision: the engine's input can begin mid-deal and a fact asserts nothing its source does not settle, so the three unknowns above are marked and never filled in; a closed tag with nothing open to join leaves no deal for the other actions to act on, and the engine never guesses a deal (Untagged messages).

**Untagged messages.** A reply link supplies the deal for an untagged message only when the replied message concerns exactly one deal. Otherwise the untagged message is not processed, unless it is a bulk statement (O7, O23). A message that carries a tag takes its deal from the tag, whatever it replies to. The engine never guesses a deal. Team decision: this is the only role a reply link plays; [Observations](#observations) (Relationships) states that the observation keeps it.

**Bulk selectors.** A bulk selector's side, long or short, is the one its message states. A named ticker selects that ticker's latest open deal of the side (O7, «по последним состояниям»). Tickers by exception select every open deal of the side except the deals of the excepted tickers. All remaining pendings selects every deal with a live pending (O23), a live pending being one the channel has neither changed nor cancelled (Entries and pendings). The `tickers by exception` selector reaches only the deals whose entry the engine knows, those an entry fact opened; a deal known only from a later fact, from before the export, is not selected (O7, «по последним состояниям»). A selector that finds no deal still yields its result, which lists none; a bulk exit that finds none carries the [`redundant close`](#result-contract) mark (O16). Team decision: the side is the message's own wording, a result states what the channel asked even where the engine's reckoning finds nothing to act on, and a bulk exit that meets nothing is the already-closed close O16 describes. A deal met only through a later fact has no entry the engine saw, so nothing tells whether it is still among the deals the message means; this is the stance of Changes and cancels, where a deal from before the export never closes by cancel.

**Unusual wording.** A wording outside the standard vocabulary is read by the closed table and its accounting in [First channel text grammar](#first-channel-text-grammar) (O4, O7); what a parsed message leaves unstated is read by Deal and position and Takes (O12, O13). Team decision: this reading reconciles O12 and O13 with O4 and O7, whose scopes the owner's wording leaves open.

**A hole in a deal's chain.** A message the profile does not process leaves a hole in the chain of each deal its references reach, because what it said is not in the ledger. The engine records the hole on every known deal it finds for such a message ([Interpreted facts](#interpreted-facts), A message the profile does not process). The hole belongs to the deal, not to its tag, and lasts as long as the deal. Every later result of that deal marks as uncertain each element the engine took from the ledger and not from the fact, with the reason «an earlier message of this deal was not processed». Three rules say which elements, and nothing else is marked:

- `levels`: every level whose share base is the remainder, whatever its share, the whole remainder included, because the remainder is the ledger's quantity and the hole leaves it wrong;
- `stop`: the stop that a stop-out, or a pending change that states no stop, reports from the deal;
- `deal`: the `redundant close` mark.

An element the fact itself states is not marked. A bulk result is marked when any deal it acts on has a hole, and no result is withheld. The not-processed outcome stays in sequence, naming the deals the engine resolved. A not-processed message that names no deal leaves no mark; this is the stated limit, and its size is measured on the saved export: 26 of its 190 deals have a result after a not-processed message of their chain, and of the 34 such messages 5 name no deal, a bulk exception list, a status list and three announcements under a pin of another wording. A not-processed bulk exit by exception names none of the deals it does not list, so its hole falls on none of them: 8712 («Вышел из всех лонгов, кроме:») leaves 5 open longs unlisted, 4 of which print 7 later results, every one a pending change or cancel, none reading the remainder or a redundant close, and one of them, a pending change that states no stop, reading the deal's held stop. Lists of tags closed under no row (9 messages: 8760, 8785, 8811, 8957, 8958, 9023, 9119, 9130, 9171) name no deal. Team decision: the ledger is the one place that holds deal state, a later result stands on what it knows, and an uncertainty names an element with its reason ([Result contract](#result-contract), Marks), so the hole needs no kind of its own.

**Entries and pendings.** An entry is at the market or deferred. A pending order (отложка) is a limit order and the blueprint of its deal, not yet a position (O22, O17). The engine learns no fills: a pending stays a blueprint, live, until the channel changes or cancels it (O22, O23). Team decision: the channel reports no fill, and the earlier run's ledger tracked none (O23), so a filled pending cannot be told from a waiting one. A deal announced «без тейка» has an entry only, and its takes are announced later (O3). A pending with several levels is several pendings with equal shares, and every level stays visible (O18, O25).

**Repeated announcement.** An entry-class fact under the tag of a deal that is open repeats that deal's announcement. The engine does not process it: it yields the not-processed outcome with the reason category `repeated announcement`, naming the open deal, and changes nothing in the deal's ledger. Team decision: no owner ruling covers an announcement under an open deal's tag, and the add-on rule of Deal and position covers a closed tag only. The rule is drawn from four exact reposts in the saved export, 8866, 8897, 8910 and 9009, each with the same text and the same photo as the announcement before it, 0 to 21 seconds earlier, and the export holds no other announcement under an open tag, so the rule asserts nothing about an announcement that differs.

**Changes and cancels.** A changed pending is a cancel plus a placement, as a limit order; a lifted pending (снял отложку) is a cancel only (O17). A cancel acts on the levels its text names, and the text outweighs the picture (O24). A cancel of all remaining pendings removes all blueprints (O23), and a message that names several deals cancels each. A deal whose pendings are all cancelled before any entry holds no position and is not open (O22). A deal from before the export never closes by cancel, because its entries are unknown (O22 applied to unknown history). A named cancel level with no price cancels nothing and is marked uncertain on `levels`. A pending change that states no stop reports the stop its deal holds: the channel's stop, "no stop in channel" for a deal the channel gave none, and no stop for a deal from before the export, whose stop is unknown; a change that states a stop replaces the held one. Team decision: a change silent on the stop leaves it as it was, so the result states what the deal holds and the change reads whole.

**Takes.** By default each take closes an equal share of the original position: one level closes all of it, and two levels close half each. A partial take consumes one ledger take per take level, in order; each take level with an unstated share takes the share of the take it consumes, which makes that equal share exact, and levels beyond the ledger's takes fall back to the equal split of those levels. A stated share keeps its stated base:

- a fraction of the position is taken from the whole accumulated position (O14);
- «треть» is always 1/3 (O2);
- «выставил 2 равных тейка» is two takes of half the position each (O3);
- non-standard wording gives all takes equal shares of the position (O13);
- a take divided in two gives each half of the divided take (O13a);
- a share stated against the remainder stays a share of the remainder. Team decision: the text names its base, the result states it, and the broker's percentage-of-free-remaining convention takes it directly.

The first take closed by hand means the price of the next take was cancelled and a take was executed at the market (O9). A take closed by hand whose deal holds no known takes, whether the deal predates the export or was announced «без тейка», is marked uncertain on `levels`, because the share to execute is unknown. A take level the channel moves replaces the earlier level, and the screenshot supplies the new price (O8).

**Stops.** БУ is zero loss: a stop at the entry, or at the average entry when there are several (O3, source 9280). The stop moves to БУ automatically after the first take unless the channel says otherwise, as in «без БУ» or «Стоп в БУ пока что НЕ», where the take is made and the stop does not move (O15, O3). A position that «вышла в ноль» was stopped out at БУ (O15): the fact of such a stop-out states a `breakeven` stop, and the result reports the stop its fact states, while a stop-out whose fact states none reports the stop its deal holds. A trader who writes «я вышел, закрыл в ноль, микро убыток» closed at the market at the current price (O21).

Team decision on stop kinds, resting on source 9280 beside those rulings: a `breakeven` stop is fixed, at the entry or average entry, and an explicit price written on a `breakeven` stop is kept. Every other stop is triggered and acts when a candle closes on the deal's announced timeframe. If the timeframe is absent, the stop is unresolved.

A deal for which the channel gives no stop passes through stating "no stop in channel" with the wire mark of [Contract readiness](#contract-readiness). The engine invents no stop, and no setting fills one in this slice (O19). Team decision: the slice has no stop policy of its own.

**Mid-term trades and БУ.** Channel post 9280 point 4 exempts mid-term longs from the automatic move of the stop to БУ, and the owner answered that the mid-term label carries nothing for the engine (O10). Team decision: the automatic move applies to every deal alike, following O10; the saved export does not exercise that divergence.

**Exits.** The engine closes a deal only on what the channel states: its stop, its takes, or a post that exits by hand (source 9280, points 6 and 7). A close for an already-closed position is emitted and annotated with the [`redundant close`](#result-contract) mark, never suppressed, and a retrospective statement of an already complete closure is commentary (O16). A bulk exit acts on the deals its selector picks, at their latest state (O7; Bulk selectors); «откупаю все это обратно» is not processed (O7).

**Time.** The engine decides from observations up to and including the one it processes, in original order, and a later message never revises an earlier result (O26). It reflects what the channel asks and does not conform it to the broker's requirements (O26, O25).

## Result contract

A result is broker-shaped, as the [Product boundary](#product-boundary) states. It states the deal, the action class, its source message with its original time, the levels with their shares, the execution kind, the stop, the size, and its marks. The action classes are:

- market entry, and deferred entry with one level or several; an entry whose execution kind the source does not state is a plain entry with the kind explicit;
- pending change, a cancel plus a placement, and pending cancel, which names one deal or, through a bulk selector, several or all remaining pendings;
- add-on, including under a reused tag;
- stop set; stop move to breakeven; breakeven suppression, where the take is made and the stop does not move; stop-out, including a position that «вышла в ноль»;
- partial take under any share rule of [Deal meaning](#deal-meaning), and take-level change, which covers setting takes after an entry-only announcement and dividing a take;
- final exit, a close by hand that ends a deal, and bulk exit, a close of several deals named by ticker or by exception.

A bulk result, a bulk exit or a pending cancel under a bulk selector, is one result for the whole selector and lists the deals it acts on in place of a single deal. A message that names several deals by tag yields a result for each.

A pending's execution kind is limit (O17); a kind the source does not state stays explicit. A pending with several levels is carried whole, and a mismatch with the wire's single price slot is marked, not resolved (O25).

**Closed values.** The compared elements of a result take their values from closed sets.

- An action class is `market entry`, `deferred entry`, `entry`, `pending change`, `pending cancel`, `add-on`, `stop set`, `stop move to breakeven`, `breakeven suppression`, `stop-out`, `partial take`, `take-level change`, `final exit` or `bulk exit`. The classes above hold the behavior behind each name, and `entry` is the plain entry with the kind explicit.
- A level's role is entry, take, exit, cancelled entry, placed entry or cancelled take. [Deal meaning](#deal-meaning) holds the behavior behind each: Entries and pendings, Changes and cancels, Takes and Exits.
- A stop's kind is `triggered`, `breakeven` or `none`. `triggered` and `breakeven` are the kinds of the team decision on stop kinds in [Deal meaning](#deal-meaning) (Stops), and `none` is its "no stop in channel".
- A share's base is `size`, `position`, `remainder` or `divided take`. `size` is the base of the equal split of the size among entry levels ([Deal meaning](#deal-meaning), Deal and position), and the other three are the bases Takes states.
- An execution kind is `market`, `limit` or `not stated`; `not stated` is the explicit kind of an execution the source does not state, as the action classes above require.

**Marks.**

- **Uncertainty** names each unsettled element, one of the deal, the action class, the levels, the execution kind, the stop and the size, and its reason, and is stated once per result, listing the elements it covers (O20). Candidates stay unpicked unless a ruling settles them: the screenshot settles the number of lines when the text says «по голубым линиям» (O18), and the text settles which levels a cancel names (O24).
- **Wire support** says whether today's wire carries the result and names the cause among the incompatibilities of [Contract readiness](#contract-readiness).
- **`redundant close`** says the close met nothing open. The engine sets it on a close of a deal it saw close and on a bulk exit whose selector finds no deal ([Deal meaning](#deal-meaning), Tags with no open deal and Bulk selectors), and the close is emitted with it, never suppressed (O16).
- **A remark inside an action message** is a listed remark of the [first channel's text grammar](#first-channel-text-grammar) (Repeating wordings with no row): it is ignored and the message's actions stay (O5, O4). What else such a message may carry, and what makes it not processed, as outside the vocabulary (O4, O7), is the one accounting rule of the [first channel's text grammar](#first-channel-text-grammar) (Reading the table, Accounting).
- **Outcomes without a signal** are two. "No signal" is recognized non-actionable content: a voice message (O11), commentary and the mid-term-long label (O10). A hedging remark (O5) has no category of its own: the commentary rows of the [text grammar](#first-channel-text-grammar) take it, and inside an action message the remark rule above leaves it ignored only where it is a listed remark. "Not processed" is text outside the vocabulary (O4, O7), an edit or a delete ([Edits and deletes](#edits-and-deletes)), and an announcement that repeats an open deal's. Each names its message and a reason category, one of voice message, commentary, companion label (the mid-term-long label), outside the vocabulary, edit, delete, unresolved deal and repeated announcement. A not-processed outcome also names the deals the engine resolved for its message, none where it resolves none, and only the engine sets them ([Interpreted facts](#interpreted-facts), A message the profile does not process). Whoever finds the cause produces the outcome: the profile every one whose cause is grammar, and the engine two, a message whose deal does not resolve, which is not processed with the reason category `unresolved deal` ([Deal meaning](#deal-meaning), Untagged messages and Tags with no open deal), and an announcement under an open deal's tag, with `repeated announcement` ([Deal meaning](#deal-meaning), Repeated announcement).
- **Telling the profile's outcomes apart.** A message that yields no fact is told by the outcome rows of the [text grammar](#first-channel-text-grammar): the voice row, the companion-label row and the commentary rows are closed, each citing its case messages. Outcome rows take no part in the accounting: a message in which the accounting leaves a clause unaccounted is not processed whatever an outcome row finds in it, and the tagged messages 8806 and 8941, which no action row matches, are commentary through their rows. A message that matches none of them is not processed, as outside the vocabulary (O4), whether it carries a deal tag or not (9015, 9118, 9165). The rules post 9280 matches the mid-term row and is the companion label (O10): its case records that category with O10 as its only authority and no fact, since the label carries nothing for the engine. Team decision: an action in a wording the table lacks must not pass as commentary, so a deal tag never turns unparsed text into an outcome with no signal.

**Printed form.** The CLI prints one JSON line per result or outcome, in source order, each naming its message id; a message that yields several prints several lines. A result line states what this contract states of a result: its deal, or in place of one the deals of a bulk result, its action class, source and original time, levels, execution kind, stop, size, uncertainty with each element's reason, wire support and the `redundant close` mark. An outcome line states its kind, its reason category and the deals the engine resolved. Prices and sizes print as the decimal text of their source and a share prints as an exact fraction in text beside its base, so no value passes through a binary float. Team decision: the stream keeps the channel's order, so a reader sees a not-processed message between the results around it.

## First channel text grammar

A deal message carries the deal tag, shaped as the ticker, a long or short marker and a serial number (O5). A new deal's announcement opens with a pin, the ticker against USDT and the timeframe, and that timeframe is the deal's announced timeframe. Two commodity pins repeat in the saved export and are pins as well: «📌 Серебро (XAG) - ⟨TF⟩» (8822, 8892, 9095) and «📌 Золото (XAUT) - ⟨TF⟩» (8821, 8929); a pin of any other wording is no pin, so an announcement row beneath it yields no fact. The profile parses the channel's vocabulary: СП, БУ, СЛ (stop loss, O4), тейк and отложка. An announcement says «Отложка» for a deferred entry (O22) and «С текущих» for a market entry; the owner quoted «С текущих» as a deal announcement (O1). Team decision: «С текущих» names the current price, and its contrast with «Отложка» is the only evidence of its meaning in the saved export. The owner equates ГП with БУ (O4); channel post 9280 classes ГП among the triggered stops, and the saved export does not exercise that divergence.

The channel's published dictionary is not in the saved export, so the profile's vocabulary is the table below, a closed set of wordings. Its source is the owner's own criterion: the standard messages are the ones that repeat (O5, «Парсим стандартные сообщения, которые повторяются и не выпадают из нормального отклонения»). Team decision: a wording repeats when it occurs in at least two messages of the saved export, and the table holds every action wording that does, plus every wording of the [case set](telegram-signals-case-set.md), whose messages the owner's rulings rest on, whether it repeats or not. A wording that occurs in one message only is the deviation O5 leaves out and is outside the vocabulary (O4, O7). The owner's terms the export lacks stand as aliases of the rows. Each row is one wording, the fact it yields, its authority where it is no case-set wording (an owner ruling, a form of another row, or a team decision with its reason) and the messages that carry it: the case-set messages first, then, after «export», a few messages of the export. The table holds nothing else: text that no row matches yields no fact, and [Result contract](#result-contract) (Marks) tells what such a message becomes (O4, O7). The table's layout, the Wording and Messages columns and the `export` marker in Messages, is read by the profile's closing test, so an edit to the layout is an edit to that test's input.

**Reading the table.**

- A message is read line by line, letter case is ignored and the letters «е» and «ё» compare equal. A row matches the wording it gives and no other form of it: another tense, person or ending is no match, and a wording matches whole words only, so «закрыл» never matches inside «закрылся» or «закрыла». Every row is a whole wording of a clause; no row is a bare word. A slot stands for what it names: ⟨N⟩ and ⟨M⟩ whole numbers, ⟨P⟩ a whole number of percent, ⟨price⟩ a number written with or without «$», ⟨TICKER⟩ a ticker, ⟨TF⟩ a timeframe as the pin header writes it, ⟨k⟩ the number of a list line.
- **Accounting.** A line is read in clauses: a sentence mark («.», «!», «?», «;»), a comma, a colon or a bracket ends a clause unless the wording of one row or one listed remark spans it. In a message that matches an action row, every clause of every line is accounted for by one of three things and by nothing else:
  - a row's wording: every word of the clause belongs to a row's wording, a slot's value or a deal tag, and the pin line is the message's pin;
  - a listed remark (Repeating wordings with no row, below), with a deal tag standing beside it as beside a row's wording;
  - symbols only: emoji, punctuation, numbers, tickers and tags.

  A clause that none of the three accounts for, or that leaves a word beside a row's wording, makes the whole message not processed, as `outside the vocabulary` (O4, O7), and none of its facts is emitted. A line of qualifier rows alone, accounted whole, is a qualifier line.
- «закрыл половину, стоп в БУ» (8881, 8915) is two clauses, «закрыл половину» and «стоп в БУ», each a row's wording; «Стоп в БУ, на ⟨price⟩» (8936) is one clause, because the wording of its row spans the comma.
- «закрыл еще треть» beside «на руках осталась 1/3 позы» (9077): the second clause is no row's wording and no listed remark, so the whole message is not processed.
- Where the wordings of two rows overlap in a clause, the longer applies and the shorter adds nothing.
- A row yields a fact for the reference it names and nothing in a message that lacks it, and a row whose reference the message lacks takes no part in the accounting. The references are: tag, the message's own deal tag, the one that ends a message that opens with a pin or that opens a line and carries its wording, with or without « - » after it; a line that carries a row's wording and opens with no tag of its own takes the tag of the nearest line above it in the same message that opens with a tag and carries more than tags, a message that opens with a pin keeps the tag that ends it, and a line above every such line takes no tag; listed tags, the tags that stand alone on their lines or in one row separated by «|»; reply, the message the observation replies to; bulk, the selector the row states. An announcement row also needs the pin, except «Открыл хэдж-шорты на ⟨TF⟩-ТФ:»: its own 📌 line is its wording, and its reference is the listed tags alone.
- A qualifier row acts on the action row of its own line; a qualifier line (8779, «Без тейка») acts on the nearest action row before it in the message, and a qualifier that names no class of the action row it reaches adds nothing. Rows that name one action class for one reference yield one fact, with the qualifiers of every line, and a message's facts follow the order in which it first mentions them.
- A row that states no size leaves it unstated, which the engine reads as 1 СП. A gap a cell names is an explicit gap of the fact ([Interpreted facts](#interpreted-facts)).

**Announcements** (reference: tag; the message opens with the pin).

| Wording | Fact | Messages |
|---------|------|----------|
| «Отложка» | `deferred entry`; execution kind `limit`; gaps: levels, stop | 8700, 8719, 8748, 8749, 8769 |
| «Новая отложка» | as «Отложка» | 8742 |
| «Здесь поставил новую отложку» | as «Отложка» | 8790 |
| «Поставил новую отложку по дневке» | as «Отложка»; «по дневке» names the timeframe the pin header already states (team decision: the wording carries no other deal element); 8723 carries no pin, so the row gives it no fact | export 8767, 8723 |
| «С текущих» | `market entry`; execution kind `market`; gaps: levels, stop | 8720, 8722, 8753, 8884 |
| «Хэдж-шорт» | `entry`; execution kind `not stated`; gaps: action class, execution kind, levels, stop | 8808 |
| «Открыл хэдж-шорты на ⟨TF⟩-ТФ:» | reference: listed tags; one `entry` per tag as «Хэдж-шорт», with the timeframe ⟨TF⟩ and the size of the list line whose ticker the tag names | 8833 |
| «⟨k⟩) ⟨TICKER⟩ - на ⟨N⟩ СП» | qualifier: a list line of the row above; the ticker names the tag whose entry takes the size ⟨N⟩ СП | 8833 |
| «на ⟨N⟩ СП» | qualifier: size ⟨N⟩ СП on an entry, an add-on or a pending change | 8742, 8769, 8779, 8804 |
| «без тейка» | qualifier: the entry carries no take levels, so its levels gap covers the entry levels only | 8742, 8769, 8779 |
| «по голубым линиям» | qualifier: the entry levels are the chart's cyan tags, their number included (O18), as a levels gap; the colour the text names replaces purple; on an add-on, execution kind `limit` (O17) | 8742, 8779 |
| «по желтым линиям» | as «по голубым линиям» with the yellow tags | 8804 |

**Add-ons and pendings** (reference: tag unless the row says otherwise).

| Wording | Fact | Messages |
|---------|------|----------|
| «добавлюсь еще» | `add-on`; gap: levels | 8779 |
| «доберу ⟨TICKER⟩ еще» | `add-on`; gap: levels | 8804 |
| «поменял отложку» | `pending change`; execution kind `limit`; gap: levels; no stop stated, and the chart's red tag supplies one by the stop rule of the chart grammar | 8701, 8768 |
| «снова поменял отложку» | as «поменял отложку»; «снова» says only that the change repeats | export 8974, 8975, 9123 |
| «поменял параметры добора и увеличил объем добора до ⟨N⟩ СП» | as «поменял отложку» with the size ⟨N⟩ СП | 8774 |
| «снял отложку» | `pending cancel`; execution kind `limit`; no levels | 8716 |
| «снял эту отложку» | as «снял отложку» | 8706 |
| «А вот эти ⟨N⟩ лимитки снял:» | reference: listed tags; one `pending cancel` per tag as «снял отложку» | 8803 |
| «ВСЕ оставшиеся отложки пока что снял» | reference: bulk, all remaining pendings, no side stated; `pending cancel`; execution kind `limit` | 9001 |
| «Снял все оставшимся отложки» | as «ВСЕ оставшиеся отложки пока что снял» | 9046 |
| «Кроме товарки» | qualifier: gap: deal, since the exception names no deal tag | 9001 |

**Takes** (reference: tag).

| Wording | Fact | Messages |
|---------|------|----------|
| «закрыл ⟨N⟩/⟨M⟩ позы» | `partial take`; one take level with the share ⟨N⟩/⟨M⟩ on base `position`; execution kind `not stated`, gap: execution kind | 8702, 9111 |
| «закрыл ⟨N⟩/⟨M⟩» | as «закрыл ⟨N⟩/⟨M⟩ позы» (a fraction of the position, O14, with «позы» left out) | export 9003, 9204, 9207 |
| «закрыл еще ⟨N⟩/⟨M⟩» | as «закрыл ⟨N⟩/⟨M⟩ позы»; «еще» adds nothing, the share is still of the position (O14) | export 9212, 9214, 9241 |
| «закрыл ⟨P⟩% позы» | as «закрыл ⟨N⟩/⟨M⟩ позы» with the share ⟨P⟩/100 in lowest terms (O14) | export 8713, 9068 |
| «по этой покупке на ⟨N⟩ СП закрываю ⟨P⟩% позы» | as «закрыл ⟨P⟩% позы»; the ⟨N⟩ СП names the purchase and gives the take no size | 8936 |
| «закрыл треть» | as «закрыл ⟨N⟩/⟨M⟩ позы» with the share 1/3 (O2) | 9227 |
| «закрыл еще треть» | as «закрыл треть»; «еще» adds nothing (O2) | export 9016, 9077, 9155 |
| «зафиксировал треть» | as «закрыл треть» | 9087 |
| «закрыл половину» | as «закрыл ⟨N⟩/⟨M⟩ позы» with the share 1/2 (team decision: «половину» is a fraction of the position as «треть» is, O2, O14) | export 8832, 8864, 8881 |
| «закрыл половину остатка» | as «закрыл ещё половину остатка» | export 8882, 9007 |
| «закрыл ещё половину остатка» | as «закрыл ⟨N⟩/⟨M⟩ позы» with the share 1/2 on base `remainder` | 8948 |
| «первый тейк закрыл вручную» | `partial take`; execution kind `market`; no levels (O9) | 8776 |
| «по ⟨price⟩» | qualifier: the price of the take level of a `partial take`, or of the exit level of a `final exit`, in its line | 8702, 8794 |
| «по текущим» | qualifier: execution kind `market` on a `partial take` or a `final exit` in its line (team decision: «по текущим» names the current price, as in «закрыл остаток по текущим») | export 9010, 9233 |
| «На остаток тейк на ⟨price⟩» | `take-level change`; one take level at ⟨price⟩ with the share 1 on base `remainder` | 8702 |
| «На остаток ставлю тейк - ⟨price⟩» | as «На остаток тейк на ⟨price⟩» | 8936 |
| «На остаток поднял тейк повыше (см. скрин)» | `take-level change`; one take level with the share 1 on base `remainder`; gap: levels, filled with the farthest green tag from the entry | 9111 |
| «Последний ТП поднял повыше (см. скрин)» | as «На остаток поднял тейк повыше (см. скрин)» | 8948 |
| «разделил тейк пополам» | `take-level change`; two take levels, each 1/2 on base `divided take`; gap: levels, filled by the count rule of the chart grammar | 8757, 8792 |
| «это разделил на 2 тейка» | `take-level change`; two take levels, each 1/2 on base `position`; gap: levels, filled by the count rule of the chart grammar | 8763 |
| «выставил 2 равных тейка» | as «это разделил на 2 тейка» | 8793 |

**Stops** (reference: tag unless the row says otherwise).

| Wording | Fact | Messages |
|---------|------|----------|
| «Стоп в БУ» | `stop move to breakeven`; stop kind `breakeven`, no level | 8702, 8776, 9111 |
| «Стоп в БУ, на ⟨price⟩» | as «Стоп в БУ» with the level ⟨price⟩ | 8936 |
| «БУ на ⟨price⟩ имеется ввиду» | reference: reply; `stop set`; stop kind `breakeven` at ⟨price⟩ | 8703 |
| «Без БУ» | `breakeven suppression`; no stop stated, and the chart's red tag supplies one by the stop rule of the chart grammar | 9227 |
| «Без БУ пока что» | as «Без БУ»; «пока что» adds nothing (the form of the owner's «Стоп в БУ пока что НЕ», O3) | export 9005, 9032, 9035 |
| «Без БУ пока» | as «Без БУ пока что» | 9087; export 9113, 9161 |
| «Пока что без БУ» | as «Без БУ пока что» | export 8991, 8997, 8998 |
| «оставшаяся треть вылетела в БУ» | `stop-out`; one exit level with the share 1 on base `remainder`; stop kind `breakeven`, no level | 9090 |
| «эта также спустя долгое время наконец-то вышла в ноль» | as «оставшаяся треть вылетела в БУ» (O15) | 9274 |

**Exits** (reference: tag unless the row says otherwise).

| Wording | Fact | Messages |
|---------|------|----------|
| «вышел в ноль» | `final exit`; one exit level with the share 1 on base `position`; execution kind `market` (O21) | 9014, 9020 |
| «вышел около ноля» | as «вышел в ноль» | 8967 |
| «откупился, но вышел около ноля» | as «вышел в ноль» | 8766 |
| «здесь вышел в ноль на отскоке» | as «вышел в ноль» | 8807 |
| «закрыл около ноля» | as «вышел в ноль» | 8863 |
| «здесь вышел» | `final exit`; one exit level with the share 1 on base `position`; execution kind `not stated`, gap: execution kind; a qualifier of its line gives `market` | 8794 |
| «аналогично, закрылся в микро-профит» | as «здесь вышел» | 9104 |
| «закрыл в микро-профит» | as «аналогично, закрылся в микро-профит»; «закрыл» is the trader as subject (O21) | export 9076, 9116 |
| «около ноля» | qualifier: execution kind `market` on a `final exit` (O21) | 8794 |
| «считаю что в ноль» | as «около ноля» | 9104 |
| «Учитывая профит сверху в общем закрыл около ноля» | as «около ноля» | 9103 |
| «по текущей цене (~⟨price⟩)» | qualifier: execution kind `market` and the exit price ⟨price⟩ on a `final exit` | 8741 |
| «этого лонга» | qualifier: names the deal the message's tag names and adds nothing to a `partial take` or a `final exit` in its line (team decision) | export 9139, 9199 |
| «остаток закрыл в небольшой минус» | `final exit`; one exit level with the share 1 on base `remainder`; execution kind `not stated`, gap: execution kind | 9103 |
| «вторую половину закрыл в ноль» | `final exit`; one exit level with the share 1 on base `remainder`; execution kind `market` (O21) | 9045 |
| «закрыл оставшуюся ⟨N⟩/⟨M⟩ лонга от ⟨price⟩» | `final exit`; one exit level with the share 1 on base `remainder`; execution kind `not stated`, gap: execution kind; a qualifier of its line gives `market` | 8741 |
| «закрыл остаток» | `final exit`; one exit level with the share 1 on base `remainder`; execution kind `not stated`, gap: execution kind (team decision: «остаток» is what is left of the position, the base the case wordings «остаток закрыл в небольшой минус» and «вторую половину закрыл в ноль» give) | export 9013, 9022, 8747 |
| «закрыл остаток по текущим» | as «закрыл остаток» with execution kind `market` (team decision: «по текущим» names the current price as «С текущих» does) | export 9265, 9268 |
| «закрыл остаток в текущий профит» | as «закрыл остаток» | export 8994, 9117 |
| «закрыл в оставшийся профит» | as «закрыл остаток» (team decision: the profit left is the remainder) | export 9011, 9018 |
| «закрыл все в остаточный профит» | as «закрыл остаток» (team decision: the remainder closes whole) | export 8960, 8961, 8962 |
| «закрыл финальный тейк» | as «закрыл остаток» (team decision: the last take ends the deal, as the «Сделка закрыта» lines beside these wordings say) | export 9151, 9235, 9240 |
| «закрыл последний тейк» | as «закрыл финальный тейк» | export 9019, 9296 |
| «прошил финальный тейк» | as «закрыл финальный тейк» | export 9049, 9062, 9072 |
| «закрыл его руками» | as «закрыл остаток» with execution kind `market` (team decision: by hand is at the market, O9) | export 9159, 9238 |
| «Вот эти ⟨N⟩ позы закрыл около ноля и в микро-убыток в случае с ⟨TICKER⟩» | reference: listed tags; one `final exit` per tag as «вышел в ноль» | 8870 |
| «Закрыл все эти оставшиеся лонги в общий убыток» | reference: listed tags; one `final exit` per tag with one exit level, the share 1 on base `remainder`; execution kind `not stated`, gap: execution kind | 9164 |
| «Закрыл эти лонги» | as «Закрыл все эти оставшиеся лонги в общий убыток» | export 8734, 8978 |
| «Закрыл все оставшиеся лонги, КРОМЕ:» | reference: bulk, tickers by exception, side long; `bulk exit`; execution kind `not stated`, gap: execution kind; the wording is followed by the tickers, separated by commas and «и» | 9277 |
| «из последних лонгов оставил только ⟨TICKER⟩» | as «Закрыл все оставшиеся лонги, КРОМЕ:» with the one ticker excepted | 9025 |

**Outcomes without a fact** (no reference needed; each applies to a message that yields no fact).

| Wording | Fact | Messages |
|---------|------|----------|
| a voice message, which carries no text | no signal, reason category `voice message` (O11) | 8787, 9284 |
| «среднесрочных» | no signal, reason category `companion label` (O10) | 9280 |
| «средняя ТВХ» | no signal, reason category `commentary` (O5) | 8806 |
| «можно было и подождать» | no signal, reason category `commentary` (O5) | 8941 |

**Repeating wordings with no row.** Team decisions, each with its reason.

- **Listed remarks.** Wordings that state no action. Inside an action message each is ignored ([Result contract](#result-contract), Marks), and a message made of nothing else is not processed. The wordings that state no action, repeat in the export (in at least two messages) and stand in at least one message that matches an action row: «Сделка закрыта» (9019, 9022, 9024), «Сделка закрыта в полный профит» (9240, 9259, 9260), «Сделка полностью закрыта» (9232, 9235, 9296), «Сняли ⟨P⟩% чистого роста» (9261, 9265, 9266), «Сняли более ⟨P⟩% чистого роста» (9232, 9264, 9296), «Сняли почти ⟨P⟩% чистого роста» (9259, 9260), «Сняли более ⟨P⟩% роста» (9221, 9238), «Well Done» (9195, 9226), «РИСК» (9287, 9288, 9292), «этот откупился» (8803, 9116), «менее чем за ⟨N⟩ дня» (9195, 9240) and «см. скрин» (8801, 8802, 8981). Each confirms or reports what the action wording of its message already says. The wordings that case messages carry, each stating no action: «Но это рисковая сделка» (8720); «Но это тоже рисковая сделка», «Хотя сейчас мало вариантов для торговли» and «В любом случае» (8722); «Попробую» (8753); «Мне не нравится что происходит на битке» (8766); «Готов снова купить, но только если даст ниже» (8790, a conditional intention with nothing posted); «Поменяю отложку, учитывая уже набранный объем позы на других активах» (8794, an intention with no change posted); «Достаточно, теперь просто жду», «Ситуация конечно неприятная», «Но это не будет продолжаться долго без существенных отскоков», «Тем более что с первой половины ноября цена еще ни разу не отретестила 200Д-МА снизу вверх» and «А любая медвежка до этого всегда шла через ретест либо 200 либо 365Д мувингов» (8803); «Если даст», «Средняя входа у меня сейчас ~⟨price⟩, и текущая цена на ⟨P⟩% ниже моей ТВХ», «Отскок будет в любом случае», «И он будет сильным», «А там уже буду думать что делать дальше», «Возможно захэджируюсь шортом» (the owner's own hedging remark, O5), «А так пока буду набирать позу» and «Если все это дело не может отскочить даже на ⟨N⟩-⟨P⟩%» (8804); «Освобожу часть ликвидности на случай непредвиденных обстоятельств» (8807, an intention with nothing posted); «Которые не откупились» (9046); «Тем не менее, большая часть сделка закрыта с профитом» (9090); «Импульс вниз негативный», «Так BTC может и до ⟨price⟩ падать» and «Буду пробовать откупать ниже» (9164, an intention with nothing posted); «Тоже еще из старых лонгов, на ⟨N⟩ СП» (9227); «Оба ранее поставленных тейка актуальны» and «Одна из нескольких оставшихся старых сделок с начала года» (9274); «В остальном там что то закрыто в профит», «Что-то около нуля», «Что-то в небольшой убыток», «Перечислять здесь досконально не буду, т.к. большого влияния на портфель нет», «В таблицу все результаты записал», «Завтра начнем новый поток с меньшим количеством позиций», «Так удобнее» and «Плюс будет гораздо больше свободной ликвидности на откуп в случае более сильной коррекции» (9277); and nothing else.
- «убрал отложку» beside «поменял параметры сделки» and «зашел по текущим», in each of its forms (8908, 8918, 8926, 8943, 8950, 8999, 9000, 9143). It states a cancel, a market entry and new deal parameters that only the chart holds, and no owner ruling says how a market entry reads when its pending is lifted in the same message. A row for part of it would drop the rest unseen, so the whole family is outside the vocabulary by decision, «убрал отложку» alone included (8971).
- «у финального тейка» (9085, 9238). It says where the close was made and gives no price, and no owner ruling reads that place as a level. A row would state a level the text does not give, and a listed remark would drop the place unseen, so it is outside the vocabulary by decision.
- «готово» (8856, 8885, 8891, 8951). It says the deal is done and not how, which each close wording of the table states for itself, and a row for it would let a confirmation close a deal. Outside the vocabulary by decision.
- A list of tags followed by a statement that they are closed, as in «Эти лонги закрыл» (8760) and «Закрыл все эти позы с небольшим убытком» (9130). The statement repeats in 9 messages of the export (8760, 8785, 8811, 8957, 8958, 9023, 9119, 9130, 9171) and no single wording of it reaches the repetition threshold above, so these closes are not processed, and a deal of such a list that the ledger holds open stays open until a later message closes it.

**Aliases.** The owner's terms the saved export lacks stand for words of the rows and are no rows of their own: «СЛ» (stop loss, O4) for «стоп», «ГП» (guaranteed profit, O4) for «БУ», «на всю малину» (O12) for «на 1 СП», and «Стоп в БУ пока что НЕ» (O3) for «Без БУ».

## First channel chart grammar

In this channel's profile, purple chart lines mark entry points. They may indicate the current price, pending levels, or both, according to the chart and accompanying message. Purple is not the only entry color: cyan (голубой) and yellow lines mark entry zones the message points at, as in «по голубым линиям» and «по желтым линиям». Each such line is a pending, and [Deal meaning](#deal-meaning) states the size and how it splits between lines; the screenshot outranks the text for the number of lines (O18). A drawn line is not proof of a live level: cancelled levels can stay drawn, and a cancelling text outweighs the picture (O24).

Green chart lines mark take-profit levels; [Deal meaning](#deal-meaning) states what each closes, by default and under an explicit share. The profile and output preserve those source shares when expressing them under the broker's [percentage-of-free-remaining convention](../../../../tradeoxy/tradeoxy_broker/docs/architecture/order-execution-model.md#signal-contract); equal shares of the original position are not repeated equal percentages of the remaining volume. This interpretation does not imply support from the current wire.

Red marks a stop; [Deal meaning](#deal-meaning) states the stop kinds and when each acts. Color identifies a candidate level, not its price or complete execution rule: OCR and chart interpretation must read the actual level and retain uncertainty when the image or message does not settle it.

**Chart evidence.** The image adapter reads a message's photo into evidence: each filled price tag found on a price axis, with its measured colour, its text, its position and whether the axis confirms it; a photo that holds no tag gives evidence of no tags. The flow supplies the evidence to the profile beside the observation, and the profile fills the facts' gaps from it. The evidence names no fact and no deal. No evidence means none was obtained, which includes a message with no photo and a photo that could not be read; the profile then leaves every chart element of the message unsettled.

**Detection limit.** A take tag that abuts the current-price tag can fuse with it into one box that reads as a current-price tag, and the take tag is lost with no signal: its class is not doubtful but one tag short. Measured on the saved export, 7 of its 1778 price tags are lost this way, and the adapter finds 1755 of the 1778.

**Colour classes.** A price tag is a filled box carrying a number on the right price axis. The profile maps a tag's measured colour to a class by its saturation and value, because hue alone separates neither red from the salmon of the current-price tag nor the take green from the muted green of the current-price tag. The level classes are purple, take green, red, cyan and yellow, whose fills are saturated and bright. The two current-price classes, salmon and muted green, are paler, carry a timer line and are no level. A tag whose colour maps to no class is ignored.

**Class and role.** A purple tag is an entry level, a green tag a take level and a red tag a stop. Cyan and yellow tags are entry levels only where the text names the colour, «по голубым линиям» or «по желтым линиям»; the colour the text names then replaces purple for that message's entry levels, and its purple tags are not read. A text that names no colour reads purple.

**Confirming a tag.** A column of tags is a price axis only when its tick labels read at least three prices; the boxes of any other column are no price tags. A tag becomes a price only when its axis confirms it. The adapter fits the axis's tick labels as a line from price to position and marks a tag confirmed when the price that line gives at the tag's position agrees with the tag's text within 4 px; a tag whose box abuts a neighbour is displaced by the chart, so its tolerance gains the heights of its neighbours. An axis with no usable fit confirms nothing. A tag the fit does not confirm is doubtful and never becomes a price, and a class that holds a doubtful tag leaves the elements it would fill unsettled, since the doubtful tag could be one of its levels. The check guards the leading digits of a price and cannot see a misread last digit: measured on every single-digit substitution in the confirmed tags of the saved export, a wrong last digit passes in about seven cases of eight, the digit before it in about two of five, the third from the right in about one of thirteen, and a wrong digit further left in fewer than one of a hundred.

**Levels from the chart.** The profile fills a gap of levels from the confirmed tags of the classes its row reads, and the gap clears only when every class the row reads is settled: it holds at least one confirmed tag and no doubtful tag. A row that states no number of levels, an announcement, an add-on or a pending change, takes every confirmed tag of its class as a level; a row that states the number, a take-level change, fills only when the class holds exactly that number of tags (the count rule). Where the class holds none, or the count does not match, the gap stays. The count rule keeps a take-level change from stating part of a deal's live takes: a deal whose live takes outnumber the row's levels stays a gap. Takes are ordered from the entry outward: a long's take levels ascend and a short's descend, the nearest to the entry first. Entry levels from the chart are ordered from the current price outward: a long's descend and a short's ascend.

**The last take.** The rows «Последний ТП поднял повыше» and «На остаток поднял тейк повыше» take the farthest green tag from the entry, whatever the number of green tags: the wording names the last take, which is the farthest, and a take the channel has moved can stay drawn (8948 draws a green tag at 0.4385, confirmed and below the current-price tag 0.4583, beside the last take 0.4834).

**The stop.** The stop of an entry, of a pending change and of a breakeven suppression, and of no other fact, comes from the chart's red tag. The red tag fills it as a triggered stop at its price when it is the one red tag the chart holds, is confirmed and lies on the loss side of the fact's own entry levels: below them for a long, above them for a short. A breakeven suppression carries no entry level and takes the one red tag with no side test (9227). For an entry and a pending change, whose entry levels come from the same chart, the stop stays unsettled while their levels do. A red tag that fails leaves the stop as it is: a gap on an entry, and no stop stated on a pending change or a breakeven suppression; a pending change then reports the stop its deal holds ([Deal meaning](#deal-meaning), Changes and cancels).

**Several charts.** An image with more than one price axis holds several charts, and the profile cannot tell which chart belongs to which fact; every chart element of the message's facts stays a gap (8833, one panel per hedge-short).

**Stale lines.** A line the chart still draws can belong to an earlier deal, and a stale tag of a class that meets the rules above fills like a live one; only the deal's state tells them apart, and the profile holds none. The size of the limit is measured on the saved export: over its 172 announcements with a photo, the deferred entries, market entries and hedge-shorts, and their 513 confirmed purple, green and red tags, 6 tags (0.9%) repeat the colour and the price of a tag from an earlier image of another deal, and by eye none of the 6 is stale. The measure sees only a repeat of a tag the export shows, so a stale line from a deal older than the export escapes it. Composed from the saved export through the engine, the path fills 162 entry results from their charts, and 1 of them repeats an earlier deal's entry level: message 9146 carries 1.615, the entry of the deal announced in 9089. By eye its image is a repeat and no stale line: the purple line stands at the message's own market price, 1.618, and the green and red lines, 2.049 and 1.172, differ from the earlier deal's 1.979 and 1.248, so no line of the earlier deal remains drawn.

## Edits and deletes

An edit or a delete is not processed under O4's rule: it yields the outcome "not processed" with the reason category `edit` or `delete`, produced by the observation flow for every channel alike and never by a channel profile, which reads messages only. [Observations](#observations) (Kinds) states the relationship each keeps, so a later ruling can give them meaning without reading the input again. Earlier results are never revised, and a deletion is not read as an exit signal.

This section is the one home of delete semantics. The saved export carries neither an edit nor a delete, and live receipt can deliver both. Whether the channel's edits and deletions carry trading meaning is unsettled at the owner, and no case of the [case set](telegram-signals-case-set.md) asserts one.

## Source observations

These are source revision observations, not imported or frozen baselines. Origin links identify repositories without claiming every local commit is remotely reachable. The relative file links describe the discovery checkout only; a prepared baseline captures its selected contracts portably and has no dependency on an absolute host path.

| Repository | Observed revision | Relevant source homes |
|------------|-------------------|-----------------------|
| [tradeoxy_analyst](https://github.com/mind-systems/tradeoxy_analyst.git) | `f956328fbc035616708779360c3a2fd4339784ee` | [Bootstrap](../../../../tradeoxy/tradeoxy_analyst/.ai-factory/handoffs/01-bootstrap-context.md), [roadmap — producer track](../../../../tradeoxy/tradeoxy_analyst/.ai-factory/ROADMAP.md#telegram-producer-track-additional), [live-producer handoff](../../../../tradeoxy/tradeoxy_analyst/.ai-factory/handoffs/04-live-signal-producer.md), [setup handoff — symbol state machine](../../../../tradeoxy/tradeoxy_analyst/.ai-factory/handoffs/03-setup-hat.md#5-the-symbol-state-machine-yours-pure) |
| [tradeoxy_broker](https://github.com/mind-systems/tradeoxy_broker.git) | `760df951f4cf5a30a08d09a23327c3770ebbde40` | [Analyst design](../../../../tradeoxy/tradeoxy_broker/docs/design/telegram-signal-producer.md), [Order execution model — Signal contract](../../../../tradeoxy/tradeoxy_broker/docs/architecture/order-execution-model.md#signal-contract) |
| [tradeoxy_core](https://github.com/mind-systems/tradeoxy_core.git) | `1aa1e999813626942343039881a27c9cc77b08e3` | [signal_contract.proto](../../../../tradeoxy/tradeoxy_core/proto/tradeoxy/v1/signal_contract.proto), [signal.proto — SignalIngressService](../../../../tradeoxy/tradeoxy_core/proto/tradeoxy/v1/signal.proto), [common.proto](../../../../tradeoxy/tradeoxy_core/proto/tradeoxy/v1/common.proto) |

## Contract readiness

The dated producer handoff describes edited-price resend as in-place repricing and deleted messages as exit signals. The current broker [Signal contract](../../../../tradeoxy/tradeoxy_broker/docs/architecture/order-execution-model.md#signal-contract) governs changing a level as cancel plus place, with no in-place repricing from a repeated signal, and defines execution types beyond the current proto's market/limit set. Broker governing behavior outranks that handoff; a missing proto surface is an implementation gap, not a different behavioral authority.

The broker's documented plan and today's proto/runtime are distinct. The current integration cannot request a source-relative size override in standard positions (`2 СП` is the example, and every stated size above 1 СП is one), suppress the broker's automatic move of its stop to breakeven after the first take, or express a stop that triggers on a candle close. A price-crossing triggered order is not candle-close confirmation. The owner reports that the implemented broker does not yet place limit orders (O17) and rejects a deal without a stop (O19), and the earlier run's account of the wire gives it a single price slot, which cannot carry a pending with several levels (O25). A pending cancel acts on an order the implemented broker does not place yet (O17), so a cancel carries that cause. The incompatibilities are named size override, breakeven suppression, candle-close stop, limit orders, deal without a stop and single price slot. The channel profile and engine retain these distinctions in the local result, and the output adapter marks the integration limits ([ARCHITECTURE](../../.ai-factory/ARCHITECTURE.md#composition-root)); none of them silently turns one behavior into another or claims that the broker executed it. The broker's governing model permits a position without a stop when neither signal nor settings supply one, although the current `SignalEvent` input shape carries stop fields; the product does not turn those fields into a universal stop requirement.

**Deriving the wire-support marks.** The output adapter derives each mark from the result's content, one rule per cause. A limit execution kind gives limit orders, and a pending cancel gives them too. A triggered stop gives candle-close stop. A stop of kind `none` gives deal without a stop. A size above 1 СП gives size override. A breakeven suppression gives breakeven suppression. A limit pending with more than one entry level, a placed entry included, gives single price slot. A result takes every mark whose rule it meets, and one that meets none carries none. Team decision: the result holds the channel's meaning and the wire's limits change with the wire, so the marks are a function of the result's content, derived in one place, and the engine's result stores none.

The engine's broker-shaped result covers the channel's meaning even where today's `SignalEvent` cannot express it. Extensions are local product output, not claims that the current broker proto or RPC accepts them. Accepted expected results follow the selected channel observations and broker behavior; unsupported wire mappings remain explicit rather than narrowing the product cases. Where the broker and core sources are not at hand, the result contract starts from the broker forms this document and the owner's answers describe, and the output marks mismatches against the incompatibilities this section lists without resolving them (O25). No source repository is changed by this scaffold.

## Corpus preparation

The owner supplies rulings and the team curates and cites them. Preparation retains the relevant text, images, original times and edit/delete relationships by reference to the saved export, then curates signal, no-signal and not-processed outcomes and the matching product expectations, independently of the implementation under test, under the [first channel chart grammar](#first-channel-chart-grammar). Ambiguous cases and unsupported observed content are settled explicitly against the chosen source profile rather than guessed by generated implementation tests, and every expected element names its authority.

The corpus, expectations and extraction configuration become versioned reference inputs under [Experiments](../experiments.md#reference-inputs-and-expectations). Captured inputs supply repeatable messages; OCR and extraction remain real product work. The canonical export is [reference/telegram-signals/ChatExport_2026-11-02_sample/](../../reference/telegram-signals/ChatExport_2026-11-02_sample/), the questions an earlier run put to the owner, with his answers, are in [owner-answers.md](../../reference/telegram-signals/owner-answers.md), and the bounded set of cases that expresses the expectations is described in [Telegram signals case set](telegram-signals-case-set.md).

## Later adapter

The initial implementation remains a lab regression/comparison workload. It builds the channel's engine, covering the channel's functionality and shaped with an eye on what tradeoxy roughly expects. Connecting it to tradeoxy, or to any trading engine up to an exchange directly, is a [later adapter](../experiments.md#later-adapter) outside the workload, and nothing is transferred into the Analyst. The lab's experimental controls, expectations and fault mutations retain their own ownership.
