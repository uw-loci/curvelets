# 3DSynFiberGen — 3D Fiber Generation Guide & Algorithm Overview

This document explains the 3D synthetic fiber generation algorithm (and how it relates to the 2D pipeline), how to run 3D generation interactively or headlessly, and how to export and review 3D results.

---

## 1. Relationship Between the 2D and 3D Algorithms

`FiberImage3D` inherits from the 2D `FiberImage` class and shares the same high-level 5-stage pipeline (**Parameters → Fiber Generation → Smoothing/Topology → Rasterization → Post-processing/Export**). However, **3D generation is not a stack of 2D slices** — every core geometric, volumetric, optical, and metrics stage uses a dedicated 3D algorithm:

| Stage | 2D Algorithm | 3D Algorithm | Key 3D Source |
| --- | --- | --- | --- |
| **1. Orientation** | Samples 2D angles around `meanAngle` using circular concentration (`alignment`). | Samples 3D unit vectors around `meanDirection` from a **Dimroth–Watson axial distribution** calibrated so the expected 3D nematic order parameter $S = \frac{1}{2}(3\langle\cos^2\theta\rangle - 1)$ matches `alignment3D` across `[0, 1]`. | `core/rng.py` (`RngUtility3D.sample_oriented_direction`) |
| **2. Fiber Curve Shape** | Step-by-step random walk / endpoint-constrained 2D polyline in the XY plane. | **Endpoint-constrained 3D Fourier curve**: constructs two orthogonal normal axes perpendicular to the fiber's end-to-end axis, synthesizes curvature-weighted sine/cosine displacement modes in 3D, dynamically brackets amplitude so contour length matches `straightness = end_to_end / length`, enforces `[minAngleChange, maxAngleChange]`, and clamps interior points inside `(W, H, D)`. | `core/rng.py` (`generate_endpoint_constrained_curve_3d`), `generation/fiber.py` |
| **3. Network Joints & Branching** | Optional pre-placed 2D joint points (`useJoints` / `jointPoints`) + 2D line-segment intersection detection. | **Generative 3D branching + proximity topology**: during `generate_fibers_3d()`, daughter fibers spawn directly off interior segments of existing parent fibers with probability `branchingProbability`, followed by optional smooth endpoint attachment and `cKDTree`/AABB 3D contact-graph detection. | `generation/sample_3d.py`, `generation/topology_3d.py` |
| **4. Smoothing** | 2D bubble, swap, and spline smoothing (`smooth()`). | 3D equivalents (`bubble_smooth_3d`, `swap_smooth_3d`, 3D spline) preserving `raw_fibers` so UI smoothing tweaks never double-smooth or re-snap topology. | `generation/fiber.py`, `generation/sample_3d.py` |
| **5. Volumetric Rasterization** | Draws each fiber onto a 2D Pillow `Image` buffer and adds it to the 2D canvas. | **True 3D volumetric tube rasterizer**: renders each fiber's 3D capsules into a local Z-slabbed buffer via `np.maximum` (anti-aliased continuous radius `width / 2`, zero intra-fiber vertex beading) and adds each fiber once into the `(Z, Y, X)` volume. 1-px binary centerlines use exact 26-connected 3D DDA traversal. | `rendering/raster_3d.py` (`render_fibers_to_volume`) |
| **6. Optical PSF & Post-processing** | 2D Gaussian blur, 2D PSF slice, noise, distance falloff, cap/normalize, 2D downsampling, optional Stage-2 cGAN realism. | **Full 3D volumetric pipeline**: 3D FFT convolution with 3D Gaussian or **Richards–Wolf Vectorial (SHG) 3D PSF** (preserving intensity scale), 3D Gaussian blur (`sigma = blurRadius`, matching 2D), 3D Poisson/Gaussian/Speckle/Salt-and-Pepper noise, 3D distance falloff, cap/normalize, 3D scale bar, and smooth `scipy.ndimage.zoom` 3D downsampling. | `postprocess/psf.py`, `postprocess/psf_kernels.py`, `postprocess/pipeline_3d.py` |
| **7. Metrics & Export** | 2D length/angle/alignment; 2D TIFF/PNG + CSV/Excel. | **3D orientation tensor** ($Q = \frac{1}{M}\sum v_i v_i^T$) nematic alignment, circular axial XY/YZ/XZ angles, anisotropic `(px_x, px_y, voxel_z)` physical lengths & curvatures, and multi-slice `ZYX` OME-TIFF stacks with `PhysicalSizeX/Y/Z` metadata. | `export/_builder_utils.py`, `export/sample_builders.py`, `export/writers.py` |

---

## 2. Step-by-Step 3D Volume Generation Flow

For each 3D sample in a batch:

1. **Sample per-fiber properties**: Draw `length`, `straightness`, `width` (plus per-segment `widthChange`), `intensity`, and a 3D unit `direction` from the calibrated Dimroth–Watson axial sampler.
2. **Place fiber endpoints in `(W, H, D)`**:
   - Either sample a free 3D start point inside the volume (respecting `imageBuffer`), **or** with probability `branchingProbability`, attach the start point onto a random interior segment of an already-generated parent fiber and record a 3D branch junction.
   - Compute the target endpoint at `start + direction * (length * straightness)`.
3. **Construct the 3D curve**: Generate a smooth 3D polyline between `start` and `end` whose contour length matches `length` (achieving the requested `straightness`), shaped by `curvature` and bounded by `[minAngleChange, maxAngleChange]`.
4. **Apply smoothing & topology**: Snapshot raw pre-smoothing fibers, apply optional 3D bubble/swap/spline smoothing, and run `apply_topology_3d()` when enabled.
5. **Rasterize into `(Z, Y, X)`**: Voxelize every 3D fiber tube into a `float32` volume (and optionally a 1-px 26-connected binary centerline volume).
6. **Apply 3D optical/imaging post-processing**: Convolve with the 3D PSF (if enabled), apply 3D blur, noise, distance falloff, intensity cap/normalization, 3D scale bar, and 3D resampling (`downSample`), then convert to `uint8` for preview and OME-TIFF export.

---

## 3. Key 3D Volume & Batch Parameters

- **`Number of images` (`nImages`)**: Number of independent **3D volumes (Z-stacks)** to generate in a batch (e.g., `1` generates one complete 3D Z-stack; `5` generates five independent 3D Z-stacks).
- **`Image width` / `Image height` / `Image depth` / `Image buffer` (`Create Structure → Structure → Image Dimensions`)**: Controls the **actual 3D voxel dimensions** used across generation, preview, and export — `(Z, Y, X) = (imageDepth, imageHeight, imageWidth)` (default `256 × 256 × 256` in `config/defaults/3d.json`; smaller sizes like `32`, `64`, or `128` render much faster), plus the empty inset margin (`imageBuffer`) around all faces. Changes take effect on the next **Generate...** click. If `downSample` is enabled with factor $f$, exported dimensions scale to $\text{round}(\text{dim} \times f)$.
  - *Note*: The `Voxel size Z/Y/X (µm)` and `Volume Z/Y/X (µm)` / `Shape Z/Y/X (px)` fields under `Create Structure → Advanced` control physical voxel spacing and the optical PSF kernel only — they do not change the fiber volume's voxel count.
- **`Mean direction [x, y, z]` & `Alignment 3D` (`Create Structure → Structure`)**:
  - `Mean direction` accepts any non-zero 3D vector in `[x, y, z]`, `(x, y, z)`, or plain `x, y, z` format (automatically normalized; negative values allowed; `[x, y, z]` and `[-x, -y, -z]` are equivalent because fibers are axial):

| Entry | Preferred Fiber Axis |
| --- | --- |
| `[1, 0, 0]` or `1, 0, 0` | Along **X** (horizontal, across width) |
| `[0, 1, 0]` or `0, 1, 0` | Along **Y** (vertical, across height) |
| `[0, 0, 1]` or `0, 0, 1` | Along **Z** (perpendicular to slices, through depth) |
| `[1, 1, 0]` | 45° diagonal in the **XY** plane |
| `[1, 0, 1]` | 45° tilted through **XZ** |
| `[1, -1, 0.5]` | Arbitrary 3D direction (auto-normalized) |

  - `Alignment 3D` (`[0, 1]`) maps directly to the 3D nematic order parameter $S$ (`0.0` = isotropic/random, `1.0` = strictly parallel to `Mean direction`).
- **`branchingProbability`**: Probability in `[0, 1]` that each newly generated fiber branches off an interior point of an existing fiber.

---

## 4. Environment Setup

Python **3.10–3.12** is recommended for the interactive `PyQt6` + `napari` GUI.

### Conda / Miniconda (Recommended on Windows)

```powershell
cd src\CurveAlign_CT-FIRE\3Dfibertracking\SyntheticFiberGen\3DSynFiberGen
conda env create -f environment.yml
conda activate synfibergen3d
```

*(Alternatively: `conda create -n synfibergen3d python=3.11 -y`, `conda activate synfibergen3d`, then `pip install -e ".[gui]"`.)*

### Standard Python `venv`

```powershell
cd src\CurveAlign_CT-FIRE\3Dfibertracking\SyntheticFiberGen\3DSynFiberGen
py -3.11 -m venv .venv-gui
.\.venv-gui\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[gui]"
```

- **Headless-only 3D generation (no GUI)**: `pip install -e .`
- **Optional extras**: `pip install -e ".[gui,realism]"` (PyTorch Stage-2 2D realism) or `pip install -e ".[gui,dev]"` (`ruff`, `pylint`).
- **Coexisting with MSYS2 `ctfire_py`**: Keep `.venv/` for `setup_ucrt64_env.sh` if you run the 2D CT-FIRE extractor subprocess, and use `synfibergen3d` or `.venv-gui/` for the main GUI app.

Verify the environment:

```powershell
python -c "import numpy, scipy, tifffile, PyQt6, napari; print('Environment OK')"
```

---

## 5. Running the 3D Fiber Generator

### Interactive GUI (Requires `PyQt6` + `napari`)

```powershell
cd src\CurveAlign_CT-FIRE\3Dfibertracking\SyntheticFiberGen\3DSynFiberGen
python app/main.py
```

1. Click the **2D / 3D mode toggle** button to switch to **3D Mode** (loads `config/defaults/3d.json`).
2. Configure geometry, `Image depth` (Z slices), and `Number of images` (3D stacks), then click **Generate**.
3. Inspect in the embedded 3D Napari viewer:
   - Switch **3D View Mode** in place (**Projection (MIP)**, **Attenuated Projection**, **Isosurface**) without re-rasterizing or resetting the camera.
   - Toggle **Show Centerline** (additive 3D paths) and **Show Joints** (3D branch/joint markers).
   - Switch **Preview Target** between **Fiber Image** and **Centerline Mask**.
   - Click **Open in Napari** for a full standalone Napari window with Z-slice sliders and contrast controls.
4. Go to the **Preview & Export** tab, pick **Concise package** or **Full geometry package** (and optionally **Choose name and location**), and click **Export Current Sample** or **Export All Samples**.

### Headless Batch / CLI

With `PyQt6` installed (writes to `output_3d/`):

```powershell
cd src\CurveAlign_CT-FIRE\3Dfibertracking\SyntheticFiberGen\3DSynFiberGen
python app/main.py config/defaults/3d.json
```

Pure headless Python (no `PyQt6` / `napari` required):

```powershell
cd src\CurveAlign_CT-FIRE\3Dfibertracking\SyntheticFiberGen\3DSynFiberGen
python -c "
from fileio.params_io import DEFAULT_3D_PATH, load_params_3d_file
from fileio.export_runner import ExportRunner3D
from generation.collections import ImageCollection3D

params = load_params_3d_file(str(DEFAULT_3D_PATH))
params.imageWidth.value = params.imageHeight.value = params.imageDepth.value = 128
params.nFibers.value = 30
params.nImages.value = 1

col = ImageCollection3D(params)
col.generate_images_3d()
ExportRunner3D().write_results(col, 'output_3d')
"
```

---

## 6. Reviewing Exported Results

Exports are written to `output_3d/save_YYYY-MM-DD_HH-MM-SS/3d_sample_000/` (or your chosen folder):

- **3D OME-TIFF Stacks (`ZYX` axes + `PhysicalSizeX/Y/Z` metadata)**:
  - `fiber_image.ome.tiff` — rendered/post-processed 3D fiber volume
  - `centerline_mask.ome.tiff` — binary 3D centerline mask
  - `centerline_instance_labels.ome.tiff`, `junction_mask.ome.tiff`, `endpoint_mask.ome.tiff` (in *Full geometry package*)
  - Open directly in **Fiji/ImageJ** or **Napari** (`napari path/to/fiber_image.ome.tiff`) to scrub through Z-slices or inspect 3D projections.
- **Ground-Truth Metrics & Metadata**:
  - `network_metrics.csv` — 3D nematic `mean_alignment`, fiber/junction/component counts, density, voxel spacing, and voxel ratios
  - `fiber_geometry_metrics.csv` — per-fiber physical/pixel lengths, straightness, circular mean XY/YZ/XZ orientations, curvature, and radius
  - `fiber_image_metrics.csv` — centerline intensity, local background, contrast, SNR, and image-domain width
  - `junctions.csv`, `endpoints.csv`, Excel summary workbook, `manifest.json`, and saved parameter JSON.

### Automated Verification

```powershell
cd src\CurveAlign_CT-FIRE\3Dfibertracking\SyntheticFiberGen\3DSynFiberGen
python -m unittest discover -s tests -p "test_*.py" -v
```
