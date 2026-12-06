Writer: `ab3f2d89d841f843e`, relieved 2026-12-07.

# Editor hand snapshot — Phase 3 closure repairs, tasks 3.8 and 3.9, the Phase 4 deepening

What lies in no file. My predecessor's snapshot is `04-phase-3-specs-and-rescue.md` in this folder; it still stands for the 3.1–3.7 specs, the R1–R6 docs rulings and the case facts it checked. My coordinator is the builder, head 01 (buffer `01/buffer.md`). The spawn message gave me no buffer or definition pointer; I took `01/buffer.md` from the previous snapshot's path named in the first order and read it whole. I never wrote to it and committed nothing.

## What I did, in order

1. **The Phase 3 closure repairs (APPLY-EDIT).**
   - Docs, `docs/workloads/telegram-signals.md`:
     - § Interpreted facts: a paragraph with the level roles each action's fact carries, and the rule that a fact never carries the stop kind `none`.
     - § Deal meaning, Changes and cancels: a pre-export deal never closes by cancel (O22 on unknown history); a named cancel level with no price cancels nothing and is marked uncertain on `levels`.
     - Tags with no open deal: the hand-closed take left the closed list (four became three, count words adjusted).
     - Takes: the hand-closed take rule with no known takes, and the share rule for a partial take.
   - Case: `btc_l_22__btc_l_23.json`, message 8936, the `partial take` result lost `"size"` and its `size` authority entry; the O14 `share` authority entry gained a `basis` (4/5 of the position summed across both tags, 6 СП, no size because base `position` carries the sum). Round-trip byte-identical checked before and after.
   - Roadmap 3.8 with spec 0016, and a one-line addition to the Phase 4 note.
2. **Two flags from the coordinator (APPLY-EDIT).**
   - Tags with no open deal gained "A take closed by hand follows its own rule in [Takes](#deal-meaning)" after the list sentence. The phrase "and nothing else" stands mid-sentence before the colon, so the clause follows the sentence, not that phrase.
   - Note 06 gained the 8768/8774 bullet: both are stop-less pending changes, yet 8768 expects stop `none` with an uncertainty and 8774 expects no stop.
3. **Phase 3 re-closure (APPLY-EDIT), after 3.8 landed as a81e794.**
   - Takes: the singular rule became "a partial take consumes one ledger take per take level, in order; each take level with an unstated share takes the share of the take it consumes, which makes that equal share exact, and levels beyond the ledger's takes fall back to the equal split of those levels".
   - Roadmap 3.9 "Consume one take per take level" with spec 0017, in 0016's form.
4. **The Phase 4 deepening (REPORT-ONLY, then APPLY-EDIT).** The report is pasted whole below. The coordinator took it whole and ordered it applied to note 04.

## Judgment calls the coordinator accepted or may still query

- Level roles (§ Interpreted facts): the paragraph states the full set the code enforces, not the three actions the order named. It says the engine reads `placed entry` on a change and `cancelled entry` on a cancel as entry levels. The coordinator said calls 1–3 stand.
- Spec 0016/0017: several unstated levels; the fallback count is "1 over the count of the levels beyond the held takes, on base `position`". Whether a beyond-level that states a share counts toward the divisor is unpinned and the spec does not say.
- Only two `NotImplementedError` messages end "is not handled yet" (the action-class ones in `_step_one` and `_dispatch`); the role messages "is not handled on …" were left as they were.
- In the note 04 apply, I moved the contracts bullet "the docs step declares the home of a channel profile's implementation" into the Unsettled section (one home) and left only the Protocol-in-`ports/` line in Contracts. The order did not ask for the move.
- In the note 04 shape section I added one sentence beyond the order's "no placeholder levels": a deferred entry with no levels leaves a deal with no pending, so a later cancel closes nothing. The coordinator may strike it; it is my finding (see the report, section 2).
- The first line of this file ends with a period, as the engine's format and the previous snapshot have it; the order quoted it without one.

## Method of the Phase 4 analysis

Scratch scripts live in `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/` (session-bound, may be cleared). Run plain scripts with `python3 -I`; scripts that read the export need `uv run python` from the repository root so the `analyst` package imports.

- `dump.py`, `dump2.py`: each case message with its export text, media kind and reply link, and each expected result summarized (action class, execution kind, stop, size, levels, uncertainty elements, wire support, and which authority entries cite `photos/`). From `dump2.py` I counted the messages whose results cite no chart image: that is the text-settled subset, the one a text-only profile can be held to.
- `dump3.py` to `dump6.py`: the export's phrase surface. The reader gives 576 observations; of them 188 start with the pin; about 520 carry a deal tag; 22 carry several tags; the rest are untagged.
- Frequencies worth keeping (dated 2026-12-07, a measurement of the sample, not a rule): announcements 86 «С текущих» and 72 «Отложка»; the first line «поменял отложку» about 91; «закрыл половину/треть/1/3» about 60 together; «закрыл финальный тейк»/«прошил финальный тейк» about 12; «убрал отложку … вошел по текущим» about 8.
- `exp1.py`, `exp2.py`: engine experiments on hand-built facts. Experiment 1: a deferred entry with no levels, then a pending cancel, leaves the deal `open` with no pendings, stop `none` with the reason "the channel gave no stop". Experiment 2: takes at 10 and 12 held at 1/2 of the position each, then a `take-level change` with 10 unstated and 11 and 12 as halves of the divided take, gives the 10-take 1/3 of the position, because `_split_takes` divides by all of the fact's levels.
- Code facts checked at 34dfd8d: `_take` loops `make_take` per level; `DealEngine._select` compares `deal.ticker` exactly; `BulkReference.direction` can be `None`; `FactStop.kind` can be `none` and `_resolve_stop` treats it as absent; `Observation = MessageObservation`; `ports/` holds only the source port.

## Open items I carry, none resolved

- 8779's wire support lacks `deal without a stop` that 8804 has (from snapshot 04; I did not recheck it this round).
- Where the profile's implementation lives (ARCHITECTURE names none), for the architecture head.
- The closed phrase table for the profile, and every item in the note's "Unsettled before decomposition" section.
- Contract-line lengths I wrote: 3.8 is 611 characters, 3.9 is 584 (whole line including `- [ ] **N.M — `).

## Warnings for my successor

- The buffer's standing entries bind: closed lists instead of "every / any" rules, no counts that measure the tree in a spec, no line numbers, a spec states now / after / contact and no check that the instruction was carried out.
- Python edits carry match-count asserts; `sed -i` fails on macOS.
- Specs 0016 and 0017 are landed history after their tasks land; the docs are the governing text and win over them. Note 0016's "Now" describes the code before 3.9.
- The note's "Owner's words that are the reason" section is byte-identical on purpose; split the file at its heading and assert the tail unchanged.

## The Phase 4 report, verbatim

The report as I sent it to the coordinator (REPORT-ONLY, the skill `roadmap-outline-deep` run as an analysis over Phase 4):

> Phase 4 can land as one change on the code as it stands. No engine change is needed, but the docs leave a handful of decisions to make first. Nothing was written under the repository. My only files are scratch scripts in the scratchpad.
>
> ## 1. Divergence between the docs and the code
>
> **Divergences:**
>
> - **The profile port does not exist.** `ARCHITECTURE.md` § What varies names `ChannelProfileProtocol`. `src/analyst/ports/` holds only `source.py`, and there is no profile module.
> - **The profile's signature is pinned nowhere.** § Interpreted facts and § Result contract (Marks) imply one observation yields facts or an outcome without a signal. `DealEngine.step` takes facts only and returns `Result | Outcome`. The profile's outcomes must reach the flow some other way, which is Phase 6's concern. Phase 4 still has to declare the return type.
> - **Edit and delete outcomes are unreachable.** § Observations (Kinds) says an observation is a message, an edit or a delete. The code has `Observation = MessageObservation` alone. The profile cannot produce the `edit` and `delete` reason categories until Phase 7 widens the type.
> - **`FactStop.kind` can still be `none`.** `StopKind` includes `none`, and `_resolve_stop` treats a fact stop of `none` like an absent stop. The new rule "a fact never carries `none`" is a convention, not a type.
> - **The profile's home is declared nowhere.** `ARCHITECTURE.md` § Folder Structure puts the Protocol in `ports/`. `adapters/telegram/` is source intake, not channel grammar. Dependency Rules say profiles depend on the core contracts they implement. A new folder for the channel profile is the architecture head's call.
>
> **Staleness in the note** (`04-interpret-the-first-channels-text.md`):
>
> - **§ Problem today** says the text surface is "defined … not by any doc" and that the docs govern only chart colors. § First channel text grammar now exists. It covers the pin header, «Отложка» and «С текущих», ignored hedges and the not-processed rule.
> - **§ Problem today** says the timeframe feeds "the candle-close stop rule of the grammar". That rule now lives in § Deal meaning (Stops).
> - **Contracts, bullet 2** says "the mark's form is Phase 1's decision". Phase 1 decided it. `Outcome` and `ReasonCategory` exist in `domain/signals/results.py`.
> - **Contracts, bullet 3** cites `### O12`, `### O17`, `### O4` and the Phase 3 rulings. The note quotes O1, O2, O3, O5, O9, O10, O11 and O21 without citing them. O23 (bulk pending cancels) appears in neither place, though messages 9001 and 9046 are Phase 4 text.
>
> ## 2. Shape for one change
>
> The code is enough. A facts-or-outcome result type and a pure `interpret(observation)` function fit the existing `Fact`, `TagReference`, `ReplyReference`, `BulkReference` and `Outcome`. One decision matters first, because engine state depends on it:
>
> - **Text-only entries have no levels.** The levels and the stop live in the image, which is Phase 5. A text-only deferred entry arrives with no levels.
> - **Run on the engine:** that deal holds no pendings. A later `pending cancel` removes nothing, so `close_if_spent` never runs and the deal stays open. A later `pending change` reports no cancelled entries.
> - **The stop is wrong too:** the result carries stop `none` with the reason "the channel gave no stop". It is marked uncertain and reads false for a channel that drew a red line.
> - **Not covered by docs:** which gaps a text-only fact states, and whether it carries a placeholder `entry` level with no price.
> - **Consequence:** § Interpreted facts says only "each explicit gap". The note must pin a closed list of image-sourced elements and the placeholder question, or ledger state drifts silently.
>
> ## 3. Where the docs leave the profile guessing
>
> The case set is an oracle on results and records no facts. Phase 4 therefore has no fact oracle. A text-only run can match a case only on text-settled elements. Of 52 case messages with a signal, 26 have no image-sourced element. Those are the 26 ids that include 8702, 8703, 8706, 8716, 8741, 8766, 8776, 9001, 9025, 9046, 9164, 9277 and 9274. The note should name the comparison rule, for example which compared fields a text-only run is held to.
>
> **Text to fact. Pinned by docs or rulings:**
>
> - the deal tag grammar and the pin header with its timeframe;
> - «Отложка» for a deferred entry and «С текущих» for a market entry;
> - the O3, O9, O13 and O13a take wordings;
> - «вышла» versus «я вышел» (O15, O21);
> - hedges ignored inside a deal message (O5).
>
> **Unpinned, with example ids:**
>
> - **Entry-class synonyms.**
>   - Announcement variants: «Новая отложка», «Поставил новую отложку», «Хэдж-шорт», a bare tag with no kind word.
>   - They map to deferred, plain, or plain with the `action class` and `execution kind` gaps seen in 8808 and 8833.
>   - The words that count as stating `market` are not tabulated.
> - **The "вышел" family.**
>   - Mapped to final exit and stop-out only by example.
>   - Unmapped: «закрыл финальный тейк» and «прошил финальный тейк», about 12 occurrences, e.g. 9049, 9151, 9195.
>   - Also unmapped: «выбил остатки в БУ», e.g. 8723, 8871.
> - **The share base of a final exit.**
>   - The cases give `remainder` for «остаток», «оставшуюся» and «вторую половину», and `position` for a plain «вышел».
>   - The 12 exits of 9164 get `remainder` from «оставшиеся».
>   - No doc states this wording rule.
> - **«откупился».**
>   - It is a fill report with no action (8803, 8766).
>   - No doc defines the word, and the cases cite § Result contract (Marks) for a rule it does not state.
>   - Rule inferred from the cases: a remark inside an action message is dropped.
> - **Execution kind of closes.**
>   - «в ноль» and «около ноля» give `market` (O21) and a plain «закрыл 2/3 позы» gives `not stated`, but 9164's exits are `not stated`.
>   - Message 8936 gets `market` only from the chart, so a text-only run produces `not stated` where the case says `market`.
> - **Compound messages not in the case set.**
>   - «убрал отложку и вошел по текущим» (8908, 8999, 9000, 9143) maps to a cancel plus a market entry on the same tag, in order.
>   - «поменял ТФ на 4H» (8752) changes a timeframe the engine never updates.
>   - Message 8723 holds a stop-out and a new entry under a new tag with no pin header.
> - **Multi-tag layouts.**
>   - 8712 and 8940 name exceptions by tag, not by ticker. 9025 uses «оставил только», not «КРОМЕ».
>   - 8920 and 8921 mention tags that are not targets.
>   - 8833 pairs a numbered list with a tag row.
> - **Ticker form.**
>   - The engine compares `ticker` exactly. Tags are lowercase, headers and bulk lists uppercase.
>   - Every header and tag pair in the export agrees case-insensitively, but no doc fixes the stored form.
>
> **Outcomes without a signal. Pinned:** voice message (O11, 8787 and 9284), hedging remark with no action (no case), and the unresolved-deal category, which the engine alone produces.
>
> **Unpinned:**
>
> - **Commentary versus outside the vocabulary.** The cases use "commentary" for tagged, action-free text (8806, 8941) and "outside the vocabulary" for untagged text (9015, 9118, 9165). § Result contract (Marks) states no discriminator. Most of the roughly 50 untagged messages in the export fall in this gap.
> - **Companion label.** § Result contract (Marks) defines it as the mid-term-long label. Case 9280, the rules post, uses it, and no message in the export is the label itself.
> - **Video, file and poll messages.** `AbsentMedia` kinds video and file, and `Poll` (9281, 9282, 9285), have no category.
> - **A reply correction** to a bulk selector (9026 on 9025) has no rule.
> - **Level role for an unresolved level.** Whether the profile states a priceless take level or an empty level list matters. The engine reads "`market` with no levels" as a take closed by hand (O9).
>
> ## 4. The note's open items
>
> - **Profile home.** Options for the architecture head, from the text of `ARCHITECTURE.md`: the Protocol goes to `ports/`, per Folder Structure. The first profile is the edge of channel grammar, and `adapters/telegram/` is not it. The note should also pin that Phase 4 is deterministic. Folder Structure's `adapters/llm/` ("text and image interpretation providers") could otherwise read as owning uncertain text.
> - **Division of a take.** The problem is wider than the note says.
>   - A `take-level change` replaces the whole take set, in `_move_takes`. The profile cannot know the unchanged take's share.
>   - **Run:** a deal holding takes 10 and 12 at 1/2 each, and a fact with 10 unstated and 11 and 12 as halves of the divided take. The result gives 10 a share of 1/3 of the position. `_split_takes` divides by the count of all levels, including the stated ones.
>   - **Consequence:** this is silent wrong output. A single moved take, per O8, behaves the same way.
>   - The chart shows every live line, so the full price set is known from the image. Only the unchanged take's share and base are unknown.
>   - **Options for the deepening:** the profile names the divided take, e.g. by price, so the engine replaces only that one. Alternatively the engine keeps the held share of a restated price, which is a code change and a docs line.
>   - The deciding fact is that the "replaces all" rule lives only in landed spec 0011, not in `docs/`.
> - **`none` stop.**
>   - The profile emits no `FactStop('none')`. `_change` reports a stop only where the fact states one.
>   - About 90 «поменял отложку» messages become pending changes with no stop. Case 8768 expects `none` plus a stop uncertainty and 8774 expects no stop.
>   - Note 06 already routes this to the case set. Phase 4's test comparison on pending changes depends on it.
>   - One reading settles both cases: the change reports the ledger's held stop. 8768's deal held `none`, and 8774's deal predates the export.
>
> ## 5. What the note should change, by anchor
>
> 1. **§ Problem today:** correct the three stale statements above, and add that the engine and the fact and outcome types exist.
> 2. **§ Contracts, bullet 2:** replace "Phase 1's decision" with the `Outcome` and reason-category contract. Add that `edit` and `delete` are unreachable until Phase 7.
> 3. **§ Contracts:** add the profile's return type and that the Protocol lives in `ports/`.
> 4. **§ Contracts, citation bullet:** list O1, O2, O3, O5, O9, O10, O11, O21 and O23.
> 5. **§ Contracts, last bullet:** replace "division" with the full take-level-change finding and its options.
> 6. **New bullets:**
>    - the closed list of gaps a text-only fact states, and the placeholder question;
>    - the stop-less change rule;
>    - the comparison rule for the 26 text-settled cases;
>    - the ticker normalization form;
>    - the discriminators for the commentary, outside-the-vocabulary and companion-label categories;
>    - the final-exit base wording rule.
> 7. **Docs repairs for the docs step, not the note:**
>    - § Result contract (Marks): add the rule that a remark inside an action message is ignored, which the cases already cite.
>    - § Interpreted facts: add that a take-level change states the live takes after the change, with the share rule.
>    - § Edits and deletes: the first sentence says an edit "yields no signal and carries the 'not processed' mark". That contradicts the two-kind taxonomy in § Result contract (Marks).
>
> The case set also shows a coverage gap: the export has 576 messages and the 60 case messages are about a tenth of it. The rest of the profile's real input has no oracle.

## What the apply made of it (note 04, as it stands after this round)

Sections in order: Gate, Problem today, The shape the phase needs, Contracts the phase rests on, Unsettled before decomposition, Owner's words that are the reason (byte-identical to before). The report's counts were turned into rules in the note (the standing counts rule): "26 text-settled cases" became "the elements whose authority cites no chart image", and the frequencies stayed in this snapshot only.
