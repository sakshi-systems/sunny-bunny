# How Hermes sessions actually behaved — full report (owner's request)

> Written 2026-11-30 ~13:10 UTC at the owner's request: «все свои попытки —
> иди ищи в базе данных, в своей памяти… всё это запишешь в репо. Объяснишь
> все попытки свои автоматизировать свою работу, потому что до сих пор —
> ни я ни ты не понимаем как работают твои сессии. Я с клодом буду
> обсуждать это.» Every claim below is backed by a queryable source; the
> sources and queries are listed at the end. Honest gaps are marked
> UNKNOWN / UNVERIFIED.

## 1. The cast — five kinds of "Hermes" that ran this mission

1. **The chat session (this one)** — the owner's Telegram DM. In the
   session store it is ONE persistent session since 2026-11-13:
   `20261113_012138_64ba60e1`, key `agent:main:telegram:dm:47921716`.
   Every owner message is an admission into this session
   (state.db `session_admissions`, principal
   `messaging:[null,"telegram","47921716",...]`). Turns run inside the
   gateway process. It wakes on: owner messages, background-process
   completion notifications for processes IT started, subagent returns.
2. **Driver ticks** — the cron job `testlab-mission-driver`
   (7831f3e5bc5f, every 20 m). Each execution creates a FRESH,
   throw-away local-DM session (routing rows `agent:main:local:dm:local-<hash>`,
   ~20–25 m apart all night; admissions `cron:7831f3e5bc5f:<execution-id>`
   → `local-<hash>`). A tick session lives only for the tick (the long
   12:34 tick ran 18 minutes and died at 12:52). Its only inheritance is
   the profile memory, the sakshi-testlab-repo skill, continuity (its own
   previous output) and STATE.md/JOURNAL.md in the repo.
3. **Subagents** — children of the chat session
   (state.db `async_delegations`: the grammar survey `deleg_a2e3ace4`
   originated `agent:main:telegram:dm:47921716`, ran 753 s, result
   re-entered the parent session as a message).
4. **One-shot agent runs (`hermes chat -q`)** — fresh process, fresh
   session, no chat context. As of this writing NEVER exercised on this
   host (0 occurrences). The latest pipeline fix depends on it —
   UNVERIFIED.
5. **Musafir** — a SEPARATE Hermes instance (own unix user
   `hermes-musafir`, own gateway, own state.db, own memory, own Telegram
   channel to the owner). Reached only via its HTTP API
   (`127.0.0.1:8643/v1`). Its API session is ONE serial conversation
   that has accumulated the whole task history 001→018 (that is why it
   re-clones instead of fetching: the no-fetch rule is IN its session
   history).

## 2. Observed session mechanics (from the databases)

- **Waking the chat session**: gateway log shows `inbound message:
  platform=telegram … msg='…'` → a turn starts. Async notifications
  (`[IMPORTANT: Background process … completed]`) arrive BETWEEN turns
  and start turns of their own.
- **Background curls** (how musafir is driven): payload file →
  `curl -m 3000 … -o response.json` in a terminal background process.
  The response is a FILE, not a message; only the process-completion
  EVENT wakes a session. Evidence: musafir responses were read by me
  only after the wake.
- **Cron sessions**: `deliver=local` writes the job output to files
  (~/.hermes/cron/…); nothing enters any chat. `no_agent` script-only
  jobs (the owner-gate notifier) never create a session: executions.db
  shows the notifier completing in ~2 s every 10 m with
  `delivery_outcome='suppressed'` (empty stdout ⇒ silence). It has never
  fired a real announcement yet — the gate has not been reached.
- **Cron execution history** (executions.db): driver runs are visible
  with start/finish; the 12:34:29→12:52:18 run is the 018-integration
  tick (18 minutes — a full cycle: fetch, gates, cherry-pick, pins,
  push).
- **Session families by routing**: dozens of `local-<hash>` tick
  sessions; the telegram DM session is a single long-lived row.

## 3. The automation attempts — intention, belief, reality, lesson

### A. Task 001 dispatch (13:38, Nov 29) — background curl WITHOUT
### notify_on_complete
- Belief: "the response file will be there when I look".
- Reality: musafir finished at 13:58; the file sat unread; I discovered
  it only when the owner pinged «он работает?» at ~14:20.
- Lesson: a background process without a completion event is invisible
  to every session. Fixed by always passing notify_on_complete=true
  (the tool literally hints this).

### B. notify_on_complete curls FROM the chat session — WORKS
- All later dispatches I started (noconfig workaround, migration,
  task-003, task-017 re-dispatch) woke THIS session on completion
  (`[IMPORTANT: Background process proc_… completed]` in the log).
- Constraint discovered: the wake goes to the session that STARTED the
  process. Driver-tick sessions die before musafir finishes ⇒ their
  completion notifications land nowhere (see I).

### C. STATE.md + JOURNAL.md as cross-session memory — WORKS, this is
### the backbone
- Every waking session (chat, tick, subagent, one-shot) reads STATE.md
  first and continues the queue. Proof: the overnight run — tick
  sessions I never saw wrote specs 004–013, dispatched, integrated,
  pushed; the 06:24 tick reconciled rulings that landed mid-flight
  (O19/O20 catch-up commits) without my involvement.
- The owner's rulings (ORACLE.md) flow the same way: chat writes them,
  ticks consume them.

### D. Driver heartbeat (created 14:37, Nov 29, every 20 m) — WORKS,
### with a cadence flaw
- Did the entire overnight build: while the owner slept, ticks wrote
  specs, dispatched musafir, integrated branches, re-pinned outputs,
  verified independently (JOURNAL 2026-11-29 18:xx → 2026-11-30 12:52;
  commits 7c22642, 4b387c2, fc6088f, 9133348, … 44f44bb).
- Flaw 1 (design): "one chunk per tick" — a tick that LANDS a task
  defers the next DISPATCH to the following tick (+20 m idle per
  landing).
- Flaw 2 (consequence of B): musafir completing between ticks wakes
  nobody; the queue learns at the next tick (+up to 20 m more).
- Combined effect observed by the owner: 44 minutes of musafir idle
  (12:15→13:00, Nov 30) after task 018 landed. The owner caught it
  twice («работа идёт?», «чё ты мне несёшь "на следующий такт"»).

### E. Subagent (grammar survey, 14:35 Nov 29) — WORKS
- delegate_task spawned a child of the chat session; 24 model calls,
  753 s; the consolidated result re-entered my session as a message and
  drove spec 002. async_delegations row exists.

### F. Musafir migration to its own clone (15:0x Nov 29) — WORKS
- Two unix users in ONE working tree collided (cross-owned untracked
  files, reflogs, FETCH_HEAD): the 002 integration needed a clean
  worktree and a reflog deletion. Root cause: file unlink and reflog
  append are per-file-OWNER operations. Fix: one clone per agent;
  exactly ONE user fetches; helpers push and ls-remote only; ACLs make
  the shared clone read-only for the helper. Since then: zero
  collisions.

### G. Provider-quota stall (09:47–10:37 Nov 30) — WATCHDOG WORKED
- musafir's zai/glm-5.2 5-hour quota: HTTP 429, retry-after 17:58.
  The 69-min-no-delivery watchdog in the driver's STATE fired: root
  cause found (09:54 tick), error-response file deleted (house rule),
  re-dispatch payload validated and parked. The owner later reported
  the quota had reset; I probed (HTTP 200) and re-dispatched 017 at
  10:37 manually — 7 h earlier than the parked plan.
- Lesson: the watchdog detects stalls correctly; the owner can also
  shortcut the wait (he has direct eyes on musafir's own channel).

### H. Owner-gate notifier + driver self-pause (07:0x Nov 30) — CREATED,
### NOT YET EXERCISED
- Motivation: the owner asked «ни я, ни ты не узнаем, когда
  закончите?». Mechanism: driver writes OWNER-GATE.md and pauses
  itself; a script-only cron (every 10 m, deliver=origin) cats the gate
  file into the owner's Telegram ONCE (sent-flag dedupe; empty stdout
  sends nothing — executions.db confirms ~2 s suppressed runs).
- UNVERIFIED: no gate has been reached yet (the fix queue is still
  running), so the knock has never actually knocked.

### I. The completion-chained cycle fix (13:05 Nov 30) — JUST DEPLOYED,
### UNVERIFIED
- Root causes of the 44-min gap (see D). Fix as deployed:
  1. driver rule: landing never defers dispatch (two chunks per tick
     allowed when one is a landing);
  2. every dispatch is now chained:
     `curl … && hermes chat -q '<one driver cycle reading STATE.md>'`
     — the completion event itself spawns a fresh one-shot agent run
     that integrates and dispatches the next task, with no tick wait.
- **UNKNOWN / TO VERIFY**: (a) whether `hermes chat -q` works at all on
  this host — it has never run here (0 occurrences in logs); (b) whether
  a one-shot run has the toolset permissions to push (it runs as
  hermes4, same as ticks — probably yes); (c) whether the chained run
  can itself re-chain (the prompt tells it to); (d) collision behavior
  between a chained cycle, a tick, and the chat session acting at once
  (the yield protocol exists in STATE and worked once for tick-vs-chat).
- The first tick carrying the new rules fires at 13:12; a one-shot
  backstop check fires at 13:25 (job 434d70ece831, once).

## 4. What we still do not understand (for the Claude discussion)

1. Where exactly do notify_on_complete events for processes started by
   DEAD sessions go? (Observed: nowhere useful. Not observed: whether
   they error, queue, or drop.)
2. Does the gateway deliver anything to a finished cron session's
   "continuity" (its own previous output) — i.e., is tick-to-tick state
   anything more than the repo files?
3. `hermes chat -q` semantics on this host: session identity, toolset,
   permissions, whether it can re-enter the queue correctly.
4. Overlapping cycles: two agent sessions committing to the same repo
   branch simultaneously — the yield protocol is a convention, not a
   lock; no serialization exists below it.
5. Why tick spacing drifted from 20 m to ~21–25 m (long ticks shift the
   schedule — executions.db `scheduled_instant` vs `finished_at`).

## 5. Sources (all on this host, for independent verification)

- `~/.hermes/state.db` (191 MB, SQLite): `session_admissions` (every
  inbound event → target session), `gateway_routing` (session keys,
  local-<hash> tick rows), `async_delegations` (subagents),
  `messages` (full transcripts). sqlite3 CLI is absent; use python
  sqlite3 (read-only URI).
- `~/.hermes/cron/executions.db`: `executions` (job runs, statuses,
  delivery outcomes, start/finish), `cron_incidents`.
- `~/.hermes/logs/gateway.log` (+agent.log, errors.log): inbound
  messages, turn starts, response-ready lines, adapter events.
- `~/projects/testlab/hermes/JOURNAL.md` — the mission chronology
  (who did what, per task, with pytest lines verbatim).
- `~/projects/testlab/hermes/STATE.md` — the queue/rules coordination
  file every session reads first.
- Scratch payloads/responses: `~/.hermes/cache/scratch/musafir-*.json`.
- Delegation transcripts: `~/.hermes/cache/delegation/live/*/task-*.log`.

## 6. Mission timeline (who, in which session, what)

- Nov 29 12:29–13:10 chat: repo study, deploy keys, corpus, branch
  hermes/build, repo-as-memory.
- 13:38 chat→musafir: task 001 dispatched (curl, NO notify) — the miss.
- 14:20 chat: discovered the completion only on the owner's ping.
- 14:35 chat→subagent: grammar survey (753 s) → spec 002.
- 14:37 chat: driver cron created (20 m).
- ~15:00–18:50 chat + ticks + musafir: tasks 001–003 integrated; the
  shared-tree collision (F) and migration; oracle Q1–Q11 answered.
- Nov 29 evening → Nov 30 12:52, mostly TICKS + musafir, chat idle:
  tasks 004–018, contract notes, example set, 005 engine, OCR, live
  receipt; 5-h quota stall (G) recovered; O14–O21 rulings written by
  the chat session as the owner answered.
- Nov 30 12:15–13:05: the 44-min idle gap the owner caught (I);
  pipeline fixes deployed 13:05; first verification 13:12/13:25 —
  PENDING as this document is written.

## Addendum (2026-11-30 13:40) — first live test of the chained-cycle fix

- The 13:12 tick obeyed the new rules: spec 019 finalized and the task
  DISPATCHED IN THE SAME CYCLE (no-defer works; commit 41254e6).
- The chained `curl && hermes chat -q` launched alive (23+ s confirmed
  by the tick) — but the client curl died minutes later (the recurring
  client-side pattern, observed on tasks 004–018). Consequences
  observed: (a) musafir keeps the task regardless (the API server holds
  accepted requests; musafir was running its corpus check from 13:22);
  (b) no response FILE will ever appear (curl owned the -o file);
  (c) the `&& hermes chat -q` continuation likely never fired (it runs
  only on curl's zero exit) — so completion detection falls back to
  musafir's BRANCH PUSH on origin or the next 20-m tick; watchdog set
  for ~14:15.
- Refined open question for the Claude discussion: the completion event
  must not depend on the health of the HTTP client that dispatched the
  task. Candidate directions: poll-based monitor (script cron watching
  for musafir's branch push), an API-server-side webhook/completion
  hook, or a durable queue between dispatch and continuation.

## Addendum 2 (2026-11-30 13:45) — the self-serve fix: monitor-gated reactor

- While answering the owner's question («сам можешь пользоваться тем,
  что находишь, или нужен внешний оркестратор?») the missing primitive
  was found IN OUR OWN cron system: the **monitor field** — a cheap
  deterministic script whose output change is the wake condition; the
  agent runs ONLY on change, otherwise the tick is silent (no LLM).
- Deployed: `testlab-delivery-reactor` (job 69e218900066, every 3 m,
  monitor = ~/.hermes/scripts/testlab-delivery-monitor.sh — digest of
  origin task-branch refs + response-file sizes; no timestamps). When
  musafir pushes a branch or a response file lands/grows, the reactor
  wakes with the diff, integrates, and dispatches the next task.
- This closes the dead-client hole: completion detection no longer
  depends on the dispatching curl's health at all — it polls the RESULT
  (origin refs), not the transport. Max reaction latency ~3 min at
  ~zero idle cost.
- Conclusion for the orchestrator question: at THIS scale (one mission,
  one repo, one helper) the answer is no external orchestrator needed —
  the trio (chat session + 20 m driver + 3 m monitor-reactor) covers
  wake-ups, delivery, and drift. When an external orchestrator WOULD pay
  back: several missions in parallel, coordination state larger than
  one repo's STATE.md, or agent-gateway restarts that must not kill
  in-flight turns.

## Addendum 3 (2026-11-30 13:48) — the report becomes a living document

- Owner's word: «Отчёт дописывай. Это поможет твоим потомкам» — this
  file is now APPEND-ONLY living history for future Hermes instances.
  Maintenance rule recorded in STATE: every session-mechanics discovery
  or pipeline verification gets an addendum here, with evidence.
- Reactor status at birth: baseline tick running 13:47:31 (first tick
  always runs — the monitor needs its reference digest); 019 in flight
  at musafir (response file will never appear — the dispatch curl died
  client-side; detection rides on the reactor's origin-refs digest).
  The reactor's first REAL wake will be musafir's 019 branch push —
  that verification lands here as addendum 4 when it happens.

## Addendum 4 (2026-11-30 14:24) — the reactor's first real wake: 019 delivered, integrated, next task dispatched, one cycle

- The monitor fired at 14:01 on hermes/build movement + (via fetch) the
  new branch hermes/task-019-divergence-markers @ 43bf315 (musafir
  13:52:39) — 9 minutes after musafir's push, with ZERO idle LLM ticks
  in between (the intermediate 3-m reactor runs were monitor-silent).
- LESSON (monitor fidelity): the monitor's own snapshot did NOT list
  the new task-019 branch (its digest ran before the push; the wake
  diff showed only the build movement). The reactor must ALWAYS fetch
  and inspect origin itself — the monitor diff is the wake signal,
  not the source of truth for what moved.
- Cycle shape (one wake, ~23 min of work): yield-marker push FIRST
  (f262c84, 14:01) so a concurrent 20-m heartbeat stands down — the
  STATE wording "the landing cycle (reactor or heartbeat)" made a
  heartbeat-vs-reactor race on the un-integrated delivery REAL, and
  the marker closes it; the marker is the standing pattern for any
  reactor cycle that may cross a heartbeat. Then: detached worktree
  verification (gates + 30 default checks + 18 charts checks, both
  pre-fix pins reproduced first), cherry-pick (e92e863, author
  preserved), integrated gates + pin reproduction, docs (ACCEPTANCE
  row 7 + tallies + pins + Q19 re-pins), spec 020 finalized on the
  landed tree (event + fact level re-measured, overlap corrected),
  payload validated, dispatch — all in the SAME wake (no-defer).
- Verification lessons recorded for future integrators:
  (a) post_close_noop_facts is a SET — an unsorted dump byte-cmp fails
  on hash-iteration order across processes; sort before comparing
  (semantic equality was the truth; pre==post projection on both
  trees proved the task mutates nothing);
  (b) tag-shortcut derivations of ledger predicates drift —
  "never-stop = all tags − stop-statement tags" misclassified btc_l_23
  (with-stop, no stop_statement events); landed-data measurement
  beats derived sets every time (this corrected the 13:41 overlap
  claim inside spec 020 at finalization).
- 020's delivery detection: monitor (3 m) + branch push; the
  completion-chained curl is best-effort only (its client death is the
  norm, tasks 004–019).

## Addendum 5 (2026-11-30 15:23) — the reactor's second delivery wake: task 020, end to end

- The monitor's diff showed the new task-020 branch DIRECTLY this time
  (unlike 019's wake — addendum 4's fidelity lesson; here the digest
  ran after the push). The reactor still fetched origin itself before
  acting — the rule stands: the monitor is the wake signal, never the
  source of truth for what moved.
- No response file again (the dispatch curl died client-side — now
  tasks 004–020: the response channel is dead ~100% of the time; the
  branch push is the real delivery signal, and the reactor makes that
  irrelevant).
- Yield marker first (a0175eb, 14:55): the 15:00 heartbeat ran
  (dispatched 15:00:19, completed ok) and committed NOTHING — origin
  stayed at a0175eb until the integration push ~15:19. First direct
  evidence the marker works against a scheduled wake, not just in
  theory. (The heartbeat that matters next is the one mid-cycle —
  markers must precede any multi-minute reactor work.)
- LESSON (host capacity): 2 cores. Two parallel OCR corpus runs
  (pre-fix + post-fix verification, each ~100% CPU) took ~21 min wall
  (~2× the ~10-min solo pass). Acceptable, but the next verification
  should serialize the OCR passes (pre-fix run during worktree
  gates, post-fix run last) or accept the wait knowingly.
- Two verification FAILs adjudicated as check-script artifacts with
  evidence (o20_adjudicate.py): (a) the set-order state-dump artifact
  (post_close_noop_facts — sorted-compare True) — addendum 4's
  lesson, REPEAT OFFENDER: the dump script itself must sort
  SET-derived lists before byte-compare; (b) an 011 allowlist
  narrower than the landed verifier's — wire_notes/signal_price/
  levels are allowed slots (price fills retire the signal_price_none
  wire note); the authoritative check is per-id path-equality vs the
  baseline pair, which PASSED. Copy the previous cycle's verifier
  allowlists verbatim instead of re-deriving them.
- Cycle shape held: one wake, 14:51–15:23 (~32 min, dominated by the
  two OCR passes), zero idle LLM ticks, no heartbeat interference,
  no dispatch (queue exhausted → owner-gate raised, driver paused).

## Addendum 6 (2026-11-30 ~17:05) — reactor wake on an ORACLE push; multi-ruling burst mid-cycle

- The monitor passes hermes/build movements, not just musafir
  deliveries: this reactor woke at 16:27 on the O22 oracle push
  (5afba14 → f516c4b). The owner was then mid-burst: four rulings in
  17 minutes (O22 16:26, O23 16:28:51, O24 ~16:37, O25 16:43), the
  last three landing WHILE this reactor was mid-cycle.
- Handling (the yield rule extended to bursts): poll git
  log/status/ps every ~45 s; never write while an oracle terminal
  process is live; after a 7-minute quiet window, ONE batched
  catch-up commit (STATE/ACCEPTANCE/OWNER-GATE reconciled for all
  four rulings, fix tasks 021–023 queued, single push). Detection
  fingerprints that worked: an uncommitted JOURNAL append during a wc
  probe (O23), and a live `cat >> hermes/ORACLE.md` + `git push`
  showing in ps (O24). Write order observed: JOURNAL append, then
  ORACLE append, then commit + push.
- Data point on oracle sessions: O24's session attempted a STATE.md
  string-replace whose target never existed — it no-opped silently.
  Confirms the standing rule: oracle sessions reliably write only
  ORACLE/JOURNAL; the STATE catch-up is always the waking tick's
  duty.
- No concurrent reactor sessions woke during the burst (only this
  session's cron scheduler worker visible in ps across ~25 minutes
  and six origin movements). Do not rely on this (mechanism
  unverified) — keep the yield-marker pattern available for cycles
  that cross a wake window.
- Driver resumed (hermes cron resume testlab-mission-driver) AFTER
  the reconciliation push, per the owner-gate protocol: the owner's
  rulings created dispatchable work (fix tasks 021–023). Resuming
  before the push would have let a tick read un-reconciled STATE.

## Addendum 7 (2026-11-30 ~17:15) — the burst outlived the quiet window; the O27 sweep

- Addendum 6's "quiet from 16:43" ended at 16:51:52: O26 landed after
  a 7-minute quiet window, and O27 at 16:56:30. A ruling burst's end
  cannot be detected by quiet-window heuristics — only the owner's
  last message ends it (here the rulings' own content signaled it:
  O26 "question set exhausted", O27 the endpoint). Reactor policy
  going forward: treat oracle bursts as open-ended; keep the
  poll-yield loop; batch the catch-up when the rulings' content
  signals completion or a long quiet window passes.
- The O27 session's script (`git add hermes/ && git commit && git
  push`, the observed oracle pattern) SWEPT this reactor's three
  in-flight uncommitted edits (ACCEPTANCE header, JOURNAL entry,
  SESSIONS-REPORT addendum 6) into its commit 95b68ba — a
  mixed-authorship commit. Nothing lost (git show verified all three
  files' content present; tree clean after); the swept JOURNAL
  entry's then-accurate claims went stale within minutes (O26/O27
  landed after it was written) and a completion entry supersedes
  them. Second recorded sweep instance (06:24 was spec edits →
  oracle commit; this one reactor edits → oracle commit). Lesson:
  mid-burst edits WILL be swept by the next oracle commit — either
  finish-and-commit between pushes or accept the sweep and reconcile;
  never race the push.
- The patch tool's "modified since last read" warning fired exactly
  as the pitfall record predicts (JOURNAL changed under the read:
  O26's append) — it remains the reliable mid-write detector.
- No concurrent reactor or heartbeat wakes throughout the ~30-minute
  burst (driver paused; only this session's cron worker alive in ps).

## Addendum 4 (2026-12-02 05:20) — downtime blindness of the monitor

- Facts: mission paused Nov 30 17:40 (owner, quota), resumed 17:52;
  musafir's 021 landed on origin 17:46; the gateway/cron daemon was
  down from ~18:00 Nov 30 until ~00:20 Dec 2 (1d 11h). On return, the
  reactor's monitor RE-BASELINED (the 021 branch entered the digest as
  pre-existing normal) — the monitor diff cannot see changes that
  happened DURING downtime. The driver's 05:02 tick caught the
  un-integrated branch via STATE reconciliation instead.
- Lesson (add to any monitor-gated design): after a daemon restart the
  first tick must RECONCILE against the durable queue state (STATE /
  JOURNAL: "what deliveries are recorded as integrated?") — not just
  diff the monitor from a fresh baseline. Monitor diffs cover the
  steady state; only STATE covers gaps.
- Open question to the owner: was the gateway outage an owner stop
  (quota) or a crash — exit-diag's tail shows nothing recent, so the
  cause is not machine-visible from inside.

## Addendum 5 (2026-12-02 05:35) — refined diagnosis: scheduler sleep, not outage

- The gateway was ALIVE through the whole 1d 11h gap (log lines
  continuous: cache sweeps Nov 30 18:40, Telegram network errors and
  self-recovery Dec 1 13:28/16:44; zero restarts). The owner's musafir
  restart (different API key) is unrelated — different instance.
- The real culprit: the CRON SCHEDULER inside the living gateway
  stopped firing right at the pause→resume boundary (last execution
  17:38, resume 17:52, nothing until Dec 2 00:20). Suspected scheduler
  bug: resumed jobs carried next_run_at IN THE PAST and were not
  caught up until a late internal re-arm.
- Procedure fix (recorded in STATE): after ANY resume, VERIFY a tick
  actually fires within one period (check executions.db), else treat
  the scheduler as wedged: flag to the owner (gateway restart is the
  owner's action, never the agent's — standing rule).

## Addendum 6 (2026-12-02 06:35) — the chained launch failed silently AGAIN

- The driver's 05:52 dispatch of task 022 used the chained
  `curl && hermes chat -q` pattern — the launch failed silently (no
  curl process, no response file, musafir idle). The delivery reactor's
  06:08 tick caught it (monitor detected no movement), probed the API
  (healthy), and re-dispatched with a plain background curl — accepted.
- Second recorded failure of the chained-launch pattern (first: task
  019, addendum 3-4). Conclusion firming up: the RELIABLE completion
  mechanism is monitor + reactor (poll the RESULT on origin); chained
  process continuations are best-effort extras, never the primary.
- Frozen-state note: at the owner's pause (06:31) task 022 is in flight
  at musafir; it will land on origin and wait un-integrated until
  resume. 021 landed fully before the pause (WITHDRAWN semantics live,
  421 tests, Q15/Q16 closed).

## Addendum 7 (2026-12-02 06:39) — delivery-reactor view: markers can race; a pause can land mid-marker

- The 022 delivery (cb100bf on origin, 06:26:33) woke BOTH the 3m
  monitor-gated reactor and the 20m driver heartbeat within ~2 minutes.
  Both wrote ownership markers into STATE/JOURNAL (driver's file writes
  06:31:55; the reactor's patches ~06:32, landing with the driver's
  blocks already inside the patch diff context). The patch tool's
  "modified by sibling subagent … after this agent's last read" warning
  was the reliable mid-write signal — the reactor stopped before any
  git work. Marker-race resolution, confirmed in practice: the session
  whose marker was WRITTEN FIRST owns the cycle; the other yields (the
  heartbeat-overlap rule applied symmetrically).
- The owner's PAUSE-AFTER-CURRENT landed while both cycles were open
  (6af87fa 06:31:27 by the manager session; the driver tick's marker was
  even swept into the manager's next commit af4c4ad 06:32:09 — the
  driver tick verified the sweep intact via git show). The draining
  driver tick then wrote an explicit "⚠ TO THE REACTOR … STOP" block
  into STATE (06:37) directing the open reactor cycle to abort, record
  a yield citing it, and leave uncommitted edits for the driver's ONE
  batched reconciliation commit — a working session-to-session protocol
  over the shared STATE file with no process-to-process channel. The
  reactor complied at 06:39 (yield entries + this addendum are the
  uncommitted edits it left).
- End state: 022 waits UN-INTEGRATED on origin (branch cb100bf, single
  Musafir commit, code-only: ledger.py + tests/test_o24_cancel_binding.py)
  until the owner resumes; all three jobs [paused]; musafir IDLE. The
  zero-delta verification (pins 8f662214…/ab347df4…, gates, ledger
  dumps — spec 022's integrator contract) is deferred to the resume
  integration; no quota burned under the pause.
