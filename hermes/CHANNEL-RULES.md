# Channel rules — «Как нужно работать в Торговом Канале» (digest)

Source: DOCX from the owner, 2026-11-29 (Telegram DM). The channel's own
subscriber dictionary — the authoritative vocabulary for the first
ChannelProfile. Full text extracted and stored verbatim at
`hermes/channel-rules-verbatim.md`.

## Vocabulary that reaches the engine

- Timeframes: ТТФ trading / МТФ junior / СТФ senior (для стопа на закрытии
  свечи — какой ТФ закрытие, надо брать из сообщения; «СТ — стоп-триггер»).
- Levels: ТП take-profit, СЛ/SL stop-loss, МДС max allowed stop, СТ trigger
  stop, БУ breakeven, ЛС logical stop, ГП guaranteed profit.
- Position size (% deposit per trade): 10% normal, 5% mixed, 2.5% counter-
  trend, «на всю малину»/«на все» — buy from current price + голубой блок
  (blue block) for the extra buy; the stated share (third/half/quarter) is
  split between current-price buys and block buys.
- СП = standard position (unit; «2 СП» = size override — a wire gap per
  contract readiness).
- WD = Well Done — all set targets closed (final-exit signal marker).
- Setups (context, not orders): ДД/ДВ, ГиП/пГиП, HH/HL/LH/LL, DT/DL, Поджим,
  Гем, РБ, Engulfing; ЛП false breakout, ТПЛ trend turn point, РТ/ПТ,
  БЛУ block level, Диагоналка.
- Hashtags: #crypto_invest, #stock_invest, #table (daily table of open deals).

## Engine-relevant consequences (profile design notes)

- Blue blocks are a first-class chart convention (extra entry zone), beside
  purple entries / green TPs / red SL.
- Position sizing has a structured scale, overridable per message; size
  unit СП maps to the broker's volume side (wire gap: source-relative size).
- Exit markers (WD, ГП) close remaining position share — final-take class.
- Stop kinds differ: СЛ vs СТ (trigger) vs МДС (max allowed) vs ЛС (logical)
  vs БУ (breakeven) — the result contract must keep them distinct, not fold
  into one "stop".
