# Plan: 6.3 — Name the deals of an outcome and refuse a repeated announcement

## Context
Right now an entry-class fact (`entry`, `market entry`, `deferred entry`) under the tag of an open deal goes through `_dispatch` into `_add_on`. That raises `NotImplementedError`, which stops the export at 8866, 8897, 8910 and 9009. The spec (`.ai-factory/specs/trickster77777/0045-…md`) and the governing doc (`docs/workloads/telegram-signals.md` § Deal meaning, Repeated announcement; § Result contract) set the target behaviour:
- `Outcome` gets a `deals` field.
- The engine handles such a fact by returning a not-processed outcome with the reason `repeated announcement`. The outcome names the open deal and records the message against it, and nothing in the deal's ledger changes.

Assumptions:
- Only `_route` (the tag path) changes. `_route_reply` and the closed-tag paths stay as they are.
- `_unresolved` and the profile keep building outcomes without `deals`, so they default to `()`.

## Settings
- Testing: yes (the task names `tests/test_deal_engine_reused_tags.py`)
- Logging: none
- Docs: no

## Tasks

### Result contract

- [ ] **Add `deals` to `Outcome` and the new reason category**
  Files: `src/analyst/domain/signals/results.py`
  - Append `"repeated announcement"` to the `ReasonCategory` Literal, after `"unresolved deal"`.
  - Add a sixth field to the frozen slotted dataclass `Outcome`: `deals: tuple[str, ...] = ()`. It goes last, after `time`, so the positional call in `tests/test_profile_oracle.py` and the keyword calls in `profiles/traders_team/profile.py` and `engine._unresolved` still build the same value, and `==` against an outcome with no deals still holds.
  - Leave `__post_init__` unchanged.
  - Leave `Result` unchanged.

### Engine

- [ ] **Refuse an entry-class fact under an open tag in `_route`** (depends on Add `deals` to `Outcome`)
  Files: `src/analyst/domain/channel/engine.py`
  - In `DealEngine._route`, inside the existing `if deal.state == "open":` branch, add a check before `self._dispatch(fact, deal)`: if `fact.action_class in ENTRY_CLASSES`, return
    `Outcome(kind="not processed", reason="repeated announcement", source=fact.source, message_id=fact.message_id, time=fact.time, deals=(deal.tag,))` together with `(deal,)`.
  - That return value means `_step_one` still calls `self.ledger.record(fact.message_id, (deal,))`. The message is linked to the deal, and the deal itself is not touched: no `add_steps` and no `restate`.
  - `_step_one`'s tag-rewrite `replace` applies only to `Result`, so it needs no change.
  - Keep `"add-on"` under an open tag on `_dispatch` → `_add_on` (the guard).
  - Leave these unchanged:
    - the closed-tag paths (`latest_open` join, `_open_routed`, redundant close);
    - `_route_reply`;
    - `_route_bulk`;
    - `_unresolved`, which passes no deals.

### Tests

- [ ] **Replace the old open-tag entry tests and pin the new rule** (depends on Refuse an entry-class fact under an open tag)
  Files: `tests/test_deal_engine_reused_tags.py`
  - Give `make_fact` a `message_id: int = 8936` parameter, and a way to pass a `ReplyReference` (for example an optional `reference` override), so that a repost and a later reply can carry distinct message ids. Import `ReplyReference` from `analyst.domain.channel`.
  - Delete the two tests that now contradict the docs: `test_entry_under_an_open_tag_adds_its_steps` and `test_deferred_entry_under_an_open_tag_joins_the_pendings`.
  - Add a test parametrized over `"entry"`, `"market entry"` and `"deferred entry"`:
    - Open `TAG_A`, then snapshot the deal's `position`, `pendings`, `entries`, `takes` and `stop` (copy the lists).
    - Feed the entry-class fact under `TAG_A` with a new message id.
    - Assert the single output equals `Outcome(kind="not processed", reason="repeated announcement", source=…, message_id=…, time=…, deals=(TAG_A,))`.
    - Assert the deal's fields equal the snapshot and the deal is still open.
  - Add a reply test:
    - Open `TAG_A`, then repost a `market entry` under `TAG_A` as message 8866.
    - Feed a `stop set` (or `partial take`) with `ReplyReference(8866)` as another message id.
    - Assert the step returns a `Result` with `deal == TAG_A`.
    - Assert `engine.ledger.concerned(8866)` is the one `TAG_A` deal.
  - Add `deals=()` assertions to the existing unresolved-deal tests, or one explicit assertion that an unresolved outcome has `deals == ()`. `test_add_on_does_not_join_a_deal_of_the_other_direction` and `test_stop_set_under_a_closed_tag_with_nothing_to_join_is_unresolved` already compare with `==` against a default, so they keep passing.
  - Keep `test_add_on_under_an_open_tag_joins_that_deal` unchanged as the guard.

- [ ] **Run the gates and update any other test that expects an add-on from an entry class under an open tag** (depends on Replace the old open-tag entry tests)
  Files: any of `tests/test_deal_engine_entries.py`, `tests/test_deal_engine_lifecycle.py`, `tests/test_deal_engine_binding.py`, `tests/test_deal_engine_pendings.py`, `tests/test_deal_engine_stops.py`, `tests/test_deal_engine_takes.py`, `tests/test_deal_engine_exits.py` that fail
  - Run `uv run pytest`, `uv run pyright` and `uv run ruff check .`.
  - Where a test feeds `entry`, `market entry` or `deferred entry` under the tag of an open deal and expects it to join, rewrite it to state the new rule: the repeated-announcement outcome naming the deal, with the ledger unchanged.
  - If the test exists to check a join, switch its fact to `add-on`.
  - Do not change any other expectation.