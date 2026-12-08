## Code Review Summary

**Files Reviewed:** 0 changed (plan review). I read the task spec 0063, its consumer spec 0064, the roadmap lines for 7.7 and 7.8, the docs section "Checking live receipt", `domain/channel/observations.py`, `domain/channel/__init__.py`, `adapters/telegram/__init__.py`, `tests/test_import_boundary.py`, `pyproject.toml`, `ARCHITECTURE.md` and `RULES.md`.
**Risk Level:** 🟡 Medium

### Context Gates
- **Architecture: OK.** `comparison.py` imports only `analyst.domain.channel` and the standard library. It is not re-exported from `adapters/telegram/__init__.py`. That matches ARCHITECTURE's rule that the telegram package exports only the saved-export reader, and `test_import_boundary.py` stays green.
- **Rules: OK.** `RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The plan matches the open line `7.7` in `.ai-factory/roadmaps/trickster77777.md`, which sits at the `[x]`/`[ ]` seam and carries `Spec: …/0063-…`. The fetch and the command are correctly left to 7.8 (spec 0064).
- **Spec walk: OK, with one gap noted below.** 0064 uses only `compare`, `statement`, `Seen` and `Comparison.same`. No consumer builds `Comparison` by hand.

### Critical Issues

1. **The spec gap is found correctly, but the plan does not settle the fix and states it inconsistently (Tasks → `statement`, step 2).**
   The plan is right that `statement(comparison)` cannot decide "every such paired message differs in `photo size` alone" from `messages`, `differences` and `edited` alone. A paired photo message that agrees never appears in `differences`. The spec's own test, "per-message lines when one photo message agrees", needs that count. However, the plan's fix has three problems:
   - **It contradicts itself.** It says "Resolve this without changing the spec's pinned `Comparison` fields" and then adds a field to `Comparison`. That is a deviation from the spec's **Types** section and should say so. The implementer should record it as `DEVIATION: spec pins Comparison(messages, differences, edited) / statement needs the paired photo count / added <name>`, so the code review reads it as deliberate rather than as drift.
   - **A natural reading fails a gate.** The plan calls it a "private … field". A plan that offers "`photos` … or similar" and "the implementer may choose the mechanism" invites `_photos`. Under `typeCheckingMode = "strict"`, Pyright's `reportPrivateUsage` treats a single-underscore member as protected. Reading `comparison._photos` from the module-level `statement` function, or passing `_photos=` in a test, is then an error. Pin one concrete form instead, for example `photo_messages: int = field(default=0, compare=False, repr=False)`. It should be a public name, documented as the number of paired messages where either side holds a `Photo` and set only by `compare`. The existing `field(init=False, repr=False, compare=False)` in `profiles/traders_team/table.py` shows the repository already uses this style.
   - **The default hides misuse.** With `default=0`, any `Comparison` built without the count never collapses the photo lines, and nothing reports it. Since `compare` is the only producer, the plan should state that `compare` always passes the count explicitly. The collapse tests should go through `compare(...)`, never a hand-built `Comparison`. The test list implies this; the plan should say it.

   Fix: in the `Types` task, add this field to `Comparison` with its exact name, type and meaning. Delete "or similar" and "the implementer may choose the mechanism". Instruct the implementer to log the `DEVIATION`.

### Positive Notes
- The pairing and field rules match the spec exactly:
  - The fields come in the closed order.
  - Time compares as an instant, because comparing aware datetimes compares UTC instants.
  - `Photo`'s path is never read.
  - `photo size` is set when either size is `None`.
  - The one-side markers are right, `messages` is the size of the union, and `edited` counts the live side only.
- Using dataclass equality for `media` is correct. Two dataclasses of different classes are never equal, so `Photo` against `AbsentMedia` and a `None` mismatch both fall out cleanly.
- The collapse condition is sound: the photo-holding paired differences must number exactly the paired photo count, and each must have `fields == ("photo size",)`. A Photo against non-Photo pair carries `media`, which correctly blocks the collapse. The `unknown` rendering and "lowest id first" also match the spec.
- The test list covers each case the spec names, plus a few the spec leaves implicit:
  - the other difference lines after the cause line;
  - an `unknown` size;
  - an export-side `edited=True` that is not counted.
- Keeping out a Telethon import and the pyright pragma is correct for this module.

## Deferred observations
- Affects: `.ai-factory/specs/trickster77777/0063-state-whether-live-receipt-matches-the-export.md` — The spec's **Types** section fixes `Comparison(messages, differences, edited)`, but its **Statement** collapse rule ("every such paired message differs in `photo size` alone") and its test ("per-message lines when one photo message agrees") need the number of paired photo messages, which those three fields do not carry. Changes run docs → roadmap → code, so the field the implementation adds (see Critical Issue 1) belongs in the spec's Types section too. That keeps the spec as the one home of the `Comparison` surface rather than leaving the code ahead of it.