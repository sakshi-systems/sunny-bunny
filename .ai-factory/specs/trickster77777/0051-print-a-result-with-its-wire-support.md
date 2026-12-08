# Print a result with its wire support

## Now

`src/analyst/adapters/` holds `telegram` and `ocr` only; no output adapter exists and `Result` carries no wire support. [Contract readiness](../../../docs/workloads/telegram-signals.md#contract-readiness) (Deriving the wire-support marks) states the six rules that derive the marks from a result's content; [Result contract](../../../docs/workloads/telegram-signals.md#result-contract) (Printed form) states the line: one JSON line per result or outcome, in source order, each naming its message id; a result line states its deal, or the deals of a bulk result, its action class, source and original time, levels, execution kind, stop, size, uncertainty with each element's reason, wire support and the `redundant close` mark; an outcome line states its kind, reason category and the deals the engine resolved; prices and sizes print as the decimal text of their source and a share as an exact fraction in text beside its base, so no value passes through a binary float.

## After

`src/analyst/adapters/output/serializer.py`, exported from `adapters/output/__init__.py`: `serialize(entry: Result | Outcome) -> str` returns one JSON line without a newline from `json.dumps(..., ensure_ascii=False)` over an insertion-ordered dict, and `wire_support(result: Result) -> tuple[str, ...]`.

**Result keys, in this order:** `type` (`"result"`), `message_id`, `time` (`time.isoformat()`, the original offset kept), `source`, `deal` (string or `null`), `deals` (list of tags), `action_class`, `levels` (list of `role`, `price`, `share`, `share_base`), `execution_kind`, `stop` (`kind`, `timeframe`, `level`, or `null`), `size`, `uncertainty` (list of `element`, `reason`), `wire_support` (list), `redundant_close` (bool). **Outcome keys:** `type` (`"outcome"`), `message_id`, `time`, `source`, `kind`, `reason_category`, `deals`. A `Decimal` prints as `format(value, "f")` (so `Decimal("706.70")` prints `"706.70"` and no exponent), a `Fraction` as `str(fraction)` (`"1"`, `"1/2"`), an absent value as `null`. The key names are the case files' own vocabulary, which the acceptance reads.

**`wire_support`**, one entry per met rule, in this order: `"size override"` when `size` is above 1; `"breakeven suppression"` for the action class of that name; `"candle-close stop"` for a stop of kind `triggered`; `"limit orders"` for an `execution_kind` of `limit` or the action class `pending cancel`; `"deal without a stop"` for a stop of kind `none`; `"single price slot"` when the result is a limit result (the `limit orders` rule met) with more than one level of role `entry` or `placed entry`.

**Tests.** `tests/test_output_serializer.py`, silent-failure surfaces: each rule meets and each misses on its boundary (size 1 and 1.5, one and two entry levels, a placed entry counted, a stop of kind `breakeven`, a `market` entry, a pending cancel with no execution kind); a result may carry several marks and none; decimal text keeps its trailing zero (`"0.13070"`); a share prints exactly (`"1/3"`); `deal` is `null` and `deals` lists the tags on a bulk result; an outcome prints its `deals`; the line parses back with `json.loads` to the key order above.

## Contact

- Measured at ca3741e, the rules reproduce the expected wire support of all 82 case results of the case set (run over the expected content of every case file, with the pending-cancel clause and with entry plus placed entry counted); counting `entry` alone fails 8768 and 8774.
- The printed keys are the one home of the line's shape; the CLI prints it unchanged and the acceptance parses it.
- `Result` is not changed; the adapter reads its fields only.
