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


if __name__ == "__main__":
    unittest.main()
