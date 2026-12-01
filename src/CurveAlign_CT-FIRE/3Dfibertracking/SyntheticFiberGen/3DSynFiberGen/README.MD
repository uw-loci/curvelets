# 3DSynFiberGen — Synthetic Fiber Generator (2D / 3D)

Interactive GUI and headless Python toolkit for generating synthetic 2D and 3D collagen/fiber networks with ground-truth centerlines, junctions, optical PSF simulation, and OME-TIFF/CSV/Excel export.

## Environment Setup

Python **3.10–3.12** is recommended when running the `PyQt6` + `napari` GUI.

### Option 1 — Conda / Miniconda (Recommended on Windows)

From the `3DSynFiberGen/` directory:

```powershell
conda env create -f environment.yml
conda activate synfibergen3d
```

Or create it manually:

```powershell
conda create -n synfibergen3d python=3.11 -y
conda activate synfibergen3d
pip install -e ".[gui]"
```

### Option 2 — Standard Python `venv`

```powershell
py -3.11 -m venv .venv-gui
.\.venv-gui\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[gui]"
```

> **Note on `.venv/` and 2D CT-FIRE:** If you use MSYS2 UCRT64 (`setup_ucrt64_env.sh`) to run the 2D `ctfire_py` subprocess, keep that headless environment in `.venv/` and install the GUI environment in Conda (`synfibergen3d`) or `.venv-gui/`.

### Optional Dependency Extras (see `pyproject.toml`)

- **Headless 3D generation only (no GUI):** `pip install -e .`
- **2D Stage-2 cGAN realism (`torch`, `torchvision`):** `pip install -e ".[gui,realism]"`
- **Linters (`ruff`, `pylint`):** `pip install -e ".[gui,dev]"`

### Verify Installation

```powershell
python -c "import numpy, scipy, tifffile, PyQt6, napari; print('Environment OK')"
python -m unittest discover -s tests -p "test_*.py" -v
```

## Quick Start

```powershell
# Launch interactive GUI (requires PyQt6 + napari)
python app/main.py

# Run headless batch from a parameter JSON (writes to output_2d/ or output_3d/)
python app/main.py config/defaults/3d.json

# Run automated test suite
python -m unittest discover -s tests -p "test_*.py" -v
```

## Documentation

- [3D Fiber Generation Guide & Algorithm Overview](docs/3d_generation_guide.md) — 2D vs. 3D algorithm comparison, step-by-step 3D pipeline, Z-depth & batch parameters, environment & running instructions, and exported result structure.
- [Audit & To-Do List](docs/audit_and_to_do_list.md)
- [Extractor Session Summary](docs/extractor_session_summary.md)
