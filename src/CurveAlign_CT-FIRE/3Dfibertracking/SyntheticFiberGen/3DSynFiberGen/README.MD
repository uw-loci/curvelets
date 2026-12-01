# 3DSynFiberGen — Synthetic Fiber Generator (2D / 3D)

Interactive GUI and headless Python toolkit for generating synthetic 2D and 3D collagen/fiber networks with ground-truth centerlines, junctions, optical PSF simulation, and OME-TIFF/CSV/Excel export.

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

- [3D Fiber Generation Guide & Algorithm Overview](docs/3d_generation_guide.md) — 2D vs. 3D algorithm comparison, step-by-step 3D pipeline, Z-depth & batch parameters, running instructions, and exported result structure.
- [Audit & To-Do List](docs/audit_and_to_do_list.md)
- [Extractor Session Summary](docs/extractor_session_summary.md)
