# Plan 006 — profile defect fixes + engine coordination (FINAL, on 4fa4cfa)

Sixth task. Fixes the profile defects recorded in spec 005 § known input
defects plus the classes found by the 17:47 corpus analysis, folded with
oracle rulings O12/O13/O13a, and patches the task-005 engine where those
rulings demand it. Executor: musafir, branch
`hermes/task-006-profile-defects` cut from `origin/hermes/build` @ 4fa4cfa.
Read `hermes/ORACLE.md` O12/O13/O13a first — they outrank this spec.

## Corpus analysis — root causes (verified against the 005-landed facts)

| id | text shape | current fact | root cause | correct reading |
|----|-----------|--------------|-----------|-----------------|
| 9293 | market prose, «…сроках до закрытия потока» | exit_bulk INJ + BTC (untargeted) | `_EXIT_VERB_RE` `закры\w+` matches the verbal NOUN «закрытия»; bare-ticker pickup scans the whole zone | COMMENTARY (no exit fact) |
| 9176 | «оба поставленных ранее ТП актуальны» | tp_change, destroys the 2-level ladder | status suppression only knows «тейк…актуальны», not «ТП»; TP-set trigger accepts the participle | COMMENTARY |
| 8947 | «каплю не достало до верхнего ТП на байбите» | spurious tp_change beside the correct exit_partial | same «ТП» gap | exit_partial only |
| 8882 | «закрыл половину остатка, верхний ТП без изменений» | exit_final share=0.5 | final-vs-partial decided by the «ещё» adverb | exit_partial + of_remainder (scope already right) |
| 8916 | «закрыл половину оставшегося» (+ real TP move) | exit_final share=0.5 | same | exit_partial + of_remainder; keep the tp_change |
| 9007 | «закрыл половину остатка» (+ real TP move) | exit_final share=0.5 | same | exit_partial + of_remainder; keep the tp_change |
| 9226 | «закрыл вторую половину этого лонга … Сделка … закрыта» | exit_partial share=0.5 | «вторую половину» names the remainder itself | exit_final + all_remainder (scope already right) |
| 9093 | «закрыл последнюю треть … Сделка закрыта ✔️» | exit_partial share=1/3 | same — «последнюю треть» names the remainder | exit_final + all_remainder |
| 9232 | «закрыл последнюю треть … Сделка полностью закрыта ✔️» | exit_partial share=1/3 | same | exit_final + all_remainder |
| 9015/9118 | «Сократился в позах» / «чуть сократился» | size_override, size_sp=None, no deal | `_SIZE_ACTION_RE` fires with no target and no amount | SIZE_OVERRIDE with size_sp=1 (O12: non-standard size text defaults to 1 СП — NOT commentary); still untargeted (no deal) |
| 9283 | «мы будем откупать альту … поставим лимитки» | exit_partial, untargeted | exit verbs match the future infinitive; no future guard for exits | COMMENTARY |
| 8756/8757/8763/8791/8792 | «разделил/разбил тейк пополам», «разделил на 2 тейка» | one tp_change, share=None | split vocabulary not shaped | two tp_change facts per O13a (below) |
| 8948 | «Последний ТП поднял повыше» | tp_change, no which-rung carrier | ordinal not carried in structure | Level.note carries «последний» |
| 9277 | «Закрыл все оставшиеся лонги, КРОМЕ: …» | keep-facts side=None | side word lives in evidence only | side=long on the bulk facts |

9274 «вышла в ноль … тейка актуальны» stays exit_final — READING POINT
for the owner (exit-at-breakeven vs price-returned-to-entry), not
auto-fixed. E37 and E38 are RESOLVED by O12/O13a — no longer open.

## Fix items (profile side)

1. **Exit verb finiteness.** `_EXIT_VERB_RE` matches finite
   first-person forms only (закрыл/закрыла/закрыли/закрываю/вышел/
   вышли/вышла/выкупил…), excluding verbal nouns (закрыти\w+) and
   3rd-person market prose (закрывается/закроется — never an exit here).
2. **Future/intent guard for exits.** «будем|буду|собира\w*|планир\w*»
   in the same line before an exit-verb infinitive (9283) suppresses
   the exit fact (mirror of the 004 entry guard).
3. **Bare-ticker bulk scoping.** `_bare_tickers` pickup only from the
   exit-verb's own line and its immediately following list lines, not
   the whole message zone (9293: INJ/BTC in prose far from the noun).
4. **TP status/hit suppression extended to «ТП».** «ТП» and «тейк\w*»
   are the same token for `_TP_HIT_RE` and the TP-set trigger; status
   words: актуальн\*, «без изменений» (8882's «верхний ТП без
   изменений» emits no TP fact). TP-set triggers require a finite verb
   (поставил), not the participle (поставленных).
5. **Final-vs-partial remainder rule (replaces the «ещё» heuristic).**
   What is closed decides the kind, not the adverb:
   - «оставшуюся|оставшийся|вторую|второй|последнюю|последний +
     fraction» (the fraction NAMES the remainder) → EXIT_FINAL,
     all_remainder. 8741, 8758, 8834, 9045 stay; 9226, 9093, 9232 join.
   - «fraction + остатк\w*|оставш\w*» (a fraction OF the remainder) →
     EXIT_PARTIAL, of_remainder. 8947, 8948, 9017, 9233, 9262 stay;
     8882, 8916, 9007 join — with or without «ещё».
   The scope MATCHER is already correct at 005 HEAD (of_remainder 8:
   8882 8916 8947 8948 9007 9017 9233 9262; all_remainder 7: 8741 8758
   8834 9045 9093 9226 9232) — only the KINDS change. Do not touch the
   scope regexes.
6. **Size default per O12.** A size action with no «на N СП» in the
   line gets size_sp=1 (9015, 9118). With no deal target they stay
   untargeted at engine level — the value, not the target, is the fix.
   8774 (deal present, size_sp=None) stays a recorded gap.
7. **Split shaping per O13a.** «разделил|разбил|поделил … пополам» and
   «разделил на N тейка» → N TP_CHANGE facts (N=2 in the corpus), each
   share=1/N, share_verbatim=«пополам» («на 2 тейка» → «2»),
   share_scope=**"of_rung"** (NEW scope value: the share is a fraction
   of the SPLIT TAKE's own share — O13a rung-relative), each level
   Level(price=None, on_chart=True, role="take", note='split'). Extend
   the `share_scope` doc in facts.py with "of_rung". Scope invariant
   holds: None iff share is None.
8. **Which-TP ordinal carrier.** A TP-move line with an explicit
   ordinal («Последний ТП», «верхний ТП») writes it verbatim into
   Level.note («последний», «верхний»). 8948; the 8916/9007 «верхний
   ТП без изменений» lines are suppressed by item 4.
9. **Keep-list side word.** «все|всех лонг\*|шорт\*» in the bulk verb
   line stamps side on that message's bulk facts (9277 → side=long).
   8712 semantics unchanged (side already via tags).

## Engine coordination items (patch task-005 code, same branch)

- **Split substitution (O13a).** A same-message tp_change group whose
  levels all carry note='split' is NOT a plain ladder replace:
  - ladder has exactly ONE rung → replace that rung with the N split
    rungs, each share = rung.share × (1/N) (None propagates — never
    invented); other rungs (none here) would stay.
  - ladder EMPTY (all five corpus cases — takes were never structured)
    → install the N split rungs with their fact shares; application
    note flags 'split of an unstructured take (base share unknown)'.
  - ladder has ≥2 rungs and the split names no ordinal → leave the
    ladder, flag 'split_target_unclear' (recorded gap; corpus: none).
- **Ordinal single-rung move.** A single-level tp_change whose
  Level.note carries an ordinal revises that rung only:
  «последний» → the last rung; «верхний» → the highest-price rung,
  flag 'ordinal_price_unknown' when prices are None. A single-level
  tp_change WITHOUT ordinal and WITHOUT split keeps today's
  replace-semantics (rule 3).
- **Rule 9 side filter.** Consume the new side stamp: 9277's keep-list
  closes only long-side open deals; the `bulk_side_unclear` note is
  gone. 8712 unchanged.

## Integrator corpus check (recomputed on the landed 4fa4cfa baseline)

Baseline (005 landed, engine-verified): 716 facts; 190 deals (184
announced + 6 stubs bnb_l_19/btc_l_22/eth_l_19/sber_l_10/sol_l_23/
wlfi_l_1); 173 closed (bulk_keep 86, exit_bulk 17, exit_final 68,
stop_out 2); 17 open; untargeted 13; unknown-remaining 10; UNPROCESSED
9165. of_remainder 8, all_remainder 7 (ids above).

After this task, per-message diff shows ONLY these messages changing:
8882 8916 8947 9007 9015 9093 9118 9176 9226 9232 9277 9283 9293 8756
8757 8763 8791 8792.

- Fact total: 719 (716 − 2 [9293 exit_bulk] + 1 [9293 commentary] − 1
  [9176 tp_change] + 1 [9176 commentary] − 1 [8947 tp_change] − 1
  [9283 exit_partial] + 1 [9283 commentary] + 5 [split halves]).
- Kinds: exit_final −3 +3 (net 0 fact-count, membership shifts);
  exit_partial −4 (8882/8916/9007 flip out, 9226/9093/9232 flip in,
  9283 suppressed); exit_bulk −2; tp_change −2 +5; commentary +3.
- Scopes: of_remainder 8 and all_remainder 7 (unchanged sets); of_rung
  10 (2 × 5 split messages); invariant None-iff-share-None holds.
- Ledger: deals 190 unchanged; eth_l_20 CLOSES at 9226 (exit_final) →
  closed 174, open 16 (eth_l_20 leaves the open list); untargeted 10
  (9293 ×2 and 9283 leave; 9015/9118 stay — no deal); ena_l_6/inj_l_8
  close at 9093/9232 instead of their current path — terminal state
  unchanged (closed), only the closure message/closer shifts;
  xag_l_1/aave_l_17/chz_l_5 keep their later closures (8891/8963/9018)
  with no reopen cycle — remaining trajectories change, terminals do
  not; unknown-remaining 10 unchanged; UNPROCESSED 9165.
- bulk_keep: recompute with the 9277 long-only filter — expected same
  86 (no open shorts at 9277; btc_s_6 enters after), VERIFY and report.
- 8793 fresh placement stays 2 × share=0.5 position-relative (O13a
  branch 1) — regression-guard it.

## Tests (constructed fixtures only — corpus files are not fixtures)

Per fix item: exit-verb finiteness (verbal noun, future, 3rd person);
ТП-abbreviation suppression; final-vs-partial both remainder rules;
O12 size default; split shaping (2 facts, of_rung, note); ordinal
carrier; side stamp. Engine: split substitution single-rung (share
halving), empty-ladder split (flag), multi-rung unclear (flag, ladder
untouched), ordinal move revises one rung, side-filtered keep-list,
9277-style no bulk_side_unclear. Keep every existing test green.

## Constraints

Same as 002–005: stdlib only, pyright strict, ruff, no new deps, no
invented values. Gates green before the push; branch
`hermes/task-006-profile-defects` pushed from musafir's own clone with
the explicit-URL recipe; report with the per-message diff, decisions,
pytest last line verbatim, commit hash.
