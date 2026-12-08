An entry-class fact under the tag of an open deal now returns a not-processed outcome with the reason `repeated announcement`. The outcome names the deal in `deals`, and the message is recorded against the deal. The deal itself is untouched. The full suite passed except one test I had just written, which I then fixed. `uv run pyright` and `uv run ruff check .` are clean, and I re-ran only the edited test file after the fix.

- **Result contract:** `results.py` has the new `"repeated announcement"` category after `"unresolved deal"`. `Outcome` has a last field `deals: tuple[str, ...] = ()`, so existing constructions still build the same value.
- **Engine:** in `_route`, the open-deal branch returns the outcome together with `(deal,)` before `_dispatch`. An `add-on` under an open tag still goes through `_dispatch` to `_add_on`. The closed-tag paths, `_route_reply`, `_route_bulk` and `_unresolved` are unchanged.
- **Tests:** in `tests/test_deal_engine_reused_tags.py`:
  - `make_fact` takes `message_id` (default 8936) and an optional `reference`.
  - I deleted the two tests that contradicted the docs.
  - I added a test over `entry`, `market entry` and `deferred entry`. It asserts the outcome, that the deal's fields are unchanged and the deal is still open, and that the message is linked to the deal.
  - I added a reply test parametrized over `stop set` and `partial take`. A reply to a repost (message 8866) resolves to the `TAG_A` deal.
  - I added a test that an unresolved outcome has `deals == ()`.
  - `test_add_on_under_an_open_tag_joins_that_deal` is unchanged.
- **Other test files:** no other test expected an entry-class fact under an open tag to join, so none needed rewriting.

DEVIATION: plan said the `deals == ()` assertion could be added to the existing unresolved tests, or as one explicit assertion / file showed those two tests compare with `==` against a default outcome, and a stop set under an unseen tag creates a deal rather than being unresolved / done: added the one explicit test, using a closed tag with nothing to join.