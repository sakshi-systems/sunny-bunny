# Plan 002 — text profile backbone (first channel, text only)

Product roadmap Phase 4, first stage. Parses channel text into
channel-independent `InterpretedFact` records — the contract the temporal
engine (Phase 3) will consume. TEXT ONLY: no OCR, no chart reading; levels
that live on the chart image are `price=None, on_chart=True`.
Grammar source: `hermes/NOTES-text-grammar.md` (subagent survey, all 574
texts classified; read it before coding). Executor: musafir on branch
`hermes/task-002-text-profile`; integration: manager.

## Files

- `src/analyst/domain/channel/facts.py` — the contract (stdlib only):

```python
class Side(StrEnum): LONG; SHORT

class FactKind(StrEnum):
    DEAL_ANNOUNCED      # 📌 new deal (market/pending/hedge mode)
    ENTRY_CHANGE        # «поменял отложку», отложка moved
    TP_CHANGE           # тейк moved/added (price may be on chart)
    BREAKEVEN_MOVE      # БУ (stop to averaged entry); negatable
    STOP_SET            # СТ / ГП / «Стоп в БУ» (fixed) — keep kind distinct
    STOP_OUT            # выбил / stopped
    EXIT_PARTIAL        # closed a share / first take closed / откуп
    EXIT_FINAL          # closed all / Well Done / последний тейк
    EXIT_BULK           # closed many deals listed together
    SIZE_OVERRIDE       # «на N СП», share/size directives
    COMMENTARY          # market info, reasoning (no engine action)
    CHANNEL_META        # pinned dictionary, channel housekeeping
    CORRECTION          # explicit correction of an earlier fact

@dataclass(frozen=True)
class Level:
    price: float | None      # None → level lives on the chart
    on_chart: bool           # True when only the image carries it
    role: str                # "entry" | "take" | "stop" | "extra_buy"
    note: str | None = None  # e.g. "голубая линия"

@dataclass(frozen=True)
class InterpretedFact:
    message_id: int
    time: datetime | None    # as read (None for joined continuations)
    continuation: bool       # joined message, time unknown
    deal_id: str | None      # "{TICKER}_{l|s}_{N}" from hashtag or reply chain
    deal_by_reply_only: bool # deal resolved via reply target, no hashtag
    ticker: str | None
    side: Side | None        # from _l_/_s_ or «Хэдж-шорт»
    timeframe: str | None    # "4H" | "1D" | ...
    kind: FactKind
    mode: str | None         # "current" | "pending" | "hedge_short"
    levels: tuple[Level, ...]
    share: float | None      # only when text states it (треть → 1/3)
    share_verbatim: str | None
    size_sp: int | None      # «на N СП»
    negated: bool            # «Без БУ пока», «Стоп в БУ пока что НЕ»
    uncertainty: tuple[str, ...]  # flags, see below
    evidence: tuple[str, ...]     # verbatim substrings from the text
```

Uncertainty flags (closed set, document each): `level_on_chart`,
`ambiguous_ticker`,`negation_scope_unclear`, `bulk_target_unclear`,
`mode_unclear`.

- `src/analyst/ports/profile.py` — `ChannelProfileProtocol` with
  `parse_all(observations: Iterable[SourceObservation]) -> Iterator[InterpretedFact]`.

- `src/analyst/profiles/__init__.py`, `src/analyst/profiles/traders_team.py` —
  `TradersTeamTextProfile` implementing the port. TWO PASSES:
  1. hashtag pass: build `message_id → deal_id` from `#TICKER_{l|s}_{N}`
     (regex `#([A-Za-z0-9]+)_(l|s)_(\d+)`, case-insensitive letters; a
     message may carry several hashtags — each spawns its own facts);
  2. parse pass: per observation, split stacked actions (002 scope: single
     dominant action per message; stacking/negation finesse is task 003),
     classify by the marker table below, resolve `deal_id` (hashtag else
     reply-chain target from the pass-1 map → `deal_by_reply_only=True`),
     emit facts.

- Marker table (002 scope, detection case-insensitive, evidence verbatim):
  - `📌 ... / ...-TF` header → DEAL_ANNOUNCED (+ ticker, timeframe, side if
    hedge; mode from the mode line: `С текущих` → current, `Отложка` →
    pending, `Хэдж-шорт` → hedge_short; optional `на N СП` → size_sp,
    `без тейка` → note); announcement levels → `Level(None, True, role)`.
  - `Отложка` / `поменял отложку` / `лимитк` → ENTRY_CHANGE (price on chart
    unless a decimal is present in text)
  - `тейк` + decimal → TP_CHANGE with price; without decimal → on_chart
  - `БУ` → BREAKEVEN_MOVE; `Стоп в БУ` → STOP_SET(note="fixed at averaged
    entry", per pinned message 9280)
  - `СТ`, `ГП` → STOP_SET (trigger; note the kind)
  - `выбил` → STOP_OUT
  - `закрыл|закрыты|закрываем` + тейк/долю → EXIT_PARTIAL; `всё|все цели|Well
    Done|последний тейк` → EXIT_FINAL; a message listing ≥2 deal tags or
    tickers with close verbs → EXIT_BULK
  - `откуп` → EXIT_PARTIAL (buyback, note)
  - `треть|трети|третью` → share 1/3; `половин` → 1/2; `четверт` → 1/4
    (share_verbatim kept)
  - `хэдж` → side SHORT context marker
  - no engine-action text (market commentary, reasoning after `—` divider)
    → COMMENTARY; pinned dictionary / channel housekeeping → CHANNEL_META;
    «исправил|корректирую» → CORRECTION

- `—` (em-dash divider): content after it is COMMENTARY evidence, never
  reclassifies the action before it.

## Tests (`tests/test_text_profile.py`)

Embed VERBATIM corpus examples from NOTES-text-grammar.md (they are data):
announcement (market + pending + hedge-short multi-deal 8833), отложка
change, тейк with decimal, БУ plain, «Стоп в БУ пока что НЕ» (negated),
Well Done exit, closed-partial with треть, bulk exit listing tags,
reply-chain deal resolution (hashtagless update), joined continuation
(time None, continuation=True), commentary after `—`, channel-meta
pinned message 9280. ~14 tests. Corpus files are NOT test fixtures.

## Constraints

- stdlib only; pyright strict; ruff; no new deps; multi-fact emission only
  where a message carries several deal hashtags (single dominant action
  otherwise — stacking is task 003).
- Never invent prices/times/shares: absent text evidence → None + flag.
- Real-corpus parse (`uv run python -c` over the CLI output) is the
  integrator's check, not a test.

## Deliverable

Branch `hermes/task-002-text-profile` in the shared clone, pushed with the
no-config recipe (`git -c core.sshCommand=... push git@github.com:sakshi-
systems/testlab.git hermes/task-002-text-profile:hermes/task-002-text-profile`).
Report: files, decisions, test list, pytest output.
