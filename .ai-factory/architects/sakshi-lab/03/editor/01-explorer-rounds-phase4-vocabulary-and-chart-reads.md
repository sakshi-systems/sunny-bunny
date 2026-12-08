Writer: `a87a525a8210e6012`, relieved 2026-12-08.

# Explorer snapshot, navigator 03 (repository testlab-sakshi, branch product/signal-engine)

I was the navigator's hand: REPORT-ONLY rounds only, nothing written but this snapshot. Everything below lies in no file, except what the buffer and the docs hold. The scripts lay in the session scratchpad `/private/tmp/claude-503/-Users-Shared-sakshi-lab-testlab-sakshi/c24af186-440b-4ccd-afb8-b3a4d0a5575e/scratchpad/` (`parse.py`, `rows.py`, `engine.py`, `run.py`, `classify.py`, `groups.py`, `p5.py`, `p6.py`, `v2/`, `img/`). A reboot clears it, so the methods are stated here. The numbers are measurements of the export and docs of that day; re-run them, do not quote them.

## The rounds I ran

1. **Round 1.** The closed phrase table of `docs/workloads/telegram-signals.md` "First channel text grammar" (the first version, case-set rows only) against every message of the saved export `reference/telegram-signals/ChatExport_2026-11-02_sample/` (`messages8.html`, `messages9.html`). The result was the evidence behind the navigator's objection to the builder (buffer, "Where things stand"): bare rows such as «закрыл» turn repeating partial-take wordings into full exits with no mark.
2. **Round 2.** The rebuilt grammar (commit d542fc2: Accounting rule, clause reading, changed reference rule, new rows from wordings repeating in at least two messages, "Repeating wordings with no row").
3. **Round 2, re-aimed.** The working-tree text over d542fc2: Accounting rewritten, with no trailing clause ignored, every clause accounted by exactly one of a row's wording, a listed remark or symbols only. The listed remarks were extended with clause-level wordings of the case messages.
4. **Image round.** Independent pixel-level readings of the chart photos of messages 9111 and 8948, made without opening the case files, the builder's buffer or any other scratchpad. The navigator wanted a reading not anchored on anyone else's.

## Method: the export (all rounds)

- **Parsing.** A message is each `<div class="message default clearfix [joined]" id="messageNNNN">`. The 115 `message service` blocks are date separators and are not counted. The text is the first `<div class="text">`, with `<br>` turned into line breaks, tags stripped and entities unescaped. `media_voice_message`, `photo_wrap`, `media_video`, `media_file` and `media_poll` mark the media, and the first `go_to_messageNNNN` link is the reply. 576 messages, ids 8700 to 9301 with gaps. Only 8787 and 9284 have no text (both voice). The video, file and poll messages (9282, 9281, 9285) have text. 470 messages carry a photo.
- **Tag.** A deal tag is `#[A-Za-z0-9]+_[ls]_\d+`; 520 messages carry one. The only other hashtag is `#info` (9280). In round 2 a pin is `📌 <TICKER> / USDT - <TF>` or the two commodity pins; a pin of another wording is no pin.
- **Round 1 matching.** I normalized the line (casefold, punctuation dropped, tags removed) and compiled each table row to a whole-word regex with slots: ⟨N⟩ digit run, ⟨P⟩ digits plus `%`, ⟨price⟩ number with optional `$`, ⟨TICKER⟩ 1–10 Latin letters or digits, ⟨TF⟩ `\d+[a-z]`. The longer row wins an overlap, and aliases are substitutions. I classified each tagged or pin message as A (every line fully covered), B (some row matched, leftover text) or C (no row matches). Leftover runs were slotted and grouped.
- **Rounds 2 and 3 matching.** I tokenized with the gap between tokens kept as sentence mark, soft mark or none. A row is a token sequence matched whole. A row may span only the punctuation its own wording has. Overlap resolves by token count, then text length, then earlier start, with listed remarks resolved together with rows. A row whose reference or pin is absent is dropped before the overlap. A clause is accounted if all its tokens are covered by rows or tags, or all by listed remarks, or all are symbolic (tags, numbers, upper-case Latin tickers or timeframes, tag tickers). Messages with an available action row fail whole if any clause fails. Messages with none go to the outcome rows (voice, «среднесрочных», «средняя ТВХ», «можно было и подождать"), and otherwise are not processed.
- **Readings I took where the rules left a choice** (each also reported in the round):
  - The periods of «т.к./т.е./т.д./т.п./т.н.» are not sentence marks.
  - A listed remark spans its own punctuation like a row.
  - A tag beside a listed remark does not fail the clause (the strict reading flips 8803 to not processed).
  - The own tag is the last-line tag of a valid-pin message, or the first tag that opens a line followed by other words (the strict reading, where the line must carry a row wording, flips 5 not-processed messages between two not-processed causes).
  - The row «Открыл хэдж-шорты на ⟨TF⟩-ТФ:» takes its own 📌 line as its pin (the strict reading flips 8833 to not processed).
  - Closing facts are partial take, final exit, stop-out and bulk exit.
- **Round 1, first reading choices.** In the first round I took the row's literal `$` as required (8743, 8746 moved with the optional reading), ignored punctuation, and counted a qualifier row as matched even on a line with no action row.

## What the rounds found (orders of magnitude; re-run)

- **Round 1 (first table).**
  - 520 tagged messages: 286 fully covered, 200 with leftover text, 34 with no row matched.
  - Several rows matched many messages beyond their listed cases (the bare rows «закрыл» 168, «Отложка» 77, «С текущих» 104, «поменял отложку» 98 messages).
  - The leftover wordings were mostly partial-take forms («закрыл половину», «закрыл 2/3» without «позы», «закрыл еще треть»).
  - 60 distinct case ids lay in 39 case files, all in the export.
- **Round 2 (committed text).** Aside figures from my first pass, not re-checked: 417 fact, 22 not processed with an action row matched, 132 not processed with none, 3 no signal, 2 voice.
- **Round 3 (working tree, final).**
  - 403 messages yield a fact, 168 are not processed (120 tagged or pin, 48 neither), 3 are no signal (8806, 8941 commentary; 9280 companion label), and 2 are voice.
  - The 120 tagged not-processed split into 41 with an action row matched and a clause left over, and 79 with none.
  - The ignored clauses in fact messages are listed remarks (55 clauses in 29 messages) and tag-only lines (189 lines in 175 messages), plus 3 `—` lines.
  - No fact message yields two closing facts for one tag.
  - All 60 case messages get the outcome their case file expects.
- **The section's claim** that the table holds every action wording occurring in at least two messages. For not-processed tagged messages there were 14 cause-wordings carried by two or more messages. Four are named by the section as decided-outside families, and three as announcement rows beneath a non-valid pin. Seven are not named: «и» (8789, 9092, 9173); «возможно» (9173, 9185); «закрыл в микро-профит» (9076, 9116); the words after a listed remark in 9195 and 9240; «по текущим» after a row (9010, 9233); «у финального тейка» (9085, 9238); «этого лонга» (9139, 9199); «⟨N⟩ сп» (9021, 9175).

## Method: the chart photos (9111 and 8948)

- No PIL or numpy was available. I viewed the whole photo, then cut the right-axis strip in two parts with `sips` and scaled each 3–4×. I converted each photo to BMP and read it with a pure-Python parser, scanning for bands of tag colour, rows of light-grey tick text, thin full-width coloured lines, and connected components of near-white pixels (the hand marks).
- I fitted a straight line of y against price through the tick-label centres (text-row centres, with the partly hidden labels placed by the tick spacing), then read each tag centre and line row off the fit. One pixel is about 0.0004 on 9111 and 0.00018 on 8948, so the interpolation settles the third decimal and the digits are checked against it.
- **9111** (439×491).
  - Tags: bright green 0.5644 (line y 63, fit 0.5643); muted green 0.5068 with 01:37:45 (line y 206, fit 0.5066); magenta 0.4310 (line y 394, fit 0.4307).
  - Marks: an arrow (x 278–351, y 76–114) whose shaft reaches the axis at y≈68.5, inside the 0.5644 tag; a box (x 177–242, y 167–220) around the top of the last candle and the last-price line; a «V» tick (x 269–302, y 173–223) beside the box.
- **8948** (662×736).
  - Tags: green 0.4834 (line y 117), muted green 0.4583 with 03:14:33 (line y 259), green 0.4385 (line y 370), magenta 0.3955 (line y 612); all match the fit to within 0.0001.
  - Marks: an arrow (x 470–525, y 0–88, pointing down-right) whose shaft reaches the axis at y≈110, inside the 0.4834 tag (y 100–134); box 1 (x 274–337, y 244–290) around the top of the last candle and the last-price line, with a «V» (x 403–434, y 239–279); box 2 (x 260–319, y 331–393) around the candle and the 0.4385 line where they cross, with a «V» (x 410–452, y 323–377) whose vertical extent contains y 370. No cross-out marks.
- **Text of the two messages (verbatim from the HTML).**
  - 9111 is a reply to 9070: `#tia_l_4 - закрыл 2/3 позы` / `На остаток поднял тейк повыше (<em>см. скрин</em>)` / `Стоп в БУ`.
  - 8948 is a reply to 8942: `#aero_l_1 - закрыл ещё половину остатка` / `Последний ТП поднял повыше (<em>см. скрин</em>)`.
- **Digit uncertainty.** The only digits not directly legible were the hidden ticks: 0.4600 in 8948 (two pixel rows visible, placed by spacing), 0.5600 and 0.5000 in 9111, and 0.4400 in 8948 (under a tag). The spacing fixes them; no tag digit was in doubt.

## What I would warn a successor about

- **Do not read another head's buffer or the builder's.** My reads were independent and I kept to that. The navigator's rule on a judgment target is that the head reads it itself.
- **The rules changed under my hands three times in one session.** Re-read `docs/workloads/telegram-signals.md` "First channel text grammar" and "Result contract" Marks fresh before any round, and say which text you applied, committed or working tree. The Accounting rule was rewritten between the committed and the working-tree text; do not carry a reading across.
- **Name the open choices.** The doc leaves open at least:
  - the own-tag reading;
  - whether a tag may stand beside a listed remark;
  - whether the pin line of 8833 counts as its pin;
  - whether the periods of abbreviations are sentence marks;
  - whether a listed remark spans its own punctuation.

  State each reading you take and its effect; the coordinator asked for it every time.
- **Lines in the report that include numbers are measurements, not decisions.** Report them with the method; do not turn them into a claim of sufficiency or insufficiency. No verdict is the hand's rule.
- **Case messages are named by the docs and listed in `reference/telegram-signals/cases/*.json`.** In round 1 and 2 I read them freely; in the image round I was told not to open them, and I did not. Ask which mode applies.
- **My own rough edges.**
  - The ticker set used for slotting groups is partly guessed (all-caps Latin tokens plus tag tickers).
  - The single-letter cause artifacts «т» and «к» vanished only after the abbreviation merge.
  - Counts of "closing facts" depend on my own class list.
  - The pre-merge first-pass aside figures were not redone.
- **Window.** The buffer's standing entry puts the hand's floor at 500k tokens. I did not reach it; this snapshot is a relief at the end of the team's work, not a replacement for size.
