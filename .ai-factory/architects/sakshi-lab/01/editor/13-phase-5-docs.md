Writer: `af34314f6648f9ac1`, relieved 2026-12-07.

# Editor hand snapshot — the stale-tag count and the Phase 5 docs step (REPORT-ONLY round, then two APPLY-EDIT rounds)

Repo `/Users/Shared/sakshi-lab/testlab-sakshi`, branch `product/signal-engine`, HEAD 776a3ee. Nothing was committed. Predecessor snapshots: `11-phase-5-deepening.md` (what the docs and code lacked for chart evidence) and `12-ocr-spike.md` (the OCR spike, its thresholds and figures). The architect's decisions letter is `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/56dfc2b4-0cc7-4587-9ca9-5b4e5912cce3/scratchpad/builder-01-phase-5-decisions.md` (items 1 to 11).

## Where things stand

- The Phase 5 docs step is applied and awaits the architect's reading, then the peer heads' (razor 02, navigator 03, architect 04), then a commit by the architect. All edits are uncommitted.
- Files changed: `docs/workloads/telegram-signals.md`, `.ai-factory/ARCHITECTURE.md`, `.ai-factory/roadmaps/trickster77777.md` (Phase 5 intro only), notes 05 and 06 under `.ai-factory/specs/trickster77777/`, and `reference/telegram-signals/cases/tia_l_4.json` (the 9111 correction). `git diff` shows each.
- Not run: any gate, test or `uv` command. The work-orders pinned no verify command.
- What slips first: the stale-line figures in the docs (172, 513, 6, 0.9%) if the export or the OCR run changes; the wording of the chart grammar's new paragraphs if the peer heads object; the three cases named below.
- Not resolved by inference: nothing is left open in the docs. The cases named below stay gaps by the coordinator's ruling.

## 1. The stale-tag count (REPORT-ONLY round, navigator 03's question)

Question: how often would an announcement's chart fill a level from a stale tag, under the stateless profile (every confirmed purple an entry level, every green a take, a red a stop only on the loss side).

Answer as reported: 6 of 172 announcements, 6 tags of 513 confirmed purple, green and red tags (0.9%), 5 distinct tags because 8909 and 8910 are two posts of one image. None is stale by eye, and none is a case message. Kinds: 3 repeat a tag of another deal of the same ticker, 3 a tag of another ticker; none repeats the deal's own earlier image. Measure limit: it sees only repeats of tags the export shows.

Method, so it can be redone. Scripts are in the session scratchpad `.../scratchpad/ed13/` (session-bound):

- `mapmsgs.py`, run with the project venv as `/Users/Shared/sakshi-lab/testlab-sakshi/.venv/bin/python -I mapmsgs.py msgs.json`. It reads the saved export through `SavedExportReader`, runs `TradersTeamProfile().interpret` on every observation and writes, per message, the photo path, whether the result is facts or an outcome, and each fact's class, tag reference and gaps. 576 observations, 470 with a photo.
- `stale_ann.py`, run with the spike venv as `../ocr/venv/bin/python -I stale_ann.py msgs.json ../ocr/all2.jsonl <status|status_stackaware|any> facts+hashtag out.json`. It reads the spike's per-image output `ocr/all2.jsonl` (all 466 images; `all3.jsonl` is identical apart from seconds). Outputs `out_status.json`, `out_status_stackaware.json`, `out_any.json`.

Definitions I fixed, none pinned by the order:

- Announcement: a message whose `interpret` returns a fact of class `market entry`, `deferred entry` or `entry` (a hedge-short is class `entry` with an `action class` gap). 172 messages, all with a photo, on 168 distinct images (four paths are shared by two messages; 8833 carries three deals on one image).
- Deal of an image: the tag references of its facts; for a message that yielded an outcome (91 photo messages) the `#tag` hashtags of its text. Without the hashtag supplement the stale lists are the same.
- Confirmed: the headline uses `status_stackaware == confirmed`, on both sides of a repeat. Strict `status` marks about 100 stacked purples doubtful that the spike showed are correct reads (170 of 171 purples confirmed stack-aware against 71 strict); strict gives 411 tags and 5 candidates, `any` (every tag with a read number) gives 520 and the same 6.
- Repeat: same colour class (purple, green, red) and the same OCR number as Decimals (commas removed), on a different image path, from a message earlier by time and id, whose image's deal set holds none of the announcement's deals. Kind (a) same deal, (b) another deal of the same ticker (ticker is the tag's first segment), (c) another ticker.
- "Would fill": purple and green always; red only on the loss-side test against the confirmed purples of the same image (below all for a long, above all for a short). All 4 reds passed. Across all 172 announcements 168 reds pass, 2 fail, 2 have no purple.

Control: the cyan lines the case set documents as stale (69,240.0 in 8768, 8804, 8936 and 8941; 715.10 in 8779, 9190 and 9227) do show up as repeats, so the search finds repeats. Announcement charts simply carry few. The opportunity for kind (b): 94 of the 172 announcements have an earlier image of another deal of the same ticker, and 3 of them repeat a tag.

The six, by eye (I opened each announcement image; I opened the source image for 5918, 6112 and 5893): 8883 green 1.887 (cake_l_4; axs_l_2, 19 Jan; a coincidence on another scale), 8909 and 8910 red 16.99 (comp_l_3; comp_l_2; the same level reused as the stop), 8922 red 0.0916 (dydx_l_3; arb_l_8), 9004 red 0.0870 (algo_l_9; safe_l_1), 9146 purple 1.615 (near_l_7; near_l_6 and algo_l_11; a market re-entry at the old level, source image is a two-panel stop-out composite). I did not open the sources for 5920 and 5886. In every one the tag is the announcement's own real level, so "repeat" is not "stale" here.

Limits worth remembering: the measure ignores repeats across colour classes and repeats on pending-change, take-level-change and add-on images; a message with only a reply reference has no deal for it; a stale line from a deal older than the export is invisible to it.

## 2. The docs step (APPLY-EDIT)

What I applied is in the diff; the anchors are `telegram-signals.md` Product boundary, Observations (Media), Interpreted facts (the gap paragraph), the First channel chart grammar paragraphs (Chart evidence, Colour classes, Class and role, Confirming a tag, Levels from the chart, The last take, The stop, Several charts, Stale lines), seven rows of the text-grammar table (only the Fact cells), ARCHITECTURE What varies / Composition root / Folder Structure / Layer/Module Communication, notes 05 and 06, the roadmap Phase 5 intro. The profile oracle's `read_table` reads only the text-grammar section's rows (first and last cell), so the new chart paragraphs, which sit after the next `## ` heading, and the changed Fact cells do not touch the closing test.

Judgment calls the orders did not pin, each reported to the coordinator:

- A pending change and a breakeven suppression carry no `stop` gap. A gap would add stop uncertainty to 8774, which expects none. A failing red leaves no stop stated and a pending change then reports the held stop.
- The red tag must be the only red tag the chart holds (the spike data has no announcement with two, apart from 8833).
- "A fact with no entry levels" is read as the breakeven suppression only. For an entry and a pending change the stop stays a gap while their levels do.
- Item 8's "doubtful" is read as: a class holding a doubtful tag leaves the elements it would fill unsettled.
- Colour thresholds are not in the docs: the class ranges are in `12-ocr-spike.md` (the table of exact thresholds). The docs say saturation and value separate the classes, not the numbers.
- The execution-kind clause about a fill drawn on the chart (8936) is untouched.
- `docs/experiments.md` is unchanged: provider version belongs in `uv.lock`, and the provenance line already covers configuration.
- Note 05 states no "26 images" and no "about 40 s": the counts rule says to write what produces the number.
- No extraction model: the Product boundary says none takes part (the architect's decision to drop `SignalExtractionProtocol` and `adapters/llm/` implies it; the letter did not say it in words).
- The decisions letter's item 7 figure was wrong: "1580 confirmed and 22 doubtful under the stack-aware rule" mixes the strict count (1,580 confirmed, 181 doubtful, 17 no fit) and the stack-aware count (1,739 confirmed, 22 doubtful, 17 no fit), out of 1,778 tags. The docs state neither; they state the measured chance that a wrong digit passes (last digit about 7 of 8, the one before it about 2 of 5, the third from the right about 1 of 13, further left fewer than 1 of 100), taken from `12-ocr-spike.md` section 6.
- The letter's item 9 reason for 8779 does not hold: an add-on is not in the stop list, so it never reads a stop. Reported, left as the architect's.
- 9111: the take is corrected to 0.5644. The basis cites two independent reads (by eye, by OCR) and the tick fit (0.5641, 8 ticks, rms 0.32 px); the navigator's separate fit of 0.5643 is not cited. A reference correction is a change to the case itself under `docs/experiments.md`; no authority entry was added.

## 3. Cases that stay gaps (coordinator's ruling, second round)

8763, 8768 and 8774: the grammar as written leaves their levels a gap (8768 and 8774 name no colour and their charts hold cyan tags only; 8763's axis has no usable tick fit). The coordinator ruled no rule change: the oracle compares only the elements a fact states and skips an element it lists as a gap, so these cases pass, and the gap is the honest reading. Note 05's Tests section now says the fill check compares filled elements only and that a gap the rules leave is not a failure, with a pointer to the docs' Confirming a tag and Levels from the chart.

## 4. Entry-level order (coordinator's second round)

Pinned in the docs, "Levels from the chart": entry levels from the chart are ordered from the current price outward, a long's descending and a short's ascending (the nearest to the current price first). The takes' order from the entry outward was pinned earlier.

Check I ran over every case in `reference/telegram-signals/cases/`: every result with two or more priced levels of role `entry` or `placed entry`, ordered against the deal's direction (a deal tag with `_s_` is short). Five results qualify, all long, and all five agree with the rule: 8779 add-on (706.70, 510.80), 8742 deferred entry (84090.0, 71560.0), 8768 pending change placed entries (81770.0, 69240.0), 8804 add-on (64330.0, 50890.0), 8774 pending change placed entries (2385.00, 1771.00). No short case has two entry levels, so the ascending half of the rule has no case behind it. 8833's three results carry one entry level each.

## 5. ARCHITECTURE

The `adapters/ocr/` line now reads: chart evidence from a photo, meaning price tags with measured colour, OCR text, position and tick-fit confirmation. The `domain/signals/` line ("broker-shaped results and extraction interpretation") is left as the coordinator ordered.

## What lies in no file

- The coordinator's words on flag 2: the oracle is gap-aware, so the gap is the honest reading and no rule changes. On flag 4: pin the order the cases list. On the end of my round: write this snapshot.
- Method knowledge not in a file: the repeat search compares OCR text as Decimals within one colour class; it must not compare across classes, because the spike showed colour (not number) separates a stop from an entry (the same red 715.10 is a stop in 9227).
- The scratchpad scripts and outputs (`ed13/`, `ocr/`) are session-bound and may vanish with the session.
