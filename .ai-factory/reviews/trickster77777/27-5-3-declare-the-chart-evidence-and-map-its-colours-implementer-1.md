I added the evidence types, the optional `evidence` parameter and the colour palette, and wrote `tests/test_profile_palette.py`. `uv run pyright` reports 0 errors, `uv run ruff check .` passes, and `uv run pytest` passes all 490 tests.

- **Evidence types:** `src/analyst/domain/signals/evidence.py` holds `Colour`, `PriceTag`, `ChartEvidence` and `parse_price`, and imports only the standard library. `__init__.py` re-exports the four names.
- **`parse_price`:** it requires digits after the dot, so "5." gives `None`. A code comment says so without citing the plan.
- **Signature:** `ChannelProfileProtocol.interpret`, `TradersTeamProfile.interpret` and `read` now take `evidence: ChartEvidence | None = None`. `interpret` passes it on to `read`, which doesn't use it yet. The existing callers in the tests are unchanged.
- **Palette:** `src/analyst/profiles/traders_team/palette.py` holds `ColourClass`, `colour_class` and one module-level table of every bound. Red has two hue intervals, 0–12 and 350–360. All bounds are inclusive.
- **Tests:**
  - The class centres and the colours that map to no class are covered.
  - There are 20 parametrized bound cases. Each asserts the computed hue, saturation or value is on the intended side of the bound before asserting the class. For example, `(255, 51, 0)` computes to a hue just under 12 and is red, and `(255, 52, 0)` is `None`.
  - The `parse_price` cases are covered.
  - A `ChannelProfileProtocol`-typed profile is called for 8700 and 8806, and each result equals the call without evidence.

I made no changes under `.ai-factory/`. No file disagreed with the plan, so there are no `DEVIATION` lines.