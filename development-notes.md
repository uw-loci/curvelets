# Development Notes

Running log of active tasks and committed changes across agent sessions.
All agents must keep this file updated per [`AGENTS.md`](./AGENTS.md).

---

## Active / Unfinished Tasks

### [3DSynFiberGen] Fix 3D Fiber Generation, Rendering, Postprocessing, Export & UI Issues
- **Status**: `in-progress` (Phase 1 complete; starting Phase 2)
- **Branch**: `3Dfiber_validation`
- **Scope**: `src/CurveAlign_CT-FIRE/3Dfibertracking/SyntheticFiberGen/3DSynFiberGen/`
- **Confirmed Design Decisions**:
  1. `alignment3D` calibration: map `[0, 1]` directly to 3D nematic order parameter $S = \frac{1}{2}(3\langle\cos^2\theta\rangle - 1)$.
  2. 3D branching (`branchingProbability`): generative branching during fiber generation.
  3. 3D Match Real Data tab: gate/disable 2D-only CT-FIRE controls in 3D mode (like Stage 2 cGAN) and guard 3D viewer against 2D/RGB inputs.
  4. 3D blur convention (`blurRadius`): standardize to `sigma = value` (matching current 2D).
- **Remaining Phases**: Phase 2 (Tasks 2.1–2.3), Phase 3, Phase 4, Phase 5, Phase 6, Phase 7.
- **Exact Next Step**: Phase 2 — Task 2.1 (calibrated 3D Dimroth-Watson axial alignment + consistent single/batch RNG seeding).

---

## Committed Changes Log

> **Entry Template** (add newest entries at the top of this section):
>
> ```markdown
> ### YYYY-MM-DD — `<short-sha>` <commit subject>
> - **Branch**: `<branch>`
> - **Issue / Task**: <brief description of bug or feature>
> - **Summary**: <what changed and which files were touched>
> - **Verification**: <tests/commands run and outcome>
> - **Follow-up**: <optional remaining items, or "None">
> ```

### 2026-11-20 — `8887cf8` 3dsynfibergen(distributions): guard flat piecewise-linear segments against div-by-zero
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Phase 1 (A7) — `PiecewiseLinear.sample()` divided by zero (`2 * a`) when a segment was flat (`y1 == y2`), producing `nan`/`inf`.
- **Summary**: Added linear fallback for `abs(a) < 1e-12`, guarded single-point/zero-width/zero-integral cases in `core/distributions.py`, and added unit tests in `tests/unit/test_distributions.py`.
- **Verification**: Full suite `python -m unittest discover -s tests -p "test_*.py" -v` — 20 tests run, 18 passed, 2 skipped (PyQt6).
- **Follow-up**: Phase 1 complete. Proceeding to Phase 2.

### 2026-11-20 — `75eb040` 3dsynfibergen(fiber): fix from_dict orientations and zero-delta smoothing guards
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Phase 1 (A5–A6) — `Fiber.from_dict()` left `orientations_*` undefined (crashing `to_dict()`), and 3D smoothing raised `ValueError` on zero-length or empty segment deltas.
- **Summary**: Initialized `orientations_*` in `Fiber.__init__`, restored/recomputed orientations in `Fiber.from_dict()`, guarded `local_diff_sum()` against zero-length vectors, guarded bubble/swap smoothing when `len(deltas) < 2` in `generation/fiber.py`, and added unit tests in `tests/unit/test_3d_generation_math.py`.
- **Verification**: `python -m unittest tests/unit/test_3d_generation_math.py -v` — 2/2 passed.
- **Follow-up**: None.

### 2026-11-20 — `697a4dd` 3dsynfibergen(smoothing): preserve raw fibers to prevent double smoothing and topology re-snap
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Phase 1 (A4) — `_build_render_fiber_image()` re-applied smoothing (quadrupling spline points a second time) and `apply_topology_3d()` on already-smoothed fibers.
- **Summary**: Saved pre-smoothing `raw_fibers` (and `raw_topology_links`/`raw_joint_points` in 3D) in `sample_2d.py`, `joints_2d.py`, and `sample_3d.py`; updated `generation.py` to snapshot `raw_fibers` and `export.py` to skip re-smoothing/re-attaching when UI smoothing signature is unchanged; added regression test in `tests/unit/test_3d_topology.py`.
- **Verification**: `python -m unittest tests/unit/test_3d_topology.py tests/smoke/test_generate_2d.py tests/smoke/test_generate_3d.py -v` — 3/3 passed.
- **Follow-up**: Phase 6 will also reuse cached 3D rendered volumes when only view/overlay settings change.

### 2026-11-20 — `35ada6a` 3dsynfibergen(params): fix 3D meanDirection/alignment3D validation and default parity
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Phase 1 (A3) — `meanDirection` rejected negative/unnormalized 3D vectors while accepting `[0, 0, 0]`, `alignment3D` was unvalidated, `minAngleChange <= maxAngleChange` and `downSample <= 1.0` were unchecked, and defaults disagreed across `3d.json`, `FiberImage3D.Params`, and `ImageCollection3D.Params`.
- **Summary**: Updated `FiberImage3D.Params.__init__` (`imageDepth=256`) and `verify()` in `generation/sample_3d.py`, removed conflicting angle overrides in `ImageCollection3D.Params.__init__` (`generation/collections.py`), and added unit tests in `tests/unit/test_3d_params.py`.
- **Verification**: `python -m unittest tests/unit/test_3d_params.py tests/smoke/test_generate_3d.py -v` — 5/5 passed.
- **Follow-up**: None.

### 2026-11-20 — `358f136` 3dsynfibergen(export): guard _sample_annulus against out-of-bounds coordinates
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Phase 1 (A1) — 3D export crashed with `ValueError: negative dimensions are not allowed` in `_sample_annulus` when fiber points fell > `far_radius` outside volume bounds.
- **Summary**: Added early empty-bounds guard (`min > max -> (nan, nan)`) for both 2D and 3D branches in `export/_builder_utils.py`, replaced `np.indices` with broadcasted 1D `np.arange` ranges, and added regression tests in `tests/unit/test_3d_export_metrics.py`.
- **Verification**: `python -m unittest tests/unit/test_3d_export_metrics.py -v` — 2/2 passed.
- **Follow-up**: Phase 5 will add downsampled coordinate scaling and anisotropic physical unit fixes to `sample_builders.py`.

### 2026-11-20 — `2fd2a35` chore(agents): add cross-agent instructions, dev notes log, and session hooks
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Establish repository-wide agent rules (`AGENTS.md`), mandatory `development-notes.md` logging, and lifecycle hooks so Antigravity, GitHub Copilot, Claude Code, and other agents follow atomic one-issue commits and seamlessly resume context in new chats.
- **Summary**: Added root `AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`, subproject `3DSynFiberGen/AGENTS.md`, `development-notes.md` (seeded with the active 3D fiber generator audit/plan), cross-agent hook scripts (`.agents/scripts/session_context.py`, `.agents/scripts/check_dev_notes.py`), Antigravity hooks (`.agents/hooks.json`), and Claude Code hooks (`.claude/settings.json`).
- **Verification**: Validated `.agents/hooks.json` and `.claude/settings.json` JSON structure and executed `session_context.py` and `check_dev_notes.py` for both `--format antigravity` and `--format claude` payloads; all checks passed.
- **Follow-up**: Await user choices on the 4 open 3DSynFiberGen 3D design decisions before starting Phase 1 fixes.
