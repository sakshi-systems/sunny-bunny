Writer: `a624ba14a50a99149`, relieved 2026-12-07.

# Editor hand snapshot — Phase 3 note, docs step, bulk-case check, decomposition report

What lies in no file. My predecessor's snapshot is `02-phase-2-and-phase-3-deepening.md` in this folder (it holds the Phase 3 deepening report this work applied, the sample-export measurements and the run-settings story); its warnings still stand. The coordinator who sends my orders is the builder, head 01 (buffer `01/buffer.md`, read whole, never written by me). I commit nothing; the coordinator committed my edits as `158871b` ("Phase 3 deepening and docs").

## State at relief

- Note 03 (`.ai-factory/specs/trickster77777/03-resolve-the-common-temporal-deal-engine.md`) is deepened and holds "The shape the phase needs", "Settled in the docs step" (eight pointers, no restated rule; numeric types are a task-spec choice, `Decimal` for prices and sizes, `Fraction` for shares) and "Test shape". Its "Owner's words that are the reason" section is untouched.
- The docs step is in `docs/workloads/telegram-signals.md` and `docs/workloads/telegram-signals-case-set.md`: deal reference and bulk selector in § Interpreted facts; producers of the outcomes without a signal and the `unresolved deal` reason category in § Result contract → Marks; the `redundant close` mark; the action-class closed value; the bulk-result paragraph; wire support marked by the output adapter in § Contract readiness; one result, one source message; the case-set sentence on numeric comparison and "a bulk result carries no deal field". The reason-category list reads "… outside the vocabulary, edit, delete and unresolved deal."
- The order to add a compared `deals` field to the four bulk cases (9025, 9277, 9001, 9046) was not applied: the check failed (findings below). The four case files and the case-set sentence about bulk results are as they were. Whether the coordinator ruled on it afterwards, I do not know.
- The decomposition below was taken by the coordinator with 3.8 folded into 3.7. No spec is written and the roadmap holds no Phase 3 task yet. A successor writes the specs from this report (see "Next" at the end).

## How I worked (method, perishable)

Scratchpad: `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/`. It holds `edit03.py`, `edit03b.py`, `edit03c.py` (the applied edits, each with a match-count assert), `lines.py` (contract-line length), and `export.txt`, a text dump of the sample export. Run Python with `-I`; `sed -i` fails on macOS.

- **Dump of the export.** `uv run python -I -c` with `sys.path.insert(0,'src')`, `from pathlib import Path`, `SavedExportReader(Path('reference/telegram-signals/ChatExport_2026-11-02_sample')).observations()`, writing `=== <id> <time> reply=<n> media=<kind>` and the text per observation. The reader takes a `Path`, not a `str` (a `str` raises `AttributeError` on `iterdir`). The export holds 576 observations, ids 8700 to 9301.
- **Pre-export check of deals.** I split the dump on `=== `, extracted every tag `#<ticker>_<l|s>_<n>`, and listed each tag's first message and whether that message is an announcement (carries the pin line). Tags whose first message is not an announcement are deals announced before the export or without a pin; I then read every message naming them.
- **Case survey.** A Python pass over `reference/telegram-signals/cases/*.json` counted result keys, value sets (action classes, roles, share bases, stop keys, uncertainty elements, wire-support causes) and printed a one-line summary per result beside the message text. This is how the closed-value strings and the field shapes below were established.
- **Link check.** A short script resolved every relative link and heading slug of the three edited files; it printed nothing wrong at the end.

## Case findings

### Bulk cases 9025, 9277, 9001, 9046 (the `deals` field order)

- **Result of the check:** cases 9025 and 9277 depend on messages before the export, so I changed nothing for the whole item.
- **Why.** The export begins at message 8700. A rule "every open long deal at this message" selects deals whose announcement or earlier state lies before it:
  - `sber_l_10` first appears at 8998 as «закрыл треть, пока что без БУ», with no announcement in the export and no later message. It is still open at 9025 and at 9277, and 9277 does not except it.
  - `sol_l_23` appears only in 8712 («Вышел из всех лонгов, кроме: …»), never again. It is open at 9025 (only ICP is excepted there). At 9277 the SOL exception covers it.
  - `bnb_l_19` first appears in 8712 as held; its replies point to messages before 8700 (8674 and others). It is open at 9025; at 9277 the BNB exception covers it.
  - `btc_l_22`, `eth_l_19`, `wlfi_l_1` and `xmr_l_3` are not the problem: `btc_l_22` is fully closed in the export (8702, 8741), `eth_l_19` closes at 8794, `wlfi_l_1` is a cancelled pending (8706), and `xmr_l_3` is announced in the export at 8723 as a new pending.
- **A reading that would clear `sber_l_10`:** message 9026 (outside the case, a reply to 9025) corrects «лонгов» to «лонгов по крипте», which excludes a stock. The case's `basis` says "every open long deal" with no crypto restriction, so that is a ruling, not a reckoning. The coordinator was offered three ways (count only deals announced inside the export; the crypto-only reading in the `basis`; lists that include deals announced before the export) and I chose none.
- **9001 and 9046:** I did not finish reckoning every pending of every deal, because one failing case already decided the order. I found no pre-export dependence in what I read: the one cancelled pre-export pending (`wlfi_l_1`) is gone before both messages. Treat them as unchecked, not as passed.
- **Fact of the cases (useful to the engine):** the four bulk results carry no `deal` field at all. Their deals appear only in an authority's `basis` (and 9001 carries a `deal` uncertainty element, because «Кроме товарки» names no deal tag). A message that names several deals by tag yields one result per deal (case 8803 gives two `pending cancel` results; 9164 gives twelve `final exit` results; 8833 gives three `entry` results).

### Case defects (to fix before Phase 6)

- **8701** (a `pending change`, case `1000pepe_l_25`) writes the new level with the role `entry`, while 8768 and 8774 write `placed entry`. Closed values lists `placed entry`.
- **8779** (an `add-on`, `bnb_l_19`) carries an uncertainty on `stop` and has no `stop` field. **8804** (an `add-on`, `btc_l_22`) carries an uncertainty on `stop` and `stop` kind `none`. The same situation is spelled two ways.

### Other measurements from the cases

- Result `action_class` values are exactly the 14 of Closed values. The case-level `action_classes` field is explaining-only and holds variants (`deferred entry, one level`, `pending cancel, bulk`, `share rule: …`, `explicit uncertainty: …`, `no signal`, `not processed`, `redundant close, retrospective statement as commentary`); none is a result value.
- Reason categories used by the cases: voice message, commentary, companion label, outside the vocabulary. No case uses hedging remark, edit, delete or `unresolved deal`.
- Field presence varies per result: `deal` is absent only on the four bulk results; `size` is present on entries, pendings, add-ons and on the partial take of 8936; `stop` is present on entries, pending changes, some add-ons, stop moves and stop-outs; `levels` is absent on stop moves, suppressions and bulk results.
- Shares are the strings `"1"`, `"1/2"`, `"1/3"`, `"2/3"`, `"4/5"`; prices are text with trailing zeros; wire-support causes seen: `candle-close stop`, `limit orders`, `size override`, `single price slot`, `deal without a stop`, `breakeven suppression`.
- The final-exit share base follows the wording, not the ledger: `1/pos` for «закрыл около ноля», `1/rem` for «остаток закрыл» and for the twelve deals of 9164 (which closes «все эти оставшиеся»), including deals with no earlier take. So the engine passes the fact's stated base for exits.
- O23's question text records that the earlier run's ledger tracked no pending fills, and the owner answered "все блюпринты снимаются"; this is the ground for treating pendings as blueprints until cancelled or changed.

## Rulings and the reasoning behind this stretch

- The coordinator ruled "your calls on flags 1, 3 and 5 stand": the bulk result lists its deals while the case holds no `deal` field (and my case-set sentence stands); `redundant close` has no case field and Coverage is left alone; the producers of the outcomes sit in Marks with a link from § Interpreted facts.
- The unresolved-reply outcome got the reason category `unresolved deal`. § Deal meaning (Deal and position) now says "each deal named by tag gets its own fact; a bulk selector is one fact, as Interpreted facts states".
- I read "a pending cancel of several or all" in the order as the bulk-selector forms only, because deals named by tag give a result per deal (8803, 9164). For that reason the pending-cancel class prose in § Result contract reads "which names one deal or, through a bulk selector, several or all remaining pendings".
- Judgment call I took and the coordinator accepted by taking the work: in the note the order bullet says the engine takes the facts in the order given (the observation order is the flow's, at Phase 6); the reader detail was dropped.
- Warning for my successor: do not decide among open choices; the coordinator expects a flag, not a guess (the bulk-case order is the example).

## Phase 3 decomposition report (REPORT-ONLY, verbatim; nothing written)

The coordinator took it with one change: **3.8 is folded into 3.7**, so seven tasks remain, `0009` to `0015`. The report below is as I sent it; where it says eight, read seven and carry 3.8's replay and no-look-ahead tests into 3.7's spec and contract line.

REPORT-ONLY: no files written. I ran `roadmap-decompose` as analysis over Phase 3, with `roadmap-engine` loaded. The phase header, intro and phase note were read in full, along with the other phases' intros and notes 04 to 07, ARCHITECTURE, the governing doc at `158871b`, the landed domain code and the case set. I cut the phase into eight tasks. Each is paired with a task spec, and the specs would be numbered `0009` to `0016` after `0008` (`note` assigns the actual numbers when it writes them). Because they would sit above `---STOP---`, the marker would move below 3.8 when they are written, which is a roadmap edit I did not make.

### Owner headings cited

I cite these by number below. The specs would carry the full `### O…` heading.

| Number | Heading |
|---|---|
| O1 | Tickers |
| O2 | Shares |
| O3 | БУ and negation scope |
| O4 | Vocabulary absent from the sample |
| O5 | Hedge semantics |
| O7 | Bulk exits |
| O8 | Prices |
| O9 | «первый тейк закрыл вручную» |
| O10 | «среднесрочные лонги» |
| O12 | «на всю малину» (2026-11-29, Q12) |
| O13 | «выставил 2 равных тейка» on a split (2026-11-29, Q13) |
| O13a | «разделил тейк пополам» (owner, 2026-11-29 evening) |
| O14 | exit percent 2.4 in message 8936 (2026-11-30) |
| O15 | «вышла в ноль» (2026-11-30, point 2) |
| O16 | redundant closes (2026-11-30, point 4) |
| O17 | entry resends and execution_type (2026-11-30, point 5) |
| O18 | the blue zone of message 8779 (2026-11-30, point 6) |
| O19 | stop price 715.1 of message 9227 (2026-11-30, point 7) |
| O20 | chart-doubt notes, per event or per fact (2026-11-30, point 8) |
| O21 | «вышла в ноль» and «я вышел в ноль» (2026-11-30, point 9 / Q14) |
| O22 | cancel of a pending that never activated (2026-11-30, Q15) |
| O23 | bulk pending cancels (2026-11-30, Q16) |
| O24 | how far the chart arbitrates level counts (2026-11-30, Q17) |
| O25 | a multi-zone pending and the wire's one price slot (2026-11-30, Q18) |
| O26 | deals whose stop arrives after the placement (2026-11-30, Q19) |

### Shared pins (first stated in 3.1, binding on all eight)

These are choices I would pin in the specs. Where one rests on a docs gap, the guess list below says so.

- **Module paths:**
  - `src/analyst/domain/channel/facts.py` for the fact and its deal references.
  - `src/analyst/domain/channel/engine.py` for `DealEngine`.
  - `src/analyst/domain/channel/deals.py` for the mutable deal ledger.
  - `src/analyst/domain/signals/results.py` for `Result`, `Outcome` and the closed values.
- **Import direction:** `channel` imports `signals`, never the reverse. The domain stays stdlib-only and imports no `Observation`. A fact carries `source`, `message_id` and an aware `time` of its own.
- **Engine step:** `DealEngine()` takes no arguments. `step(facts: Sequence[Fact]) -> tuple[Result | Outcome, ...]` returns one entry per fact, in the order given, and never sorts.
- **Closed values:** they are `Literal`s taken from § Result contract (Closed values). The specs link to that section and do not copy its lists.
- **Numbers:** prices and sizes are `Decimal` built from text. Shares are `Fraction`. Floats are never used.
- **Wire support:** `Result` carries no wire-support field, because the output adapter marks it under the amended § Contract readiness. `Result` keeps every distinction the adapter derives marks from: size, execution kind, stop kind, level roles and counts, and the action class.
- **`redundant close`:** a boolean on the result's marks.
- **Interface markers:** no new abstraction is introduced, so no `Protocol` is needed here.

### The tasks

#### 3.1 — Open deals from entry facts
**Contract line (720 chars, over target but within range):**
> No fact, result or engine type exists. Add frozen stdlib dataclasses `Fact` with tag, reply and bulk deal references in `src/analyst/domain/channel/facts.py`, `Result` and `Outcome` with the closed values (`Decimal` prices and sizes, `Fraction` shares) in `src/analyst/domain/signals/results.py`, and `DealEngine.step(facts)` in `src/analyst/domain/channel/engine.py`, one result per fact. It opens deals from market, deferred and plain entries: default 1 СП, equal split of levels, limit pendings, stop `none` or `triggered`. Imports no `Observation`. Tests: `tests/test_deal_engine_entries.py`. Spec: `.ai-factory/specs/trickster77777/0009-open-deals-from-entry-facts.md`.

**Spec pins:**
- **Type shape:** one `Fact` with an `action` field and one `Result` with `action_class`, not a union per class. A union would put the dispatch in many places (the polymorphism-philosophy question). The task lays down the whole fact, result and outcome type surface. Later tasks add behavior and add no fields.
- **Fact fields:** deal reference, action class, source, message id, time, levels (role, price, share, base), size, execution kind, stop (kind and level), timeframe, gaps (element plus a free-text reason).
- **`Outcome` fields:** kind (`no signal` or `not processed`), reason category (the eight, including `unresolved deal`), message identity. Phase 4's profile also produces it.
- **Opening behavior:**
  - The engine registers a deal under its tag, ticker and direction, and stores the announced timeframe.
  - The default size is 1 СП, and a stated size is taken as stated (O12, O18).
  - Several entry levels split the size equally, each as a `size`-based fraction (O18).
  - Pendings are `limit`, market entries are `market`, and a plain entry is `not stated` (O17).
  - Takes with no stated share split the position equally: 1 level takes 1, 2 levels take 1/2 each.
  - A stop with no price in the channel becomes kind `none` plus an uncertainty on `stop`, never an invented stop (O19).
  - A triggered stop with no timeframe, from the fact or the ledger, carries an uncertainty on `stop`.
  - Uncertainty is stated once per result, merging the fact's gaps with the engine's own (O20).
  - A multi-level pending is carried whole (O25).
  - «Без тейка» means no take levels (O3).
- **Silent-failure tests:**
  - Size default against stated size, plus the equal split sums to exactly 1 for 2 and 3 levels.
  - Execution kind per entry class.
  - The result's time and message id equal the fact's (Phase 1 pinned decision (c); O26).
  - A stop-less entry.
  - A triggered stop with no timeframe.
  - Gap-merge uniqueness per element.
  - A short deal.
  - Prices keep their text form in the sense that `Decimal("706.70") == Decimal("706.7")`.

**Why here:** types alone fail the gate, because they deliver no observable value. Facts in and entry results out is the smallest slice that does.

#### 3.2 — Change and cancel pendings
**Contract line (549 chars):**
> A deal opened by a deferred entry cannot change. Extend `DealEngine.step` with `pending change`, a cancel plus a placement whose cancelled levels come from the deal's live pendings, and `pending cancel` by tag, one result per deal the fact names. A deal whose pendings are all cancelled before any entry holds no position and is not open. A cancel acts on the levels the fact names. Tests: `tests/test_deal_engine_pendings.py`. Spec: `.ai-factory/specs/trickster77777/0010-change-and-cancel-pendings.md`.

**Spec pins:**
- A changed pending is a cancel plus a placement. A lifted pending is a cancel only, with execution kind `limit` (O17).
- The cancelled levels are the ledger's live pendings, with their prices. A cancel that names levels removes only those (O24).
- A message naming several deals gets one fact per deal, so one result per deal.
- An all-cancelled, never-entered deal is not open and does not linger (O22).
- A pending change restates the whole new state (entry, take, stop) from the fact.
- **Silent-failure tests:**
  - Cancel by price subset.
  - The ledger after a cancel and a re-place.
  - A two-deal cancel gives two results (the 8803 shape).
  - Cancel then take.

**Why here:** it touches only the pending side of the ledger and depends only on 3.1.

#### 3.3 — Resolve takes and take levels
**Contract line (571 chars):**
> Extend `DealEngine.step` with `partial take` and `take-level change`. Without a stated share the takes split the position equally; a stated share keeps its base (`position`, `remainder`, `divided take`); a divided take gives each half of that take; a moved take replaces the earlier level; a take closed by hand cancels the next take and executes one at the market. Shares are `Fraction`, never float. Tests: `tests/test_deal_engine_takes.py`. Spec: `.ai-factory/specs/trickster77777/0011-resolve-takes-and-take-levels.md`.

**Spec pins:**
- «Треть» is always 1/3 (O2). A share against the remainder stays against the remainder (§ Takes team decision). «2 равных тейка» gives 1/2 of the position each (O3). Non-standard wording gives equal shares of the position (O13). A divided take gives half of the divided take's share to each (O13a).
- A moved take replaces the earlier level, and the price comes from the fact (O8).
- A take closed by hand cancels the next take in the ledger and executes one at the market, with no price (O9).
- Takes set after an entry-only announcement fill the ledger (O3).
- **Silent-failure tests:**
  - Each share rule yields exact fractions.
  - A divided take's halves sum back to the divided take's share.
  - A take-level change after «без тейка».
  - The «закрыл вручную» result lists the cancelled take with the ledger's price and share.
  - Take levels in the ledger afterwards.

**Why here:** it needs only entries, and 3.4 reads its first-take state.

#### 3.4 — Move and hold the stop
**Contract line (540 chars):**
> Extend `DealEngine.step` with `stop set`, `stop move to breakeven` and `breakeven suppression`. The stop moves to БУ after the deal's first take unless a fact suppresses it; a БУ stop is fixed at the entry or average entry and keeps an explicit price; every other stop is triggered and, with no announced timeframe, unresolved. The engine invents no stop and sets none from a setting. Tests: `tests/test_deal_engine_stops.py`. Spec: `.ai-factory/specs/trickster77777/0012-move-and-hold-the-stop.md`.

**Spec pins:**
- The automatic move to БУ after the first take emits no result. It is ledger state only, and the broker does it (O15, O3).
- «Без БУ» emits `breakeven suppression`, with the take made and the stop unmoved (O3).
- The automatic move applies to every deal alike, with no mid-term exemption (O10).
- No stop is invented (O19).
- **Silent-failure tests:**
  - The stop state after the first take with and without suppression.
  - A БУ stop keeps an explicit price.
  - A triggered stop keeps the ledger's timeframe.
  - A mid-term deal moves to БУ.

**Why here:** it reads 3.3's first-take state, and 3.5's stop-out reads the stop state this task defines.

#### 3.5 — Close deals
**Contract line (433 chars):**
> Extend `DealEngine.step` with `final exit` and `stop-out`, which close a deal; the stop-out states the stop in force. A close that finds nothing open in the engine's own reckoning is still emitted and carries the `redundant close` mark. A later take or stop on a closed deal is not applied silently. Tests: `tests/test_deal_engine_exits.py`. Spec: `.ai-factory/specs/trickster77777/0013-close-deals.md`.

**Spec pins:**
- The share and base of a final exit come from the fact. The engine does not derive remainder against position. The cases show `1/rem` and `1/pos` following the stated wording, and 9164 uses `1/rem` for deals with no earlier take.
- Stop-out against final exit follows the class the profile gave (O21: «вышла» is the stop firing, «я вышел» is a manual close).
- The stop-out result's stop is the one the ledger holds (БУ after the first take unless suppressed), not a stop taken from the fact (O15).
- A redundant close is emitted with `redundant close` and never suppressed (O16). The retrospective statement of a closure is the profile's commentary outcome.
- A deal is open while it holds a non-cancelled entry and has not been closed in full (O22).
- **Silent-failure tests:**
  - The mark is set only when the ledger holds nothing open.
  - The close is not dropped.
  - Stop-out reports БУ after a take and the triggered stop before one.
  - A close on a closed deal.
  - A close on a deal that was never opened.

**Why here:** closed state is what 3.6's tag reuse and 3.7's bulk selection key on.

#### 3.6 — Join a reused tag to its open deal
**Contract line (551 chars):**
> A tag can return after its deal closed. Extend the engine's deal resolution: a fact under a closed deal's tag joins the open deal of the same ticker and direction, `add-on` adds its steps there, and the position is the sum of steps under both tags; the result names the message's own tag. A share against the position is taken from that sum. Tests: `tests/test_deal_engine_reused_tags.py`, with the 6 СП sequence. Spec: `.ai-factory/specs/trickster77777/0014-join-a-reused-tag-to-its-open-deal.md`.

**Spec pins:**
- A tag resolves to its own deal if open, else to the open deal of the same ticker and direction, else to nothing open (see guess 6).
- The position is the sum of the steps under both tags, and the O14 sequence is 3 + 3 = 6 СП with «80% от всей позиции».
- `add-on` adds its levels and size to the open deal.
- The result's `deal` is the message's own tag. Cases 8804 and 8936 name `btc_l_22` while the open deal is `btc_l_23`'s.
- **Silent-failure tests:**
  - The O14 sequence gives a position of 6 and a share of 4/5.
  - An add-on under an open tag.
  - An add-on under a closed tag joins the other open deal.
  - Different directions never join.

**Why here:** it needs closed state (3.5) and the pending and take sides, and it changes how every later tag reference resolves.

#### 3.7 — Bind replies and bulk selectors
**Contract line (525 chars):**
> Extend `DealEngine.step` to record the deals each processed message concerned. A reply reference resolves to the one deal of the replied message; otherwise the fact yields an `Outcome` `not processed` with reason `unresolved deal`. A bulk reference resolves to the deals it selects and yields one `bulk exit` or `pending cancel` result listing them. Tests: `tests/test_deal_engine_binding.py`. Spec: `.ai-factory/specs/trickster77777/0015-bind-replies-and-bulk-selectors.md`.

**Spec pins:**
- The record is keyed by message id and holds deal objects, not tags. It is deal context, not a history of emitted signals (§ Interpreted facts, ARCHITECTURE "Anti-Patterns").
- A reply resolves only when the replied message concerned exactly one deal. Zero, many, or an unrecorded message give `unresolved deal`, and the engine never guesses a deal (§ Untagged messages).
- A tagged message takes its deal from the tag, whatever it replies to.
- A bulk exit acts on every open deal the selector picks, at its latest state, and a bulk cancel acts on every deal with a live pending, removing all blueprints (O7, O23).
- A bulk result is one result with `deals` listed, and its `deal` is `None`.
- **Silent-failure tests:**
  - A reply to a one-deal message binds.
  - A reply to a three-deal message (the 8803 shape) is unresolved.
  - A reply to an unrecorded id is unresolved.
  - A tagged reply ignores the reply target.
  - Exception selectors and all-pendings.
  - A bulk result lists exactly the open deals.
  - Replay rebuilds the same record.

**Why here:** both mechanisms read the full deal state, so this comes last among the behavior tasks.

#### 3.8 — Replay and no look-ahead over whole deals
(Folded into 3.7 by the coordinator; the text is kept as sent.)

**Contract line (420 chars):**
> Add `tests/test_deal_engine_lifecycle.py` over hand-built facts: whole-deal sequences from placement to close, and replay. Feeding earlier facts back through `step` rebuilds the same deal context, and a result never depends on a later fact. No production code changes. Spec: `.ai-factory/specs/trickster77777/0016-replay-and-no-look-ahead-over-whole-deals.md`.

**Spec pins:**
- Whole-deal sequences: placement, change, take by hand, stop move, close.
- Replay equality: running facts one step at a time gives the same results as replaying earlier facts and then continuing.
- No look-ahead: the results for the first n facts are identical whether or not later facts exist (O26).
- The engine does not re-sort an out-of-order sequence.
- **Silent-failure tests:** these are the tests themselves. Replay and look-ahead are the properties a unit test per class cannot reach.

**Why here:** these are properties of the whole step, checkable only once the ledger is complete (O26, Key Principles item 2). It could fold into 3.7 if you want fewer tasks, but it would be a tests-only entry otherwise.

### Why the cut falls here

Each task changes one slice of deal state, and a class family shares the rules of its slice. The order follows what each task reads:
- Entries create deals.
- Pendings and takes change them.
- Stops read the first-take state.
- Closes read the stop state.
- Tag reuse needs closed state.
- Reply and bulk selection need every state.

One task per class (14 tasks) would put one class's rules on shared state and fail the "one reason to revert" test. Types as a separate first task would fail "independently observable value". Folding stops into takes would hide the automatic breakeven state transition. Folding reuse and bulk into the earlier tasks would make each of them depend on closed state that does not exist yet.

### Where the implementer would still guess

**Needs a one-line docs ruling before decomposition:**
1. **Ticker in a fact.** § Interpreted facts gives "the deal tag, with its direction marker" and no ticker. The engine needs the ticker for tag reuse and bulk selectors without parsing the tag grammar. I would pin that the fact carries tag, ticker and direction.
2. **Bulk selector direction and scope.** The selector forms list no direction, but cases 9025 and 9277 select "every open long deal". It is also unstated whether a named ticker selects every open deal or only the latest (O7's «по последним состояниям»), and what a selector that resolves to nothing yields.
3. **Fills are not tracked.** § Entries and pendings says a pending is not yet a position, but never says the engine learns no fills. O23's question text says "the ledger tracks no pending fills". I would write that pendings stay blueprints until cancelled or changed, and that a live pending means a non-cancelled one whether or not it filled. That reading underlies "open", "every deal with a live pending" and the redundant-close test.
4. **Deals the export never announced.** Several cases act on deals announced before the export: 8702, 8774, 8779, 8998 and 9227. What the engine does with a fact for an unknown tag is unwritten: whether it opens the deal implicitly, whether `redundant close` applies (it should not), and how a cancelled-entry level with no known price appears (case 8774 has one without a price).
5. **«Закрыл вручную» (O9).** The doc gives no fact vocabulary for it. I would pin that a partial take with execution kind `market` and no stated share takes its share from the next ledger take.
6. **A tag with no open deal.** A fact under a closed or unknown tag, and an `add-on` with no open deal of that ticker and direction, have no stated outcome.

**Spec pins I would take, flagged because the docs do not state them:**
7. When a take result carries `size`: case 8936 expects 6 on its partial take, and no other take case carries one.
8. The `deal` named on a reused-tag result. The cases use the message's own tag.
9. Which side produces the uncertainties on a plain `entry`: the fact's gaps or the engine. Case 8833 has `action class` and `execution kind` on every plain entry. I would pin that the profile states gaps and the engine adds only what it derives (stop, timeframe).
10. The stop-out's stop, from the ledger or from the fact. I would pin the ledger.
11. An entry fact under the tag of an already-open deal. It is unstated whether this is an error or a second entry.
12. Same-element duplicate uncertainties across the fact and the engine. I would pin one per element, with the first reason kept.

**Case defects to fix before Phase 6:**
13. Case 8701 (a pending change) uses the role `entry` for the new level, while 8768 and 8774 use `placed entry`. Closed values lists `placed entry`.
14. Cases 8779 and 8804 are both add-ons with an uncertainty on `stop`, but 8779 has no `stop` field and 8804 has `stop` kind `none`.

## Next (for my successor)

1. The coordinator folded 3.8 into 3.7. Carry its replay equality, no-look-ahead and no-re-sort tests into 3.7's spec and contract line (the 3.7 line, 525 chars, has room for a short clause; its test file becomes `tests/test_deal_engine_binding.py` plus whole-deal replay tests, or add `tests/test_deal_engine_lifecycle.py` in the same spec — the order will say). The specs are `0009` to `0015`; the number is assigned by `note` at write time.
2. Expect the coordinator to rule on the 14 guess items before the specs (items 1 to 6 are docs rulings, and they change the specs of 3.1, 3.6 and 3.7 most). The case defects 13 and 14 and the `deals` field of the bulk cases are open and are not in the specs.
3. Contract lines: target about 600, range 400 to 1000; count with the engine's command. The `---STOP---` marker moves below the last Phase 3 task when the tasks are written (it now sits above the Phase 3 header). Architect head 04 is called after the decomposition.
4. Spec discipline from the buffer: a spec holds what is true now, what must be true after and what breaks on contact; no check clause, no position in a file, no measurement of the tree, no fence around a neighbour; a closed list of kinds, never an "every branch" guard; no count of the tree (link to Closed values instead of copying its list).
5. Phase 2's note `02-read-saved-observations.md` still says "No code exists" in "Problem today"; I did not touch it.
