# Plan: 6.5 — Record the hole a missed message leaves

## Context
A `MissedMessage` (from 6.4) has no way into the engine yet, and `Deal` has nothing that says its ledger is missing a message. This task adds a hole flag to `Deal`, set through a `Deal` method, and a new engine entry `DealEngine.step_missed`. That entry resolves each reference of the missed message the same way `_route` and `_route_reply` resolve a fact's reference. It marks every deal it resolves, records the message against those deals, and returns the outcome naming them. Governing behavior: `docs/workloads/telegram-signals.md` § "Deal meaning" (A hole in a deal's chain; Tags with no open deal; Untagged messages) and § "Interpreted facts" (A message the profile does not process). The task spec is `.ai-factory/specs/trickster77777/0047-record-the-hole-a-missed-message-leaves.md`.

Assumptions pinned by the spec, not left open:
- A closed tag with no open deal of its ticker and direction resolves to the closed deal itself.
- A reply resolves to the one concerned deal whatever its state, closed included. This is broader than `_route_reply`, which leaves a non-closing fact on a closed deal unresolved.
- `step_missed` changes only the hole flag and the message record. It does not run `_close_message` or the first-take bookkeeping, because no take happens.
- Deals are deduplicated by `serial`, the same way `DealLedger.record` does it. The outcome names each deal's `tag`.

## Settings
- Testing: yes (the task names `tests/test_deal_engine_binding.py`)
- Logging: none
- Docs: no

## Tasks

### Ledger

- [ ] **Give `Deal` a hole flag and its transition**
  Files: `src/analyst/domain/channel/deals.py`
  - Add `hole: bool = False` as the last field of the `@dataclass(slots=True) class Deal`, after `breakeven_suppressed`.
  - Add `def record_hole(self) -> None` with a one-line docstring in the style of its neighbours (e.g. "Mark that a message of this deal was not processed."). It sets `self.hole = True`.
  - It is a transition like `close`, `set_stop`, `move_to_breakeven` and `suppress_breakeven`. It does not depend on `state`, and it is idempotent.
  - Do not change `DealLedger.open` or `create_unknown`; they keep the default.
  - Nothing outside `Deal` may assign `hole`.

### Engine entry

- [ ] **Add `DealEngine.step_missed`** (depends on Give `Deal` a hole flag)
  Files: `src/analyst/domain/channel/engine.py`
  - Import `MissedMessage` from `.facts` next to the existing `BulkReference, Fact, FactStop, ReplyReference, TagReference` import.
  - Add a public `def step_missed(self, missed: MissedMessage) -> Outcome` right after `step`.
  - Add a private helper `_resolve_missed(self, reference: TagReference | ReplyReference) -> Deal | None`. It reads the ledger and never writes to it:
    - **`TagReference`**, following `_route`:
      - `deal = self.ledger.get(reference.tag)`; if that is `None`, return `None`. Never call `create_unknown` or `_open`.
      - If `deal.state == "open"`, return `deal`.
      - Otherwise, if `self.ledger.latest_open(reference.ticker, reference.direction)` is not `None`, return that deal.
      - Otherwise return the closed `deal`. Do not add `_route`'s final unresolved branch here.
    - **`ReplyReference`**, following `_route_reply`:
      - `concerned = self.ledger.concerned(reference.message_id)`.
      - Return the single deal when `len(concerned) == 1`, whatever its state; otherwise return `None`.
      - Do not copy `_route_reply`'s `deal.state == "open"` guard.
  - In `step_missed`:
    - Walk `missed.references` in order and collect the resolved deals into a list, skipping `None`.
    - Skip a deal whose `serial` is already collected.
    - Call `deal.record_hole()` once per collected deal.
    - Call `self.ledger.record(missed.outcome.message_id, resolved)`. `record` already ignores an empty sequence. This is what lets a later reply to the missed message resolve.
    - Return `replace(missed.outcome, deals=tuple(deal.tag for deal in resolved))`, keeping the outcome's `kind`, `reason`, `source` and `time`.
  - Do not call `_refresh_taken_before` or `_close_message`.

### Tests

- [ ] **Cover `step_missed` in the binding tests** (depends on Add `DealEngine.step_missed`)
  Files: `tests/test_deal_engine_binding.py`
  - Add `MissedMessage` to the `analyst.domain.channel` import.
  - Add a helper `missed(*references, message_id=None) -> MissedMessage`. It builds an `Outcome(kind="not processed", reason="outside the vocabulary", source="channel", message_id=…, time=TIME)` with the `_ids` counter and wraps it with the given references.
  - Reuse `open_deal`, `close_deal`, `held`, `reply_fact`, `step_one` and `TagReference`/`ReplyReference`.
  - Write one test per case, each with a docstring citing "A hole in a deal's chain" in the style of the file's existing tests:
    1. **A tag of an open deal:** the outcome's `deals == (TAG_A,)` and `held(engine, TAG_A).hole is True`.
    2. **A closed tag with an open deal of its ticker and direction:**
       - Open `TAG_A`, close it, then open `TAG_B` for the same `PEPE`/`long`.
       - A missed message referencing `TagReference(TAG_A, PEPE, "long")` names `(TAG_B,)`.
       - `TAG_B` holds the hole and `TAG_A` does not.
    3. **A closed tag with nothing open to join:**
       - Open `TAG_A`, close it, open no replacement.
       - `missed(TagReference(TAG_A, PEPE, "long"))` names `(TAG_A,)`.
       - `held(engine, TAG_A).hole is True` and its `state` stays `"closed"`.
    4. **A reply to a message of one open deal:** open `TAG_A` with `message_id=1`; `ReplyReference(1)` names `(TAG_A,)` and sets its hole.
    5. **A reply to a message of one closed deal:**
       - Open `TAG_A` with `message_id=1`, then `close_deal(engine, TAG_A)`.
       - `missed(ReplyReference(1))` names `(TAG_A,)` and sets its hole.
       - Its `state` stays `"closed"`.
    6. **A reply to a message of two deals:**
       - Open `TAG_A` and `TAG_B` with the same `message_id`.
       - The outcome names `()` and neither deal's hole is set.
    7. **A tag never seen:** this is the never-creates-a-deal guard.
       - The outcome names `()` and `engine.ledger.get(tag) is None`.
       - `engine.ledger.deals()` is unchanged in length.
    8. **Repeated reference and repeated message:**
       - One missed message with a tag and a reply that both reach `TAG_A` names `(TAG_A,)` once.
       - A second missed message on the same deal leaves `hole is True`, a single flag.
    9. **Outcome fields:** the returned outcome equals `replace(original, deals=…)`, so `reason`, `kind`, `source`, `message_id` and `time` are kept.
    10. **Message recorded:** after a missed message with id `M` resolves `TAG_A`, a `reply_fact("stop set", M, stop=FactStop("triggered", Decimal("95")))` binds to `TAG_A` via `step_one`.
  - Run `uv run pyright`, `uv run ruff check .` and `uv run pytest tests/test_deal_engine_binding.py`, then run the full `uv run pytest`.