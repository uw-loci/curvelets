import math
import tempfile
import unittest

import numpy as np


class Export3DMetricsTest(unittest.TestCase):
    def test_sample_annulus_out_of_bounds_returns_nan_without_crash(self):
        from export._builder_utils import _sample_annulus

        vol = np.full((32, 32, 32), 20, dtype=np.uint8)
        mask = np.zeros_like(vol, dtype=bool)
        for coord in (
            np.array([-20.0, 16.0, 16.0]),
            np.array([16.0, 16.0, 100.0]),
            np.array([16.0, -15.0, 16.0]),
        ):
            mean_val, std_val = _sample_annulus(vol, mask, coord, 3.0, 6.0)
            self.assertTrue(math.isnan(mean_val))
            self.assertTrue(math.isnan(std_val))

        img2d = np.full((32, 32), 20, dtype=np.uint8)
        mask2d = np.zeros_like(img2d, dtype=bool)
        mean_2d, std_2d = _sample_annulus(img2d, mask2d, np.array([-25.0, 10.0]), 3.0, 6.0)
        self.assertTrue(math.isnan(mean_2d))
        self.assertTrue(math.isnan(std_2d))

        mean_in, std_in = _sample_annulus(vol, mask, np.array([16.0, 16.0, 16.0]), 3.0, 6.0)
        self.assertAlmostEqual(mean_in, 20.0)
        self.assertAlmostEqual(std_in, 0.0)

    def test_export_runner_3d_succeeds_when_fibers_exceed_volume_depth(self):
        from fileio.export_runner import ExportRunner3D
        from fileio.params_io import DEFAULT_3D_PATH, load_params_3d_file
        from generation.collections import ImageCollection3D

        params = load_params_3d_file(str(DEFAULT_3D_PATH))
        params.imageWidth.value = 48
        params.imageHeight.value = 48
        params.imageDepth.value = 48
        params.nFibers.value = 6
        params.nImages.value = 1

        collection = ImageCollection3D(params)
        collection.generate_images_3d()
        with tempfile.TemporaryDirectory() as td:
            ExportRunner3D().write_results(collection, td)

    def test_global_alignment_score_handles_antiparallel_3d_fibers(self):
        from core.geometry import Vector
        from export.builders import build_canonical_sample, build_network_metrics
        from generation.fiber import Fiber
        from generation.sample_3d import FiberImage3D

        p = FiberImage3D.Params()
        p.imageWidth.value = 64
        p.imageHeight.value = 64
        p.imageDepth.value = 64
        sample3d = FiberImage3D(p)
        for i in range(10):
            z0, z1 = (10.0, 50.0) if i % 2 == 0 else (50.0, 10.0)
            fp = Fiber.Params(
                segment_length=10.0, n_segments=4, start_width=3.0, straightness=1.0,
                start=Vector(10.0 + i * 4.0, 32.0, z0), end=Vector(10.0 + i * 4.0, 32.0, z1),
            )
            f = Fiber(fp)
            f.generate_3d()
            sample3d.fibers.append(f)

        canonical = build_canonical_sample(sample3d, "img0", "s0")
        net = build_network_metrics(canonical)
        self.assertAlmostEqual(float(net["mean_alignment"].iloc[0]), 1.0, places=5)

    def test_anisotropic_physical_lengths_and_ome_tiff_metadata(self):
        import tifffile
        from core.geometry import Vector
        from export.builders import build_canonical_sample
        from export.writers import export_canonical_research_package
        from generation.fiber import Fiber
        from generation.sample_3d import FiberImage3D

        p = FiberImage3D.Params()
        p.imageWidth.value = 32
        p.imageHeight.value = 32
        p.imageDepth.value = 32
        p.psfPixelSizeX.value = 0.2
        p.psfPixelSizeY.value = 0.2
        p.psfPixelSizeZ.value = 0.5  # anisotropic Z!
        sample3d = FiberImage3D(p)

        # Fiber strictly along Z of length 10 voxels -> physical length must be 10 * 0.5 = 5.0 um (NOT 10 * 0.2 = 2.0 um!)
        fp = Fiber.Params(
            segment_length=5.0, n_segments=2, start_width=2.0, straightness=1.0,
            start=Vector(16.0, 16.0, 5.0), end=Vector(16.0, 16.0, 15.0),
        )
        f = Fiber(fp)
        f.generate_3d()
        f.intensity = 180.0
        sample3d.fibers.append(f)

        vol = sample3d.render_fiber_volume_3d()
        canonical = build_canonical_sample(sample3d, "img_aniso", "s_aniso", fiber_image_array=vol)
        self.assertAlmostEqual(canonical.fibers[0].metrics["contour_length_px"], 10.0, places=4)
        self.assertAlmostEqual(canonical.fibers[0].metrics["contour_length_um"], 5.0, places=4)

        with tempfile.TemporaryDirectory() as td:
            export_canonical_research_package(td, canonical, include_excel=False)
            with tifffile.TiffFile(f"{td}/images/fiber_image.ome.tiff") as tif:
                ome_xml = tif.ome_metadata or ""
                self.assertIn('PhysicalSizeX="0.2"', ome_xml)
                self.assertIn('PhysicalSizeZ="0.5"', ome_xml)

    def test_validation_metrics_skips_disabled_outputs(self):
        from core.geometry import Vector
        from generation.fiber import Fiber
        from generation.sample_3d import FiberImage3D

        p = FiberImage3D.Params()
        p.imageWidth.value = 32
        p.imageHeight.value = 32
        p.imageDepth.value = 32
        p.generateFiberImage.value = False
        p.generateCenterlineLabel.value = True
        sample3d = FiberImage3D(p)
        fp = Fiber.Params(start=Vector(5, 16, 16), end=Vector(25, 16, 16), n_segments=2, straightness=1.0)
        f = Fiber(fp)
        f.generate_3d()
        sample3d.fibers.append(f)

        metrics = sample3d.calculate_validation_metrics_3d(fiber_volume=None, centerline_volume=sample3d.render_centerline_volume_3d())
        self.assertTrue(math.isnan(metrics["fiber_voxel_count"]))
        self.assertGreater(metrics["centerline_voxel_count"], 0)


if __name__ == "__main__":
    unittest.main()
