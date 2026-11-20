import unittest

import numpy as np


class DistributionsTest(unittest.TestCase):
    def test_piecewise_linear_flat_segment_does_not_divide_by_zero(self):
        from core.distributions import PiecewiseLinear

        np.random.seed(42)
        dist = PiecewiseLinear(0.0, 10.0, [[2.0, 1.0], [8.0, 1.0]])
        samples = np.array([dist.sample() for _ in range(2000)], dtype=float)
        self.assertTrue(np.all(np.isfinite(samples)))
        self.assertTrue(np.all((samples >= 2.0) & (samples <= 8.0)))
        self.assertAlmostEqual(float(np.mean(samples)), 5.0, delta=0.2)

    def test_piecewise_linear_sloped_and_single_point(self):
        from core.distributions import PiecewiseLinear

        np.random.seed(123)
        single = PiecewiseLinear(0.0, 10.0, [[4.5, 1.0]])
        self.assertAlmostEqual(single.sample(), 4.5)

        tri = PiecewiseLinear(0.0, 10.0, [[0.0, 0.0], [10.0, 2.0]])
        samples = np.array([tri.sample() for _ in range(4000)], dtype=float)
        # Expected mean of triangular PDF proportional to x on [0, 10] is 20/3 ~= 6.67
        self.assertAlmostEqual(float(np.mean(samples)), 20.0 / 3.0, delta=0.25)


if __name__ == "__main__":
    unittest.main()
