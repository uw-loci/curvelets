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

    def test_3d_alignment_calibrated_to_nematic_order_parameter(self):
        import numpy as np
        from core.geometry import Vector
        from core.rng import RngUtility3D

        np.random.seed(2026)
        mean_dir = Vector(-1.0, 2.0, -0.5).normalize()
        mean_arr = mean_dir.to_array()

        for target_s in (0.0, 0.25, 0.5, 0.75, 1.0):
            dirs = np.array([
                RngUtility3D.sample_oriented_direction(mean_dir, target_s).to_array()
                for _ in range(4000)
            ])
            cos_theta = dirs @ mean_arr
            realized_s = float(0.5 * (3.0 * np.mean(cos_theta ** 2) - 1.0))
            tol = 0.01 if target_s in (0.0, 1.0) else 0.035
            self.assertAlmostEqual(realized_s, target_s, delta=tol)

    def test_3d_single_and_parallel_batch_first_sample_seed_match(self):
        from fileio.params_io import DEFAULT_3D_PATH, load_params_3d_file
        from generation.collections import ImageCollection3D

        p1 = load_params_3d_file(str(DEFAULT_3D_PATH))
        p1.imageWidth.value = 64
        p1.imageHeight.value = 64
        p1.imageDepth.value = 64
        p1.nFibers.value = 5
        p1.nImages.value = 1
        p1.seed.use = True
        p1.seed.value = 77
        c1 = ImageCollection3D(p1)
        c1.generate_images_3d()

        p2 = load_params_3d_file(str(DEFAULT_3D_PATH))
        p2.imageWidth.value = 64
        p2.imageHeight.value = 64
        p2.imageDepth.value = 64
        p2.nFibers.value = 5
        p2.nImages.value = 2
        p2.seed.use = True
        p2.seed.value = 77
        c2 = ImageCollection3D(p2)
        c2.generate_images_3d()

        pts1 = [(p.x, p.y, p.z) for p in c1.get(0).fibers[0].points]
        pts2 = [(p.x, p.y, p.z) for p in c2.get(0).fibers[0].points]
        self.assertEqual(len(pts1), len(pts2))
        for a, b in zip(pts1, pts2):
            for ca, cb in zip(a, b):
                self.assertAlmostEqual(ca, cb, places=6)

    def test_3d_curve_honors_straightness_and_max_angle_and_curvature(self):
        import math
        import numpy as np
        from core.geometry import Vector
        from core.rng import RngUtility3D
        from generation.fiber import Fiber

        np.random.seed(1234)
        for target_s in (0.65, 0.85, 0.95):
            realized = []
            for _ in range(15):
                n_seg = 24
                seg_len = 6.0
                chord = n_seg * seg_len * target_s
                fp = Fiber.Params(
                    segment_length=seg_len,
                    n_segments=n_seg,
                    start_width=3.0,
                    straightness=target_s,
                    start=Vector(20.0, 128.0, 128.0),
                    end=Vector(20.0 + chord, 128.0, 128.0),
                    min_angle_change=0.0,
                    max_angle_change=45.0,
                    curvature_scale=0.8,
                )
                f = Fiber(fp)
                f.generate_3d()
                pts = np.array([[p.x, p.y, p.z] for p in f.points])
                plen = float(np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
                ch = float(np.linalg.norm(pts[-1] - pts[0]))
                realized.append(ch / plen)
                turns = RngUtility3D._polyline_turn_angles_deg(pts)
                self.assertLessEqual(float(np.max(turns)), 46.0)
            self.assertAlmostEqual(float(np.mean(realized)), target_s, delta=0.02)

        # Higher curvature_scale should produce higher mean turn angle at equal straightness
        low_turns, high_turns = [], []
        for curv, bucket in ((0.1, low_turns), (2.5, high_turns)):
            np.random.seed(99)
            for _ in range(25):
                pts = np.array([
                    p.to_array()
                    for p in RngUtility3D.generate_endpoint_constrained_curve_3d(
                        Vector(10, 10, 10), Vector(10, 10, 130), 20, 7.0, 0.85, 90.0, curvature_scale=curv
                    )
                ])
                bucket.append(float(np.mean(RngUtility3D._polyline_turn_angles_deg(pts))))
        self.assertGreater(float(np.mean(high_turns)), float(np.mean(low_turns)))

        # adjust_angle must produce exact target_angle relative to current_dir
        cur = Vector(1.0, 0.0, 0.0)
        rnd = Vector(0.2, 0.9, 0.4).normalize()
        for deg in (10.0, 35.0, 80.0):
            adj = RngUtility3D.adjust_angle(rnd, cur, math.radians(deg))
            self.assertAlmostEqual(math.degrees(cur.angle_with(adj)), deg, delta=1e-5)


if __name__ == "__main__":
    unittest.main()
