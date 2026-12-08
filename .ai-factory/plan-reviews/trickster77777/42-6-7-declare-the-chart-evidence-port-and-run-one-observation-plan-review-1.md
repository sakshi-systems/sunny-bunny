## Plan review: 6.7, the chart evidence port and `ObservationFlow`

**Files checked:** the task spec (0050), the Phase 6 note, the 6.7–6.11 roadmap lines, `.ai-factory/ARCHITECTURE.md`, `.ai-factory/RULES.md`, `ports/` (`profile.py`, `source.py`, `__init__.py`), `domain/channel/` (`observations.py`, `facts.py`, `engine.py`, `deals.py`, `__init__.py`), `domain/signals/` (`__init__.py`, `evidence.py`, `results.py`), `adapters/ocr/reader.py`, `adapters/telegram/saved_export.py`, `pyproject.toml` and `tests/test_deal_engine_binding.py`.
**Risk level:** 🟢 Low

### Context gates
- **Architecture: OK.** Under "Dependency Rules", the observation flow may depend only on the domain and `ports`. The plan limits `flow.py` to `analyst.domain.channel`, `analyst.domain.signals`, `analyst.ports`, `collections.abc` and `typing`, which fits. "Layer/Module Communication" says the flow gets a photo's evidence through the chart port and hands it to the profile beside the observation. The plan does that.
- **Rules: OK.** `RULES.md` sets no project-specific rules.
- **Roadmap: OK.** The plan matches the open contract line 6.7 in `.ai-factory/roadmaps/trickster77777.md` and its spec 0050. It also matches the Phase 6 note's "Contracts the phase rests on":
  - a step for each observation, driven by a thin loop over the source;
  - a `match` that ends in `assert_never`;
  - an eager, single read of each photo;
  - a three-way branch on the profile's return;
  - no access to `ledger` and no serialization.
- **Downstream use: OK.** Spec 0052 builds `ObservationFlow` and calls `flow.run(source)` inside `compose`. The constructor and `run` signatures in the plan fit that use.

### Checks against the code
- **Port.** `RapidOcrChartReader.read(self, photo: Photo) -> ChartEvidence | None` is identical to the planned protocol method. `SavedExportReader.observations()` returns `tuple[MessageObservation, ...]`, which satisfies `Iterable[Observation]`. Inserting `.chart` before `.profile` and `.source` in `ports/__init__.py` keeps the imports sorted for Ruff.
- **Engine.** `DealEngine.step(facts: Sequence[Fact]) -> tuple[Result | Outcome, ...]` and `step_missed(missed: MissedMessage) -> Outcome` exist as the plan cites them.
  - `step_missed` returns `replace(missed.outcome, deals=...)` and calls `record_hole()` on each deal it resolves. Test case 6 (the outcome's `deals` names the tag, and the deal's `hole` is `True`) therefore checks real behaviour.
  - `ledger.get(tag)` exists for that assertion.
- **Type narrowing.** `ChannelProfileProtocol.interpret` takes a `MessageObservation`, so calling it inside `case MessageObservation():` type-checks. After the `isinstance` checks for `Outcome` and then `MissedMessage`, `got` narrows to `tuple[Fact, ...]`, so the final `self._engine.step(got)` type-checks.
- **Pyright probe.** I ran the probe shape myself in a temporary directory, using `uv run pyright` from the repo root so the strict config and `extraPaths = ["src"]` apply.
  - With `Observation` as the plain alias: 0 errors.
  - With `MessageObservation | Other`: exactly one error at the `assert_never` line, `Argument of type "Other" cannot be assigned to parameter "arg" of type "Never" in function "assert_never"`.
  - The plan's expected output is correct.
- **Probe files.** `ed17/decomp/probe/` exists nowhere in the repo, so the spec's file names point at scratch files from the decomposition session. Running the probe and not committing it matches the contract line's guard, which asks only that "a strict-Pyright probe passes on one kind and fails at `assert_never` on two".
- **Test fixtures.** `ChartEvidence(())`, `Fact` (via a `make_fact`-style helper), `TagReference`, `MissedMessage(outcome, references)` and a timezone-aware `MessageObservation` can all be built as the plan describes. `tests/` is inside Pyright's `include`, so the stubs are type-checked in strict mode. In particular, the stub profile's `interpret` needs to keep `evidence: ChartEvidence | None = None` to match the protocol, and the plan's Pyright gate enforces that.

### Critical issues
None.

### Positive notes
- The photo is read before the profile is called. The plan tests this read count and order across all three kinds of profile return, which is exactly where a broken order or a duplicate read would go unnoticed.
- Case 3 asks for the very same evidence object to reach the profile, so it catches a flow that would copy the evidence or rebuild it.
- Case 6 reads the ledger only to make its assertion, so the guard against the flow reading `ledger` stays intact.

PLAN_REVIEW_PASS