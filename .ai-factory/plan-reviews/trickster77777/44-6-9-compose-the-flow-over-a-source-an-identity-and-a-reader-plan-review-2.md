## Code Review Summary

**Files Reviewed:** 6 planned files: `src/analyst/adapters/telegram/saved_export.py`, `src/analyst/app/composition.py` (new), `src/analyst/app/__init__.py`, `tests/test_saved_export_reader.py`, `tests/test_composition.py` (new) and `pyproject.toml`. I also read the code around them: `app/flow.py`, `config/settings.py`, `ports/*`, the `__init__.py` files of the `ocr`, `output` and `telegram` adapters, `adapters/ocr/reader.py`, `adapters/output/serializer.py`, `profiles/traders_team/profile.py`, `domain/channel/engine.py`, `tests/test_observation_flow.py`, `tests/test_settings.py` and `tests/test_profile_entries.py`.
**Risk Level:** 🟢 Low

### Context Gates
- **Architecture: OK.** ARCHITECTURE "Dependency Rules" says the flow depends only on the domain and `ports`, and that only composition may depend on adapters, profiles and `config`. The plan leaves `flow.py` unchanged and limits the composition imports to the allowed layers. Nothing under `adapters/` or `profiles/` imports `analyst.app`, so the new re-exports cannot create an import cycle.
- **Rules: OK.** `.ai-factory/RULES.md` exists and sets no rule that conflicts with the plan.
- **Roadmap: OK.** The plan matches task 6.9 in `.ai-factory/roadmaps/trickster77777.md`. Its `Spec:` tag points to `0052-…`, and the plan covers every "After" item in that spec. The plan also fixes the environment-isolation gap from plan-review 1 with the autouse `clear_settings_environment` fixture.

Checks against the code that hold:
- When `channel_id` is unset, `observations()` checks the title on every page. The plan keeps that loop and gives `_source` the first page's already-parsed document, so the error message and its type are unchanged.
- `AnalystSettings` rejects `telegram` mode without a `channel_id`, so the telegram test has to pass a `channel_id`. The plan does this.
- A text-only entry with `evidence=None` still produces facts: `read()` fills the gaps with `CHART_NOT_SETTLED`, and `DealEngine.step` turns them into a `Result`. A stub source whose messages all have `media=None` can therefore produce result lines without calling `FailingReader`.
- `map(serialize, …)` is accepted as `Iterator[str]`. Ruff's `select` list (`E4, E7, E9, F, I`) contains no rule that flags `map`.
- The slow test uses the `slow` marker that `pyproject.toml` already registers.

### Critical Issues

**1. In the "Order and lines" test, the middle message can be a commentary message, but the spec requires a not-processed one.**
The spec's test clause says: "a **not-processed** message prints between the results around it". The plan allows "a commentary *or* out-of-vocabulary message". In `TradersTeamProfile.interpret`, a commentary line matches an `OUTCOME_ROWS` pattern and becomes `Outcome(kind="no signal", …)`, not `"not processed"`. A test built on commentary passes but checks the wrong surface. It never shows that a message the profile does not process still produces a line at its place in the order.

Fix: require the middle message to be outside the vocabulary. Its text should match no read rule and no outcome row, and it should have no tag and `reply_to=None`, so `_not_processed` returns a plain `Outcome`, not a `MissedMessage`. Assert both `"type": "outcome"` and `"kind": "not processed"` on the middle line.

**2. Nothing stops the "another resulting message" from reusing the first entry's tag.**
The plan says to take "an entry text that profile tests already use, with a tag". It does not say the second resulting message needs a different tag. If the implementer posts the same entry twice, `DealEngine` (around line 204) returns `Outcome(reason="repeated announcement")` for the second one. The third line is then an outcome, and the "outcome between two results" assertion fails. The equality check against `ObservationFlow` still passes. The failure would be loud, but the plan sends the implementer straight into it.

Fix: say that the two entries carry different tags. For example, use the `#1000pepe_l_25` text from `test_observation_flow`/`test_saved_export_reader` and a `#vet_l_5` entry from `test_profile_entries.py`.

### Positive Notes
- One `_source` helper feeds both `identity` and `observations()`, and `observations()` passes in the document it already parsed. The two values cannot drift apart, and the page is not parsed twice.
- `compose` is required to be a plain function, and the "unregistered identity" test calls it without `next()`. Together they prove the error comes before the first line.
- `FailingReader` and `FailingSource` make an unexpected call fail loudly instead of passing silently.
- The telegram test checks both that a `ValueError` is raised and that it is not an `UnknownSourceIdentityError`. This catches the subclass slipping through `pytest.raises(ValueError)`.
- Storing `identity` on `UnknownSourceIdentityError` gives task 6.10's CLI what it needs to print the identity to standard error. The plan does not pull any of 6.10's scope into this task.