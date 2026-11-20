import unittest

import numpy as np


class Raster3DTest(unittest.TestCase):
    def _make_straight_fiber(self, width=4.0, intensity=100.0, n_segments=10):
        from core.geometry import Vector
        from generation.fiber import Fiber

        fp = Fiber.Params(
            segment_length=6.0,
            n_segments=n_segments,
            start_width=width,
            straightness=1.0,
            start=Vector(10.0, 24.0, 24.0),
            end=Vector(70.0, 24.0, 24.0),
        )
        f = Fiber(fp)
        f.generate_3d()
        f.intensity = intensity
        return f

    def test_single_fiber_has_no_vertex_intensity_beading(self):
        from rendering.raster_3d import render_fibers_to_volume

        fiber = self._make_straight_fiber(width=4.0, intensity=100.0, n_segments=10)
        vol = render_fibers_to_volume([fiber], (48, 48, 80))
        # No voxel along a single fiber with intensity=100 should ever exceed 100!
        self.assertEqual(int(vol.max()), 100)
        # Core along the centerline should be uniformly 100 across all interior x
        core = vol[24, 24, 12:68]
        self.assertTrue(np.all(core == 100))

    def test_two_crossing_fibers_still_add_intensity(self):
        from core.geometry import Vector
        from generation.fiber import Fiber
        from rendering.raster_3d import render_fibers_to_volume

        f1 = self._make_straight_fiber(width=3.0, intensity=100.0, n_segments=4)
        fp2 = Fiber.Params(
            segment_length=6.0, n_segments=4, start_width=3.0, straightness=1.0,
            start=Vector(40.0, 10.0, 24.0), end=Vector(40.0, 38.0, 24.0),
        )
        f2 = Fiber(fp2)
        f2.generate_3d()
        f2.intensity = 100.0
        vol = render_fibers_to_volume([f1, f2], (48, 48, 80))
        # Crossing point (z=24, y=24, x=40) should sum 100 + 100 = 200
        self.assertEqual(int(vol[24, 24, 40]), 200)

    def test_width_cross_section_is_monotonic_across_2_5_px(self):
        from rendering.raster_3d import render_fibers_to_volume

        counts = []
        for w in (1.0, 2.0, 2.4, 2.6, 3.0, 4.0):
            fiber = self._make_straight_fiber(width=w, intensity=200.0, n_segments=5)
            vol = render_fibers_to_volume([fiber], (48, 48, 80), binary=True, line_width_override=w)
            counts.append(int((vol[:, :, 40] > 0).sum()))
        for prev, curr in zip(counts, counts[1:]):
            self.assertLessEqual(prev, curr, f"Non-monotonic cross-sections: {counts}")
        self.assertEqual(counts[0], 1)
        self.assertGreater(counts[-1], counts[0])

    def test_diagonal_centerline_is_thin_and_connected(self):
        from scipy.ndimage import label
        from core.geometry import Vector
        from generation.fiber import Fiber
        from rendering.raster_3d import render_fibers_to_volume

        fp = Fiber.Params(
            segment_length=10.0, n_segments=1, start_width=1.0, straightness=1.0,
            start=Vector(5.0, 5.0, 5.0), end=Vector(55.0, 55.0, 55.0),
        )
        f = Fiber(fp)
        f.generate_3d()
        vol = render_fibers_to_volume([f], (64, 64, 64), binary=True, centerline_only=True, line_width_override=1)
        # 26-connectivity structure
        struct26 = np.ones((3, 3, 3), dtype=int)
        _, n_comp = label(vol > 0, structure=struct26)
        self.assertEqual(n_comp, 1)
        # Should be ~51 voxels (1-voxel-thin diagonal), not 300+ dilated voxels
        vox_count = int((vol > 0).sum())
        self.assertLessEqual(vox_count, 80)
        self.assertGreaterEqual(vox_count, 50)

    def test_lazy_volume_allocation_and_3d_scale_bar(self):
        from generation.sample_3d import FiberImage3D
        from rendering.raster_3d import draw_scale_bar_on_volume

        params = FiberImage3D.Params()
        params.imageWidth.value = 128
        params.imageHeight.value = 128
        params.imageDepth.value = 64
        sample = FiberImage3D(params)
        self.assertIsNone(sample.image)

        params.scale.use = True
        params.scale.value = 5.0
        vol = np.zeros((32, 128, 128), dtype=np.uint8)
        with_bar = draw_scale_bar_on_volume(vol, params)
        self.assertGreater(int((with_bar[-1] == 255).sum()), 10)
        self.assertEqual(int(with_bar[0].sum()), 0)


if __name__ == "__main__":
    unittest.main()
