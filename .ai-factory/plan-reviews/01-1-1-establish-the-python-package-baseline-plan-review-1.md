## Code Review Summary

**Scope:** Plan review of `01-1-1-establish-the-python-package-baseline.md`.
**Files Reviewed:** 23 instruction, planning and repository-context files, including both new plan artifacts in full.
**Risk Level:** 🟡 Medium

### Context Gates

- Architecture: aligned with [Architecture — Folder Structure](../ARCHITECTURE.md#folder-structure). The proposed `src/analyst` package preserves the intended transfer boundary without importing lab infrastructure or sibling repositories.
- Rules: checked ancestor and repository instructions, `.ai-factory/RULES.md`, and the referenced Analyst stack and architecture. No project-specific review skill-context file exists. No convention violation identified.
- Roadmap: the plan matches task **1.1 — Establish the Python package baseline** in the default [roadmap](../ROADMAP.md#phase-1--prepare-the-transferable-product-project) and follows its [task spec](../specs/0001-python-package-baseline.md). Tasks 1.2 and 1.3 own settings, development gates and command documentation. The named product roadmap is separate downstream work.
- Repository state: `git diff HEAD` is empty; `git status` shows only the untracked plan directory. The package files do not exist yet. Existing ignore rules exclude the representative local environments and caches while leaving all four proposed deliverables visible.

### Critical Issues

No critical security, migration or runtime issue identified. One medium-severity plan finding remains below.

### Findings

**Medium — The proposed lock step does not record the resolved build environment required by the task spec.**

Location: [plan — Dependency resolution and installation](../plans/01-1-1-establish-the-python-package-baseline.md#dependency-resolution-and-installation), together with its **Package definition** step.

The task spec's **After** section requires `uv.lock` to record the resolved build environment. The plan declares an unconstrained `hatchling` build requirement and relies on `uv lock`, `uv lock --check` and `uv sync --locked`. Those commands do not lock isolated build dependencies merely because they appear in `[build-system].requires`.

Reproduced outside the checkout with the exact proposed metadata, uv 0.13.6 and Python 3.12.16: `uv lock --python 3.12` succeeded and generated a lockfile containing only `tradeoxy-analyst-signals` at the editable source `.`. `uv lock --check` also succeeded. Neither Hatchling nor its transitive dependencies appeared. Consequently, the planned checks can pass while subsequent clean builds resolve a different build toolchain. uv documents build dependency resolution and separate [build constraints](https://docs.astral.sh/uv/reference/settings/#build-constraint-dependencies).

Extend the plan with an explicit mechanism to record and reuse the resolved backend and transitive build dependency versions within the permitted package files. For example, verified exact build constraints in `pyproject.toml` can be recorded by uv in the generated lockfile. Add a check that both isolated installation and distribution builds honor that recorded build resolution; a successful lock freshness check alone does not establish it. Keep these as build requirements, without adding runtime dependencies.

### Positive Notes

- Explicit wheel package selection handles the different distribution and import names.
- Artifact inspection and an installed-wheel import outside the checkout address failures that an editable import could miss, including omission of `py.typed`.
- The plan preserves Python 3.12+, repository hygiene and the separation of package setup from later settings and gates.
- No persistence, network service, credential handling or application behavior is introduced, so no migration or application security work is missing from this task.

Validation was limited to repository inspection, installed CLI help, ignore checks and the temporary lockfile reproduction. No application files were created or changed in the repository.
