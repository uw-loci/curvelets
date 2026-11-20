# Development Notes

Running log of active tasks and committed changes across agent sessions.
All agents must keep this file updated per [`AGENTS.md`](./AGENTS.md).

---

## Active / Unfinished Tasks

### [3DSynFiberGen] Fix 3D Fiber Generation, Rendering, Postprocessing, Export & UI Issues
- **Status**: `awaiting-decision` (audit & 7-phase plan completed; no code edits yet)
- **Branch**: `3Dfiber_validation`
- **Scope**: `src/CurveAlign_CT-FIRE/3Dfibertracking/SyntheticFiberGen/3DSynFiberGen/`
- **Confirmed Issues Summary**:
  - **Phase 1 (Crashes & Params)**: `_sample_annulus` negative-dimension crash on out-of-bounds/downsampled 3D export (`export/_builder_utils.py:127`); `meanDirection` rejects negative components while `alignment3D` is unvalidated (`generation/sample_3d.py:250-265`); double smoothing & double `apply_topology_3d()` in `_build_render_fiber_image()` (`app/controllers/export.py:132-156`); `Fiber.from_dict()` missing `orientations_*` (`generation/fiber.py:306`); zero-delta crashes in 3D smoothing; piecewise-linear div-by-zero (`core/distributions.py:255`).
  - **Phase 2 (3D Geometry & Topology)**: `generate_endpoint_constrained_curve_3d()` produces straight needles (`~0.9991` vs requested `0.94-0.99`), ignores `minAngleChange`, cancels `curvature`/`maxAngleChange` via capped binary search (`high_scale=4.0`); `sample_oriented_direction()` severely over-aligns (`alignment3D=0.5` -> nematic `S=0.946`); `apply_topology_3d()` rarely connects in sparse volumes and kinks 2-point/neighbor segments.
  - **Phase 3 (3D Rasterization & Memory)**: single-fiber segment overlap doubles intensity at vertices (`[100, 200]`); non-monotonic width discontinuity at `2.5 px` (`2.4 px` -> 5 voxels vs `2.6 px` -> 1 voxel); `np.indices()` memory explosion; eager `(D,H,W)` zero allocation in `FiberImage3D.__init__()` bloating IPC; hardcoded 1-slice 3D scale bar.
  - **Phase 4 (Postprocess & PSF)**: `_update_fiber_params_from_ui()` omits all PSF fields; `PSFManager.apply()` rescales intensities to `[0, 255]` and never calls `set_last_psf_stats()`; Richards-Wolf Debye weights & voxel-scale mismatch in `psf_kernels.py`; 3D blur sigma (`radius/3`) differs 3x from 2D; 3D `downSample` uses integer striding (`0.75` is a no-op); `scipy.stats.poisson.rvs` `int64` memory overhead.
  - **Phase 5 (Metrics & Export)**: `_global_alignment_score()` cancels antiparallel axial 3D fibers to `0.0`; arithmetic mean of `atan2` angles; anisotropic `voxel_size_z_um` ignored in `s_um`/`contour_length_um` & OME-TIFF metadata; validation metrics force rendering disabled outputs; O(N^2*S^2) topology/contact loops; `FiberImage3D.to_csv_data()` mixes 2D/3D metrics.
  - **Phase 6 (3D UI, Napari & Async)**: 3D Match Real Data controls un-gated (crashes / 2D-as-3D RGB preview); synchronous 3D render + 6.35s vectorial PSF on Qt main thread; broken render cache + double redraw on `preview_3d_view_combo`; camera reset on every redraw; `toggle_mode()` discards unsaved UI edits; 3D joints hidden.
  - **Phase 7 (Tests)**: headless unit/regression tests covering all 6 phases above.
- **Open Design Decisions (waiting on user input before Phase 1 starts)**:
  1. `alignment3D` calibration: map `[0, 1]` to 3D nematic order parameter $S = \frac{1}{2}(3\langle\cos^2\theta\rangle - 1)$ *(recommended)* vs $\langle|\cos\theta|\rangle$.
  2. 3D branching (`branchingProbability`): generative branching during fiber generation *(recommended)* vs improved post-hoc endpoint snapping.
  3. 3D Match Real Data tab: gate/disable 2D-only CT-FIRE controls in 3D *(recommended)*, and optionally allow loading 3D TIFF stacks as `"Input Image"`.
  4. Blur convention (`blur` vs `blurRadius`): standardize 3D to `sigma = value` (matching 2D) vs keep `sigma = value / 3.0`.
- **Files Modified So Far**: none yet (agent setup committed in `2fd2a35`).
- **Exact Next Step**: Confirm the 4 design decisions with the user, then execute Phase 1 (one atomic commit per issue/task, logging each commit below).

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

### 2026-11-20 — `2fd2a35` chore(agents): add cross-agent instructions, dev notes log, and session hooks
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Establish repository-wide agent rules (`AGENTS.md`), mandatory `development-notes.md` logging, and lifecycle hooks so Antigravity, GitHub Copilot, Claude Code, and other agents follow atomic one-issue commits and seamlessly resume context in new chats.
- **Summary**: Added root `AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`, subproject `3DSynFiberGen/AGENTS.md`, `development-notes.md` (seeded with the active 3D fiber generator audit/plan), cross-agent hook scripts (`.agents/scripts/session_context.py`, `.agents/scripts/check_dev_notes.py`), Antigravity hooks (`.agents/hooks.json`), and Claude Code hooks (`.claude/settings.json`).
- **Verification**: Validated `.agents/hooks.json` and `.claude/settings.json` JSON structure and executed `session_context.py` and `check_dev_notes.py` for both `--format antigravity` and `--format claude` payloads; all checks passed.
- **Follow-up**: Await user choices on the 4 open 3DSynFiberGen 3D design decisions before starting Phase 1 fixes.
