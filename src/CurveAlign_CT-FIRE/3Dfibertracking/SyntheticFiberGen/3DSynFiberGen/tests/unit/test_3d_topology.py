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

    def test_generative_branching_matches_probability_even_in_sparse_volume(self):
        from fileio.params_io import DEFAULT_3D_PATH, load_params_3d_file
        from generation.collections import ImageCollection3D

        # branchingProbability = 1.0 -> every fiber after fiber 0 branches off an existing fiber
        params = load_params_3d_file(str(DEFAULT_3D_PATH))
        params.nFibers.value = 12
        params.branchingProbability.value = 1.0
        params.seed.use = True
        params.seed.value = 11
        col = ImageCollection3D(params)
        col.generate_images_3d()
        sample = col.get(0)

        self.assertEqual(len(sample.topology_links), 11)
        self.assertEqual(len(sample.joint_points), 11)
        # Connected tree -> 1 topology component
        metrics = sample.calculate_validation_metrics_3d(include_raster_metrics=False, include_contact_metrics=True)
        self.assertEqual(metrics["topology_graph_component_count"], 1)
        self.assertGreaterEqual(metrics["geometric_contact_edge_count"], 11)

        # branchingProbability = 0.0 -> zero topology links
        params0 = load_params_3d_file(str(DEFAULT_3D_PATH))
        params0.nFibers.value = 10
        params0.branchingProbability.value = 0.0
        col0 = ImageCollection3D(params0)
        col0.generate_images_3d()
        self.assertEqual(len(col0.get(0).topology_links), 0)

    def test_attach_endpoint_preserves_two_point_fiber_opposite_end(self):
        from core.geometry import Vector
        from generation.fiber import Fiber
        from generation.topology_3d import _attach_endpoint_to_segment_3d

        f = Fiber(Fiber.Params(n_segments=1))
        f.points = [Vector(0.0, 0.0, 0.0), Vector(10.0, 0.0, 0.0)]
        f.widths = [3.0]
        _attach_endpoint_to_segment_3d(f, 0, Vector(1.0, 2.0, 3.0), Vector(0.0, 0.0, 0.0), Vector(0.0, 10.0, 0.0))
        self.assertAlmostEqual(f.points[0].x, 1.0)
        self.assertAlmostEqual(f.points[1].x, 10.0)
        self.assertAlmostEqual(f.points[1].y, 0.0)
        self.assertAlmostEqual(f.points[1].z, 0.0)

    def test_contact_edges_kdtree_matches_exact_distance(self):
        from core.geometry import Vector
        from generation.fiber import Fiber
        from generation.sample_3d import FiberImage3D
        from generation.topology_3d import build_geometric_contact_edges_3d

        p = FiberImage3D.Params()
        p.imageWidth.value = 64
        p.imageHeight.value = 64
        p.imageDepth.value = 64
        sample = FiberImage3D(p)

        f0 = Fiber(Fiber.Params())
        f0.points = [Vector(10, 10, 10), Vector(50, 10, 10)]
        f1 = Fiber(Fiber.Params())
        f1.points = [Vector(10, 11.5, 10), Vector(50, 11.5, 10)]  # distance 1.5
        f2 = Fiber(Fiber.Params())
        f2.points = [Vector(10, 30, 10), Vector(50, 30, 10)]  # distance 20
        sample.fibers = [f0, f1, f2]

        edges = build_geometric_contact_edges_3d(sample, contact_radius=2.0)
        self.assertEqual(edges, [(0, 1)])
        edges_tight = build_geometric_contact_edges_3d(sample, contact_radius=1.0)
        self.assertEqual(edges_tight, [])


if __name__ == "__main__":
    unittest.main()
