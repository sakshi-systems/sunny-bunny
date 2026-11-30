"""Text profile of the «Traders team by Mozart» channel (002→006).

Turns channel text into channel-independent ``InterpretedFact`` records.
Grammar sources: ``hermes/NOTES-text-grammar.md`` (survey) and
``hermes/ORACLE.md`` (owner rulings O1–O17 — authority over every prior
reading). Scope: the 002 backbone, the 003 completions (stacking,
negation semantics, the unprocessed rule), the 004 hardening (residual
action shapes: mixed multi-tag attribution, deal-size reports, deferred
levels on action messages) and the 006 defect layer (nine profile fixes
over the 005-landed facts, folded with O12/O13/O13a).

Two passes (spec 002):
1. hashtag pass — ``#TICKER_{l|s}_{N}`` (case-insensitive) builds the
   message→deal map, the first-seen map (a deal's first message) and the
   ticker deal map (every ticker with a deal somewhere in the stream —
   the O7 pass-1 knowledge for bulk-exit flags);
2. parse pass — announcements, then EVERY action marker of a message:
   stacking (spec 003) — a message emits all its actions, not just the
   dominant one (116 corpus messages carry ≥2). Joined continuations get
   interpolated timestamps (O6) in the same call.

Emission order inside one message (spec 003): announcement facts first
(📌 headers and inline new-deal lines alike), then the action markers in
the order of their first matching line; markers sharing a line follow the
fixed rank exit → TP → stop → breakeven. The «—» divider line still ends
the action zone — tails never reclassify an action and never feed price,
share or size extraction (002).

Readings where the spec/oracle leave room (documented decisions):

- «Стоп в БУ пока что НЕ» and «Без БУ» are instructions per O3: the take
  is made (now, at market) and the stop is NOT moved to breakeven. Both
  emit an exit fact + a STOP_SET stays-fact (``negated=True``, level note
  "no BU move", NOT a breakeven move). When the message carries its own
  exit verb, that verb's fact is the exit — no second exit is spawned.
  Exit-at-market is not a contract slot: it shows as an exit fact without
  levels, the verbatim phrase riding the evidence.
- «без тейка» on an announcement is the deferred-TP state (O3):
  ``Level(None, True, "take", note="tp deferred")`` — announced later,
  not absent forever. On non-announcements it yields no extra fact.
- «выставил 2 равных тейка» (O3: equal 1/2 halves) emits one TP_CHANGE
  fact PER LEVEL — two facts, share 1/2 each (position-relative, O13
  branch 1); no share token is written in the text, so
  ``share_verbatim`` stays None. «разделил/разбил тейк пополам» and
  «разделил на N тейка» (O13a branch 2, 006) emit N TP_CHANGE facts,
  each ``share=1/N``, ``share_verbatim`` «пополам»/the N digits,
  ``share_scope="of_rung"`` (a fraction of the SPLIT TAKE's own share)
  and ``Level(None, True, "take", note="split")`` — the engine performs
  the split substitution on the ladder.
- «первый тейк закрыл вручную» (O9) emits EXIT_PARTIAL (at market; no
  share in text) + a TP-cancellation TP_CHANGE whose level note carries
  the ruling ("tp level cancelled, taken at market").
- Exit verbs are FINITE (006): the verbal noun «закрытия» (9293) and
  3rd-person market prose «закрывается» (9283) are not exits; the
  instrumental «закрытием» (9167) and the bare infinitives «закрывать»/
  «закрыть» keep their 002 phantom readings (recorded gaps — the
  integrator diff pins the messages unchanged). A future/intent word
  («будем|буду|собира…|планир…») before an exit-verb infinitive
  suppresses the exit (9283, the 004 entry guard's mirror).
- Bare-ticker bulk exits pick their tickers from the exit-verb's own
  line and the run of pure list lines after it (006, 9293's prose
  pick-up) — never the whole zone. Bulk exits keep the 002 shapes
  (per-deal hashtag facts, bare-ticker facts).
  ``bulk_target_unclear`` fires ONLY for a bare ticker with no deal
  anywhere in the stream (O7 pass-1); keep-lists no longer add it —
  resolution to the latest open deal per ticker is engine work.
  Single-survivor keep-lists (9025) keep the 002 fallthrough: spec 003
  does not cover them. A «все/всех лонг|шорт» word in the bulk verb
  line stamps ``side`` on the bare-ticker bulk facts (006, 9277 →
  long; 8712's tag facts already carry their side).
- «тейк» (в любой форме) and «ТП» are one token for the TP status/hit
  suppression
  (006): «…ТП актуальны» (9176), «верхний ТП без изменений» (8882) and
  hit verbs («каплю не достало до верхнего ТП», 8947) emit no TP fact;
  a participle («поставленных ранее ТП») is not a set trigger — the
  trigger needs a finite verb («поставил ТП повыше», 9007). A TP-move
  line with an explicit ordinal («Последний ТП», 8948) writes it into
  ``Level.note`` verbatim (lower-cased) — the engine revises that rung.
- Final-vs-partial (006, replaces the «ещё» heuristic): WHAT is closed
  decides the kind — a share naming the remainder itself
  (``all_remainder``: «оставшуюся 1/3», «вторую половину»,
  «последнюю треть») is EXIT_FINAL; a fraction OF the remainder
  (``of_remainder``: «половину остатка») is EXIT_PARTIAL. The scope
  MATCHER is untouched from 005 — only the kind follows the scope.
- Messages the standard dictionary cannot parse (O4) emit ONE
  UNPROCESSED fact with the full text as evidence and no deal
  attribution (no guessing): the reversal buyback «откуп… обратно»
  (O7), hedge-intent prose «захэджируюсь» (O5), out-of-band table
  references («таблица», #table). Recognized commentary stays
  COMMENTARY: a resolved deal's own talk, market talk, and policy
  statements with a negated intent («выходить по СТ я не планирую»).
- «по #neo_l_3 … без фиксаций и без БУ» (8921) is a status line: the
  fixes are explicitly absent, so the O3 take-now reading cannot apply —
  the line yields no actions and the message stays deal commentary.
- The BU family by line shape: «Стоп … в БУ» (words between allowed —
  «Стоп сразу в БУ», «Стоп стоит в БУ») is the fixed-stop statement;
  a motion verb between («стоп перевел в БУ», 9066) is the breakeven
  move; «выбил/вылетела … в БУ» is a stop-out; plain «БУ» elsewhere is
  a breakeven move. O15 adds the position-subject zero exit:
  «вышла/вышло/вышли … в ноль» is a stop-out (the breakeven stop was
  hit) — trader-subject «вышел/закрыл в ноль» and approximate
  «около ноля» stay exits. A stop-out whose evidence states the
  breakeven outcome («в БУ», «в ноль») carries one
  ``Level(None, False, "stop", note="at breakeven")`` — the outcome
  form, never a price.
- O16 (016): ретроспективная рамка — комментарий, не действие. Строка
  не-действия не рождает exit-факта: «тем не менее» / «большая часть …
  закрыта» (итоговый пересказ), «можно (было|будет|бы) …
  закрыть/закрываться» (возможность), закр/откр-глагол с предметом
  «разрыв» (цена закрывает разрыв), будущее возвратное
  «закроется/закроются» (закрывается неделя/день/свеча), слова-
  состояния «"открыто"/"закрыто"» в кавычках, а также творительный
  «закрытием» (продолжение 006-правила про отглагольные существительные).
  Легитимные семьи не тронуты: связанное пассивное эхо «Сделка
  закрыта», «готово», действие автора и предмет позиции (тейк,
  остаток) остаются exit-действиями. Пять несвязанных строк
  не-действия падают в комментарий (fallthrough); строка пересказа
  поверх стоп-аута факта не даёт — доминантное действие уже есть.
- O17 (017): the entry action's shape is the place-half companion
  test. A cancel verb (снял/убрал beside «отложк»/«лимитк», either
  word order) with NO place half — no «по текущ…» market companion
  and no change verb (поменял/вернул/поставил новую/поменяю/
  переставлю/выставил) — is CANCEL-ONLY: ``FactKind.ENTRY_CANCEL``
  (8706/8716/8782/8786/8971, the 8803 tag list, the unbound bulk
  lines 9001/9046). With a market companion the fact STAYS
  ``ENTRY_CHANGE`` with ``mode=None`` — the cancel + market-place
  composite (8908); the resend path NEVER derives ``market``, the
  market-ness lives in the verbatim evidence only. A change verb
  beside «отложк»/«лимитк», or the new-pending intent
  («прикроюсь новыми отложками», 8973), is a pending RE-PLACE:
  ``ENTRY_CHANGE`` with ``mode="pending"`` (a pending order is a
  limit order by definition — the projection derives LIMIT from it).
- Vocabulary kept actionable per O4/CHANNEL-RULES: ГП = БУ →
  BREAKEVEN_MOVE; СЛ → STOP_SET; «на всю малину» → SIZE_OVERRIDE with
  size 1 СП. A size action with NO stated size at all gets
  ``size_sp=1`` (O12, 006: «Сократился в позах», 9015/9118 — NOT
  commentary); a stated size the matcher does not cover («увеличил
  объем добора до 3 СП», 8774) stays None — the recorded gap.
- O18 (018): дефолт размера 1 СП — видимое правило. Анонс сделки
  (``DEAL_ANNOUNCED``) без заявленного размера получает ``size_sp=1`` и
  флаг ``size_source: default``; сайты O12 (9015/9118) несут тот же
  флаг (их размер уже 1). Заявленные размеры флага не несят никогда —
  их источник это дословная цитата. Дробный заявленный размер
  («на 1.5 СП», 8835) полем не владеет по контракту (002): вербатим
  остаётся в evidence, оперативный размер — видимый дефолт 1, как
  леджер и раньше считал его 1.0 молча.
- An announcement's deals are the tags on BARE tag lines only: a tag
  quoted inside a mode line («прошлый #ltc_l_7 выбил…», 9202) is
  context, not an announced deal — the announcement emits one fact.
- An inline new deal (8723: a first-seen bare-line tag + opening
  vocabulary «поставил новую отложку») emits DEAL_ANNOUNCED — emitted
  first, before the message's other actions; the opening line announces
  the deal instead of counting as an ENTRY_CHANGE. «по дневке» is not a
  contract timeframe token — ``timeframe`` stays None there.
- Levels priced from text decimals keep the price; the fact carries
  ``chart_authoritative`` (O8: the chart image is the price authority).
  Exit prices stay in evidence only (002 — no truthful level role).
- Continuation times interpolate LINEARLY between the previous and the
  next block-head timestamps (O6), flagged ``time_interpolated``; a run
  of continuations splits the interval evenly. With no next head the
  previous head's time is kept (still flagged); before any head a
  continuation keeps ``time=None`` — nothing was interpolated, no flag.
- A negated intent («выходить по СТ я не планирую») yields nothing; a
  negated exit verb («шорты пока не закрываю», «которые не откупились»)
  suppresses only the exit category of its line. A тейк that was HIT
  («прошил/ударил в финальный тейк») is the exit event's description,
  not a TP order change. An entry action needs a pending verb beside
  «отложк» (either word order) or an entry verb: «лимитк» state
  mentions and a bare «по текущ…» are not entries.
- Multi-tag messages with one non-bulk action keep 002's first-tag
  attribution; their other actions are emitted alongside (8723).
- Mixed-action multi-tag messages (8803): an exit line that carries a
  tag of its own attributes to THAT tag with the 002 single-deal
  semantics; a pending-cancel line («снял/убрал … лимитк», either word
  order — the «отложк» shapes mirrored) followed by bare tag lines
  cancels each of those deals' pendings — an ENTRY_CHANGE per following
  tag. EXIT_BULK for every own tag stays ONLY for the true bulk shapes:
  a verb line with no tag of its own (8789) or with the tag list on the
  verb line itself (9092). A bare «лимитк» mention without a cancel
  verb stays a non-action (002).
- Future-tense entry verbs (поменяю, переставлю, выставлю beside
  «отложк»/«лимитк») are entry actions — the pending change they name
  (8794); attribution follows the standard rule.
- A deal-size statement on a line without any other action marker
  («на 2 СП», «В сделке 2 СП», «в сделке было 2СП») is a SIZE_REPORT —
  the size the message states, not a directive (that stays
  SIZE_OVERRIDE); the taken amount («+1.5 СП») stays verbatim in the
  evidence, no invented field (9175/9227/9255).
- O14 (014) add-on semantics: a «добор(а) … до N СП» directive line
  parses its target value (8774, the only corpus line of the form —
  «добор» in the line is required, a bare «до N СП» is never read);
  SIZE_OVERRIDE facts carry ``size_semantics`` — ``"increment"``
  (добавка: добер*/добав*/докуп* + «еще/ещё» + «на N СП» in ONE line,
  8779/8804), ``"set_to"`` (the «объем добора до N СП» target form,
  8774) or ``None`` (everything else, SIZE_REPORT included). The field
  is profile→engine data: it is never serialized and never rides an
  event.
- Deferred levels on non-announcements (004, 9166/8779): «без тейка»
  and «без стопа и тейка» set a deferred take/stop level
  (``Level(None, True, …, note="… deferred")``) with NO
  ``level_on_chart`` — the note is the honesty carrier: no level exists
  yet, it is neither on the chart nor set.
- «Готов» joins the strong-final family only in its bare line-initial
  form («Готов ✔️», 8843): mid-sentence «готов» («Готов снова купить»,
  «Долиться готов») is predicate prose, not a finality marker.
- Exit-adjacent info rides the fact's evidence without new fields or
  flags: a remainder-share line («на руках осталась 1/3 позы», 9077)
  joins the exit's evidence (no computed share — the stated one
  stands); a keep-list exception line beside a pending-cancel
  («* Кроме товарки», 9001) joins the entry's evidence.
- O2 share scopes (005): the remainder semantics are matched in the
  same zone the share token came from — «половину остатка» /
  «половину оставшегося» → ``share_scope="of_remainder"`` (the fraction
  applies to what remains); «оставшуюся 1/3», «последнюю треть»,
  «вторую половину» → ``"all_remainder"`` (the fraction names the
  remaining amount itself — consumed is all of it). Any other share
  token → ``"original"`` (plain fraction of the original allocation);
  no share → scope ``None``. O13a adds ``"of_rung"`` — the split
  share is a fraction of the split take's OWN share. The engine must
  not read evidence, so the scope decision lives here, beside the
  token.

009 — the chart-evidence seam (``parse_all(…, chart_reader=…)``):
a reader present, a photo on the message and on-chart levels in the
facts → the photo is read once, and the levels align PER ROLE against
the candidates of the role's color (purple→entry, green→take,
red→stop, cyan→extra_buy; CHANNEL-RULES). Decisions where the spec
leaves room:

- The alignment set is EVERY ``on_chart=True`` level of the message's
  facts — deferred («tp deferred») and negated («no BU move») levels
  included: the grounding's corpus counting (412 messages nominate
  431 on-chart levels: entry 310 / stop 94 / take 25 / extra_buy 2)
  matches exactly this set, and the per-message per-role 1:1 shape is
  stated over it. Text-priced levels never participate — a stated
  price is never refilled from the image (O8 makes the chart the
  authority; overwriting a stated value is a 010 decision, not 009's
  to take silently).
- Counts that disagree with m > 0 (the spec names n == 1, m > 1 —
  8779's two cyan lines against one extra_buy level) NEVER pick: the
  price stays None and the ``chart_ambiguous_candidates`` flag lists
  the candidate prices verbatim after ": ". The same no-pick default
  governs the shapes the spec's enumeration does not name (n > 1
  against m ≠ n).
- O18 (018): зонное семейство («(по|на) (голуб|желт)… лини…» в note
  уровня ИЛИ роль ``extra_buy``) выравнивается по CYAN-кандидатам, а
  не по цвету роли, и КОЛИЧЕСТВО линий графика арбитрирует: при m > n
  уровни семейства факта РАСШИРЯЮТСЯ до одного уровня на кандидат
  (цена заполнена, ``on_chart=True``, role/note сохранены, цены по
  возрастанию), равный сплит заявленного размера едет флагом
  ``chart_zone_split: <per>+<per>`` (только при заявленном размере);
  ``chart_ambiguous_candidates`` для этого класса исчезает. m == n —
  прежнее 1:1 заполнение, m < n — прежний never-pick. ПРОЧИЕ роли
  (take/stop/вход вне семейства) держат правила 009 без изменений —
  график не надёжный источник количества для них (неснятые линии
  8776, таймер-протечки в кандидатах 8763/8792/9111); генерализации
  арбитража количества за пределы семейства нет.
- The alignment outcome notes ride the fact's ``uncertainty`` flags
  (the honesty-note home of this profile — the same place
  ``level_on_chart``/``chart_authoritative`` live), the two listing
  forms carrying their payload after ": ". A level's own ``note``
  (СТ/СЛ tokens, zone verbatims, deferred markers, ordinals) is never
  clobbered: it is load-bearing for ``stop_kind`` and the deferred
  semantics.
- A fully-settled fact drops ``level_on_chart`` (no price lives
  unread on the image any more) and gains ``chart_price``; a
  partially-settled fact keeps both — each flag tells its own level's
  truth. ``chart_authoritative`` is never touched by the enrichment:
  a filled price is image evidence, not text evidence.
- The message's (single) photo is ``photo_paths[0]`` — the corpus
  pairs photos 1:1 (470 observations, exactly one photo each); the
  path travels to the reader exactly as the observation carries it
  (relative to the export root), resolution is the provider's own
  concern. The reading memo is per ``parse_all`` call; a reading's
  image-level ``notes`` ride the port for the provider's doubt and no
  009 rule consumes them (a task-010 wiring decision).
- With ``chart_reader=None`` the default path is byte-identical: the
  enrichment never runs, images are never touched.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Final

from analyst.domain.channel.chart import (
    ChartColor,
    ChartLine,
    ChartReader,
    ChartReading,
)
from analyst.domain.channel.facts import (
    AMBIGUOUS_TICKER,
    BULK_TARGET_UNCLEAR,
    CHART_ALIGNMENT_BY_PRICE_ORDER,
    CHART_AMBIGUOUS_CANDIDATES,
    CHART_AUTHORITATIVE,
    CHART_PRICE,
    CHART_PRICE_UNREADABLE,
    CHART_ZONE_SPLIT,
    LEVEL_ON_CHART,
    MODE_UNCLEAR,
    NO_CHART_CANDIDATE,
    SIZE_SOURCE,
    TIME_INTERPOLATED,
    FactKind,
    InterpretedFact,
    Level,
    Side,
)
from analyst.domain.channel.observation import SourceObservation

# Deal hashtags: #TICKER_{l|s}_{N} (spec 002, case-insensitive letters).
_TAG_RE = re.compile(r"#([A-Za-z0-9]+)_(l|s)_(\d+)", re.IGNORECASE)
_TAG_SEPARATORS_RE = re.compile(r"[|и\s]+")
_PIN_MARKERS = ("📌", "🔶")
_HEADER_TICKER_RE = re.compile(r"📌\s*([A-Za-z0-9]+)\s*/")
_NUMBERED_LINE_RE = re.compile(r"^\d\)\s*([A-Za-z0-9]+)\b")
_TIMEFRAME_RE = re.compile(r"(?<![0-9A-Za-z])(\d+[HDWM])(?![0-9A-Za-z])")
_HEDGE_RE = re.compile(r"хэдж", re.IGNORECASE)
_MODE_LINE_RE = re.compile(r"хэдж|отложк|с\s+текущ", re.IGNORECASE)
_NO_TP_RE = re.compile(r"\bбез\s+(?:стоп\w*\s+и\s+)?тейк\w*", re.IGNORECASE)
# «без стопа …» — the stop is deferred alongside the take (9166, 004).
_NO_STOP_RE = re.compile(r"\bбез\s+стоп\w*", re.IGNORECASE)
# A remainder-share statement («на руках осталась 1/3 позы») —
# exit-adjacent info that rides the exit fact's evidence (004).
_REMAINDER_HAND_RE = re.compile(r"\bна\s+руках\b\s*остал\w*", re.IGNORECASE)
# Deal-size statements (004): «на 2 СП», «В сделке 2 СП», «в сделке было
# 2СП» — the size the message states, not a directive.
_SIZE_REPORT_RE = re.compile(
    r"\b(?:в\s+сделке\s+(?:было\s+)?|на\s+)(\d+(?:\.\d+)?)\s?СП\b",
    re.IGNORECASE,
)
_ZONE_LINE_RE = re.compile(
    r"(?:по|на)\s+(?:голуб\w+|желт\w+)\s+лини\w*", re.IGNORECASE
)
_SIZE_SP_RE = re.compile(r"\bна\s+(\d+(?:\.\d+)?)\s?СП\b", re.IGNORECASE)
# O14 (014): «добор(а) … до N СП» — объём добора, заданный целью (8774,
# единственная строка корпуса с этой формой). «добор» в строке обязателен —
# голое «до N СП» не обобщается (в корпусе его нет, мера неизмерима).
_ADDON_TARGET_RE = re.compile(
    r"\bдобор(?:а)?\b[^\n]*\bдо\s+(\d+(?:\.\d+)?)\s?СП\b", re.IGNORECASE
)
# Форма «…объем добора до N СП» — цель объёма добора (set_to).
_ADDON_SET_TO_RE = re.compile(
    r"\bобъем\s+добор(?:а)?\b[^\n]*\bдо\s+(\d+(?:\.\d+)?)\s?СП\b", re.IGNORECASE
)
# Глаголы добора (O14): добер*/добав*/докуп* — признак добавки к позиции.
_ADDON_VERB_RE = re.compile(r"\b(?:добер\w*|добав\w*|докуп\w*)\b", re.IGNORECASE)
# «еще/ещё» — добавка всегда «сверх» уже набранного.
_ADDON_AGAIN_RE = re.compile(r"\bещ[её]\b", re.IGNORECASE)
_CORRECTION_RE = re.compile(
    r"\b(?:исправил\w*|корректиро\w*|извиняюсь)\b", re.IGNORECASE
)
# «выбил/вылетела … в БУ» — the stop took the position out (E11 family).
_STOP_OUT_RE = re.compile(r"\b(?:выбил\w*|вылетел\w*)\b", re.IGNORECASE)
# O15: «вышла/вышло/вышли … в ноль» — the POSITION itself left at
# breakeven (the stop was hit; zero loss). Position-subject forms only:
# the trader-subject «вышел/закрыл в ноль» (masculine, the trader acted)
# and the approximate «около ноля» (genitive «ноля», not accusative
# «ноль») never match — they stay exits.
_BREAKEVEN_POS_SUBJ_RE = re.compile(
    r"\b(?:вышла|вышло|вышли)\b[^\n]{0,30}?\bв\s+ноль\b", re.IGNORECASE
)
# «в БУ» as the stop-out's OUTCOME form (the выбил/вылетел family) —
# the preposition form only, not any bare «БУ» mention.
_BU_OUTCOME_RE = re.compile(r"\bв\s+бу\b", re.IGNORECASE)
# A negated exit verb («шорты пока не закрываю», «которые не откупились»)
# is not an exit action — it suppresses the exit category of its line.
_NEG_EXIT_RE = re.compile(r"\bне\s+(?:закр\w+|откуп\w*)\b", re.IGNORECASE)
_NEG_INTENT_RE = re.compile(
    r"\bне\s+(?:планир\w+|собира\w+|намерен\w*)\b", re.IGNORECASE
)
_NO_FIX_RE = re.compile(r"\bбез\s+фиксаци\w*", re.IGNORECASE)
# Finite exit verbs (006 fix 1): verbal nouns («закрытия», 9293) and
# 3rd-person market prose («закрывается», 9283) are not exits — the
# negative lookahead subtracts the nominal forms and the reflexive
# 3rd-person present from the «закры» family; O16 (016) adds the
# instrumental «закрытием» («с ранним закрытием» — the verbal noun,
# never an action; «открытием» never matched the family at all). The
# infinitives («закрывать», «закрыть», «откупать») still match — a
# future/intent word before one suppresses it (fix 2, _future_exit);
# the O16 line guards below (_NON_ACTION_EXIT_LINE_RES) carry the rest
# of the non-action frames.
_EXIT_VERB_RE = re.compile(
    r"\bзакры(?!(?:ти[еяию]\b|тием\b|вается\b|ваются\b))\w+"
    r"|\b(?:зафиксировал\w*|зафиксиру\w*|вышел\w*|вышла\w*|выхож\w*|откуп\w*)\b",
    re.IGNORECASE,
)
# 006 fix 2: a future/intent word before an exit-verb INFINITIVE makes
# the line intent, not an exit (9283 «мы будем откупать»).
_FUTURE_INTENT_RE = re.compile(
    r"\b(?:будем|буду|собира\w*|планир\w*)\b", re.IGNORECASE
)
_EXIT_INFINITIVE_RE = re.compile(
    r"\b(?:закрывать\w*|закрыть\w*|откупать\w*|выкупать\w*|выходить\w*)\b",
    re.IGNORECASE,
)
# Strong-final vocabulary. The bare «Готов» matches only line-initial
# (004): mid-sentence «готов» («Готов снова купить», «Долиться готов»)
# is predicate prose, not a finality marker.
_STRONG_FINAL_RE = re.compile(
    r"Well\s+Done|Готово|Сделка\s+закрыта|^\W*Готов\b",
    re.IGNORECASE,
)
# O16 (016): не-действие не рождает exit-факта — негативные стражи по
# измеренным грамматикам, на строку целиком (действие — автор-деятель
# либо связанное пассивное эхо «Сделка закрыта»; остальное — пересказ,
# возможность, чужой предмет или состояние):
# - уступительно-ретроспективная рамка («тем не менее», «большая
#   часть … закрыта») — итоговый пересказ сделки, не действие;
# - модально-условное «можно (было|будет|бы) … закрыть/закрываться» —
#   возможность, не закрытие («готово» рядом всё равно несёт факт);
# - предмет «разрыв» при закр/откр-глаголе — цена закрывает разрыв,
#   не позицию (тейк/остаток — предмет позиции, остаётся действием);
# - будущее возвратное «закроется/закроются» — закрывается
#   неделя/день/свеча, не позиция;
# - слова-состояния «"открыто"/"закрыто"» в кавычках — состояние
#   пролива, не позиция.
_NON_ACTION_EXIT_LINE_RES = (
    re.compile(r"\bтем\s+не\s+менее\b", re.IGNORECASE),
    re.compile(r"\bб[оо]льш\w*\s+часть\b[^.\n]{0,80}\bзакрыт\w*", re.IGNORECASE),
    re.compile(
        r"\bможно\b[^.\n]{0,60}?\b(?:закрыть|закрываться)\b", re.IGNORECASE
    ),
    re.compile(r"\b(?:закр|откр)\w+\b[^.\n]{0,40}?\bразрыв\w*", re.IGNORECASE),
    re.compile(r"\bзакроет\w*\b", re.IGNORECASE),
    re.compile(r"[\"«']\s*(?:открыто|закрыто)\s*[\"»']", re.IGNORECASE),
)
# 006 fix 5 replaced the «ещё» weak-final heuristic: WHAT is closed now
# decides the kind (the remainder rule in _exit_action) — a share-less
# line keeps the strong/weak-final family by falling to EXIT_FINAL.
_TP_INDEX_RE = re.compile(r"\b(?:первый|второй)\s+тейк\w*", re.IGNORECASE)
# Any stated size token («на 2 СП», «до 3 СП», «на 1.5 СП») — its presence
# blocks the O12 default (a stated-but-unmatched size stays None).
_ANY_SIZE_TEXT_RE = re.compile(r"\b\d+(?:\.\d+)?\s?СП\b", re.IGNORECASE)
_SHARE_WORD_RE = re.compile(r"\b(?:трет[ьиь]\w*|половин\w*|четверт\w*)\b")
_SHARE_FRACTION_RE = re.compile(r"\b(\d+)\s*/\s*(\d+)\b")
_SHARE_PERCENT_RE = re.compile(r"\b(\d+(?:\.\d+)?)\s?%\s*поз", re.IGNORECASE)
# O2 share scopes (005): the remainder semantics live in the line, beside
# the share token. ``of_remainder`` — the share token itself followed by
# a remainder word («половину остатка», «половину оставшегося»);
# ``all_remainder`` — a remainder-designating word immediately before the
# share token («оставшуюся 1/3», «последнюю треть», «вторую половину»).
_SHARE_TOKEN = r"\b(?:трет[ьиь]\w*|половин\w*|четверт\w*|\d+\s*/\s*\d+)"
_OF_REMAINDER_RE = re.compile(
    rf"{_SHARE_TOKEN}\s+(?:остат\w*|оставш\w*)", re.IGNORECASE
)
_ALL_REMAINDER_RE = re.compile(
    r"\b(?:оставшую\w*|оставший\w*|последн\w*|втор\w*)\s+"
    rf"{_SHARE_TOKEN}",
    re.IGNORECASE,
)
_TP_TOKEN_RE = re.compile(r"\bтейк\w*|\bТП\b", re.IGNORECASE)
# «Стоп … в БУ» with words between («Стоп сразу в БУ», «Стоп стоит в БУ»)
# is still the fixed-stop statement; a motion verb between («стоп
# перевел в БУ», 9066) is the breakeven move itself.
_STOP_IN_BU_RE = re.compile(r"\bстоп\w*[^\n]{0,25}?\bв\s+бу\b", re.IGNORECASE)
_BU_MOTION_RE = re.compile(
    r"\b(?:перевед\w*|перевод\w*|переве\w*|передвин\w*|перетащ\w*)\b",
    re.IGNORECASE,
)
_NEG_STOP_IN_BU_RE = re.compile(
    r"стоп\s+в\s+бу\b[^\n]{0,30}?\bне\b", re.IGNORECASE
)
_NO_BU_RE = re.compile(r"\bбез\s+бу\b", re.IGNORECASE)
_BU_RE = re.compile(r"(?<!до\s)\bбу\b", re.IGNORECASE)
_CT_RE = re.compile(r"\bСТ\b", re.IGNORECASE)
_SL_RE = re.compile(r"\bСЛ\b", re.IGNORECASE)
_GP_RE = re.compile(r"\bГП\b", re.IGNORECASE)
_MALINA_RE = re.compile(r"\bна\s+всю\s+малину\b", re.IGNORECASE)
_SIZE_ACTION_RE = re.compile(
    r"\b(?:добор\w*|добер\w*|добавл\w*|докуп\w*|увелич\w*\s+объем\w*|"
    r"сократ\w*)\b",
    re.IGNORECASE,
)
# An entry action needs a pending verb next to «отложк»/«лимитк» (either
# word order: «снял … отложку» / «отложку … снял»; future forms поменяю,
# переставлю, выставлю — 004) or an entry verb: colloquial «лимитки»
# state mentions and a bare «по текущ…» (9286 market talk, 8741 exit
# prices) are not entries.
_ENTRY_ACTION_RE = re.compile(
    r"(?:(?:поменял\w*|поменяю|переставлю|выставлю|снял\w*|убрал\w*|вернул\w*|поставил\w*)\s[^\n]{0,60}?(?:отложк\w*|лимитк\w*)"
    r"|(?:отложк\w*|лимитк\w*)[^\n]{0,60}?(?:поменяю|переставлю|выставлю|снял\w*|убрал\w*|поставил\w*|вернул\w*))"
    r"|нов\w*\s+отложк\w*"
    r"|\bактивир\w*"
    r"|\b(?:зашел|вошел|захожу|вхожу)\b",
    re.IGNORECASE,
)
# A pending CANCEL (снял/убрал beside «отложк»/«лимитк»): the verb whose
# following tag lines each name a cancelled pending (8803, 004).
_PENDING_CANCEL_RE = re.compile(
    r"(?:(?:снял\w*|убрал\w*)\s[^\n]{0,60}?(?:отложк\w*|лимитк\w*)"
    r"|(?:отложк\w*|лимитк\w*)[^\n]{0,60}?(?:снял\w*|убрал\w*))",
    re.IGNORECASE,
)
# O17 (017): a pending RE-PLACE — the change verbs beside «отложк»/
# «лимитк» (either word order; «поменял/вернул/поставил новую/
# поменяю/переставлю/выставил»): the action's place half is a pending.
_PENDING_CHANGE_RE = re.compile(
    r"(?:(?:поменял\w*|поменяю|переставлю|выставлю|выставил\w*|вернул\w*|поставил\w*)"
    r"\s[^\n]{0,60}?(?:отложк\w*|лимитк\w*)"
    r"|(?:отложк\w*|лимитк\w*)[^\n]{0,60}?"
    r"(?:поменял\w*|поменяю|переставлю|выставлю|выставил\w*|вернул\w*|поставил\w*))",
    re.IGNORECASE,
)
# O17 (017): the market companion («по текущ…» / «с текущ…») — the
# place half is a MARKET entry («убрал отложку, вошел по текущим»); a
# pending cannot wait, so this is never a pending re-place.
_MARKET_COMPANION_RE = re.compile(r"\b(?:по|с)\s+текущ\w*", re.IGNORECASE)
# O17 (017): the new-pending intent («…прикроюсь новыми отложками») —
# the place half announces fresh pendings (8973).
_NEW_PENDING_RE = re.compile(r"нов\w*\s+отложк\w*", re.IGNORECASE)
# Inline new-deal vocabulary: a first-seen bare tag line beside it opens
# a deal (8723) instead of changing an old one.
_OPENING_RE = re.compile(
    r"\b(?:поставил\w*\s+нов\w*\s+отложк\w*|нов\w*\s+отложк\w*|открыл\w*)\b",
    re.IGNORECASE,
)
_EQUAL_TP_RE = re.compile(
    r"\bвыставил\w*\s+(\d+)\s+равн\w*\s+тейк\w*", re.IGNORECASE
)
# O13a split vocabulary: «разделил/разбил/поделил тейк пополам» and
# «разделил на N тейка» reshape ONE already-set take into N new ones,
# each 1/N of the split take's own share (rung-relative).
_SPLIT_IN_HALF_RE = re.compile(
    r"\b(?:разделил\w*|разбил\w*|поделил\w*)\b[^\n]{0,30}?\b(?:тейк\w*|ТП\b)"
    r"[^\n]{0,20}?\bпополам\b",
    re.IGNORECASE,
)
_SPLIT_IN_N_RE = re.compile(
    r"\b(?:разделил\w*|разбил\w*|поделил\w*)\b[^\n]{0,20}?\bна\s+(\d+)\s+тейк\w*",
    re.IGNORECASE,
)
# 006 fix 8: the which-TP ordinal («Последний ТП», «верхний ТП») rides
# the level's note verbatim (lower-cased) — the engine revises that
# rung only.
_TP_ORDINAL_RE = re.compile(
    r"\b(последн\w*|верхн\w*)\s+(?:тейк\w*|ТП\b)", re.IGNORECASE
)
# 006 fix 9: «все/всех лонг\w*|шорт\w*» in the bulk verb line stamps
# the side on that message's bulk facts (9277 → long).
_BULK_SIDE_RE = re.compile(
    r"\b(?:все|всех)\b[^\n]{0,30}?\b(лонг\w*|шорт\w*)\b", re.IGNORECASE
)
_MANUAL_TP_CLOSE_RE = re.compile(r"\bтейк\w*\s+закр\w+\s+вручную", re.IGNORECASE)
# A take that was HIT («прошил/ударил/зацепил финальный тейк») is the
# exit event's description; «…тейк/ТП актуальны» and «…без изменений»
# are status statements; a participle («поставленных ранее ТП», 9176)
# is not a set trigger — neither is a TP order change. «тейк\w*» and
# «ТП» are the same token (006 fix 4).
_TP_HIT_RE = re.compile(
    r"\b(?:прошил\w*|ударил\w*|достал\w*|взял\w*|пробил\w*|зацеп\w*)\b"
    r"[^\n]{0,30}?\b(?:тейк\w*|ТП\b)"
    r"|\b(?:тейк\w*|ТП\b)[^\n]{0,30}?\b(?:актуальн\w*|без\s+изменений)"
    r"|\bпоставленн\w*[^\n]{0,30}?\b(?:тейк\w*|ТП\b)",
    re.IGNORECASE,
)
_BUYBACK_REVERSAL_RE = re.compile(
    r"\bоткуп\w*\b[^\n]{0,80}?\bобратно\b", re.IGNORECASE
)
_HEDGE_INTENT_RE = re.compile(r"(?:за)?хэджир\w*", re.IGNORECASE)
_TABLE_RE = re.compile(r"#table\b|\bтаблиц\w*", re.IGNORECASE)
_KEEP_LIST_RE = re.compile(r"\bкроме\b|оставл\w*\s+только", re.IGNORECASE)
_BARE_TICKER_RE = re.compile(r"\b([A-Z]{2,10})\b")
# 006 fix 3: a pure bare-ticker list line («BTC, ETH, BNB» / «и AVAX») —
# the only lines allowed to feed the bare-ticker pickup after the verb
# line itself.
_BARE_LIST_LINE_RE = re.compile(r"^[\sA-Z0-9,и:|/*&+—–.-]*$")
_DIVIDER_LINES = frozenset({"—", "–"})
# Module-private sentinel: «take the message's resolved deal» in _fact.
_UNSET = "\x00message-deal"

# Price tokens, in priority order: $-suffixed («97000$»), bare decimals
# («0.0197»), or a preposition plus a 2+ digit integer («на 86230»).
_PRICE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?P<num>\d+(?:\.\d+)?)\$"),
    re.compile(r"(?P<num>\d+\.\d+)"),
    re.compile(r"(?:\b(?:по|на|от)\s*|~\s*)(?P<num>\d{2,})(?![HDWM%])"),
)

# Same-line emission rank for action categories (spec 003: markers found
# in text order; a shared line follows the survey §3 class precedence —
# stop-out → exit → entry → size → TP → stops → breakeven).
_CATEGORY_RANK: dict[str, int] = {
    "stop_out": 0,
    "exit": 1,
    "entry": 2,
    "size": 3,
    "malina": 3,
    "size_report": 3,
    "equal_tp": 4,
    "tp": 4,
    "tp_deferred": 4,
    "split": 4,
    "stop_stays": 5,
    "stop_in_bu": 6,
    "breakeven": 7,
    "guaranteed_profit": 7,
    "trigger_stop": 8,
    "stop_loss": 8,
    "stop_deferred": 8,
}


def _action_zone(text: str) -> str:
    """Text before the first ``—`` divider line; after it is commentary."""
    lines = text.split("\n")
    for index, line in enumerate(lines):
        if line.strip() in _DIVIDER_LINES:
            return "\n".join(lines[:index])
    return text


def _stripped_lines(zone: str) -> tuple[str, ...]:
    return tuple(line.strip() for line in zone.split("\n") if line.strip())


def _marker_lines(
    lines: tuple[str, ...], *patterns: re.Pattern[str]
) -> tuple[str, ...]:
    """Verbatim lines carrying any of the markers, in text order."""
    return tuple(
        line
        for line in lines
        if any(pattern.search(line) for pattern in patterns)
    )


def _deal_ticker(deal_id: str) -> str:
    return deal_id.partition("_")[0]


def _deal_side(deal_id: str) -> Side:
    tail = deal_id.partition("_")[2]
    return Side.SHORT if tail.startswith("s_") else Side.LONG


def _first_timeframe(zone: str) -> str | None:
    match = _TIMEFRAME_RE.search(zone)
    return match.group(1) if match else None


def _first_price(zone: str) -> float | None:
    best: tuple[int, int, float] | None = None
    for order, pattern in enumerate(_PRICE_PATTERNS):
        match = pattern.search(zone)
        if match is None:
            continue
        key = (match.start(), order)
        if best is None or key < (best[0], best[1]):
            best = (match.start(), order, float(match.group("num")))
    return best[2] if best is not None else None


def _size_sp(zone: str) -> int | None:
    """«на N СП» — fractional sizes do not fit the int field (stay None)."""
    match = _SIZE_SP_RE.search(zone)
    if match is None:
        return None
    value = float(match.group(1))
    return int(value) if value.is_integer() else None


def _addon_target_sp(zone: str) -> int | None:
    """«добор(а) … до N СП» — цель объёма добора (O14, 8774).

    Только в строке с существительным «добор»: голое «до N СП» в корпусе
    не встречается и не разбирается (узкое правило спеки 014).
    """
    match = _ADDON_TARGET_RE.search(zone)
    if match is None:
        return None
    value = float(match.group(1))
    return int(value) if value.is_integer() else None


def _addon_semantics(zone: str) -> str | None:
    """Разметка смысла строки размера (O14): increment / set_to / None.

    ``"increment"`` — строка-добавка: глагол добора (добер*/добав*/
    докуп*) вместе с «еще/ещё» и «на N СП» в ОДНОЙ строке зоны
    (8779 «добавлюсь еще на 2 СП», 8804 «доберу … еще на 3 СП»).
    ``"set_to"`` — форма «…объем добора до N СП» (8774). Всё прочее —
    ``None`` (строки SIZE_REPORT и добавочного глагола не несут).
    """
    for line in zone.split("\n"):
        if (
            _ADDON_VERB_RE.search(line) is not None
            and _ADDON_AGAIN_RE.search(line) is not None
            and _SIZE_SP_RE.search(line) is not None
        ):
            return "increment"
    if _ADDON_SET_TO_RE.search(zone) is not None:
        return "set_to"
    return None


def _size_report_sp(text: str) -> int | None:
    """Stated deal size (004); fractional sizes stay None (verbatim only)."""
    match = _SIZE_REPORT_RE.search(text)
    if match is None:
        return None
    value = float(match.group(1))
    return int(value) if value.is_integer() else None


def _numbered_sizes(lines: tuple[str, ...]) -> dict[str, tuple[int | None, str]]:
    """Map lower-case tag ticker -> (size, line) from «N) TICKER - …» lines."""
    result: dict[str, tuple[int | None, str]] = {}
    for line in lines:
        header_match = _NUMBERED_LINE_RE.match(line)
        if header_match is None:
            continue
        ticker = header_match.group(1).lower()
        if ticker not in result:
            result[ticker] = (_size_sp(line), line)
    return result


def _share(zone: str) -> tuple[float, str] | None:
    """Share of the position as (fraction, verbatim token), text-stated only."""
    word = _SHARE_WORD_RE.search(zone)
    if word is not None:
        token = word.group(0)
        lowered = token.lower()
        if lowered.startswith("трет"):
            return 1 / 3, token
        if lowered.startswith("половин"):
            return 1 / 2, token
        return 1 / 4, token
    fraction = _SHARE_FRACTION_RE.search(zone)
    if fraction is not None:
        value = int(fraction.group(1)) / int(fraction.group(2))
        return value, fraction.group(0)
    percent = _SHARE_PERCENT_RE.search(zone)
    if percent is not None:
        return float(percent.group(1)) / 100, percent.group(1) + "%"
    return None


def _share_scope(zone: str) -> str | None:
    """O2 remainder semantics of the share token in this zone (005).

    ``"of_remainder"`` («половину остатка») / ``"all_remainder"``
    («оставшуюся 1/3», «последнюю треть», «вторую половину»); ``None``
    when no remainder pattern sits beside the share token (the plain
    original-allocation fraction). Called on the same text the share was
    extracted from.
    """
    if _OF_REMAINDER_RE.search(zone) is not None:
        return "of_remainder"
    if _ALL_REMAINDER_RE.search(zone) is not None:
        return "all_remainder"
    return None


def _tp_marker(text: str) -> re.Match[str] | None:
    """A тейк/ТП mention that is not a TP negation («без … тейка»)."""
    for match in _TP_TOKEN_RE.finditer(text):
        before = text[max(0, match.start() - 25) : match.start()]
        if re.search(r"\bбез\s[\w\s]{0,20}$", before, re.IGNORECASE):
            continue
        return match
    return None


def _exit_marker(line: str) -> bool:
    """A live exit marker on the line (006 fixes 1 + 2, O16 guards).

    The exit-verb family matches finite forms AND infinitives; an
    infinitive preceded by a future/intent word («будем|буду|собира…|
    планир…», 9283 «мы будем откупать») is intent, not an exit — the
    004 entry guard's mirror. Strong-final markers always count. O16
    (016): a non-action line (retrospective frame, modal possibility,
    a gap object, a future week, quoted state words) never carries a
    live marker — no exit fact is born from it.
    """
    if any(
        pattern.search(line) is not None for pattern in _NON_ACTION_EXIT_LINE_RES
    ):
        return False
    if _STRONG_FINAL_RE.search(line) is not None:
        return True
    for match in _EXIT_VERB_RE.finditer(line):
        if _EXIT_INFINITIVE_RE.fullmatch(match.group(0)) is not None:
            if _FUTURE_INTENT_RE.search(line[: match.start()]) is not None:
                continue
        return True
    return False


def _bulk_side(text: str) -> Side | None:
    """Side word of the bulk verb line («все оставшиеся лонги»)."""
    match = _BULK_SIDE_RE.search(text)
    if match is None:
        return None
    return Side.SHORT if match.group(1).lower().startswith("шорт") else Side.LONG


def _bare_tickers(zone: str) -> tuple[str, ...]:
    """Upper-case standalone tokens (bulk exits by bare ticker names)."""
    return tuple(
        token
        for token in _BARE_TICKER_RE.findall(zone)
        if not _TAG_RE.search(token)
    )


def _bare_tag_line_tags(lines: tuple[str, ...]) -> tuple[str, ...]:
    """Tags of lines that consist of tags and separators only, in order.

    The announcement tag line (``#tag``, ``#a | #b``, ``#a и #b``); a tag
    quoted inside prose («прошлый #ltc_l_7 выбил…») is context, not a deal
    of this message's announcement.
    """
    result: list[str] = []
    for line in lines:
        if _TAG_RE.search(line) is None:
            continue
        rest = _TAG_SEPARATORS_RE.sub("", _TAG_RE.sub(" ", line))
        if not rest:
            found = _TAG_RE.finditer(line)
            result.extend(match.group(0)[1:].lower() for match in found)
    return tuple(result)


def _line_categories(line: str) -> tuple[str, ...]:
    """Action categories a single action-zone line carries, rank-ordered.

    Coexistence rules (corpus-driven): a stop-out line owns its «в БУ»;
    an exit line owns its «тейк» mentions (no TP fact for «закрыл финальный
    тейк») but coexists with the BU family («закрыл половину, стоп в БУ»);
    «выбил» returns alone. Guards: a negated intent («не планирую») kills
    the policy line; a negated exit verb («не закрываю», «не откупились»)
    suppresses only the exit; a no-fixes status («без фиксаций и без БУ»)
    suppresses only the BU family.
    """
    if _NEG_INTENT_RE.search(line):
        # Policy statement («выходить по СТ я не планирую»): no actions.
        return ()
    if _STOP_OUT_RE.search(line):
        return ("stop_out",)
    if _BREAKEVEN_POS_SUBJ_RE.search(line):
        # O15: «вышла … в ноль» — the position exited itself at the
        # breakeven stop; not a market exit (the exit-verb matcher
        # «вышла\w*» below never fires for this line).
        return ("stop_out",)
    categories: list[str] = []
    exit_line = (
        _NEG_EXIT_RE.search(line) is None and _exit_marker(line)
    )
    if exit_line:
        categories.append("exit")
    if _NO_FIX_RE.search(line) is None:
        if _NEG_STOP_IN_BU_RE.search(line) or _NO_BU_RE.search(line):
            categories.append("stop_stays")
        elif _STOP_IN_BU_RE.search(line):
            if _BU_MOTION_RE.search(line):
                categories.append("breakeven")
            else:
                categories.append("stop_in_bu")
        elif not exit_line and _BU_RE.search(line):
            categories.append("breakeven")
    if not exit_line and _TP_HIT_RE.search(line) is None:
        if (
            _SPLIT_IN_HALF_RE.search(line) is not None
            or _SPLIT_IN_N_RE.search(line) is not None
        ):
            categories.append("split")
        elif _EQUAL_TP_RE.search(line) is not None:
            categories.append("equal_tp")
        elif _tp_marker(line) is not None:
            categories.append("tp")
    if _NO_TP_RE.search(line) is not None:
        # O3/004: «без тейка» (also «без стопа и тейка») — the level is
        # deferred, not absent; on action messages it is its own fact.
        categories.append("tp_deferred")
    if _NO_STOP_RE.search(line) is not None:
        categories.append("stop_deferred")
    if _CT_RE.search(line):
        categories.append("trigger_stop")
    if _SL_RE.search(line):
        categories.append("stop_loss")
    if _GP_RE.search(line):
        categories.append("guaranteed_profit")
    if _MALINA_RE.search(line):
        categories.append("malina")
    if _ENTRY_ACTION_RE.search(line):
        categories.append("entry")
    if _SIZE_ACTION_RE.search(line):
        categories.append("size")
    if not categories and _SIZE_REPORT_RE.search(line) is not None:
        # 004: a clean line carrying only a size statement reports the
        # deal's size — a directive verb would have made it "size".
        return ("size_report",)
    return tuple(categories)


def _entry_action_shape(action_text: str) -> tuple[FactKind, str | None]:
    """O17 (017): the entry action's ``(kind, mode)`` — the place-half
    companion test.

    A cancel verb (снял/убрал beside «отложк»/«лимитк», either word
    order) is CANCEL-ONLY exactly when the action carries NO place
    half: no «по текущ…» market companion and no change verb
    (поменял/вернул/поставил новую/поменяю/переставлю/выставил) —
    FactKind.ENTRY_CANCEL, no mode. Otherwise the fact stays
    ENTRY_CHANGE: mode ``pending`` iff the place half is a pending (a
    change verb beside «отложк»/«лимитк», or the new-pending intent)
    with NO market companion — a market-companion resend keeps
    ``None``: the resend path NEVER derives ``market`` (the ruling's
    «keep null», enforced structurally; the market-ness lives in the
    verbatim evidence lines only).
    """
    market = _MARKET_COMPANION_RE.search(action_text) is not None
    change = _PENDING_CHANGE_RE.search(action_text) is not None
    if _PENDING_CANCEL_RE.search(action_text) and not market and not change:
        return FactKind.ENTRY_CANCEL, None
    pending_place = (change or _NEW_PENDING_RE.search(action_text)) and not market
    return FactKind.ENTRY_CHANGE, "pending" if pending_place else None


# 009: the channel's color nomination (CHANNEL-RULES) — a role's
# candidates are the lines of its color. The FACT's role wins over
# color when they disagree: color nominates candidates, the message
# settles meaning (a cyan line never fills a take level).
_ROLE_COLOR: Final[dict[str, ChartColor]] = {
    "entry": ChartColor.PURPLE,
    "take": ChartColor.GREEN,
    "stop": ChartColor.RED,
    "extra_buy": ChartColor.CYAN,
}

# O18 (018): видимый дефолт размера — значение флага, которым профиль
# помечает факт с размером, который сообщение НЕ заявляло (1 СП; дефолт
# O12 стал общим правилом — инъекция с явным источником, не догадка).
_SIZE_SOURCE_DEFAULT: Final = f"{SIZE_SOURCE}: default"


def _is_zone_family_level(level: Level) -> bool:
    """O18 (018): уровень зонного семейства — note «(по|на) (голуб|желт)…
    лини…» или роль ``extra_buy``; выравнивается по CYAN-кандидатам."""
    if level.role == "extra_buy":
        return True
    return (
        level.note is not None and _ZONE_LINE_RE.search(level.note) is not None
    )


def _candidate_price_text(line: ChartLine) -> str:
    """A candidate's price in its verbatim form, for listing notes."""
    if line.price_text is not None:
        return line.price_text
    if line.price is not None:
        return repr(line.price)
    return "unreadable"


def _price_sort_key(price: float | None) -> tuple[bool, float]:
    """Ascending-price sort key; an unreadable (None) price sorts last."""
    return (price is None, price if price is not None else 0.0)


@dataclass(frozen=True)
class _Message:
    """Per-message parse context shared by the classifier branches."""

    observation: SourceObservation
    zone: str
    lines: tuple[str, ...]
    own: tuple[str, ...]
    deal: str | None
    deal_by_reply: bool
    time: datetime | None
    interpolated: bool


class TradersTeamTextProfile:
    """Channel text profile for «Traders team by Mozart» (002→006, 009 seam)."""

    def parse_all(
        self,
        observations: Iterable[SourceObservation],
        chart_reader: ChartReader | None = None,
    ) -> Iterator[InterpretedFact]:
        observation_list = list(observations)
        tags: dict[int, tuple[str, ...]] = {}
        by_id: dict[int, SourceObservation] = {}
        first_seen: dict[str, int] = {}
        for observation in observation_list:
            by_id[observation.message_id] = observation
            text = observation.text
            if text:
                found = tuple(
                    match.group(0)[1:].lower() for match in _TAG_RE.finditer(text)
                )
                if found:
                    tags[observation.message_id] = found
                    for deal in found:
                        first_seen.setdefault(deal, observation.message_id)
        interpolated = self._interpolated_times(observation_list)
        deal_map = {
            _deal_ticker(deal) for deals in tags.values() for deal in deals
        }
        # 009: the photo-reading memo lives per parse_all call — the
        # same image path is read at most once; nothing persists
        # between calls (no stored readings).
        readings: dict[str, ChartReading] = {}
        for observation in observation_list:
            if not observation.text:
                continue
            facts = tuple(
                self._parse_message(
                    observation, tags, by_id, first_seen, interpolated, deal_map
                )
            )
            if chart_reader is None:
                # The default path: facts byte-identical, images never
                # touched (the regression contract).
                yield from facts
                continue
            yield from self._align_chart_evidence(
                observation, facts, chart_reader, readings
            )

    def _align_chart_evidence(
        self,
        observation: SourceObservation,
        facts: tuple[InterpretedFact, ...],
        reader: ChartReader,
        readings: dict[str, ChartReading],
    ) -> tuple[InterpretedFact, ...]:
        """009 Part B: fill on-chart level prices from image evidence.

        Runs only when the message has a photo AND its facts nominate
        on-chart levels (any level with ``on_chart=True`` — the corpus
        counting the grounding uses). The message's (single) photo is
        read once, then the levels align PER ROLE against the
        candidates of the role's color; a role nobody nominated never
        reads, a color nobody nominated never fills. O18 (018): уровни
        зонного семейства выведены из цветовых групп — их арбитраж
        отдельный (``_align_zone_family``).
        """
        if not observation.photo_paths:
            return facts
        spots: dict[str, list[tuple[int, int]]] = {}
        # O18 (018): уровни зонного семейства выходят из цветовых групп
        # ролей — они выравниваются по CYAN-кандидатам (зона голубого
        # блока), количество линий арбитрирует.
        zone_spots: list[tuple[int, int]] = []
        for fact_index, fact in enumerate(facts):
            for level_index, level in enumerate(fact.levels):
                if level.on_chart and level.price is None:
                    if _is_zone_family_level(level):
                        zone_spots.append((fact_index, level_index))
                    else:
                        spots.setdefault(level.role, []).append(
                            (fact_index, level_index)
                        )
        if not spots and not zone_spots:
            # No on-chart level: the reader is never called.
            return facts
        photo = observation.photo_paths[0]
        reading = readings.get(photo)
        if reading is None:
            reading = reader.read_chart(Path(photo))
            readings[photo] = reading
        levels: list[list[Level]] = [list(fact.levels) for fact in facts]
        notes: list[list[str]] = [[] for _ in facts]
        filled: set[tuple[int, int]] = set()
        for role, role_spots in spots.items():
            candidates = [
                line
                for line in reading.lines
                if line.color is _ROLE_COLOR[role]
            ]
            if not candidates:
                for fact_index, _ in role_spots:
                    notes[fact_index].append(NO_CHART_CANDIDATE)
                continue
            if len(role_spots) != len(candidates):
                # Counts disagree (the n == 1, m > 1 corpus case is
                # 8779: two cyan lines vs one extra_buy level) — NEVER
                # pick; the note lists the candidates verbatim.
                listing = ", ".join(
                    _candidate_price_text(line) for line in candidates
                )
                flag = f"{CHART_AMBIGUOUS_CANDIDATES}: {listing}"
                for fact_index, _ in role_spots:
                    notes[fact_index].append(flag)
                continue
            if len(role_spots) > 1:
                # n == m > 1: pair both sides by ascending price —
                # the ordering assumption, stated as a note.
                for fact_index, _ in role_spots:
                    notes[fact_index].append(CHART_ALIGNMENT_BY_PRICE_ORDER)
                role_spots = sorted(
                    role_spots, key=lambda spot: _price_sort_key(
                        levels[spot[0]][spot[1]].price
                    )
                )
            candidates = sorted(
                candidates, key=lambda line: _price_sort_key(line.price)
            )
            for (fact_index, level_index), line in zip(
                role_spots, candidates, strict=True
            ):
                if line.price is None:
                    # The matched candidate's price text was unreadable
                    # — the provider's per-line doubt rides the note.
                    unreadable = (
                        f"{CHART_PRICE_UNREADABLE}: {line.note}"
                        if line.note is not None
                        else CHART_PRICE_UNREADABLE
                    )
                    notes[fact_index].append(unreadable)
                    continue
                levels[fact_index][level_index] = replace(
                    levels[fact_index][level_index], price=line.price
                )
                filled.add((fact_index, level_index))
        if zone_spots:
            self._align_zone_family(
                facts, zone_spots, reading, levels, notes, filled
            )
        enriched: list[InterpretedFact] = []
        for fact_index, fact in enumerate(facts):
            if not notes[fact_index] and not any(
                spot[0] == fact_index for spot in filled
            ):
                enriched.append(fact)
                continue
            new_levels = tuple(levels[fact_index])
            flags = list(fact.uncertainty)
            if all(level.price is not None for level in new_levels) and (
                LEVEL_ON_CHART in flags
            ):
                # Every level settled: level_on_chart would lie — the
                # price no longer "lives on the image" unread; the
                # filled ones carry chart_price instead. An unsettled
                # level keeps the flag (it stays only for unsettled
                # chart levels).
                flags.remove(LEVEL_ON_CHART)
            appended = [CHART_PRICE] if any(
                spot[0] == fact_index for spot in filled
            ) else []
            appended.extend(dict.fromkeys(notes[fact_index]))
            flags.extend(dict.fromkeys(appended))
            enriched.append(
                replace(fact, levels=new_levels, uncertainty=tuple(flags))
            )
        return tuple(enriched)

    def _align_zone_family(
        self,
        facts: tuple[InterpretedFact, ...],
        zone_spots: list[tuple[int, int]],
        reading: ChartReading,
        levels: list[list[Level]],
        notes: list[list[str]],
        filled: set[tuple[int, int]],
    ) -> None:
        """O18 (018): зонное семейство — количество линий графика арбитрирует.

        Уровни семейства (note «(по|на) (голуб|желт)… лини…» или роль
        ``extra_buy``) выравниваются по CYAN-кандидатам, а не по цвету
        роли. Счёт ведётся по сообщению в целом, как в ролевых группах
        009 (n — все уровни семейства сообщения, m — линии графика):
        m > n — уровни РАСШИРЯЮТСЯ до одного уровня на кандидат (цена
        заполнена, ``on_chart=True``, role/note сохранены, цены по
        возрастанию), равный сплит заявленного размера едет флагом
        ``chart_zone_split``; m == n — прежнее 1:1 заполнение 009;
        m < n — прежний never-pick. Take/stop уровни сюда не попадают:
        для них график не надёжный источник количества (Q17).
        """
        candidates = [
            line for line in reading.lines if line.color is ChartColor.CYAN
        ]
        if not candidates:
            for fact_index, _ in zone_spots:
                notes[fact_index].append(NO_CHART_CANDIDATE)
            return
        candidates = sorted(
            candidates, key=lambda line: _price_sort_key(line.price)
        )
        m = len(candidates)
        n = len(zone_spots)
        if m < n:
            # Never-pick 009: кандидаты перечислены дословно.
            listing = ", ".join(
                _candidate_price_text(line) for line in candidates
            )
            for fact_index, _ in zone_spots:
                notes[fact_index].append(
                    f"{CHART_AMBIGUOUS_CANDIDATES}: {listing}"
                )
            return
        if m == n:
            if n > 1:
                for fact_index, _ in zone_spots:
                    notes[fact_index].append(CHART_ALIGNMENT_BY_PRICE_ORDER)
            for (fact_index, level_index), line in zip(
                zone_spots, candidates, strict=True
            ):
                if line.price is None:
                    notes[fact_index].append(
                        f"{CHART_PRICE_UNREADABLE}: {line.note}"
                        if line.note is not None
                        else CHART_PRICE_UNREADABLE
                    )
                    continue
                levels[fact_index][level_index] = replace(
                    levels[fact_index][level_index], price=line.price
                )
                filled.add((fact_index, level_index))
            return
        # m > n: количество линий графика побеждает. Расширение по
        # факту (в корпусе семейство всегда в одном факте): уровни
        # семейства факта становятся по одному уровню на кандидат;
        # role/note — с уровня-шаблона, первого уровня семейства факта.
        # Многофактный m > n (уровни семейства в разных фактах) в
        # корпусе и парсере не встречается — каждый факт расширяется
        # независимо, граница задокументирована.
        per_fact: dict[int, list[int]] = {}
        for fact_index, level_index in zone_spots:
            per_fact.setdefault(fact_index, []).append(level_index)
        for fact_index, level_indexes in per_fact.items():
            fact = facts[fact_index]
            template = levels[fact_index][level_indexes[0]]
            expanded = [
                Level(line.price, True, template.role, note=template.note)
                for line in candidates
            ]
            if any(level.price is not None for level in expanded):
                # (fact_index, -1): после расширения индексы уровней
                # сдвигаются — финальный проход читает только fact_index.
                filled.add((fact_index, -1))
            for line in candidates:
                if line.price is None:
                    notes[fact_index].append(
                        f"{CHART_PRICE_UNREADABLE}: {line.note}"
                        if line.note is not None
                        else CHART_PRICE_UNREADABLE
                    )
            drop = set(level_indexes)
            new_levels: list[Level] = []
            for index, level in enumerate(levels[fact_index]):
                if index == level_indexes[0]:
                    new_levels.extend(expanded)
                elif index in drop:
                    continue
                else:
                    new_levels.append(level)
            levels[fact_index] = new_levels
            # Равный сплит ЗАЯВЛЕННОГО размера по зонам — только при
            # заявленном размере (дефолтный помечен size_source и
            # сплит не несёт); size_sp остаётся заявленным ИТОГОМ.
            if fact.size_sp is not None and not any(
                flag == _SIZE_SOURCE_DEFAULT
                or flag.startswith(f"{SIZE_SOURCE}: ")
                for flag in fact.uncertainty
            ):
                per_zone = fact.size_sp / m
                per_zone_text = (
                    str(int(per_zone))
                    if per_zone == int(per_zone)
                    else str(per_zone)
                )
                notes[fact_index].append(
                    f"{CHART_ZONE_SPLIT}: {'+'.join([per_zone_text] * m)}"
                )

    def _interpolated_times(
        self, observations: list[SourceObservation]
    ) -> dict[int, datetime]:
        """O6: continuation times, interpolated between block-head stamps."""
        result: dict[int, datetime] = {}
        previous: datetime | None = None
        index = 0
        while index < len(observations):
            if observations[index].time is not None:
                previous = observations[index].time
                index += 1
                continue
            run_end = index
            while run_end < len(observations) and observations[run_end].time is None:
                run_end += 1
            run = observations[index:run_end]
            if previous is not None:
                nxt = (
                    observations[run_end].time
                    if run_end < len(observations)
                    else None
                )
                if nxt is not None:
                    span = nxt - previous
                    for offset, item in enumerate(run, start=1):
                        result[item.message_id] = previous + span * (
                            offset / (len(run) + 1)
                        )
                else:
                    # No next head (O6): keep the previous head's time.
                    for item in run:
                        result[item.message_id] = previous
            index = run_end
        return result

    def _parse_message(
        self,
        observation: SourceObservation,
        tags: dict[int, tuple[str, ...]],
        by_id: dict[int, SourceObservation],
        first_seen: dict[str, int],
        interpolated: dict[int, datetime],
        deal_map: set[str],
    ) -> Iterator[InterpretedFact]:
        zone = _action_zone(observation.text or "")
        lines = _stripped_lines(zone)
        if not lines:
            return
        own = tags.get(observation.message_id, ())
        deal, by_reply = self._resolve_deal(observation, tags, by_id)
        message = _Message(
            observation=observation,
            zone=zone,
            lines=lines,
            own=own,
            deal=deal,
            deal_by_reply=by_reply,
            time=interpolated.get(observation.message_id, observation.time),
            interpolated=observation.message_id in interpolated,
        )
        first = lines[0]
        pinned = first.startswith(_PIN_MARKERS)
        if pinned and not own:
            # Pin marker without a deal tag: stream/course/dictionary post.
            yield self._fact(
                message,
                kind=FactKind.CHANNEL_META,
                deal_id=None,
                evidence=(first,),
            )
            return
        if pinned:
            yield from self._announcements(message)
            return
        if _CORRECTION_RE.search(zone):
            evidence = _marker_lines(lines, _CORRECTION_RE)
            yield self._fact(message, kind=FactKind.CORRECTION, evidence=evidence)
            return
        if _BUYBACK_REVERSAL_RE.search(zone):
            # «откупаю всё это обратно» — out of the standard set (O7/O4).
            yield self._unprocessed_fact(message)
            return
        facts = self._stacked_facts(message, first_seen, deal_map)
        if facts:
            yield from facts
            return
        yield from self._fallthrough(message)

    def _fallthrough(self, message: _Message) -> Iterator[InterpretedFact]:
        """No action parsed: deal talk / market talk stays commentary;
        non-standard vocabulary marks the message UNPROCESSED (O4)."""
        if message.deal is not None:
            yield self._fact(
                message, kind=FactKind.COMMENTARY, evidence=(message.lines[0],)
            )
            return
        text = message.observation.text or ""
        if _HEDGE_INTENT_RE.search(text) or _TABLE_RE.search(text):
            yield self._unprocessed_fact(message)
            return
        yield self._fact(
            message, kind=FactKind.COMMENTARY, evidence=(message.lines[0],)
        )

    def _unprocessed_fact(self, message: _Message) -> InterpretedFact:
        """One fact, full text as evidence, no deal attribution (O4)."""
        text_lines = _stripped_lines(message.observation.text or "")
        return self._fact(
            message, kind=FactKind.UNPROCESSED, deal_id=None, evidence=text_lines
        )

    def _resolve_deal(
        self,
        observation: SourceObservation,
        tags: dict[int, tuple[str, ...]],
        by_id: dict[int, SourceObservation],
    ) -> tuple[str | None, bool]:
        """Own first hashtag, else the reply chain (transitive, cycle-safe)."""
        own = tags.get(observation.message_id)
        if own:
            return own[0], False
        seen = {observation.message_id}
        target = observation.reply_to_message_id
        while target is not None and target not in seen:
            seen.add(target)
            target_observation = by_id.get(target)
            if target_observation is None:
                return None, False
            found = tags.get(target)
            if found:
                return found[0], True
            target = target_observation.reply_to_message_id
        return None, False

    def _announcements(self, message: _Message) -> Iterator[InterpretedFact]:
        zone, lines, own_all = message.zone, message.lines, message.own
        announced = _bare_tag_line_tags(lines) or own_all
        if _HEDGE_RE.search(zone):
            mode: str | None = "hedge_short"
        elif re.search(r"отложк", zone, re.IGNORECASE):
            mode = "pending"
        elif re.search(r"с\s+текущ", zone, re.IGNORECASE):
            mode = "current"
        else:
            mode = None
        uncertainty: tuple[str, ...] = () if mode else (MODE_UNCLEAR,)
        timeframe = _first_timeframe(zone)
        header = lines[0]
        header_match = _HEADER_TICKER_RE.search(header)
        header_ticker = header_match.group(1) if header_match else None
        sizes = _numbered_sizes(lines)
        zone_size = _size_sp(zone) if len(announced) == 1 else None
        zone_match = _ZONE_LINE_RE.search(zone)
        zone_note = zone_match.group(0) if zone_match else None
        no_tp = _NO_TP_RE.search(zone)
        mode_line = next(
            (line for line in lines if _MODE_LINE_RE.search(line)), None
        )
        base_evidence = [header]
        if mode_line is not None and mode_line != header:
            base_evidence.append(mode_line)
        levels = [Level(None, True, "entry", note=zone_note)]
        if no_tp is not None:
            levels.append(Level(None, True, "take", note="tp deferred"))
        for deal in announced:
            tag_ticker = _deal_ticker(deal)
            ticker = (
                header_ticker
                if header_ticker is not None and len(announced) == 1
                else tag_ticker
            )
            side = Side.SHORT if mode == "hedge_short" else _deal_side(deal)
            numbered = sizes.get(tag_ticker)
            size = numbered[0] if numbered is not None else zone_size
            # O18 (018): размер не заявлен — видимый дефолт 1 СП с
            # флагом источника; заявленный размер флага не несёт.
            size_default = size is None
            if size is None:
                size = 1
            evidence = list(base_evidence)
            if numbered is not None:
                evidence.append(numbered[1])
            yield self._fact(
                message,
                kind=FactKind.DEAL_ANNOUNCED,
                deal_id=deal,
                deal_by_reply_only=False,
                ticker=ticker,
                side=side,
                timeframe=timeframe,
                mode=mode,
                levels=tuple(levels),
                size_sp=size,
                uncertainty=(
                    uncertainty + (_SIZE_SOURCE_DEFAULT,)
                    if size_default
                    else uncertainty
                ),
                evidence=tuple(evidence),
            )

    def _inline_announcements(
        self, message: _Message, first_seen: dict[str, int]
    ) -> tuple[InterpretedFact, ...]:
        """A first-seen bare tag line with opening vocabulary opens a deal."""
        if _OPENING_RE.search(message.zone) is None:
            return ()
        new_deals = [
            deal
            for deal in _bare_tag_line_tags(message.lines)
            if first_seen.get(deal) == message.observation.message_id
        ]
        if not new_deals:
            return ()
        zone, lines = message.zone, message.lines
        if _HEDGE_RE.search(zone):
            mode: str | None = "hedge_short"
        elif re.search(r"отложк", zone, re.IGNORECASE):
            mode = "pending"
        elif re.search(r"с\s+текущ", zone, re.IGNORECASE):
            mode = "current"
        else:
            mode = None
        uncertainty: tuple[str, ...] = () if mode else (MODE_UNCLEAR,)
        timeframe = _first_timeframe(zone)
        no_tp = _NO_TP_RE.search(zone)
        levels = [Level(None, True, "entry")]
        if no_tp is not None:
            levels.append(Level(None, True, "take", note="tp deferred"))
        opening_lines = [line for line in lines if _OPENING_RE.search(line)]
        facts: list[InterpretedFact] = []
        for deal in new_deals:
            evidence = list(opening_lines)
            tag_line = next(
                (
                    line
                    for line in lines
                    if deal in _bare_tag_line_tags((line,))
                ),
                None,
            )
            if tag_line is not None and tag_line not in evidence:
                evidence.append(tag_line)
            facts.append(
                self._fact(
                    message,
                    kind=FactKind.DEAL_ANNOUNCED,
                    deal_id=deal,
                    deal_by_reply_only=False,
                    ticker=_deal_ticker(deal),
                    side=_deal_side(deal),
                    timeframe=timeframe,
                    mode=mode,
                    levels=tuple(levels),
                    # O18 (018): инлайн-анонс размера не заявляет —
                    # видимый дефолт 1 СП (флаг источника).
                    size_sp=1,
                    uncertainty=uncertainty + (_SIZE_SOURCE_DEFAULT,),
                    evidence=tuple(evidence),
                )
            )
        return tuple(facts)

    def _stacked_facts(
        self, message: _Message, first_seen: dict[str, int], deal_map: set[str]
    ) -> tuple[InterpretedFact, ...]:
        """All actions of a message: announcements first, then markers in
        the order of their first matching line (spec 003)."""
        announcements = self._inline_announcements(message, first_seen)
        first: dict[str, int] = {}
        category_lines: dict[str, list[str]] = {}
        for index, line in enumerate(message.lines):
            for category in _line_categories(line):
                if category not in first:
                    first[category] = index
                category_lines.setdefault(category, []).append(line)
        facts: list[InterpretedFact] = list(announcements)
        has_exit = "exit" in first
        for category, _ in sorted(
            first.items(), key=lambda item: (item[1], _CATEGORY_RANK[item[0]])
        ):
            if category == "entry" and announcements:
                # The opening line announced a new deal, not changed one.
                continue
            facts.extend(
                self._category_facts(
                    message, category, tuple(category_lines[category]),
                    has_exit, deal_map,
                )
            )
        return tuple(facts)

    def _category_facts(
        self,
        message: _Message,
        category: str,
        lines: tuple[str, ...],
        has_exit: bool,
        deal_map: set[str],
    ) -> tuple[InterpretedFact, ...]:
        joined = " ".join(lines)
        if category == "stop_out":
            # O15: a stop-out whose evidence states the outcome at
            # breakeven («в БУ», «вышла … в ноль») carries the stop
            # level — WHERE the stop sat, never a price (the phrase
            # states the outcome, not a level price; no chart read
            # involved).
            levels = (
                (Level(None, False, "stop", note="at breakeven"),)
                if any(
                    _BREAKEVEN_POS_SUBJ_RE.search(line)
                    or _BU_OUTCOME_RE.search(line)
                    for line in lines
                )
                else ()
            )
            return (
                self._fact(
                    message, kind=FactKind.STOP_OUT, levels=levels,
                    evidence=lines,
                    # The at-breakeven level states a semantics, not a
                    # chart-nominated price — LEVEL_ON_CHART would lie
                    # (the 004 deferred-level precedent).
                    no_level_uncertainty=True,
                ),
            )
        if category == "exit":
            return self._exit_action(message, lines, deal_map)
        if category == "equal_tp":
            match = _EQUAL_TP_RE.search(joined)
            count = int(match.group(1)) if match is not None else 0
            if count < 2:
                return self._tp_change(message, lines)
            # O3: equal takes — one fact per level, share 1/N each.
            return tuple(
                self._fact(
                    message,
                    kind=FactKind.TP_CHANGE,
                    deal_id=message.deal,
                    deal_by_reply_only=message.deal_by_reply,
                    levels=(Level(None, True, "take"),),
                    share=1 / count,
                    evidence=lines,
                )
                for _ in range(count)
            )
        if category == "split":
            # O13a: a split of ONE already-set take — N facts, each
            # share 1/N of the SPLIT TAKE's own share (rung-relative,
            # share_scope "of_rung"), the level note carrying 'split'
            # for the engine's substitution.
            half = _SPLIT_IN_HALF_RE.search(joined)
            count_match = _SPLIT_IN_N_RE.search(joined)
            if half is not None:
                count = 2
                verbatim: str | None = "пополам"
            elif count_match is not None:
                count = int(count_match.group(1))
                verbatim = count_match.group(1)
            else:
                count = 0
                verbatim = None
            if count < 2:
                return self._tp_change(message, lines)
            return tuple(
                self._fact(
                    message,
                    kind=FactKind.TP_CHANGE,
                    deal_id=message.deal,
                    deal_by_reply_only=message.deal_by_reply,
                    levels=(Level(None, True, "take", note="split"),),
                    share=1 / count,
                    share_verbatim=verbatim,
                    share_scope="of_rung",
                    evidence=lines,
                )
                for _ in range(count)
            )
        if category == "tp":
            return self._tp_change(message, lines)
        if category == "tp_deferred":
            # 004: deferred level — the note is the honesty carrier; no
            # LEVEL_ON_CHART (no level exists yet, it is not on the chart).
            return (
                self._fact(
                    message,
                    kind=FactKind.TP_CHANGE,
                    levels=(Level(None, True, "take", note="tp deferred"),),
                    evidence=lines,
                    no_level_uncertainty=True,
                ),
            )
        if category == "stop_deferred":
            return (
                self._fact(
                    message,
                    kind=FactKind.STOP_SET,
                    levels=(Level(None, True, "stop", note="stop deferred"),),
                    evidence=lines,
                    no_level_uncertainty=True,
                ),
            )
        if category == "stop_in_bu":
            price = _first_price(joined)
            level = Level(
                price, price is None, "stop", note="fixed at averaged entry"
            )
            return (
                self._fact(
                    message, kind=FactKind.STOP_SET, levels=(level,),
                    evidence=lines,
                ),
            )
        if category == "stop_stays":
            facts: list[InterpretedFact] = []
            if not has_exit:
                # O3: the take is made NOW, at market (no exit verb said it).
                share_pair = _share(message.zone)
                facts.append(
                    self._fact(
                        message,
                        kind=FactKind.EXIT_PARTIAL,
                        share=share_pair[0] if share_pair is not None else None,
                        share_verbatim=(
                            share_pair[1] if share_pair is not None else None
                        ),
                        share_scope=(
                            _share_scope(message.zone)
                            if share_pair is not None
                            else None
                        ),
                        evidence=lines,
                    )
                )
            facts.append(
                self._fact(
                    message,
                    kind=FactKind.STOP_SET,
                    negated=True,
                    levels=(Level(None, True, "stop", note="no BU move"),),
                    evidence=lines,
                )
            )
            return tuple(facts)
        if category == "breakeven" or category == "guaranteed_profit":
            price = _first_price(joined)
            level = Level(price, price is None, "stop")
            return (
                self._fact(
                    message, kind=FactKind.BREAKEVEN_MOVE, levels=(level,),
                    evidence=lines,
                ),
            )
        if category == "trigger_stop" or category == "stop_loss":
            token_match = (
                _CT_RE.search(joined)
                if category == "trigger_stop"
                else _SL_RE.search(joined)
            )
            token = token_match.group(0) if token_match is not None else None
            price = _first_price(joined)
            level = Level(price, price is None, "stop", note=token)
            return (
                self._fact(
                    message, kind=FactKind.STOP_SET, levels=(level,),
                    evidence=lines,
                ),
            )
        if category == "malina":
            # CHANNEL-RULES: «на всю малину» — the full standard position.
            return (
                self._fact(
                    message, kind=FactKind.SIZE_OVERRIDE, size_sp=1,
                    evidence=lines,
                ),
            )
        if category == "entry":
            price = _first_price(joined)
            level = Level(price, price is None, "entry")
            kind, mode = _entry_action_shape(joined)
            following = self._following_cancel_tags(message, lines)
            if following:
                # 8803: the cancel line's following tag lines each name a
                # cancelled pending — one fact per tag; O17: cancel-only
                # («снял … лимитки») is ENTRY_CANCEL, a place half beside
                # it keeps the ENTRY_CHANGE composite.
                return tuple(
                    self._fact(
                        message,
                        kind=kind,
                        mode=mode,
                        deal_id=deal,
                        deal_by_reply_only=False,
                        levels=(level,),
                        evidence=lines + (tag_line,),
                    )
                    for deal, tag_line in following
                )
            # 9001: a keep-list exception line rides the entry's evidence
            # — no new flag, the closed uncertainty set stays closed.
            exceptions = tuple(
                line
                for line in message.lines
                if _KEEP_LIST_RE.search(line) is not None and line not in lines
            )
            return (
                self._fact(
                    message,
                    kind=kind,
                    mode=mode,
                    levels=(level,),
                    evidence=lines + exceptions,
                ),
            )
        if category == "size_report":
            return (
                self._fact(
                    message,
                    kind=FactKind.SIZE_REPORT,
                    size_sp=_size_report_sp(joined),
                    evidence=lines,
                ),
            )
        if category == "size":
            zone_match = _ZONE_LINE_RE.search(message.zone)
            levels: tuple[Level, ...] = (
                (
                    Level(
                        None,
                        True,
                        "extra_buy",
                        note=zone_match.group(0) if zone_match else None,
                    ),
                )
                if zone_match
                else ()
            )
            # O12 (006 fix 6): any non-standard size text with NO stated
            # size defaults to 1 СП — but a stated size the matcher does
            # not cover stays None, never overwritten with the default.
            # O14 (014): «добор(а) … до N СП» разбирается целью объёма
            # добора (8774); смысл строки размечается для движка.
            # O18 (018): сам дефолт теперь видимый — флаг источника.
            size = _size_sp(message.zone)
            if size is None:
                size = _addon_target_sp(message.zone)
            size_default = False
            if size is None and _ANY_SIZE_TEXT_RE.search(message.zone) is None:
                size = 1
                size_default = True
            return (
                self._fact(
                    message,
                    kind=FactKind.SIZE_OVERRIDE,
                    levels=levels,
                    size_sp=size,
                    size_semantics=_addon_semantics(message.zone),
                    uncertainty=(
                        (_SIZE_SOURCE_DEFAULT,) if size_default else ()
                    ),
                    evidence=lines,
                ),
            )
        return ()

    def _tp_change(
        self, message: _Message, lines: tuple[str, ...]
    ) -> tuple[InterpretedFact, ...]:
        joined = " ".join(lines)
        price = _first_price(joined)
        # 006 fix 8: an explicit which-TP ordinal («Последний ТП»,
        # «верхний ТП») rides the level's note verbatim (lower-cased) —
        # the engine revises that rung only.
        ordinal = _TP_ORDINAL_RE.search(joined)
        note = ordinal.group(1).lower() if ordinal is not None else None
        level = Level(price, price is None, "take", note=note)
        return (
            self._fact(
                message,
                kind=FactKind.TP_CHANGE,
                deal_id=message.deal,
                deal_by_reply_only=message.deal_by_reply,
                levels=(level,),
                evidence=lines,
            ),
        )

    def _following_cancel_tags(
        self, message: _Message, lines: tuple[str, ...]
    ) -> tuple[tuple[str, str], ...]:
        """(deal, tag_line) pairs for a pending-cancel's tag lines (8803).

        A cancel line («снял … лимитки») followed by bare tag lines
        cancels each of those deals' pendings — per-tag attribution.
        """
        if not any(_PENDING_CANCEL_RE.search(line) for line in lines):
            return ()
        last = max(
            index
            for index, line in enumerate(message.lines)
            if line in lines
        )
        result: list[tuple[str, str]] = []
        for line in message.lines[last + 1 :]:
            for deal in _bare_tag_line_tags((line,)):
                result.append((deal, line))
        return tuple(result)

    def _bare_scope_tickers(
        self, message: _Message, indicator_lines: tuple[str, ...]
    ) -> tuple[str, ...]:
        """Bare tickers of the exit-verb line(s) + following list lines.

        006 fix 3: the pickup reads only the exit-verb's own line and
        the run of pure bare-ticker list lines immediately after it —
        never the whole message zone (9293: INJ/BTC sit in prose far
        from the noun).
        """
        picked: list[str] = []
        for index, line in enumerate(message.lines):
            if line not in indicator_lines:
                continue
            picked.extend(_bare_tickers(line))
            for follow in message.lines[index + 1 :]:
                if _BARE_LIST_LINE_RE.match(follow) and _bare_tickers(follow):
                    picked.extend(_bare_tickers(follow))
                else:
                    break
        return tuple(picked)

    def _exit_action(
        self,
        message: _Message,
        indicator_lines: tuple[str, ...],
        deal_map: set[str],
    ) -> tuple[InterpretedFact, ...]:
        indicator_text = " ".join(indicator_lines)
        share_pair = _share(indicator_text)
        share_scope = _share_scope(indicator_text)
        buyback = re.search(r"\bоткуп\w*", indicator_text) is not None
        partial_index = _TP_INDEX_RE.search(indicator_text) is not None
        keep_list = _KEEP_LIST_RE.search(message.zone) is not None
        evidence = indicator_lines
        # 004: in a multi-tag message an exit line that carries a single
        # tag of its own attributes to THAT tag (8803, 002 single-deal
        # semantics); EXIT_BULK for every own tag stays ONLY for the true
        # bulk shapes — the verb line with no tag of its own (8789) or
        # with the tag list on it (9092).
        exit_deal: str | None = None
        if len(message.own) >= 2:
            tagged: list[str] = []
            for line in indicator_lines:
                tagged.extend(
                    match.group(0)[1:].lower()
                    for match in _TAG_RE.finditer(line)
                )
            if len(set(tagged)) != 1:
                return tuple(
                    self._fact(
                        message,
                        kind=FactKind.EXIT_BULK,
                        deal_id=deal,
                        deal_by_reply_only=False,
                        negated=keep_list,
                        evidence=evidence,
                    )
                    for deal in message.own
                )
            exit_deal = tagged[0]
        if exit_deal is None:
            bare = self._bare_scope_tickers(message, indicator_lines)
            if len(bare) >= 2:
                # 006 fix 9: «все/всех лонг|шорт» in the bulk verb line
                # stamps the side on the bare-ticker bulk facts.
                bulk_side = _bulk_side(indicator_text)
                facts: list[InterpretedFact] = []
                for ticker in bare:
                    uncertainty = (AMBIGUOUS_TICKER,)
                    if ticker.lower() not in deal_map:
                        # O7 pass-1: no known deal for this ticker — the
                        # engine cannot resolve the target from the profile.
                        uncertainty = uncertainty + (BULK_TARGET_UNCLEAR,)
                    facts.append(
                        self._fact(
                            message,
                            kind=FactKind.EXIT_BULK,
                            deal_id=None,
                            deal_by_reply_only=False,
                            ticker=ticker,
                            side=bulk_side,
                            negated=keep_list,
                            uncertainty=uncertainty,
                            evidence=evidence,
                        )
                    )
                return tuple(facts)
        # 006 fix 5: WHAT is closed decides the kind — the remainder rule
        # replaces the «ещё» heuristic. A share naming the remainder itself
        # (all_remainder: «оставшуюся 1/3», «вторую половину», «последнюю
        # треть») is an EXIT_FINAL; a fraction OF the remainder
        # (of_remainder: «половину остатка») is an EXIT_PARTIAL; any other
        # share, a buyback or an indexed take («первый тейк») is partial;
        # a share-less line keeps the strong/weak-final family.
        if share_pair is not None and share_scope == "all_remainder":
            kind = FactKind.EXIT_FINAL
        elif buyback or share_pair is not None or partial_index:
            kind = FactKind.EXIT_PARTIAL
        else:
            kind = FactKind.EXIT_FINAL
        share_value = share_pair[0] if share_pair is not None else None
        share_verbatim = share_pair[1] if share_pair is not None else None
        # 004: a remainder-share line beside the exit rides its evidence
        # (9077) — exit-adjacent info, no computed share, no new field.
        evidence = evidence + tuple(
            line
            for line in message.lines
            if _REMAINDER_HAND_RE.search(line) is not None
            and line not in indicator_lines
        )
        deal_id = message.deal if exit_deal is None else exit_deal
        by_reply = message.deal_by_reply if exit_deal is None else False
        facts = [
            self._fact(
                message,
                kind=kind,
                deal_id=deal_id,
                deal_by_reply_only=by_reply,
                share=share_value,
                share_verbatim=share_verbatim,
                share_scope=(
                    share_scope if share_pair is not None else None
                ),
                evidence=evidence,
            )
        ]
        if _MANUAL_TP_CLOSE_RE.search(indicator_text) is not None:
            # O9: closed manually at market — that TP level is cancelled.
            manual_lines = tuple(
                line
                for line in indicator_lines
                if _MANUAL_TP_CLOSE_RE.search(line)
            )
            facts.append(
                self._fact(
                    message,
                    kind=FactKind.TP_CHANGE,
                    deal_id=deal_id,
                    deal_by_reply_only=by_reply,
                    levels=(
                        Level(
                            None,
                            True,
                            "take",
                            note="tp level cancelled, taken at market",
                        ),
                    ),
                    evidence=manual_lines,
                )
            )
        return tuple(facts)

    def _fact(
        self,
        message: _Message,
        *,
        kind: FactKind,
        deal_id: str | None = _UNSET,
        deal_by_reply_only: bool = False,
        ticker: str | None = None,
        side: Side | None = None,
        timeframe: str | None = None,
        mode: str | None = None,
        levels: tuple[Level, ...] = (),
        share: float | None = None,
        share_verbatim: str | None = None,
        share_scope: str | None = None,
        size_sp: int | None = None,
        size_semantics: str | None = None,
        negated: bool = False,
        uncertainty: tuple[str, ...] = (),
        evidence: tuple[str, ...] = (),
        no_level_uncertainty: bool = False,
    ) -> InterpretedFact:
        if deal_id == _UNSET:
            # Default: the message's resolved deal (own tag or reply chain).
            deal_id = message.deal
            deal_by_reply_only = message.deal_by_reply
        flags = list(uncertainty)
        if ticker is None and deal_id is not None:
            ticker = _deal_ticker(deal_id)
        if side is None and deal_id is not None:
            side = _deal_side(deal_id)
        if ticker is not None and len(ticker) <= 2 and AMBIGUOUS_TICKER not in flags:
            flags.append(AMBIGUOUS_TICKER)
        if not no_level_uncertainty:
            # A deferred level states that NO level exists yet (the note
            # is the honesty carrier): LEVEL_ON_CHART would lie — the
            # level is not on the chart, it is not set (004).
            if any(level.price is None for level in levels) and LEVEL_ON_CHART not in flags:
                flags.append(LEVEL_ON_CHART)
            if (
                any(level.price is not None for level in levels)
                and CHART_AUTHORITATIVE not in flags
            ):
                flags.append(CHART_AUTHORITATIVE)
        if message.interpolated and TIME_INTERPOLATED not in flags:
            flags.append(TIME_INTERPOLATED)
        # O2 (005): the scope exists exactly when a share exists; no
        # remainder pattern beside the token means the plain fraction of
        # the original allocation.
        if share is not None and share_scope is None:
            share_scope = "original"
        return InterpretedFact(
            message_id=message.observation.message_id,
            time=message.time,
            continuation=message.observation.time is None,
            deal_id=deal_id,
            deal_by_reply_only=deal_by_reply_only,
            ticker=ticker,
            side=side,
            timeframe=timeframe,
            kind=kind,
            mode=mode,
            levels=levels,
            share=share,
            share_verbatim=share_verbatim,
            share_scope=share_scope,
            size_sp=size_sp,
            size_semantics=size_semantics,
            negated=negated,
            uncertainty=tuple(flags),
            evidence=evidence,
        )
