import unittest
from copy import deepcopy


class TopologyAndSmoothing3DTest(unittest.TestCase):
    def test_raw_fibers_preserved_before_smoothing_no_double_spline(self):
        from fileio.params_io import DEFAULT_3D_PATH, load_params_3d_file
        from generation.collections import ImageCollection3D

        params = load_params_3d_file(str(DEFAULT_3D_PATH))
        params.imageWidth.value = 64
        params.imageHeight.value = 64
        params.imageDepth.value = 64
        params.nFibers.value = 4
        params.spline.use = True
        params.spline.value = 4

        collection = ImageCollection3D(params)
        collection.generate_images_3d()
        sample = collection.get(0)

        self.assertEqual(len(sample.raw_fibers), len(sample.fibers))
        for raw_f, smooth_f in zip(sample.raw_fibers, sample.fibers):
            expected_pts = (len(raw_f.points) - 1) * 4 + 1 if raw_f.params.n_segments > 1 else len(raw_f.points)
            self.assertEqual(len(smooth_f.points), expected_pts)

        # Re-smoothing from raw_fibers (as UI rebuild does on smoothing edits)
        # must produce identical point counts, not 4x*4x = 16x.
        resmoothed = deepcopy(sample.raw_fibers)
        for f in resmoothed:
            f.spline_smooth(4)
        for smooth_f, re_f in zip(sample.fibers, resmoothed):
            self.assertEqual(len(smooth_f.points), len(re_f.points))


if __name__ == "__main__":
    unittest.main()
