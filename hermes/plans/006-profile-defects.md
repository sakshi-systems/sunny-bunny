# Plan 006 — profile defect fixes (DRAFT, spec-writing tick 17:47)

Sixth task. Fixes the profile defects recorded in spec 005 § known input
defects, plus new classes found by the 17:47 corpus analysis. Executor:
musafir, branch `hermes/task-006-profile-defects` cut from the landed
task-005 HEAD. **Status: DRAFT — the integrator corpus check and the
engine-coordination items must be recomputed against the landed task-005
output before dispatch; do not dispatch until task 005 is integrated.**

## Corpus analysis — root causes (all verified against 004/fc6088f facts)

| id | text shape | current fact | root cause | correct reading |
|----|-----------|--------------|-----------|-----------------|
| 9293 | market prose, «…сроках до закрытия потока» | exit_bulk INJ + BTC (untargeted, ambiguous_ticker) | `_EXIT_VERB_RE` `закры\w+` matches the verbal NOUN «закрытия»; bare-ticker pickup scans the whole message zone | no exit fact (commentary) |
| 9176 | «оба поставленных ранее ТП актуальны» | tp_change, destroys the ladder under replace semantics | `_TP_HIT_RE` status suppression only knows «тейк…актуальны», not the «ТП» abbreviation; the TP-set trigger accepts the participle «поставленных» | no fact (commentary) |
| 8947 | «каплю не достало до верхнего ТП на байбите» | spurious tp_change alongside the correct exit_partial | same «ТП»-abbreviation gap in `_TP_HIT_RE` (miss-verbs + ТП) | exit_partial only |
| 9274 | «наконец-то вышла в ноль … Оба ранее поставленных тейка актуальны» | exit_final (ada_l_18) | «вышла» matches `_EXIT_VERB_RE`, «в ноль» `_WEAK_FINAL_RE` | READING POINT (below) — not auto-fixed |
| 8882 | «закрыл половину остатка, верхний ТП без изменений» | exit_final share=0.5 | final-vs-partial decided by the «ещё» adverb (present on 8947/8948/9017/9233/9262, absent here) | exit_partial + of_remainder |
| 8916 | «закрыл половину оставшегося» (+ real TP move line) | exit_final share=0.5 | same «ещё» heuristic | exit_partial + of_remainder; keep the tp_change |
| 9007 | «закрыл половину остатка» (+ real TP move line) | exit_final share=0.5 | same | exit_partial + of_remainder; keep the tp_change |
| 9226 | «закрыл вторую половину этого лонга … Сделка … закрыта» | exit_partial | «вторую половину» (the remainder itself, all_remainder carrier) treated as a plain partial | exit_final + all_remainder |
| 9015/9118 | «Сократился в позах» / «чуть сократился» | size_override, no deal, no size | `_SIZE_ACTION_RE` «сократ\w*» fires with no target and no amount | commentary (E37 tension noted below) |
| 9283 | «мы будем откупать альту … поставим лимитки» | exit_partial, untargeted | `_EXIT_VERB_RE` matches the future infinitive «откупать»; no future guard for exits (004 added one for entries) | no fact (commentary) |
| 8756/8757/8763/8791/8792 | «разделил/разбил тейк пополам» | one tp_change, share=None, no split shape | split vocabulary not shaped (cf. 8793's two share=0.5 facts) | two tp_change facts, share=None, sv=«пополам», note='split' |
| 8948 | «Последний ТП поднял повыше» | tp_change, no which-rung carrier | ordinal («последний») not carried in structure | Level.note carries the ordinal (see item 7) |
| 9277 | «Закрыл все оставшиеся лонги, КРОМЕ: …» | keep-facts side=None | side word «лонгов» lives in evidence only | side=long on the bulk facts (see item 8) |

## Fix items (profile side)

1. **Exit verb finiteness.** `_EXIT_VERB_RE` must match finite
   first-person action forms only (закрыл/закрыла/закрыли/закрываю/
   выхожу/вышел/вышли/выкупил…), excluding verbal nouns
   (закрыти\w+: «до закрытия потока») and future intent. The
   corpus exit verbs are: закрыл(-а/-и), закрылась? no — see audit:
   closed-forms only; «закрывается/закроется» (market 3rd person) never
   appears as an exit in this corpus — keep them out.
2. **Future/intent guard for exits.** «будем|буду|собира\w*|планир\w*»
   within the same line before an exit-verb infinitive (9283 «будем
   откупать») suppresses the exit fact (mirror of the 004 entry guard).
3. **Bare-ticker bulk scoping.** `_bare_tickers` pickup only from the
   exit-verb's own line and its immediately following list lines (9277
   shape), not the whole message zone (9293: INJ/BTC in prose far from
   the noun).
4. **TP status/hit suppression extended to the «ТП» abbreviation.**
   `_TP_HIT_RE` (and the TP-set trigger) must treat «ТП» and «тейк\w*» as
   the same token: «оба … ТП актуальны» (9176), «не достало до верхнего
   ТП» (8947), «верхний ТП без изменений» (8882) emit no TP fact; status
   words: актуальн\*, «без изменений». TP-set triggers require a finite
   verb (поставил), not the participle (поставленных).
5. **Final-vs-partial remainder rule (replaces the «ещё» heuristic).**
   What is closed decides the kind, not the adverb:
   - «оставшуюся|оставшийся|вторую|второй|последнюю|последний + fraction»
     (the fraction NAMES the remainder) → EXIT_FINAL, all_remainder
     (8741, 8758, 8834, 9045 stay; 9226 joins).
   - «fraction + остатк\w*|оставш\w*» (a fraction OF the remainder) →
     EXIT_PARTIAL, of_remainder (8947, 8948, 9017, 9233, 9262 stay;
     8882, 8916, 9007 join — with or without «ещё»).
   Spec 005 Part-A corpus expectation shifts: of_remainder 5 → 8
     (+8882, +8916, +9007), all_remainder 4 → 5 (+9226; recheck 9093
     against the rule), exit_final 67 → shifts (xag_l_1, aave_l_17,
     chz_l_5 close later or stay open; eth_l_20 closes at 9226).
     Recompute the full ledger expectation table on landed task-005
     HEAD before dispatch.
6. **size_override target/amount requirement.** A size action without a
   deal target (tag or reply) AND without «на N СП» in the line →
   COMMENTARY (9015, 9118). 8774 (deal present, «увеличил объем добора
   до 3 СП», size_sp=None) stays as recorded gap — minor.
7. **Split shaping.** «разделил|разбил|поделил … пополам» and
   «разделил на N тейка» → N TP_CHANGE facts (N=2 in the corpus), each
   share=None, share_verbatim=«пополам», Level(price=None, on_chart=True,
   note='split'). Engine-side resolution (rung vs position) is a
   coordination item; E38's «share 0.5 each» reading is a reading point.
8. **Which-TP ordinal carrier.** A TP-move line with an explicit ordinal
   («Последний ТП», «верхний ТП») writes it into Level.note verbatim
   («последний», «верхний»). 8948, 8916, 9007. The engine's
   replace-ladder rule must not destroy multi-rung ladders on single-rung
   moves — coordination item.
9. **Keep-list side word.** «все|всех лонг\*|шорт\*» in the bulk verb
   line stamps side on that message's bulk facts (9277 → long). 8712
   already carries side via tags — semantics unchanged there.

## Engine coordination items (patch task-005 code, same branch)

- Rule 3 (tp_change replaces ladder): a single-rung MOVE (move verb:
  поднял/опустил/перенёс/поставил повыше + ordinal note) revises that
  rung only; a split pair (note='split') re-shapes the resolved rung
  into halves (rung share × ½ each; multi-rung «тейк» singular → flag,
  recorded gap).
- Rule 9 side filter consumes the new side stamp (9277 no longer
  bulk_side_unclear).
- 9226 exit_final closes eth_l_20; 8882/8916/9007 partials keep
  xag_l_1/aave_l_17/chz_l_5 open past those messages — verify against
  their later closures (8891 closes xag_l_1; chz_l_5's 9018
  «закрыл в оставшийся профит» still closes it).

## New reading points for the owner (next owner touchpoint)

- **9274** «вышла в ноль … Оба ранее поставленных тейка актуальны» —
  exit at breakeven (deal closed) vs price returned to entry (deal
  open, TPs still valid). Engine consequence: ada_l_18 closed at 9274
  (current) vs open at end. Propose Q12 with both readings.
- **E37 tension**: EXAMPLE-SET E37 read 9015 as portfolio-wide
  SIZE_OVERRIDE; this spec makes it COMMENTARY (no deal target, no
  amount — nothing engine-actionable). Owner's word settles it.
- **E38 split halves**: halves of the POSITION (0.5 each) vs halves of
  the split RUNG's share. Propose Q13; engine uses rung-relative until
  ruled.

## Integrator corpus check

Recompute on landed task-005 HEAD after it integrates (expected shape:
716 facts stay 716 ± the suppressed spurious facts — 9293 loses 2,
9176 loses 1, 8947 loses 1, 9283 loses 1, 9015/9118 lose 1 each →
~709; splits add +5; exits reclassified 4). Exact table in the dispatch
payload; per-message diff must show only the audited messages changing.

## Constraints

Same as 002–005: stdlib only, pyright strict, ruff, no new deps, no
invented values. Gates green before the push; explicit-URL push recipe
from musafir's own clone; constructed fixtures only (corpus files are
not fixtures).
