The engine now handles `partial take` and `take-level change` on a tag reference. `uv run pytest` passes (77 tests, including the unchanged entry and pending tests). `uv run pyright` reports 0 errors, and `uv run ruff check .` passes.

- **Ledger (`deals.py`):** `Deal` has `first_take_made: bool = False` after `entered`. `Deal.make_take()` always sets the flag, pops and returns `takes[0]` when there is one, and returns `None` otherwise. It leaves `state`, `position` and `stop` alone.
- **Dispatch (`engine.py`):** `TAKE_CLASSES` sits next to `PENDING_CLASSES`. Both lists share one unseen-tag path (`create_unknown`) and no `state` check, then go to `_change`, `_cancel`, `_take` or `_move_takes`. Entry classes and the `NotImplementedError` fallbacks are unchanged.
- **`_take` (`engine.py`):** Every fact level must be role `take`, otherwise `NotImplementedError`.
  - A market partial take with no levels is the take closed by hand. It returns `cancelled take` (the consumed price, share and base) followed by `take` (price `None`, same share and base). When no take is held, it returns a bare `take` plus a `levels` uncertainty.
  - Any other partial take uses `_split_takes` and removes one held take.
  - The result keeps `execution_kind` from the fact, with `stop=None` and `size=fact.size`.
- **`_move_takes` (`engine.py`):** Same role check. It replaces the ledger's takes with `deal.restate(takes, None)`, and the result has `execution_kind`, `stop` and `size` all `None`.
- **Tests (`tests/test_deal_engine_takes.py`):** The 10 planned cases (equal shares, stated shares, divided take, take closed by hand with and without held takes, takes set after «без тейка», moved take, size, `first_take_made`, and take closed by hand after a pending change). They build state only through `DealEngine.step`, and each docstring cites its ruling.

No DEVIATION: the files matched the plan.