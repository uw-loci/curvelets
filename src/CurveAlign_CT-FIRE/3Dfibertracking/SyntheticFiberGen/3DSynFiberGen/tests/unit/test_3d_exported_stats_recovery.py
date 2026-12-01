import json
import math
import random
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from core.distributions import Uniform
from export.builders import build_canonical_sample
from export.writers import export_full_raw_geometry
from fileio.params_io import DEFAULT_3D_PATH, load_params_3d_file
from generation.sample_3d import FiberImage3D


def compute_nematic_order_and_director(vectors: np.ndarray) -> tuple[float, np.ndarray]:
    """Compute 3D nematic order parameter S and principal director from 3D vectors."""
    arr = np.asarray(vectors, dtype=float)
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    valid = norms[:, 0] > 1e-8
    unit = arr[valid] / norms[valid]
    tensor = (unit.T @ unit) / float(len(unit))
    eigvals, eigvecs = np.linalg.eigh(tensor)
    lam_max = float(eigvals[-1])
    director = eigvecs[:, -1]
    order_s = max(0.0, min(1.0, 0.5 * (3.0 * lam_max - 1.0)))
    return order_s, director


def load_polylines_from_centerlines_json(path: Path):
    payload = json.loads(path.read_text(encoding="utf-8"))
    polylines = []
    mean_widths = []
    for fiber in payload["fibers"]:
        pts = np.asarray(
            [[pt["x_px"], pt["y_px"], pt["z_px"]] for pt in fiber["points"]],
            dtype=float,
        )
        polylines.append(pts)
        radii = [pt["radius_px"] for pt in fiber["points"] if pt.get("radius_px") is not None]
        if radii:
            mean_widths.append(2.0 * float(np.mean(radii)))
    return payload, polylines, mean_widths


class Exported3DStatsRecoveryTest(unittest.TestCase):
    def _generate_and_export(
        self,
        *,
        seed: int = 42,
        n_fibers: int = 120,
        box: int = 96,
        mean_dir=(1.0, 1.0, 0.0),
        alignment3d: float = 0.8,
        length_range=(28.0, 44.0),
        straight_range=(0.86, 0.92),
        width_range=(2.5, 3.5),
        intensity_range=(120.0, 160.0),
        branch_prob: float = 0.0,
        blur_radius: float = 0.0,
    ):
        random.seed(seed)
        np.random.seed(seed)
        params = load_params_3d_file(str(DEFAULT_3D_PATH))
        params.imageWidth.value = box
        params.imageHeight.value = box
        params.imageDepth.value = box
        params.imageBuffer.value = 4
        params.nImages.value = 1
        params.nFibers.value = n_fibers
        params.meanDirection.value = list(mean_dir)
        params.alignment3D.value = alignment3d
        params.length = Uniform(params.length.lower_bound, params.length.upper_bound, *length_range)
        params.straightness = Uniform(
            params.straightness.lower_bound, params.straightness.upper_bound, *straight_range
        )
        params.width = Uniform(params.width.lower_bound, params.width.upper_bound, *width_range)
        params.intensity = Uniform(
            params.intensity.lower_bound, params.intensity.upper_bound, *intensity_range
        )
        params.branchingProbability.value = branch_prob
        params.blurRadius.use = blur_radius > 0.0
        if blur_radius > 0.0:
            params.blurRadius.value = blur_radius
        params.noise.use = False
        params.noiseMean.use = False
        params.psfEnabled.use = False
        params.spline.use = False
        params.bubble.use = False
        params.swap.use = False

        img = FiberImage3D(params)
        img.generate_fibers_3d()
        cl_mask = img.render_centerline_volume_3d()
        base_vol = img.render_fiber_volume_3d()
        img.calculate_validation_metrics_3d(fiber_volume=base_vol, centerline_volume=cl_mask)
        final_vol = FiberImage3D.apply_postprocessing_3d(base_vol, params)
        sample = build_canonical_sample(
            img,
            image_id="3d_sample_000",
            sample_id="3d_sample_000",
            centerline_mask=cl_mask,
            fiber_image_array=final_vol,
        )
        return sample

    def test_recover_generation_statistics_from_saved_3d_files(self):
        target_dir = np.asarray([1.0, 1.0, 0.0], dtype=float)
        target_dir /= np.linalg.norm(target_dir)
        sample = self._generate_and_export(
            seed=42,
            n_fibers=120,
            box=96,
            mean_dir=(1.0, 1.0, 0.0),
            alignment3d=0.80,
            length_range=(28.0, 44.0),
            straight_range=(0.86, 0.92),
            width_range=(2.5, 3.5),
            intensity_range=(120.0, 160.0),
            branch_prob=0.5,
        )

        with tempfile.TemporaryDirectory() as td:
            sdir = Path(td) / "3d_sample_000"
            export_full_raw_geometry(sdir, sample, include_excel=False)

            cl_payload, polylines, cl_widths = load_polylines_from_centerlines_json(
                sdir / "geometry" / "centerlines.json"
            )
            segs_df = pd.read_csv(sdir / "geometry" / "fiber_segments.csv")
            geom_df = pd.read_csv(sdir / "metrics" / "fiber_geometry_metrics.csv")
            img_df = pd.read_csv(sdir / "metrics" / "fiber_image_metrics.csv")
            net_df = pd.read_csv(sdir / "metrics" / "network_metrics.csv")

        # 1. Fiber count
        self.assertEqual(len(cl_payload["fibers"]), 120)
        self.assertEqual(int(net_df["num_fibers"].iloc[0]), 120)

        # 2. Recover fiber-level end-to-end directions, lengths, and straightness from centerlines.json alone
        fiber_vectors, lengths, straights = [], [], []
        for pts in polylines:
            diffs = np.diff(pts, axis=0)
            total_len = float(np.linalg.norm(diffs, axis=1).sum())
            end_to_end = pts[-1] - pts[0]
            end_to_end_len = float(np.linalg.norm(end_to_end))
            fiber_vectors.append(end_to_end)
            lengths.append(total_len)
            straights.append(end_to_end_len / total_len)

        s_fiber, dir_fiber = compute_nematic_order_and_director(np.asarray(fiber_vectors))
        angle_err_deg = math.degrees(math.acos(min(1.0, abs(float(np.dot(dir_fiber, target_dir))))))
        self.assertLess(angle_err_deg, 6.0)
        self.assertAlmostEqual(s_fiber, 0.80, delta=0.10)

        # 3. Verify segment-level tensor from fiber_segments.csv matches network_metrics.csv
        seg_vecs = (
            segs_df[["end_x_px", "end_y_px", "end_z_px"]].to_numpy()
            - segs_df[["start_x_px", "start_y_px", "start_z_px"]].to_numpy()
        )
        s_seg, _ = compute_nematic_order_and_director(seg_vecs)
        self.assertAlmostEqual(s_seg, float(net_df["mean_alignment"].iloc[0]), places=4)
        # Because fibers are curved (straightness ~0.89), segment-level S is lower than fiber-level S
        self.assertLess(s_seg, s_fiber)

        # 4. Length, straightness, width, and branching recovery
        self.assertAlmostEqual(float(np.mean(lengths)), 36.0, delta=3.0)
        self.assertAlmostEqual(float(np.mean(lengths)), float(geom_df["contour_length_px"].mean()), places=4)
        self.assertAlmostEqual(float(np.mean(straights)), 0.89, delta=0.03)
        self.assertAlmostEqual(float(np.mean(cl_widths)), 3.0, delta=0.25)
        self.assertAlmostEqual(float((2.0 * geom_df["radius_mean_px"]).mean()), float(np.mean(cl_widths)), places=4)

        realized_branch_rate = int(net_df["topology_link_count"].iloc[0]) / 119.0
        self.assertAlmostEqual(realized_branch_rate, 0.50, delta=0.15)
        # Unblurred centerline intensity is >= sampled mean due to branch/crossing additive overlap
        self.assertGreaterEqual(float(img_df["centerline_intensity_mean"].mean()), 130.0)

    def test_blur_alters_image_domain_metrics_while_geometry_remains_exact(self):
        sample = self._generate_and_export(
            seed=7,
            n_fibers=60,
            box=80,
            mean_dir=(0.0, 0.0, 1.0),
            alignment3d=0.90,
            length_range=(28.0, 36.0),
            straight_range=(0.98, 1.00),
            width_range=(2.8, 3.2),
            intensity_range=(140.0, 160.0),
            branch_prob=0.0,
            blur_radius=1.5,
        )

        with tempfile.TemporaryDirectory() as td:
            sdir = Path(td) / "3d_sample_000"
            export_full_raw_geometry(sdir, sample, include_excel=False)
            geom_df = pd.read_csv(sdir / "metrics" / "fiber_geometry_metrics.csv")
            img_df = pd.read_csv(sdir / "metrics" / "fiber_image_metrics.csv")
            net_df = pd.read_csv(sdir / "metrics" / "network_metrics.csv")

        # Geometric ground truth still matches input settings tightly
        self.assertAlmostEqual(float(geom_df["straightness"].mean()), 0.99, delta=0.01)
        self.assertAlmostEqual(float((2.0 * geom_df["radius_mean_px"]).mean()), 3.0, delta=0.15)
        # Nearly straight fibers have segment-level alignment close to input alignment3D
        self.assertAlmostEqual(float(net_df["mean_alignment"].iloc[0]), 0.90, delta=0.10)
        # 3D Gaussian blur lowers peak centerline intensity below the raw 140-160 range
        self.assertLess(float(img_df["centerline_intensity_mean"].mean()), 110.0)


if __name__ == "__main__":
    unittest.main()
