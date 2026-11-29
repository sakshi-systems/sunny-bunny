# Text grammar — «Traders team by Mozart» corpus (ChatExport_2026-11-02_sample)

Notes for the text-profile parsing spec. Everything below is derived from the 576
JSON observations produced by `uv run analyst observations …` (fields:
message_id, time, from_name, text, photo_paths, thumb_paths, edited,
reply_to_message_id, source_page) plus the channel dictionary
(`hermes/CHANNEL-RULES.md` / `hermes/channel-rules-verbatim.md`).

Corpus facts: 576 messages; 574 with non-empty text (2 photo-only, ids 8787,
9284); single author («Traders team by Mozart»); `edited` is false for all
messages in this sample; 300 messages have `reply_to_message_id`; 470 carry
photos; time span 2026-01-05 → 2026-10-30 (+06:00); 190 distinct deal
hashtags.

Classification was done from TEXT ALONE. Every message got exactly one
**primary class** (17 classes, precedence-ordered, section 3) plus multi-label
marker incidence (section 4), because ~20 % of messages carry two or more
actions.

---

## 1. The two physical shapes of a message

- **Block head** (226 msgs): has `time` and `from_name`. The export writes the
  timestamp once per visually-joined block.
- **Joined continuation** (350 msgs): `time = null`, `from_name = null`.
  Semantically an independent message (own message_id, own text, own reply_to,
  often its own photo), but its exact timestamp is NOT in the export — it must
  be interpolated between the head's time and the next block's time.
  162 of the 350 continuations also carry a `reply_to_message_id`.

The task hint «joined messages without time are continuations» is confirmed:
continuations keep full message semantics (they open deals, close deals, etc.)
and MUST NOT be merged into the previous message's text.

## 2. Global message grammar

Two top-level shapes cover essentially everything:

1. **Deal announcement** — starts with `📌` (188 messages):
   `📌 {NAME} / {QUOTE} - {TF}` header line, blank line, mode line
   (`С текущих` / `Отложка` / `Хэдж-шорт`), blank line, deal hashtag on its own
   line. Always accompanied by a chart photo (106/106 market, 75/75 pending,
   4/4 short announcements have `photo_paths`).
2. **Deal update** — starts with `#tag` (roughly `#tag - {verb phrase}`), then
   optional extra action lines, then optional reasoning after a `—` divider
   (13 messages use a line consisting of `—` to separate signal from prose).

Everything else is **non-deal prose** (market commentary, channel meta,
errata). A single update message frequently stacks 2–3 actions (see §4).

---

## 3. Primary action classes (574 messages-with-text, mutually exclusive)

Precedence order used (first match wins): announcement shapes → correction →
stop-out → bulk multi-deal exit → partial exit → final exit → entry-mode
change → pending change → position size → TP change → breakeven → stop-other →
deal commentary → market info. Counts sum to 574.

| # | class | count | recognition (text-only) |
|---|-------|-------|--------------------------|
| 1 | `new-deal-market` | 106 | starts `📌`, has deal tag, mode `С текущих…` |
| 2 | `new-deal-pending` | 75 | starts `📌`, has tag, line-initial `Отложка` |
| 3 | `new-deal-short` | 4 | starts `📌`, `хэдж` word or `_s_` tag |
| 4 | `correction` | 2 | `извиняюсь` / `а не #tag`, short |
| 5 | `stop-out` | 2 | `выбил(о)` … `в БУ` |
| 6 | `exit-bulk-multi-deal` | 11 | ≥2 tags (or bare ticker list) + `Вышел из всех` / `Закрыл эти` / `оставляю только` / `КРОМЕ:` |
| 7 | `exit-partial` | 117 | `закрыл|закрываю|зафиксировал` + share (треть/половина/N/N/N%) or TP-index close |
| 8 | `exit-final` | 77 | `закрыл` all/остаток/финальный/последний, `вышел`, `откупился`, `Well Done`, `Готово ✔`, `Сделка закрыта` |
| 9 | `entry-mode-change` | 11 | `вошел/зашел по текущим`, `активировал вручную`, `поменял ТФ/параметры` |
| 10 | `pending-change` | 107 | `(поменял|снял|убрал|вернул|поставил)…отложк` / `новая отложка` |
| 11 | `position-size` | 4 | `добор|добавлюсь|доберу|докуп|увеличил объем|сократился` |
| 12 | `tp-change` | 8 | `тейк|ТП|разделил|разбил` (no close verb, no `без тейка`) |
| 13 | `breakeven` | 2 | `БУ`/`безубыток` positive, no exit verb |
| 14 | `stop-other` | 1 | stop-family token, no `БУ`, no action |
| 15 | `deal-commentary` | 6 | has tag, no order action |
| 16 | `market-info` | 37 | no tag, no action |
| 17 | `channel-meta` | 4 | `📌`/`🔶` without tag (stream start, ТК course, pinned dictionary) |

### Verbatim examples per class (full text + message_id)

**new-deal-market (106)**
- `8704` (reply→None, time set): `📌 ZEN / USDT - 1D\n\nС текущих\n\n#zen_l_1`
- `9202`: `📌 LTC / USDT - 1D\n\nС текущих (т.к. прошлый #ltc_l_7 выбил последнюю треть в БУ)\n\n#ltc_l_8`
  (note: mode line may embed a reference to a previous deal's outcome)

**new-deal-pending (75)**
- `8700`: `📌 1000PEPE / USDT - 1D\n\nОтложка\n\n#1000pepe_l_25`
- `8742`: `📌 BTC / USDT - 1D\n\nНовая отложка на 3 СП по голубым линиям, без тейка\n\n#btc_l_23`
- `8769`: `📌 SOL / USDT - 1D\n\nОтложка на 2 СП, без тейка\n\n#sol_l_24`
  (mode line may carry: size override `на N СП`, chart-zone qualifier `по голубым линиям`,
  TP negation `без тейка`, risk caveats `но это рисковая сделка`)

**new-deal-short (4)**
- `8808`: `📌 HYPE / USDT - 1D\n\nХэдж-шорт\n\n#hype_s_1`
- `8833`: `📌 Открыл хэдж-шорты на 1D-ТФ:\n\n1) BTC - на 3 СП\n2) ETH - на 3 СП\n3) XRP - на 1 СП\n\n#btc_s_6 | #eth_s_5 | #xrp_s_2`
  (multi-deal announcement: numbered list of per-deal sizes, tags joined with `|`)

**correction (2)**
- `8810` (reply→8809, a XRP announcement): `второй XRP, извиняюсь`
- `8920` (reply→8915): `извиняюсь, это #vet_l_5, а не #neo_l_3`
  (retag erratum; the correct deal must be re-attributed and the wrong one discounted)

**stop-out (2)** (3rd occurrence of «выбил» is embedded in announcement 9202)
- `8723` (reply→8713): `#xmr_l_2 - выбил остатки в БУ\n\nПоставил новую отложку по дневке\n\n#xmr_l_3`
  (stop-out + new deal opened in the SAME message, with the new tag inline)
- `8871` (reply→8864): `#dash_l_6 - этот выбил остатки в БУ`

**exit-bulk-multi-deal (11)**
- `8712`: `Вышел из всех лонгов, кроме:\n\n#bnb_l_19\n#btc_l_22\n#eth_l_19\n#sol_l_23\n#zen_l_1\n#dash_l_5\n#xmr_l_2\n\n—\n\nТрамп с Гренландией внес свои коррективы…`
  (keep-list: the LISTED tags survive; all other open deals close)
- `9171` (reply→9164): 12 stacked tags (`#icp_l_4 … #sei_l_14`), `—` divider, then
  `⚠️ Снова закрыл все эти лонги, где-то чуть выше, где-то чуть ниже ТВХ…`
  (close-list: the LISTED tags close)
- `8789`: `#vvv_l_2 и #trx_l_8\n\nЗакрыл этих с мини-профитом` (tags joined with `и`)
- `9277`: `Закрыл все оставшиеся лонги, КРОМЕ: BTC, ETH, BNB, XMR, SOL, ADA, TRX и AVAX\n\nВ остальном там что то закрыто в профит… В таблицу все результаты записал`
  (bulk exit referenced by BARE TICKER NAMES, no hashtags — and mentions an external «таблица»)

**exit-partial (117)**
- `8702` (reply→8682, pre-window): `#btc_l_22 - по 97000$ закрыл 2/3 позы\n\nНа остаток тейк на 103890$\n\nСтоп в БУ`
  (triple-action: exit at price + new TP for remainder + stop→BU)
- `8743` (reply→8733): `#rose_l_7 - закрыл 2/3 позы по 0.0197\n\nСтоп в БУ`
- `9087` (reply→9078): `#aero_l_3 - зафиксировал треть\n\nБез БУ пока`
  (exit verb can be `зафиксировал`; explicit negation of the BU default)
- also: `8713` `закрыл 75% позы`; `8776` `первый тейк закрыл вручную` (TP-index close);
  `8936` `по этой покупке на 3 СП закрываю 80% позы` (present tense)

**exit-final (77)**
- `9195` (reply→9189): `#zec_l_15 - закрыл финальный тейк. Сняли почти +33% чистого роста менее чем за 3 дня\n\nWell Done`
- `8741` (reply→8702): `#btc_l_22 - закрыл оставшуюся 1/3 лонга от 86230, по текущей цене (~87900$)`
- `9085` (reply→9063): `#sushi_l_4 - зафиксировал остаток руками, у финального тейка\n\nСделка закрыта ✔️`
- also: `8797` `закрыл остатки по текущим`; `8807` `здесь вышел в ноль`;
  `8959` `тоже выхожу с небольшим убытком в -0.19 СП`; `9165` `Отмена, откупаю все это обратно`

**entry-mode-change (11)**
- `8755` (reply→8754): `#jto_l_3 - активировал вручную прямо у ТВХ, по 0.4515$`
  (limit order filled manually; exit price doubles as entry level evidence)
- `8918`: `#aero_l_1 - убрал отложку, поменял параметры сделки и зашел по текущим`
  (pending removed + market re-entry + params changed in one message)
- `8752`: `#chz_l_4 - поменял ТФ на 4H, параметры сделки и вошел по текущим (на равных 2 тейка)`

**pending-change (107)**
- `8701` (reply→8700): `#1000pepe_l_25 - поменял отложку`
- `8974` (reply→8970): `#ordi_l_4 - снова поменял отложку`
- variants: `8706` `снял эту отложку`; `8716` `снял отложку`; `8732` `вернул отложку с новыми параметрами`
- **no new price in text** — the moved level lives on the attached chart screenshot
  (99/107 of these messages carry photos)

**position-size (4)**
- `8804` (reply→8742): `#btc_l_22 - по желтым линиям доберу BTC еще на 3 СП, если даст\n\n—\n\nСредняя входа у меня сейчас ~92000$, и текущая цена на 27% ниже моей ТВХ…`
- `8779` (reply→8674): `#bnb_l_19 - по голубым линиям добавлюсь еще на 2 СП\n\nБез тейка`
- global (no tag): `9015` `Сократился в позах…`; `9118` `В целом, чуть сократился из-за этого`

**tp-change (8)**
- `8757` (reply→8749): `#hype_l_8 - разделил тейк пополам`
- `8793`: `#sol_l_24 - выставил 2 равных тейка`
- `8948`: `#aero_l_1 - закрыл ещё половину остатка\n\nПоследний ТП поднял повыше (см. скрин)`
  (close + TP-move combo; new level only «на скрине»)

**breakeven (2 as primary class; see §4 for the real incidence)**
- `8703` (reply→8702, continuation, no tag — deal comes from the reply target):
  `БУ на 86230 имеется ввиду`
- `9066` (reply→9053): `#inj_l_5 - стоп перевел в БУ`

**stop-other (1)**
- `8805`: `Я также напомню, стопы в последних сделках я ставил только для расчета размера позы, выходить по СТ я не планирую. Жду первого вменяемого отскока…`
  (policy statement, not an order change; the only live corpus use of «СТ»)

**deal-commentary (6)**
- `8806` (reply→8804): `#btc_l_22 - 82837$ получается у меня сейчас средняя ТВХ по битку\n\nДостаточно высоко…`
- `8996` (reply→8987): `#xag_l_2 - зацепило )` (price reached the zone)
- `9185`: `#xmr_l_3 - монеро оживает…`

**market-info (37)**
- `8813`: `Конечно, вся эта ситуация с Ираном снова начинает путать мне все карты…`
- `8800`: `С каждой новой волной снижения на 4H-ТФ, сила продавца истощается…\n\nЦели отскока на скрине. Добавлять, тем не менее, пока больше не планирую…\n\nОстались только 3 лимитки из актуальных`
  («лимитки» = colloquial for pending orders, 4 messages)

**channel-meta (4)**
- `9280` 🔶 pinned dictionary post (see §5): `🔶 Вся важная информация по работе в текущем потоке собрана здесь.\n\n—\n\n1) САМОЕ ВАЖНОЕ - Как читать мои сделки (сокращения и т.п)…\n\n4) В классических торговых сделках мы переводим стоп в БУ всегда после взятия первого тейка, если я не написал обратного. Стоп в БУ - означает, что стоп мы переводим в Безубыток - на точку входа. если точек входа было несколько, то на усредненную… Стоп в БУ - фиксированный, не триггерный. Остальные стопы (СТ и ГП) - триггерные.`
- `9278` `📌 Начинаем 23-ый поток…`, `9281`/`9300` `📌 ТК №23 …` (course/stream announcements, no deals)

### Photos by class (weak secondary signal, not a class criterion)

new-deal-market 106/106, new-deal-pending 75/75, new-deal-short 4/4,
entry-mode-change 11/11, tp-change 8/8 — announcements and order changes
essentially always carry a fresh chart screenshot; exit-partial 105/117,
pending-change 99/107, exit-final 48/77, market-info 6/37, exit-bulk 0/11,
channel-meta 0/4.

---

## 4. Marker vocabulary — verified counts (multi-label incidence)

Claimed counts from the task brief, re-measured (case-sensitive, as
discovered — the brief's numbers only match case-sensitive token matching):

| marker | claimed | verified | how it matches |
|--------|---------|----------|----------------|
| `Отложка` | 75 | **75** | line-initial `Отложка` (announcements). Word family `отложк*` anywhere: 202 messages («поменял отложку» 93, «снял/убрал/вернул отложку» ~10) |
| `БУ` | 103 | **103** | `\bБУ\b`. Context split: `Стоп в БУ` 47–50, **`Без БУ( пока)` ≈ 41 NEGATIONS**, `выбил … в БУ` 3, `БУ на 86230` 1, «дойдет до БУ» 1, `Стоп в БУ пока что НЕ` 1 |
| `треть` | 40 | **40** | word family `трет[ьиь]` (треть/трети/третью/третьей); exact `\bтреть\b` = 36 |
| `тейк` | 50 | **50** | substring, e.g. `тейк`, `тейки`, `финальный тейк` |
| `СП` | 22 | **22** | `\bСП\b` (see size formats below) |
| `стоп` | 9 | **9** | lowercase `\bстоп\w*\b` only. Capitalized `Стоп` adds **49** more (mostly `Стоп в БУ`); 57 messages contain a stop-family token overall |
| `СТ` | 3 | **3** | 8805 (policy), 9278, 9280 (dictionary). **Zero live СТ order changes** in the sample |
| `ТП` | 5 | **5** | noun usage for the level: `верхний ТП`, `Последний ТП поднял повыше`, `оба поставленных ранее ТП актуальны` |
| `ГП` | 1 | **1** | only inside pinned dictionary 9280; no live ГП action |

Additional markers found (not in the brief):

- `С текущих` 104 · `Well Done` 2 · `готово ✔` 4 (✔ appears in 32 msgs) ·
  `закрыл/выхожу/вышел/откуп*` exit verbs 187 msgs (`закрыл` alone 173) ·
  `поменял отложку` 93 + `снова поменял` 4 · `выбил` 3 · `откупился/откупаю` 14 ·
  `хэдж` 10 · `половин*` 37 · `1/3` 20, `2/3` 11, `N%` share 24 · `ТВХ` 5 ·
  `лимитк*` 4 · `добор/доберу/добавлюсь` (size adds) · `голуб*` 2 (blue
  lines), `желт*` 1 (yellow lines — NOT in CHANNEL-RULES) · `скрин` 8 ·
  `—` divider line 13 · `перезайду` 5 · `усредн*` 1 · `реверс` 1.
- **Absent from this sample entirely** (despite CHANNEL-RULES): `СЛ`/`SL` (0),
  `МДС` (0), `ЛС` (0), `WD` as literal acronym (0 — written out «Well Done»),
  `#crypto_invest`, `#stock_invest`, `#table` (0). Stop levels for new deals
  are never written in text — they are drawn on the chart photo.

### Multi-action stacking (critical for the parser)

116 of 574 messages carry ≥2 of {exit-verb, Стоп в БУ, тейк, отложк*,
треть, половин*}. Canonical stacks:

- exit + `Стоп в БУ` — **50×** (`закрыл 2/3 позы по 0.0197\n\nСтоп в БУ`)
- exit + тейк-for-remainder — 27× (`…закрыл 2/3 позы\n\nНа остаток тейк на 103890$`)
- stop-out + new deal inline — `8723`
- negation pairs: `Без тейка` (pending without TP), `Без БУ пока` (default BU
  NOT applied), `Стоп в БУ пока что НЕ`, `шорты пока не закрываю`,
  `без фиксаций и без БУ`. **Negation handling is mandatory**, otherwise ~41
  БУ occurrences are misread as BU moves.

### Default rules stated by the channel (message 9280) — inferrable facts

- After the first take-profit is taken, stop moves to BU **by default**
  («если я не написал обратного») — so `exit-partial` of TP-index 1 implies a
  BU move unless the message says `Без БУ пока`.
- `Стоп в БУ` is a FIXED (non-trigger) stop at average entry («на
  усредненную», if several entries).
- All deal parameters (стоп, тейки, доборы) are declared at announcement
  time — i.e. on the chart, not in follow-up text.

---

## 5. Deal identity grammar

### Hashtag convention

- Format `#{TICKER}_{l|s}_{N}`, lower case in practice: **184 `…_l_N` + 6
  `…_s_N` = 190 distinct deal tags** (plus one non-deal tag `#info` on the
  pinned post). `l` = long, `s` = short (хэдж-шорт); counters are
  **independent per ticker and per side** (btc: l=22,23,24 vs s=6; xrp:
  l=16,17 vs s=1,2; the numbers continue from before the export window —
  the sample starts mid-stream at #btc_l_22).
- **One hashtag = one deal, for the deal's whole life.** All updates reuse the
  same tag; deals never renumber. Messages per deal: median 3, max 8, 25
  single-message deals.
- Update form: `#tag - {action phrase}` (single dash separator) — ~200
  messages. Multi-deal lists stack tags on consecutive lines (announcement
  `8833`, bulk exits `8712/8734/9171`), or join with `|` (8833) or `и` (8789).
- 7 of 190 deals have NO in-window announcement: 6 legacy deals opened before
  the export start (#btc_l_22, #bnb_l_19, #eth_l_19, #sol_l_23, #wlfi_l_1,
  #sber_l_10 — their first messages are already updates) + 1 deal announced
  inline in an update message (#xmr_l_3, introduced inside 8723).
- 2 non-standard tickers: `#h_l_1` (header `📌 H / USDT - 4H`, msg 8720) and
  `#at_l_1` (`📌 AT / USDT - 4H`, 8722).

### reply_to usage (threading)

Of 574 text messages: **279 replies point into the same deal** (the reply
chain is linear — each update usually replies to the *previous message of
that deal*, not to the announcement: #rose_l_7 chain 8724→8730→8733→8743→8747);
**274 have no reply** (all 185 announcements plus many updates);
**21 reply elsewhere**: hashtag-less clarifications whose deal must be
inherited from the reply target (`8703` «БУ на 86230 имею ввиду» → 8702),
errata (`8810`), commentary→commentary chains, and 4 targets before the export
window (`reply→MISSING`).

**Deal attribution rule for a text parser: `deals(msg) = hashtags(msg) ∪
deals(reply_target)`.** Both mechanisms co-exist and are individually
unreliable (hashtags absent on ~150 deal-relevant messages; replies absent on
274).

### Header grammar after 📌

- Standard: `📌 {TICKER} / {QUOTE} - {TF}` — 172×. Quotes: `USDT` 173×, plus
  named instruments with ticker in parens: `Золото (XAUT)`, `Серебро (XAG)` (3×),
  `Медь (XCUUSD)`, `Нефть (UKO)`, `НОВАТЭК (NVTK)`, `Озон (OZON)`,
  `Лукойл (LKOH)` — metals, oil, RU equities.
- Timeframes: `4H` 111×, `1D` 62×, `24H` 1× (oil). In-body TF words: `ТТФ`,
  `МТФ`, `СТФ` (6), `дневк*` (3), «по дневке».
- Non-standard headers: `📌 Открыл хэдж-шорты на {TF}-ТФ:` + numbered size list
  (`1) BTC - на 3 СП`) + `|`-joined tags; `📌 Открыл еще один хэдж-шорт по BNB
  на 1.5 СП`; stream/course headers (`📌 Начинаем 23-ый поток`, `📌 ТК №23 - …`).
- Mode line vocabulary: `С текущих` (90 plain + 14 with caveats/size:
  `С текущих, но это рисковая сделка`, `С текущих. На 3 СП`, `С текущих,
  перезайду`), `Отложка` (72 plain + variants `Отложка, на 2 СП`,
  `Отложка на 2 СП, без тейка`, `Новая отложка на 3 СП по голубым линиям,
  без тейка`, `Здесь поставил новую отложку…`), `Хэдж-шорт` (2).

### Number formats

- Prices: `$`-suffixed integers (`97000$`, `103890$`, `73$`, `4540$`),
  `$`-suffixed decimals (`0.4515$`), bare decimals (`по 0.0197`, `по 0.515`),
  approximations with `~` (`~87900$`, `~92000$`), prepositions `по / на / от`
  (`по 97000$`, `тейк на 103890$`, `от 86230`). Russian decimal comma not
  observed for prices in this sample.
- Percents: `+45% роста`, `+33% чистого роста`, `-0.19 СП` (signed, can
  denominate СП!), `75% позы` / `80% позы` (share of position), `на 27% ниже`.
- Shares of position: fractions `2/3` (11), `1/3` (20); words `треть` (36+),
  `половина/половину` (37); percents (24). `четверть`: 0.
- Size: `на 3 СП` (9), `на 2 СП` (7), `1.5 СП` (2), `1 СП`, fractional
  `0.19 СП`, `0.4 СП`, `0.08 СП`, tight `2СП` (1). «на всю малину» / «на все»
  from CHANNEL-RULES: 0 occurrences in this sample.

---

## 6. What TEXT alone cannot resolve

1. **Entry / TP / SL levels at announcement.** The announcement text carries
   ticker, TF, mode, size — the levels are drawn on the chart photo (entry
   purple/green/red per CHANNEL-RULES). No announcement in the sample quotes
   an entry, TP or SL price in text.
2. **Pending-order price after «поменял отложку».** The new level is only on
   the attached screenshot (99/107 such messages have photos).
3. **Share per TP / green-line count.** «разделил тейк пополам», «на равных 2
   тейка», «первый тейк закрыл» reference chart geometry; the fraction each TP
   represents is not in text.
4. **Stop kind.** СЛ vs СТ (trigger) vs МДС vs ЛС — never named in live deal
   text; only `Стоп в БУ` (fixed, per dictionary) appears. Whether a stop is
   trigger/fixed requires the chart and TF context.
5. **СП absolute value.** СП is source-relative (10%/5%/2.5% of deposit per
   CHANNEL-RULES); the deposit % is never in the message.
6. **Which blue/yellow block a «добор» belongs to** («по голубым линиям
   добавлюсь», «по желтым линиям доберу») — chart zones, no prices.
7. **Exact time of 350 continuations** (`time = null`): must be interpolated
   between block-head timestamps.
8. **Actual exit price** when only «по текущей цене» / «по текущим» is given.
9. **Erratum referent by bare ticker** («второй XRP, извиняюсь») — needs the
   reply target to resolve the deal.
10. **Hedge pairing**: `#btc_l_22` and `#btc_s_6` coexist; whether the short
    hedges the long is never stated.

---

## 7. Proposal: minimal «interpreted fact» record (text-profile parser output)

Emit **one record per (message, deal, action)** — a message can yield several
facts (50× exit+BU alone). Core envelope on every record:

| field | type | evidence (examples) |
|-------|------|---------------------|
| `message_id` / `source_page` | id | always available |
| `time` | iso or null + `[earliest, latest]` bounds | head time; continuations get interpolated bounds from neighbor heads |
| `is_continuation` | bool | `time == null` |
| `deal_id` | `#ticker_l_N` / `#ticker_s_N` | hashtags in message; else inherited from `reply_to` target (e.g. 8703→#btc_l_22); `multi` scope for bulk lists |
| `ticker`, `side` (`long`/`short`) | str | from deal tag suffix / `хэдж-шорт` word; bare-ticker bulk lists keep ticker only, side=unknown |
| `timeframe` | `4H`/`1D`/`24H`/… | header `📌 X / USDT - 1D`; updates: `поменял ТФ на 4H` (8752) |

Action payload (`kind` = one of the classes in §3):

- `kind` — enum: `announcement`, `entry`, `pending`, `tp`, `bu`, `stop`,
  `exit`, `stop_out`, `size`, `bulk_exit`, `commentary`, `correction`, `meta`.
- `entry` — `{mode: market|limit|manual, price?: number, size_sp?: number}`.
  Evidence: `С текущих` (mode, no price); `Отложка` (limit, price on chart →
  `price: null` + `level_on_chart: true`); `активировал вручную прямо у ТВХ,
  по 0.4515$` (8755: manual + price); `на 3 СП` (size).
- `limit` — `{action: set|move|cancel|reinstate, price?: number}`. Evidence:
  `поменял отложку` (move, price absent), `снял эту отложку` (cancel),
  `вернул отложку с новыми параметрами` (reinstate).
- `tp` — `{index?: 1|2|last, action: set|split|move|hit|cancel, price?: number,
  share?: fraction}`. Evidence: `разделил тейк пополам` (split, share .5),
  `выставил 2 равных тейка` (set×2), `Последний ТП поднял повыше (см. скрин)`
  (move, price on chart), `На остаток тейк на 103890$` (set, price),
  `закрыл финальный тейк` (hit, index=last).
- `sl` — `{kind: bu|fixed|trigger|unknown, action: move|out, price?: number}`.
  Evidence: `Стоп в БУ` (kind=bu, price=null→avg entry), `Стоп в БУ, на
  64330$` (8936: bu WITH price), `выбил остатки в БУ` (action=out, kind=bu).
  Keep СТ/ГП/СЛ/МДС/ЛС distinct per CHANNEL-RULES even though unused here.
- `exit` — `{share: fraction (1.0 = full), price?: number, reason:
  tp|manual|stop|market|time, pnl_pct?: signed number, marker?:
  well_done|ready}`. Evidence: `закрыл 2/3 позы по 0.0197` (share 2/3, price,
  reason=manual), `закрыл 75% позы` (share .75), `вышел в ноль` (share 1.0,
  reason=market, pnl≈0), `откупаю все это обратно` (short cover, share 1.0),
  `Well Done` (marker), `Сняли почти +33% чистого роста` (pnl_pct).
- `size_share` — `{sp: number, action: add|reduce|set, zone?: blue|yellow}`.
  Evidence: `добавлюсь еще на 2 СП` (add, sp=2, zone=blue), `увеличил объем
  добора до 3 СП` (set), `Сократился в позах` (reduce, multi-deal, sp=null).
- `uncertainty` — list of flags, each with evidence: `level_on_chart` (no
  price in text), `negation` (`Без БУ пока` 9087, `без тейка` 8742, `Стоп в БУ
  пока что НЕ`), `share_inferred_default` (BU-after-first-TP rule from 9280),
  `time_interpolated` (continuation), `deal_by_reply_only` (8703),
  `deal_by_ticker_name` (9277), `multi_deal_scope` (8712/9171),
  `reply_target_missing` (pre-window), `retag_correction` (8920).
- `evidence` — the verbatim matched substring(s) + rule id, per field, so
  every number in the fact table is traceable to source text.

Minimum viable version: envelope + `kind` + one of the action payloads +
`uncertainty`. The 50× exit+`Стоп в БУ` and 27× exit+`тейк на остаток` stacks
show a single-action record shape would lose half the signal.

---

## 8. Open ambiguities

1. `#h_l_1` / `#at_l_1` — headers `📌 H / USDT - 4H`, `📌 AT / USDT - 4H`:
   which assets are «H» and «AT»? (single/double-letter tickers break
   ticker-mapping tables).
2. «треть 40»: word family `трет*` = 40 vs exact `треть` = 36 — which token
   definition does the spec adopt (трети/третью/третьей included)?
3. «стоп 9» is only the lowercase count; capitalized `Стоп` (49, mostly `Стоп
   в БУ`) makes 57 — confirm the brief's counting convention
   (case-sensitive token match, as verified for all other markers).
4. CHANNEL-RULES vocabulary absent from this sample: СЛ/SL, МДС, ЛС, WD (as
   acronym), ГП (only in dictionary), «на всю малину», #crypto_invest,
   #stock_invest, #table. Different stream/period, or retired vocabulary?
   (9277 references an external «таблица» — results table lives outside the
   export.)
5. «Стоп в БУ пока что НЕ» (one message) — confirm the negation scope
   (BU move explicitly withheld despite the default).
6. Hedge semantics: `_s_` deals are called «хэдж-шорт» — hedge of a concurrent
   `_l_` deal on the same ticker, or independent shorts? Text never says;
   both l and s deals on BTC/ETH/XRP/BNB/HYPE coexist.
7. Continuation timing: is interpolating between block-head timestamps
   acceptable for the result contract, or must continuation facts carry
   `time: null` + bounds?
8. Bulk exits referencing deals by bare ticker names (9277, 9025 «оставил
   только ICP») — resolve to the latest open deal per ticker? Ambiguous when
   two deals share a ticker.
9. `поменял отложку` carries no new price — is chart OCR in scope for the
   text-profile parser, or must these stay `price: null`?
10. Exit share when only a TP index is given («первый тейк закрыл») — is the
    share derived from TP-line counts (chart) or left unknown?
