import unittest


class GenerationMath3DTest(unittest.TestCase):
    def test_fiber_from_dict_roundtrip_preserves_and_recomputes_orientations(self):
        from core.geometry import Vector
        from generation.fiber import Fiber

        fp = Fiber.Params(
            segment_length=5.0,
            n_segments=4,
            start_width=3.0,
            straightness=0.95,
            start=Vector(10.0, 20.0, 30.0),
            end=Vector(30.0, 20.0, 30.0),
        )
        fiber = Fiber(fp)
        fiber.generate_3d()
        data = fiber.to_dict()

        restored = Fiber.from_dict(data)
        self.assertEqual(len(restored.orientations_xy), len(fiber.orientations_xy))
        self.assertEqual(restored.to_dict()["orientations_xy"], data["orientations_xy"])

        # Without stored orientations, from_dict should recompute them cleanly.
        data_no_orient = dict(data)
        data_no_orient.pop("orientations_xy")
        data_no_orient.pop("orientations_yz")
        data_no_orient.pop("orientations_xz")
        recomputed = Fiber.from_dict(data_no_orient)
        self.assertEqual(len(recomputed.orientations_xy), len(fiber.points) - 1)

    def test_3d_smoothing_guards_zero_and_degenerate_segments(self):
        from core.geometry import Vector
        from generation.fiber import Fiber

        # Duplicate point -> zero-length delta
        fp = Fiber.Params(start=Vector(0, 0, 0), end=Vector(10, 0, 0), n_segments=3)
        fiber = Fiber(fp)
        fiber.points = [Vector(0, 0, 0), Vector(0, 0, 0), Vector(5, 1, 2), Vector(10, 0, 0)]
        fiber.widths = [3.0, 3.0, 3.0]
        fiber.bubble_smooth_3d(5)
        fiber.swap_smooth_3d(10)
        self.assertEqual(len(fiber.points), 4)

        # Single-point fiber -> empty deltas (must not crash)
        single = Fiber(fp)
        single.points = [Vector(1, 2, 3)]
        single.widths = []
        single.bubble_smooth_3d(3)
        single.swap_smooth_3d(5)
        self.assertEqual(len(single.points), 1)


if __name__ == "__main__":
    unittest.main()
