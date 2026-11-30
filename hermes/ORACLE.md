# ORACLE — the owner's rulings (2026-11-29, answers to EXAMPLE-SET Q1–Q11)

The versioned acceptance reference. Owner's words quoted; the structured
rule under each. Where a ruling changes the parser design, the spec that
consumes it is named. This file is the authority; agent tests are
regression only (STATE standing rule).

## O1 — Tickers
Owner: single- and double-letter tickers exist («H» is a real instrument).
Rule: no shape/mapping assumptions on tickers — record as-is.

## O2 — Shares
Owner: «треть/трети/третью» — always 1/3; «половину остатка» — share of
the REMAINDER, not of the original position.
Rule: third → 1/3; half-of-remainder → fraction applied to what remains.

## O3 — БУ and negation semantics (revises the Q3 draft reading)
Owner's words:
- «БУ - это zero loss, когда стоп лосс передвигается на точку входа.»
- «Когда сообщение "без бу" - это значит тэйк надо сделать сейчас, но
  стоплосс в безубыток не двигается.»
- «Без тэйка - выставляется только вход, а тэйк будет объявлен позже.»
- «Выставил 2 равных тэйка - означает что на двух уровнях были выставлены
  тэйки на равные 1/2 позиции. На картинке в этом сообщении видно, на
  каких ценах должны быть тейки.»
- «Стоп в БУ пока что НЕ - значит тэйк сделан, но стоплосс в БУ не
  двигается.»

Rules:
- «Без БУ» is NOT a withheld default: it is an instruction — take profit
  NOW (market exit) AND the stop is not moved to breakeven. Emits TWO
  facts: exit + stop-stays.
- «Стоп в БУ пока что НЕ» — the take was made, the stop is not (yet)
  moved: exit fact + stop-stays fact.
- «Без тэйка» — deal announced with entry only; TP is DEFERRED (announced
  later), not absent forever.
- «выставил 2 равных тэйка» — TP levels at two prices, equal halves
  (1/2 + 1/2) of the position; prices on the chart image.

## O4 — Vocabulary and the UNPROCESSED rule (new, first-class)
Owner: СЛ = stop loss; ГП = guaranteed profit, same as БУ; «на всю
малину» = standard position (СП). «Остальные случаи - если не парсятся
стандартным словарём надо игнорировать с пометкой, что сообщение не
обработано.»
Rule: a message that the standard dictionary cannot parse is IGNORED and
marked UNPROCESSED — no guessing, no error. Out-of-band references (the
results table, #table) fall under this rule.

## O5 — Hedge semantics
Owner: `_l_` = long, `_s_` = short in the deal tag. Prose like «возможно
захэджируюсь» is ignored; only standard recurring messages are parsed
(deviations → O4). No PnL pairing between `_l_` and `_s_` deals.

## O6 — Continuation time
Owner: interpolation is acceptable.
Rule: joined continuations get timestamps interpolated between block-head
timestamps, flagged `time_interpolated`.

## O7 — Bulk exits
Owner: bulk exits resolve to the LATEST OPEN deal per ticker.
«откупаю всё это обратно» is out of the standard set → UNPROCESSED (O4).
Rule: EXIT_BULK facts carry bare tickers; resolution to the latest open
deal per ticker happens in the engine (needs deal state).

## O8 — Prices
Owner: «вся информация про цены - на чарте.»
Rule: the chart image is THE price authority. Text decimals are secondary
evidence only; the engine prefers OCR levels.

## O9 — «первый тейк закрыл вручную»
Owner: means the NEXT TP level's price was cancelled and the take was
executed at market instead.
Rule: emits exit-at-market + cancellation of that TP level.

## O10 — «среднесрочные лонги»
Owner: accompanying information, not engine information; the engine needs
the ticker and the prices from the attached screenshot.
Rule: COMMENTARY.

## O11 — Voice messages
Owner: not an entry trigger in this channel; accompanying information,
ignored.
Rule: no facts from voice observations.

## O12 — «на всю малину» and the size default (2026-11-29, Q12)
Owner: «это означает - 1СП, одна стандартная позиция. Вообще, если не
указано иначе - любой нестандартный текст = 1СП.»
Rule: size directives default to 1 СП (one standard position) unless the
message states otherwise. Msg 9015 / «на всю малину»-context lines are
SIZE_OVERRIDE with size = 1 СП — NOT commentary. (Revises spec 006's
E37 reading.)

## O13 — equal TP shares are shares of the POSITION (2026-11-29, Q13)
Owner: «при любом нестандартном тексте - все тэйки берут равные доли от
позиции. В данном случае "выставил 2 равных тейка" - два тейка с равными
долями.»
Rule: equal takes split equal shares of the WHOLE POSITION («выставил 2
равных тейка» → 1/2 + 1/2 of the position), not of the split rung's
share. **Spec 006's rung-relative engine default is WRONG — engine share
math must be position-relative.** Affects in-flight task 005 Part A:
integrator review must correct it on landing.

## O13a — refinement (owner, 2026-11-29 evening): «разделил тейк пополам»
Owner: «#xrp_l_16 - разделил тейк пополам — в данном случае происходит
изменение уже установленного тейка на два других. В этом случае это по
1/2 от размера того тейка, который делится.»
Rule: SPLIT of an already-set take («разделил тейк») replaces that take
with N new ones, each 1/N **of the split take's own share** —
rung-relative, NOT position-relative. So O13 has two branches:
- «выставил N равных тейков» (fresh placement) → 1/N of the POSITION;
- «разделил тейк (пополам/на N)» (split of an existing take) → 1/N of
  the SPLIT TAKE's share, the original take disappearing.
Grammar discriminator: «выставил» = place; «разделил» = split.

## O14 — tag reuse, add-on accounting, whole-position shares (2026-11-30)
Owner's rulings on the btc_l_22/l_23 case (reading points 1 and 3):
- The channel has an author-side tag bug: an add-on may arrive under a
  CLOSED deal's tag (l_22) while the new deal was announced under a
  different tag (l_23); economically it is ONE position across both tags.
  Measured blast radius: 3 of 190 deals (btc_l_22, eth_l_19, icp_l_4).
- The ledger MUST account for add-on purchases («доберу ещё на N СП» /
  «на N СП» lines), including those arriving under a reused tag; the
  remaining size is the SUM of all rungs (announced + add-ons).
- Exit shares («закрываю 80% позы») are of the WHOLE accumulated
  position, never of the triggering rung alone.
- Case 8936 ruling: position = 3 СП (l_23, blue lines) + 3 СП (l_22,
  yellow add-on) = 6 СП; «закрываю 80%» = 4.8 СП closed, remainder
  1.2 СП, take 77690, stop in BU.
- Reading point 3 (8794) resolves by the same rule: a late message under
  a closed tag continues the economic position (add-on/exit), it is not
  a reopen-or-new-deal question.

## O15 — «вышла в ноль» and the automatic-BU default (2026-11-30, point 2)
Owner's ruling:
- «вышла в ноль» = the breakeven stop was hit — zero loss. Event shape:
  **stop_out with stop_kind=breakeven**, NOT a market exit, NOT
  price-returned commentary. The stop at the entry point triggers by
  itself — no action is required from the signal side; the engine
  records the outcome.
- **Default (engine semantics)**: after the FIRST take is taken, the stop
  automatically sits at breakeven — always — unless the channel said
  otherwise («тэйк без бу пока что» family, which O3 already defines as
  take-now + no BU move). This matches the broker's own automatic
  stop-to-breakeven after the first take (CONTRACTS §explicit
  unsupported: the signal cannot suppress it).
- Acceptance reading point 2 CLOSED by this ruling.

## O16 — redundant closes: emit + annotate, never suppress (2026-11-30, point 4)
Owner's ruling and design confirmation:
- A close event for an already-closed position is a NORMAL outcome: the
  consumer treats the broker's "nothing to close" error as confirmation
  of closure, not a failure. The engine NEVER suppresses a close event
  on ledger grounds — the ledger is a reconstruction that can drift
  (O14's lesson), so it may only annotate, never veto.
- Parser refinement: retrospective framing («тем не менее», «большая
  часть была закрыта с профитом», past-tense praise) is COMMENTARY — no
  exit fact is born from it. 9090's closer is the single stop_out (O15);
  the false exit 1.0 must not appear.
- Event-level annotation: when the ledger's own math says remaining = 0
  at emission, the event carries `ledger_redundant_close` in local
  notes — visible, informational, non-suppressing.
- Acceptance reading point 4 CLOSED by this ruling.

## O17 — entry resends: LIMIT by definition, cancel-only for «снял» (2026-11-30, point 5)
Owner's ruling:
- «поменял отложку» = **cancel + place**, execution_type **LIMIT** — a
  pending order is a limit order by definition (a market order cannot
  wait), so this is a derivation, not an invention; the `6.4`/
  `execution_type_none` gap notes fall away for resend events of the
  отложка family. Non-отложка resends keep null.
- «снял отложку» = **cancel-only** — a distinct event shape with no
  place half; today it renders identically to «поменял» and must not.
- Strategic direction (owner): today's broker can neither reprice levels
  in place nor place limit orders AT ALL — the signal side still builds
  and exposes this full surface (LIMIT entries, cancel+place,
  cancel-only), marked as unsupported on today's wire, so the capability
  manifests explicitly and the whole system becomes easier to build.
  This extends the workload's principle: express the channel's meaning
  even where the current wire cannot carry it; never narrow the product
  to the wire.
- Acceptance reading point 5 CLOSED.

## O18 — the chart is the structural truth; size defaults to 1 СП (2026-11-30, point 6)
Owner's ruling (simplifies the plural-grammar question away):
- **When a screenshot is present, the chart is the more reliable source
  of truth for structure**: the colored lines the chart shows ARE the
  deal's levels. Two cyan lines = **two pendings (две отложки)**; the
  entry splits **equally** across them. Grammar (plural «по голубым
  линиям» vs singular) no longer arbitrates — the chart's line count
  does.
- **Size comes from the message** («2 СП»); when the message states no
  size, the default is **1 СП** (extends O12's default into a general
  rule).
- Text keeps owning intent and kind; the chart owns structure and
  prices (O8), now explicitly including the COUNT of zones.
- 8779 concretely: two cyan lines 706.70 / 510.80 = two add-on pendings,
  2 СП split 1+1.
- Acceptance reading point 6 CLOSED.

## O19 — divergences between channel and broker law (2026-11-30, point 7)
Owner's ruling (the mirror-and-law principle):
- The engine mirrors the channel honestly and marked; the broker stays
  the law of execution; divergences between them are EXPLICIT markers
  with behavior predictions — countable surfaces, never silent fitting.
- **A. Suppressed auto-BU («Без БУ»)**: the engine reflects the channel's
  request, the note carries the stop reference it concerns
  (stop_ref: <price>, e.g. 715.1), plus a divergence marker: «channel:
  no BU after this take; broker law: auto-BU — BU WILL be applied».
  The broker remains as built; the signal neither suppresses nor
  negotiates.
- **B. Deals without any stop**: the engine never invents a stop. It
  emits the deal as-is: `no_stop_in_channel` + wire-side
  `broker_requires_stop` (uncarryable/rejected) — the failed placement
  is named. Filling a stop, if ever, comes ONLY from settings with an
  explicit source (e.g. an МДС policy per instrument,
  `stop_source: settings_mds`) — a visible injection by the operator,
  never a guess by the engine. Alternatively the broker evolves to
  accept stop-less positions (its own governing model already permits
  them; the requirement is an implementation property).
- No-stop and suppressed-BU counts belong in the acceptance tallies.
- Acceptance reading point 7 CLOSED.

## O20 — chart-doubt dedup stays, count rides along (2026-11-30, point 8)
Owner's ruling (accepted the manager's recommendation):
- Event-level dedup of chart-doubt flags STAYS: one summary note per
  event (clean wire), not 1:1 per fact.
- The event's local notes gain `chart_doubt_count: N` — the fold is
  honest: one note, visible count of doubtful facts behind it.
- Acceptance reading point 8 CLOSED. All eight reading points are now
  ruled (O14-O20); the fix tasks carry them.

## O21 — zero-exit phrase boundary (2026-11-30, point 9 / Q14)
Owner's ruling:
- Trader-subject zero phrases («**я** вышел / закрыл в ноль», «около
  ноля», «микро-») = **manual market exit at current price** — exit
  event, market.
- Position-subject phrases («вышла / вылетела в ноль / в БУ») = stop_out
  at breakeven (O15). The grammatical subject is the discriminator
  between automatic (stop) and manual (market) closure.
- Owner's validation note: the distinction is to be validated on live
  trades or backtest — recorded as a Phase-8 live-verification item.
- Acceptance reading point 9 (Q14) CLOSED. All nine points ruled.

## O22 — a pending is a blueprint; full withdrawal is terminal (2026-11-30, Q15)
Owner's ruling:
- A pending (отложка) is a LIMIT ORDER — not a position yet, but it
  EXISTS as the deal's blueprint.
- Cancelling the blueprint is an OBSERVED event, not an inference. When
  ALL announced entry levels are cancelled and the deal never activated
  (no entry fill observed), the deal reaches a TERMINAL status —
  WITHDRAWN — and is excluded from the open-deal count. trx_l_9
  (8790 placed, 8803 «эти 2 лимитки снял») is withdrawn, not open.
- Partial cancellation (some levels remain) keeps the deal
  announced/open with the remaining blueprint.
- Cancelling levels AFTER activation is a level change on an ACTIVE
  deal (O14 family), never a withdrawal.
- Acceptance Q15 CLOSED.

## O23 — bulk pending cancels withdraw ALL live blueprints (2026-11-30, Q16)
Owner's ruling (follows O22 directly):
- «ВСЕ оставшиеся отложки (пока что) снял» (9001, 9046) = withdrawal of
  every deal still in the blueprint state: the ledger resolves the
  target set from its OWN observed state — all announced deals with
  live entry levels and no activation transition to WITHDRAWN at that
  message's time. Resolving to the observed blueprint set is not an
  invention; inventing specific ticker targets would be.
- Activated deals (positions) are not touched — only remaining
  PENDINGS. The serialized event may stay unbound (no single
  strategy_source_id — it targets a set); the ledger applies the set
  semantics.
- «пока что» needs no special state: withdrawal is terminal for the
  blueprint; a later re-place on the same tag is a new blueprint
  (O14 tag-reuse continuation applies).
- Acceptance Q16 CLOSED.

## O24 — separate truths: text-authority cancels vs chart parse quality (2026-11-30, Q17)
Owner's ruling (refines the Q17 framing — two truths were being mixed):
- **Text cancels are TEXT-AUTHORITATIVE and BINDING**: when a message
  cancels levels («отменил/снял тейк/лимитку…»), the engine resolves
  WHICH levels from the deal's own level set by the text's reference
  (первый тейк → the next Take per O9; «эти 2 лимитки» → the two
  pendings per O22/O23) and cancels them in the blueprint/ledger. At
  minimum a blueprint exists when a cancel arrives. The chart NEVER
  arbitrates cancels — drawn-but-cancelled lines are irrelevant; text
  outweighs the picture.
- **Chart count/structure arbitration stays with the delegated family**
  («по … линиям», as landed in 018): only there does the text hand the
  line set to the chart.
- **Chart parse quality is a separate axis**: OCR noise (leaked timer
  and axis texts, 8763/8792/9111) must be CAUGHT by the reader —
  extend the decoy filters; what slips through is flagged (chart_doubt)
  and never silently overrides text. A bad parse loses to text, always.
- 8776 concretely: the cancel binds to the deal's next-Take level (O9);
  the 3 drawn green lines carry no authority.
- Acceptance Q17 CLOSED. Follow-up fix tasks: (a) level-binding for
  text cancels against the deal's blueprint; (b) OCR decoy-filter
  extension for timer/axis leaks.

## O25 — we build what the channel gives; the wire is a reference (2026-11-30, Q18)
Owner's ruling:
- **We build what the CHANNEL gives.** The engine's task is to be the
  truthful machine for THIS TG channel; multi-zone pendings render
  fully: `signal_price` carries the best single representative (first
  level ascending), BOTH levels and the split live in local — the
  second zone is NEVER dropped. The wire shrinks nothing.
- **The wire is a reference (ориентир), not a constraint.** If engine
  output and wire diverge later, an ADAPTER is built under that gap —
  and building that adapter is NOT our task. Our scope: the engine of
  this TG channel. Engine | adapter | wire are separate owners.
- The local block is the engine's true output surface; the serialized
  event is a degraded projection of it (marked, never narrowing).
- Acceptance Q18 CLOSED.

## O26 — time-honesty is absolute; hindsight is forbidden even where possible (2026-11-30, Q19)
Owner's ruling:
- The engine emits what the channel says, in the order time delivers
  it, with no attempt to satisfy broker requirements — that surface is
  the ADAPTER's, never the channel engine's.
- The engine never looks into the future. In the LIVE path this is
  physics; in the EXPORT path the full corpus sits on disk and
  hindsight is technically possible — and FORBIDDEN: the export stream
  must stay field-for-field with the live stream (the parity invariant,
  suite-tested since task 013). Any marker requiring future knowledge
  (e.g. «stop to follow» on a placement) is out by construction.
- Q19 closed: later-stop placements (47 deals, 48 events, btc_l_22
  excepted — no placement event) stay unmarked; the count lives in the
  census/tallies. The temporal divergence (broker wants stop-at-entry,
  channel sends stop-later) is adapter territory per O25.
- Why the question arose at all: the export path physically CONTAINS
  the future; Q19 was the guard asking whether hindsight is allowed.
  Answer: no.

## O27 — the mission's endpoint: everything stays in THIS repo (2026-11-30)
Owner's ruling: «в аналиста мы ничего не будем переносить. Всё должно
остаться в готовом виде в этом репо. Это точка в нашей миссии.»
- NO transfer to the Analyst. Product roadmap Phase 9 (prepare reviewed
  Analyst transfer) is VOID.
- The deliverable is the finished engine in this repository: gates
  green, pins byte-stable, tallies honest, oracle complete (O1–O26+),
  live smoke + the owner's final verdict.
- The engine remains the channel's truthful machine — the standalone
  product of this mission.

## O28 — production intake: the MTProto userbot relay (2026-11-30)
Owner's ruling: «этот подход выглядит максимально архитектурно-правильным.»
- The PRODUCTION intake for the real channel is a userbot relay: a
  self-hosted MTProto client (pure Python — Telethon-class, no external
  binaries, same constraint as the OCR stack), subscribed to «Traders
  team by Mozart» as an ordinary subscriber, feeding the engine in
  real time.
- Architecturally it is a THIRD input adapter behind the existing
  SourceObservationProtocol port (export reader, Bot API live, MTProto
  live) — same observation shape, selected at composition; the core
  does not change.
- Gains over the Bot API path: DELETES become observable (a user
  client receives channel-message deletion events — the
  "deletes unobservable" boundary was a Bot API limit, not Telegram's)
  and there is no 24-hour update window.
- When the relay lands, a new oracle ruling will be needed: what a
  DELETED deal message MEANS for the deal (the dated producer handoff
  says deletes are exit signals; the broker's governing model outranks
  it on mechanics — owner's word will settle the semantics).
- Sequencing: the Bot API smoke on the test channel stays FIRST (it
  validates the live seam as built); the MTProto adapter is queued
  after. Forward-unwrapping drops to optional.
- Relay credentials (API_ID/API_HASH + a dedicated account session)
  come from the owner when its task starts; secrets never enter the
  repo.
