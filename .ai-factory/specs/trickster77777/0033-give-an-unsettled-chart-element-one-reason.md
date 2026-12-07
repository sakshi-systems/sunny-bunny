# Give an unsettled chart element one reason

## Now

*Cap Python and add the OCR dependencies* has landed ([0032](0032-cap-python-and-add-the-ocr-dependencies.md)). `src/analyst/profiles/traders_team/gaps.py` holds four reasons for a gap on `levels` or `stop`: `LEVELS_ON_CHART`, `ENTRY_LEVELS_ON_CHART`, `COLOUR_LINES_ON_CHART` and `STOP_ON_CHART`, beside `ACTION_CLASS_NOT_STATED`, `EXECUTION_KIND_NOT_STATED` and `DEAL_NOT_NAMED`. The rows of `rows/announcements.py`, `rows/pendings.py` and `rows/takes.py` list them, and two qualifier effects in `rows/announcements.py` rewrite one: «без тейка» gives an entry class the `levels` reason `ENTRY_LEVELS_ON_CHART` unless the colour reason is already there, and the colour rows «по голубым линиям» and «по желтым линиям» give an entry class `COLOUR_LINES_ON_CHART` and give an add-on the execution kind `limit`. `tests/test_profile_entries.py`, `tests/test_profile_takes.py` and `tests/test_profile_pendings.py` assert the four constants.

[Interpreted facts](../../../docs/workloads/telegram-signals.md#interpreted-facts) gives every gap of levels or of a stop one reason: that the chart does not settle it, whatever the chart grammar's cause. The reason of a gap that the chart fills later is the same whichever row listed it, so a row's own wording of the cause has no reader.

## After

**One reason.** `gaps.py` holds `CHART_NOT_SETTLED = "the chart does not settle it"` in place of the four constants. Every row that lists a gap on `levels` or on `stop` uses it, and the reason text stays a module constant, one constant per reason ([0019](0019-declare-the-profile-port-and-yield-the-outcomes.md), **Shared pins**, Gap reasons). `ACTION_CLASS_NOT_STATED`, `EXECUTION_KIND_NOT_STATED` and `DEAL_NOT_NAMED` stay as they are.

**Qualifiers.** The rows «без тейка», «по голубым линиям» and «по желтым линиям» stay in the table, and the reason rewrite leaves their effects. The colour rows keep giving an add-on the execution kind `limit` and change nothing else on a fact; «без тейка» changes nothing on a fact. The effects that record the colour and the missing take come with [0036](0036-read-the-colour-a-text-names.md).

**Gap elements.** The elements each row lists stay: `levels`, `stop`, `action class`, `execution kind` and `deal` where the row lists them. Only the reason on a `levels` or `stop` gap changes.

**Tests.** The three test files read `CHART_NOT_SETTLED` where they asserted a levels or stop reason, each citing the ruling it pins. The cases that asserted a colour or an entry reason (8742 and 8769, and the hand-built «Без тейка» line after a deferred row) assert `CHART_NOT_SETTLED` on the `levels` gap.

**Rulings.**

- `### O18 — the blue zone of message 8779 (2026-11-30, point 6)`
- `### O8 — Prices`

Both in [owner-answers](../../../reference/telegram-signals/owner-answers.md).

## Contact

- The engine merges a fact's gap reasons into the result's uncertainty by element, and the oracle compares elements only, so the engine's results and the oracle's verdicts do not move.
- A test that writes a reason as a literal in a hand-built gap, as `tests/test_profile_oracle.py` does for a stop, builds its own gap and is not a use of a constant.
- Two reasons on one element before the change collapse into one: a fact with «без тейка» and a colour row no longer differs from either alone in its reason.
- A row that writes the new reason as a literal forks the constant.
