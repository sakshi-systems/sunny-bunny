## Plan Review Summary

**Files reviewed:** the task spec (0034), roadmap line 5.3, `ARCHITECTURE.md`, `RULES.md`, `pyproject.toml`, `domain/signals/__init__.py` and `results.py`, `ports/profile.py` and `ports/__init__.py`, `profiles/traders_team/profile.py` and `reading.py`, `tests/test_profile_outcomes.py`, and the call sites of `read` and `interpret` across `tests/`.
**Risk level:** 🟢 Low

### Context Gates
- **Architecture — OK.** `ARCHITECTURE.md` § dependency rules says a profile may import "the domain (… the chart evidence), `ports` and the standard library". The palette's dependencies are exactly that: `analyst.domain.signals` plus `colorsys`. Keeping `domain/signals/evidence.py` on the standard library alone matches the module outline, which describes `domain/signals/` as "broker-shaped results and extraction interpretation". It also respects the import cycle the spec names (`domain/channel/facts.py` imports `domain/signals`).
- **Rules — OK.** `RULES.md` sets no project-specific rules.
- **Roadmap — OK.** The plan matches the open line **5.3 — Declare the chart evidence and map its colours** in `.ai-factory/roadmaps/` (Phase 5). Its `Spec:` tag resolves to `specs/trickster77777/0034-…`, and every value in the plan comes from that spec's § "After": fields, signature, palette table and test cases.

### Critical Issues
None.

### Checks against the code
- **Signatures.** `ports/profile.py` currently imports only `Outcome` from `analyst.domain.signals`, so extending it to `ChartEvidence, Outcome` is correct. `TradersTeamProfile` is the only implementer of `ChannelProfileProtocol`. `read(observation)` in `profile.py` is the only production caller of `read`. The plan gives the Protocol and the class the same `= None` default, which meets the spec's § "Contact" requirement.
- **Import order.** ruff selects `E4, E7, E9, F, I`, with isort's default order-by-type. The existing `__init__.py` already shows this: `ENTRY_CLASSES` comes before `ActionClass`. So `ENTRY_CLASSES, ChartEvidence` in `reading.py`, and `parse_price` after the classes in the `.evidence` lines (which go before `.results`), are both what ruff settles on.
- **Unused parameter.** Neither the ruff selection nor strict pyright reports an unused function parameter, so the plan is right that no `del` or suppression is needed.
- **Dataclass style.** `@dataclass(frozen=True, slots=True)` is the style `results.py` already uses.
- **"Unchanged without evidence" fixture.** I ran the sample: 8700 returns a `tuple` (facts) and 8806 returns `Outcome(kind='no signal', reason='commentary', …)`. The `SAMPLE` path and the module-scoped `SavedExportReader` fixture in `test_profile_outcomes.py` exist as the plan describes. The non-vacuity assertions and the call through `ChannelProfileProtocol` are useful additions.
- **Bound arithmetic.** I computed each worked example with `colorsys`:
  - `(255,51,0)` → hue 11.999999999999996; `(255,52,0)` → 12.235.
  - Saturation for (255, 51) → exactly `0.8`, so `>= 0.8` holds; for (255, 52) → 0.796.
  - Value: 217 → 0.851, 216 → 0.847, 230 → 0.902, 229 → 0.898.
  - Cyan's value bound behaves the same way: 128 → 0.502, 127 → 0.498.
  - Every other hue bound has an integer pair straddling it, about 0.235° apart at full saturation. For example `(127,255,0)` gives 90.12 and `(128,255,0)` gives 89.88.

  The plan's rule — first assert which side of the bound the computed HSV coordinate falls on, then assert the class — is the right guard against float noise. The hue ranges are separated by gaps, so a colour just beyond any bound cannot land in another class.
- **`parse_price`.** `re.fullmatch(r"\d[\d,]*(?:\.\d+)?|\.\d+", …)` anchors both alternatives to the whole string. I checked it against every positive and negative case in the spec: «1,2» → 12, «40 000» / «12:34» / «» / «1.2.3» / «8.2a» → `None`. The plan flags «5.» as ambiguous in the spec and resolves it to "digits required after the dot". That is a defensible reading of "at most one dot and digits", and no spec case contradicts it.

### Positive Notes
- Putting every palette bound in one module-level table, with red's two hue intervals as data rather than a special case, keeps each number in one place. The later fill tasks (0035–0037) can read classes without duplicating thresholds.
- The plan stays within the task's boundary. It doesn't create `chart.py` or `fill`, which belong to 0035, and `accounted(observation)` keeps its parameter as the spec requires.
- Comments and docstrings are explicitly kept free of plan-layer references, and the test comments follow the existing `# O<n> — <ruling>:` style seen in `test_profile_carried_tag.py`.
- The list of existing callers under **Thread the optional evidence parameter** is incomplete. `tests/test_profile_entries.py` also calls `read(...)` and `PROFILE.interpret(...)`. This doesn't change any work: the plan's claim that every caller stays valid holds because of the `= None` default, and no caller needs editing.

PLAN_REVIEW_PASS