# Development Notes

Running log of active tasks and committed changes across agent sessions.
All agents must keep this file updated per [`AGENTS.md`](./AGENTS.md).

---

## Active / Unfinished Tasks

*(None currently active — all 7 phases of the `3DSynFiberGen` 3D remediation plan are complete.)*

---

## Deferred / Optional Follow-ups

Minor sub-items from the `3DSynFiberGen` 3D audit intentionally left untouched or deferred for later review:

- [ ] **`E6` — Standardize `dims_px` axis ordering across 2D extractors**: `export/sample_builders.py` uses `(X, Y, Z)` while `extractors/ct_fire.py` and `extractors/param_suggestions.py` use `(Z, Y, X)`. Left untouched to keep 2D CT-FIRE extraction unchanged per `CLAUDE_EXTRACTOR.md`.
- [ ] **`G2` (partial) — Anisotropic voxel `scale=(dz, dy, dx)` in Napari 3D layers**: Physical spacing is applied to all 3D physical metrics and written to OME-TIFF (`PhysicalSizeX/Y/Z`), while Napari viewer layers (`app/preview/napari_bridge.py`) currently display in isotropic voxel coordinates.
- [ ] **`F4` (partial) — Dedicated async `RenderWorker3D` for post-processing/PSF tweaks**: Initial 3D volume rasterization now pre-renders in `GenerationWorker` and is cached, and vectorial PSF runs in ~0.23 s, so post-processing edits currently run synchronously on the cached volume.
- [ ] **Live GUI verification in `PyQt6` + `napari` environment**: Launch the app and run the 3 GUI tests skipped in headless CLI Python (`tests/unit/test_distribution_dialog.py`, `tests/unit/test_embedded_preview.py`, and `test_update_fiber_params_from_ui_syncs_psf_fields` in `tests/unit/test_3d_postprocess_psf.py`) to visually verify the 3D Napari viewer, camera preservation, and `'Joint Points'` layer.
- [ ] **Implement session restore loading (`metadata/session_params.json`)**: Update `Session → Parameters: Open...` (`app/controllers/params.py:load_pressed`) so selecting an exported `metadata/session_params.json` restores `current_mode` (2D/3D), `params_2d` & `params_3d`, preview/overlay/joints UI toggles, and export detail (and auto-detects 2D vs. 3D when opening flat `2d.json`/`3d.json` parameter files).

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

### 2026-12-01 — `589bbe4` 3dsynfibergen(ui): move Image Dimensions to top of Structure tab
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: `Image Dimensions` (`Image width`, `Image height`, `Image depth`, `Image buffer`) are generation-time controls that require clicking `Generate...`, so placing them in the `Outputs` subtab next to live render toggles caused confusion.
- **Summary**: Moved the `Image Dimensions` `QGroupBox` from `build_outputs_tab()` to the top of `build_structure_tab()` (above `Values`) in `app/ui_sections/create_structure.py` while keeping all widget attributes and other controls unchanged; updated the UI location in `docs/3d_generation_guide.md`.
- **Verification**: `py_compile` + `python -m unittest tests/unit/test_signal_bindings.py -v` — passed.
- **Follow-up**: None.

### 2026-12-01 — `38a2ba6` docs(3dsynfibergen): use fiber-level end-to-end terminology instead of chord
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Replace geometry jargon ("chord") with clearer fiber-analysis terminology ("fiber-level" / "end-to-end fiber vector") in the 3D guide and recovery test.
- **Summary**: Updated `docs/3d_generation_guide.md` and `tests/unit/test_3d_exported_stats_recovery.py` to refer to fiber-level end-to-end vectors (`fiber_vectors`, `s_fiber`, `dir_fiber`).
- **Verification**: `python -m unittest tests/unit/test_3d_exported_stats_recovery.py -v` — 2/2 passed.
- **Follow-up**: None.

### 2026-12-01 — `691abc5` 3dsynfibergen(tests): verify recovering 3D generation stats from exported data files
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Add an automated verification test checking whether exported 3D fiber data files (`geometry/centerlines.json`, `geometry/fiber_segments.csv`, `metrics/*.csv`) accurately recover input statistical generator settings (orientation, alignment, length, straightness, width, intensity, branching) and documenting expected chord-vs-segment and blur/overlap differences.
- **Summary**: Added `src/CurveAlign_CT-FIRE/3Dfibertracking/SyntheticFiberGen/3DSynFiberGen/tests/unit/test_3d_exported_stats_recovery.py` verifying independent 3×3 orientation-tensor recovery from saved files and testing blur vs. geometric metric separation.
- **Verification**: `python -m unittest tests/unit/test_3d_exported_stats_recovery.py -v` — 2/2 passed in 2.95s.
- **Follow-up**: None.

### 2026-12-01 — `e354cdc` docs(3dsynfibergen): add Conda environment.yml and Python environment setup guide
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Add an environment setup guide and Conda spec for creating the 3D fiber generator GUI/CLI Python environment.
- **Summary**: Created `src/CurveAlign_CT-FIRE/3Dfibertracking/SyntheticFiberGen/3DSynFiberGen/environment.yml` (`synfibergen3d`, Python 3.11, editable install with `[gui]`) and added Conda, `venv`, optional extras, coexistence with MSYS2 `.venv`, and verification instructions to `README.MD` and `docs/3d_generation_guide.md`.
- **Verification**: Verified YAML syntax and commands against `pyproject.toml` extras (`gui`, `realism`, `dev`).
- **Follow-up**: None.

### 2026-12-01 — `aa521df` 3dsynfibergen(ui): add 3D meanDirection tips, info button, flexible vector parsing, and docs
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Improve UX and guidance for defining 3D `Mean direction` under `Create Structure → Structure` and eliminate bracket/whitespace parse failures.
- **Summary**: Updated `core/params.py` (`Param.parse`) to trim whitespace and accept `[x, y, z]`, `(x, y, z)`, plain `x, y, z`, or space-separated bracketed vectors; updated `app/ui_sections/create_structure.py` (`Mean direction [x, y, z]:` label, placeholder, tooltips on `Mean direction` and `Alignment 3D`, and `?` info button); toggled `mean_direction_info_button` visibility in `app/main_window.py`; updated `meanDirection` hint in `generation/sample_3d.py`; expanded `docs/3d_generation_guide.md` with direction examples and volume-dimension clarifications; added unit tests in `tests/unit/test_3d_params.py`.
- **Verification**: `py_compile` + `python -m unittest tests/unit/test_3d_params.py tests/unit/test_signal_bindings.py tests/smoke/test_params_roundtrip.py -v` — 7/7 passed.
- **Follow-up**: None.

### 2026-12-01 — `fb5f037` docs(3dsynfibergen): add 3D fiber generation algorithm and usage guide
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Document the 3D fiber generation algorithm, 2D vs. 3D comparison, Z-slice/batch parameters, running instructions, and exported result review workflow.
- **Summary**: Added `src/CurveAlign_CT-FIRE/3Dfibertracking/SyntheticFiberGen/3DSynFiberGen/docs/3d_generation_guide.md` and updated `README.MD` with quick-start commands and a link to the guide.
- **Verification**: Markdown reviewed and links verified against current repository paths.
- **Follow-up**: None.

### 2026-11-20 — `9d80c7a` 3dsynfibergen(ui): cache 3D volumes, pre-render in worker, preserve camera, add 3D joints layer
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Phase 6 (F4, G1–G8) — 3D rasterization blocked the Qt UI thread and bypassed cache when `abort_check` was passed, switching 3D view modes triggered double redraws and reset the camera, 3D overlays used wrong scaling (`(display-1)/(source-1)`) and thin lines without additive blending, 3D joints had no visualization layer, 3D mode cleared `joint_points_field`, mode toggling discarded unsaved edits, and post-processing numeric fields did not trigger redraws.
- **Summary**: Enabled 3D volume caching even with `abort_check` in `generation/sample_3d.py`; pre-rendered sample 0's active 3D volume inside `app/workers/generation_worker.py`; reused and persisted 3D raster caches in `app/controllers/export.py`; guarded `joint_points_field` in `app/controllers/generation.py`; persisted unsaved edits via `parse_params()` before mode switch in `app/controllers/session_state.py`; wired `on_3d_view_mode_changed`, `refresh_joints_overlay`, and post-processing `editingFinished` redraws in `app/main_window.py`; updated 3D centerline/joint overlay scaling (`display_dim/source_dim`) and added `get_joint_points_3d()` in `app/preview/overlays.py`; added in-place 3D rendering mode switch, camera preservation across same-shape redraws, `'linear'`/`'nearest'` interpolation split, `'additive'` centerline blending, and Napari 0.4/0.5-compatible `'Joint Points'` layer in `app/preview/napari_bridge.py`; added `tests/unit/test_3d_ui_overlays.py`.
- **Verification**: Full suite `python -m unittest discover -s tests -p "test_*.py" -v` — 43 tests run, 40 passed, 3 skipped (missing `PyQt6`/`napari`), 0 failures.
- **Follow-up**: None (all 7 phases complete).

### 2026-11-20 — `6ddbcfd` 3dsynfibergen(ui): gate 2D-only Match Real Data controls in 3D mode and guard 3D viewer
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Phase 6 (A2) — 2D-only CT-FIRE extraction, soft-IOU, Input Image, and CT-FIRE Overlay remained active in 3D mode, calling 2D renderers on `FiberImage3D` and sending 2D RGB arrays to `populate_3d_viewer`.
- **Summary**: Gated 2D-only preview targets and Match Real Data controls cleanly in 3D mode in `app/main_window.py` and `app/controllers/extraction.py` (showing clear 2D-only status), hid `show_ctfire_overlay_checkbox` in 3D, and guarded `populate_3d_viewer()` against 2D RGB arrays and `collection is None` in `app/preview/napari_bridge.py`.
- **Verification**: `py_compile` + `python -m unittest tests/unit/test_signal_bindings.py -v` — passed.
- **Follow-up**: Complete Task 6.2 (3D render caching, worker pre-rendering, Napari UX, and UI state persistence).

### 2026-11-20 — `1f32105` 3dsynfibergen(export): fix 3D nematic tensor alignment, anisotropic units, OME-TIFF spacing, and validation rendering
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Phase 5 (E1–E5) — `_global_alignment_score` canceled antiparallel 3D fibers to `0.0`, orientation means used non-circular arithmetic mean, physical 3D lengths/curvatures ignored anisotropic `voxel_size_z_um`, OME-TIFF omitted `PhysicalSize*`, downsampled image sampling used unscaled coordinates, validation metrics rendered disabled volumes, and `FiberImage3D.to_csv_data` lacked Z endpoints and 3D alignment.
- **Summary**: Switched `_global_alignment_score` in `export/_builder_utils.py` to 3x3 orientation tensor nematic order $S$; added `_axial_circular_mean_deg` and 3D `scale`-aware `_infer_units`; updated `export/sample_builders.py` for anisotropic physical lengths/curvatures and downsampled coordinate scaling; added `PhysicalSizeX/Y/Z` OME-TIFF metadata in `export/writers.py`; guarded disabled volume rendering and added `Start Z`/`End Z` + 3D tensor alignment in `generation/sample_3d.py`; expanded `tests/unit/test_3d_export_metrics.py`.
- **Verification**: `python -m unittest tests/unit/test_3d_export_metrics.py tests/unit/test_3d_generation_math.py tests/smoke/test_export_package.py -v` — 11/11 passed.
- **Follow-up**: Phase 5 complete. Proceeding to Phase 6 (3D UI gating, Napari UX, and caching/threading).

### 2026-11-20 — `5232af6` 3dsynfibergen(geometry): keep straightness=1.0 fibers strictly straight regardless of minAngleChange
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Follow-up bug caught by Phase 5 tests — `Fiber.Params` defaulted `min_angle_change=15`, causing `generate_endpoint_constrained_curve_3d()` to bend `straightness=1.0` fibers slightly.
- **Summary**: Short-circuited `generate_endpoint_constrained_curve_3d()` in `core/rng.py` to return an exact straight line whenever `straightness >= 0.9999`.
- **Verification**: `python -m unittest tests/unit/test_3d_export_metrics.py tests/unit/test_3d_generation_math.py -v` — 10/10 passed.
- **Follow-up**: None.

### 2026-11-20 — `1aad290` 3dsynfibergen(postprocess): match 3D blur sigma to 2D, use zoom downsampling, optimize Poisson noise
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Phase 4 (D4, D5, F5) — 3D blur used `sigma = radius / 3` (3x off from 2D), 3D `downSample` used integer striding (no-op for `0.75` and dropped thin fibers at `0.5`), and `scipy.stats.poisson.rvs()` allocated `int64` arrays.
- **Summary**: Updated `ImageUtility3D.gaussian_blur_3d` in `postprocess/pipeline_3d.py` to `sigma = float(radius)`; switched 3D downsampling in `generation/sample_3d.py` to `scipy.ndimage.zoom` (`order=0` masks / `order=1` volumes); switched noise generation in `generation/sample_2d.py` to `np.random.poisson` + `float32`; added tests in `tests/unit/test_3d_postprocess_psf.py`.
- **Verification**: `python -m unittest tests/unit/test_3d_postprocess_psf.py -v` — 5 passed, 1 skipped (napari).
- **Follow-up**: Phase 4 complete. Proceeding to Phase 5 (3D metrics & export).

### 2026-11-20 — `322e33f` 3dsynfibergen(psf): sync UI PSF params, preserve intensity scale, fix Richards-Wolf weights and speed
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Phase 4 (D1–D3) — `_update_fiber_params_from_ui()` ignored all PSF controls, `PSFManager.apply()` rescaled intensities to `[0, 255]` and never populated `last_psf_stats`, and `generate_psf_vectorial()` used wrong Debye weights (`1+cos` on all three integrals) and took 6.35s on a 4D array.
- **Summary**: Added full PSF UI parameter syncing in `app/controllers/export.py`; updated `postprocess/psf.py` to preserve intensity scale, support `return_float=True`, propagate `abort_check`, and record `set_last_psf_stats()`; rewrote `generate_psf_vectorial()` in `postprocess/psf_kernels.py` with exact Richards-Wolf weights (`1+cos`, `sin`, `1-cos`) and separable Simpson matrix multiplication (>50x faster); added `tests/unit/test_3d_postprocess_psf.py`.
- **Verification**: `python -m unittest tests/unit/test_3d_postprocess_psf.py -v` — 2 passed, 1 skipped (napari).
- **Follow-up**: Complete Task 4.2 (blur parity, smooth 3D downsampling, Poisson noise optimization).

### 2026-11-20 — `6f62b2b` 3dsynfibergen(memory): make FiberImage3D.image lazy and upgrade 3D scale bar
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Phase 3 (C3, F1) — `FiberImage3D.__init__` eagerly allocated `(D, H, W)` uint8 zero volumes (16–128 MB per instance, inflating IPC pickling), and the 3D scale bar was hardcoded to 10 um on 1 slice via a throwaway `FiberImage3D` instance.
- **Summary**: Made `FiberImage3D.image = None` until rendered (guarding `add_noise_3d`, `draw_scale_bar_3d`, `apply_effects_3d`), removed throwaway `FiberImage3D` in `apply_postprocessing_3d`, upgraded `draw_scale_bar_on_volume` in `rendering/raster_3d.py` to reuse `compute_scale_bar_spec` with caps and label, and added tests in `tests/unit/test_3d_raster.py`.
- **Verification**: `python -m unittest tests/unit/test_3d_raster.py tests/smoke/test_generate_3d.py -v` — 6/6 passed.
- **Follow-up**: Phase 3 complete. Proceeding to Phase 4 (postprocessing & PSF).

### 2026-11-20 — `2a75a9e` 3dsynfibergen(raster): eliminate single-fiber beading, fix width discontinuity, and remove np.indices overhead
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Phase 3 (C1, C2, F2) — Single-fiber rendering doubled intensity at vertices (`[100, 200]`), width rendering shrank from 5 voxels to 1 voxel across `2.5 px`, 1-px centerlines were over-dilated, and `np.indices` allocated gigabytes on long segments.
- **Summary**: Rewrote `rendering/raster_3d.py` with per-fiber Z-slabbed local `np.maximum` patches (zero intra-fiber beading, inter-fiber additive), continuous monotonic anti-aliased tube coverage (`radius = width / 2`), exact 26-connected 3D DDA for 1-px binary centerlines, and chunked broadcasted 1D ranges; added `tests/unit/test_3d_raster.py`.
- **Verification**: `python -m unittest tests/unit/test_3d_raster.py tests/smoke/test_generate_3d.py -v` — 5/5 passed.
- **Follow-up**: Complete Task 3.2 (lazy 3D volume allocation & 3D scale bar).

### 2026-11-20 — `a7343cb` 3dsynfibergen(topology): implement generative 3D branching and KDTree/AABB contact acceleration
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Phase 2 (B3, F3) — `apply_topology_3d()` rarely connected fibers in sparse 3D volumes, kinked/detached 2-point fibers, and `build_geometric_contact_edges_3d()` scaled as O(N^2*S^2).
- **Summary**: Added generative 3D branching (`_sample_branch_attachment_3d`) inside `FiberImage3D.generate_fibers_3d()` so daughter fibers spawn off parent interiors per `branchingProbability`; smoothed `_attach_endpoint_to_segment_3d()` and guarded 2-point fibers; accelerated `build_geometric_contact_edges_3d()` with `scipy.spatial.cKDTree` + AABB overlap pre-filtering in `generation/topology_3d.py`; added quantized joint deduplication in `sample_3d.py` and unit tests in `tests/unit/test_3d_topology.py`.
- **Verification**: `python -m unittest tests/unit/test_3d_topology.py -v` — 4/4 passed.
- **Follow-up**: Phase 2 complete. Proceeding to Phase 3 (3D rasterization & memory).

### 2026-11-20 — `fa53204` 3dsynfibergen(geometry): fix 3D curve straightness, curvature spectrum, angle bounds, and adjust_angle
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Phase 2 (B1) — `generate_endpoint_constrained_curve_3d()` produced straight needles (`~0.9991` vs requested `0.94–0.99`), ignored `minAngleChange`, canceled out `curvature`/`maxAngleChange` via capped binary search (`high_scale=4.0`), and `adjust_angle()` rotated around `current_dir` leaving angles unchanged.
- **Summary**: Rewrote `generate_endpoint_constrained_curve_3d()` in `core/rng.py` with curvature-shaped Fourier mode weighting, normalized displacement fields, dynamic exponential bracketing on resampled polylines, `maxAngleChange` mode-damping/relaxation, `minAngleChange` support, and volume boundary clamping; fixed `adjust_angle()` and `acos` clamping; passed `min_angle_change` and `volume_bounds` from `generation/fiber.py` and `generation/sample_3d.py`; added math tests in `tests/unit/test_3d_generation_math.py`.
- **Verification**: `python -m unittest tests/unit/test_3d_generation_math.py -v` — 5/5 passed.
- **Follow-up**: Complete Task 2.3 (generative 3D branching & topology acceleration).

### 2026-11-20 — `425b34b` 3dsynfibergen(rng): calibrate 3D axial alignment to nematic order S and unify batch seeding
- **Branch**: `3Dfiber_validation`
- **Issue / Task**: Phase 2 (B2, F6) — `sample_oriented_direction` produced nematic order `S=0.946` at `alignment3D=0.5`, failed to reach isotropic `0.0` or exact `1.0`, and sequential vs parallel batches diverged on sample 0 for the same seed.
- **Summary**: Replaced linear direction blending in `core/rng.py` with an exact Dimroth-Watson axial sampler calibrated via Dawson's integral so expected nematic order $S$ matches `alignment3D` across `[0, 1]`; unified sequential and parallel per-sample seed derivation via `_derive_sample_seed` in `generation/collections.py`; added statistical & reproducibility tests in `tests/unit/test_3d_generation_math.py`.
- **Verification**: `python -m unittest tests/unit/test_3d_generation_math.py -v` — 4/4 passed.
- **Follow-up**: Continue Phase 2 (Task 2.2: 3D curve geometry).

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
