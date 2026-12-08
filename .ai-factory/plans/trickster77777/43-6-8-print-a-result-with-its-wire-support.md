# Plan: 6.8 — Print a result with its wire support

## Context
Add the single output adapter. It prints a `Result` or `Outcome` as one JSON line, with keys in a fixed order and values as exact text. It also derives a result's wire-support marks from the result's content using the six rules in the governing spec ([Contract readiness](docs/workloads/telegram-signals.md#contract-readiness), the "Deriving the wire-support marks" paragraph; [Result contract](docs/workloads/telegram-signals.md#result-contract), the "Printed form" paragraph). The task spec `.ai-factory/specs/trickster77777/0051-print-a-result-with-its-wire-support.md` sets the key names, their order and the rule order.

Facts from the code (`src/analyst/domain/signals/results.py`):
- `Outcome` stores its reason category in the field `reason`. The printed key is `reason_category`, as the spec says.
- `Result.size` is `Decimal | None`. When it is `None`, the size-override rule is not met.
- `Result.execution_kind` is `ExecutionKind | None`.
- `Result.stop` is `Stop | None`.

The `"single price slot"` rule fires only when the `"limit orders"` rule is met. That means an `execution_kind` of `limit` or the action class `pending cancel`, together with more than one level whose role is `entry` or `placed entry`. This follows the spec's own wording ("a limit result (the `limit orders` rule met)").

## Settings
- Testing: yes (the task names `tests/test_output_serializer.py`)
- Logging: none
- Docs: no

## Tasks

### Output adapter

- [ ] **Add the serializer module and the `output` package**
  Files: `src/analyst/adapters/output/__init__.py`, `src/analyst/adapters/output/serializer.py`
  Create `adapters/output/`. Its `__init__.py` re-exports `serialize` and `wire_support` with the `from .serializer import serialize as serialize` style used in `adapters/ocr/__init__.py`. `serializer.py` imports only the standard library (`json`, `decimal`, `fractions`) and `analyst.domain.signals`. It imports no profile, `app`, `config` or other adapter (ARCHITECTURE "Dependency rules").
  - `wire_support(result: Result) -> tuple[str, ...]` adds one mark per rule met, in this fixed order:
    1. `"size override"` when `result.size is not None and result.size > 1`.
    2. `"breakeven suppression"` when `action_class == "breakeven suppression"`.
    3. `"candle-close stop"` when `stop is not None and stop.kind == "triggered"`.
    4. `"limit orders"` when `execution_kind == "limit"` or `action_class == "pending cancel"`.
    5. `"deal without a stop"` when `stop is not None and stop.kind == "none"`.
    6. `"single price slot"` when the limit-orders condition holds and `sum(level.role in ("entry", "placed entry"))` is greater than 1.

    Compute the limit condition once in a private helper so rules 4 and 6 share it. A result that meets no rule gets `()`.
  - `serialize(entry: Result | Outcome) -> str` builds a plain insertion-ordered `dict` and returns `json.dumps(d, ensure_ascii=False)`. Use the default separators and no `sort_keys`. The line has no newline. Dispatch with `isinstance` or `match` on the two types, ending in `assert_never` for strict Pyright.
    - **Result key order:** `type` = `"result"`, `message_id`, `time` (`time.isoformat()`), `source`, `deal` (str or `None`), `deals` (list), `action_class`, `levels` (a list of dicts in the order `role`, `price`, `share`, `share_base`), `execution_kind`, `stop` (a dict `kind`, `timeframe`, `level`, or `None`), `size`, `uncertainty` (a list of dicts `element`, `reason`), `wire_support` (a list from `wire_support(result)`), `redundant_close`.
    - **Outcome key order:** `type` = `"outcome"`, `message_id`, `time`, `source`, `kind`, `reason_category` (from `outcome.reason`), `deals` (list).
  - Value helpers:
    - A `Decimal` becomes `format(value, "f")`, so `"706.70"` keeps its trailing zero and never shows an exponent.
    - A `Fraction` becomes `str(value)`.
    - `None` becomes `None`, which prints as `null`.

    No value may pass through `float`.
  - Guard: `domain/signals/results.py` (`Result`, `Outcome`) is not modified. The adapter only reads their fields.

### Tests

- [ ] **Write `tests/test_output_serializer.py`** (depends on the serializer module)
  Files: `tests/test_output_serializer.py`
  Build `Result` and `Outcome` values directly, with a timezone-aware `TIME` constant as in `tests/test_observation_flow.py`. Use a small `_result(**overrides)` factory so each test changes only the field under test. Assert exact text and exact tuples. Cover these silent-failure boundaries:
  - **Size override:** size `Decimal("1")` gives no mark, `Decimal("1.5")` gives the mark, and `None` gives no mark.
  - **Breakeven suppression:** given by that action class only. A `stop move to breakeven` result with a stop of kind `breakeven` gives neither `candle-close stop` nor `deal without a stop`.
  - **Candle-close stop:** given by a stop of kind `triggered`.
  - **Deal without a stop:** given by a stop of kind `none`.
  - **Limit orders:**
    - an execution kind of `limit` gives the mark;
    - `market` gives no mark;
    - a `pending cancel` with `execution_kind=None` gives the mark.
  - **Single price slot:**
    - a limit result with one `entry` level gives no mark;
    - a limit result with two `entry` levels gives the mark;
    - one `entry` plus one `placed entry` counts as two and gives the mark;
    - a `market` result with two entry levels gives no mark.
  - **Several marks and none:**
    - one result meets several rules, and the marks come back in the fixed order;
    - a plain market entry with a stop of kind `triggered` removed gives `()`.
  - **Exact text of values:**
    - a price of `Decimal("0.13070")` prints `"0.13070"`;
    - a decimal with an exponent form (for example `Decimal("1E+1")`) prints without an exponent;
    - a share of `Fraction(1, 3)` prints `"1/3"` and `Fraction(1)` prints `"1"`;
    - `time` keeps its original offset (`+06:00`).
  - **Bulk result:** `deal` is `null` and `deals` lists the tags.
  - **Outcome:** prints `reason_category` from `reason`, and prints its `deals`.
  - **Shape:**
    - `serialize` returns a string with no `"\n"`;
    - `list(json.loads(line))` equals the exact key order for both a result and an outcome;
    - parsing with `json.loads(line, parse_float=...)` shows that no JSON number appears where a decimal is expected.

  Finally, run `uv run pyright`, `uv run ruff check .` and `uv run pytest`. All three must pass.