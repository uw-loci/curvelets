import unittest


class Params3DValidationTest(unittest.TestCase):
    def _load_default_3d(self):
        from fileio.params_io import DEFAULT_3D_PATH, load_params_3d_file

        return load_params_3d_file(str(DEFAULT_3D_PATH))

    def test_defaults_match_across_json_and_classes(self):
        from generation.collections import ImageCollection3D
        from generation.sample_3d import FiberImage3D

        p_json = self._load_default_3d()
        p_sample = FiberImage3D.Params()
        p_coll = ImageCollection3D.Params()

        self.assertEqual(p_sample.imageDepth.get_value(), p_json.imageDepth.get_value())
        self.assertEqual(p_coll.imageDepth.get_value(), p_json.imageDepth.get_value())
        self.assertEqual(p_sample.minAngleChange.get_value(), p_json.minAngleChange.get_value())
        self.assertEqual(p_coll.minAngleChange.get_value(), p_json.minAngleChange.get_value())
        self.assertEqual(p_sample.maxAngleChange.get_value(), p_json.maxAngleChange.get_value())
        self.assertEqual(p_coll.maxAngleChange.get_value(), p_json.maxAngleChange.get_value())

    def test_mean_direction_accepts_negative_and_unnormalized_vectors(self):
        params = self._load_default_3d()
        for vec in ([-1.0, 0.0, 0.0], [1.0, -2.5, 3.0], [0.0, 0.0, -1.0]):
            params.meanDirection.value = vec
            params.verify()

    def test_mean_direction_parse_accepts_flexible_vector_formats(self):
        params = self._load_default_3d()
        cases = {
            "[1, 0, 0]": [1.0, 0.0, 0.0],
            " [1, -0.5, 0.25] ": [1.0, -0.5, 0.25],
            "(0, 1, 0)": [0.0, 1.0, 0.0],
            "1, 0, 0": [1.0, 0.0, 0.0],
            "[0 0 1]": [0.0, 0.0, 1.0],
        }
        for raw, expected in cases.items():
            params.meanDirection.parse(raw, float)
            self.assertEqual(params.meanDirection.get_value(), expected)
            params.verify()

        for invalid in ("", "   ", "[]", "()", "1, , 0"):
            with self.assertRaises(ValueError):
                params.meanDirection.parse(invalid, float)

    def test_mean_direction_rejects_zero_or_wrong_length(self):
        params = self._load_default_3d()
        for bad in ([0.0, 0.0, 0.0], [1.0, 0.0], [1.0, 0.0, 0.0, 1.0]):
            params.meanDirection.value = bad
            with self.assertRaises(ValueError):
                params.verify()

    def test_alignment3d_and_angle_bounds_validated(self):
        params = self._load_default_3d()
        params.alignment3D.value = 1.5
        with self.assertRaises(ValueError):
            params.verify()

        params.alignment3D.value = -0.1
        with self.assertRaises(ValueError):
            params.verify()

        params.alignment3D.value = 0.5
        params.minAngleChange.value = 30.0
        params.maxAngleChange.value = 10.0
        with self.assertRaises(ValueError):
            params.verify()

        params.minAngleChange.value = 10.0
        params.maxAngleChange.value = 30.0
        params.downSample.use = True
        params.downSample.value = 1.5
        with self.assertRaises(ValueError):
            params.verify()


if __name__ == "__main__":
    unittest.main()
