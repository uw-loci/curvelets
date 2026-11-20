import time
import unittest

import numpy as np


class PostprocessAndPSF3DTest(unittest.TestCase):
    def test_psf_preserves_intensity_scale_and_records_stats(self):
        from fileio.params_io import DEFAULT_3D_PATH, load_params_3d_file
        from generation.sample_3d import FiberImage3D
        from postprocess.psf import get_last_psf_stats, set_last_psf_stats

        set_last_psf_stats(None)
        params = load_params_3d_file(str(DEFAULT_3D_PATH))
        params.psfEnabled.use = True
        params.psfType.value = "3D Gaussian"

        vol = np.zeros((32, 32, 32), dtype=np.uint8)
        vol[13:19, 13:19, 8:24] = 60
        out = FiberImage3D.apply_postprocessing_3d(vol, params)

        # Must preserve intensity scale (not rescale max=60 up to 255!)
        self.assertLessEqual(int(out.max()), 60)
        self.assertGreater(int(out.max()), 20)
        stats = get_last_psf_stats()
        self.assertIsNotNone(stats)
        self.assertTrue(stats["volume"])
        self.assertAlmostEqual(stats["before_mean"], float(vol.mean()), places=3)

    def test_vectorial_psf_is_fast_normalized_and_centered(self):
        from fileio.params_io import DEFAULT_3D_PATH, load_params_3d_file
        from postprocess.psf import PSFManager

        params = load_params_3d_file(str(DEFAULT_3D_PATH))
        params.psfEnabled.use = True
        params.psfType.value = "Vectorial (SHG)"

        t0 = time.perf_counter()
        kernel = PSFManager(params).get_kernel()
        elapsed = time.perf_counter() - t0

        self.assertEqual(kernel.shape, (33, 65, 65))
        self.assertAlmostEqual(float(kernel.sum()), 1.0, places=5)
        peak = np.unravel_index(int(np.argmax(kernel)), kernel.shape)
        self.assertEqual(peak, (16, 32, 32))
        # Separable matrix-multiply Debye integral should be well under 1 second
        self.assertLess(elapsed, 2.0)

    def test_update_fiber_params_from_ui_syncs_psf_fields(self):
        try:
            from app.controllers.export import ExportWorkflowMixin
        except ModuleNotFoundError as exc:
            self.skipTest(f"Missing GUI dependency for UI sync test: {exc.name}")
        from generation.sample_3d import FiberImage3D

        class _Check:
            def __init__(self, v):
                self._v = v
            def isChecked(self):
                return self._v

        class _Text:
            def __init__(self, t):
                self._t = t
            def text(self):
                return self._t

        class _Combo:
            def __init__(self, t):
                self._t = t
            def currentText(self):
                return self._t

        class _DummyHost(ExportWorkflowMixin):
            is_3d_mode = True
            generate_centerline_checkbox = _Check(True)
            generate_fiber_checkbox = _Check(True)
            centerline_mask_width_field = _Text("1")
            show_centerline_checkbox = _Check(False)
            centerline_color_combo = _Combo("Neon Green")
            bubble_check = _Check(False)
            bubble_field = _Text("10")
            swap_check = _Check(False)
            swap_field = _Text("100")
            spline_check = _Check(False)
            spline_field = _Text("4")
            distance_falloff_check = _Check(False)
            distance_falloff_field = _Text("64.0")
            cap_check = _Check(False)
            cap_field = _Text("255")
            normalize_check = _Check(False)
            normalize_field = _Text("255")
            sample_check = _Check(False)
            sample_field = _Text("0.5")
            blur_radius_check = _Check(False)
            blur_radius_field = _Text("5.0")
            scale_check = _Check(False)
            scale_field = _Text("5.0")
            noise_model_combo = _Combo("No Noise")
            noise_mean_check = _Check(False)
            noise_mean_field = _Text("10.0")
            noise_std_check = _Check(False)
            noise_std_field = _Text("10.0")
            saltpepper_check = _Check(False)
            saltpepper_field = _Text("0.01")
            apply_psf_checkbox = _Check(True)
            psf_type_combo = _Combo("3D Gaussian")
            psf_gaussian_na_field = _Text("1.4")
            psf_gaussian_wavelength_field = _Text("0.9")
            psf_voxel_z_field = _Text("0.5")
            psf_voxel_y_field = _Text("0.25")
            psf_voxel_x_field = _Text("0.25")

        params = FiberImage3D.Params()
        _DummyHost()._update_fiber_params_from_ui(params)
        self.assertTrue(params.psfEnabled.use)
        self.assertEqual(params.psfType.get_value(), "3D Gaussian")
        self.assertAlmostEqual(params.psfGaussianNA.get_value(), 1.4)
        self.assertAlmostEqual(params.psfPixelSizeZ.get_value(), 0.5)

    def test_3d_blur_matches_2d_sigma_convention(self):
        from scipy.ndimage import gaussian_filter
        from postprocess.pipeline_3d import ImageUtility3D

        vol = np.zeros((21, 21, 21), dtype=np.float32)
        vol[10, 10, 10] = 200.0
        blurred = ImageUtility3D.gaussian_blur_3d(vol, 2.5)
        expected = gaussian_filter(vol, sigma=2.5)
        np.testing.assert_allclose(blurred, expected, atol=1e-5)

    def test_3d_downsample_uses_smooth_zoom_for_fractional_factors(self):
        from fileio.params_io import DEFAULT_3D_PATH, load_params_3d_file
        from generation.sample_3d import FiberImage3D

        params = load_params_3d_file(str(DEFAULT_3D_PATH))
        vol = np.zeros((64, 64, 64), dtype=np.uint8)
        vol[31, 31, 10:54] = 200  # Thin 1-px line at odd coordinates (would be dropped by [::2])

        params.downSample.use = True
        params.downSample.value = 0.75
        out75 = FiberImage3D.apply_postprocessing_3d(vol, params)
        self.assertEqual(out75.shape, (48, 48, 48))
        self.assertGreater(int(out75.max()), 0)

        params.downSample.value = 0.5
        out50 = FiberImage3D.apply_postprocessing_3d(vol, params)
        self.assertEqual(out50.shape, (32, 32, 32))
        self.assertGreater(int(out50.max()), 0)

    def test_3d_poisson_and_poisson_gaussian_noise(self):
        from fileio.params_io import DEFAULT_3D_PATH, load_params_3d_file
        from generation.sample_3d import FiberImage3D

        np.random.seed(7)
        params = load_params_3d_file(str(DEFAULT_3D_PATH))
        params.noiseModel.value = "Poisson+Gaussian"
        params.noiseMean.use = True
        params.noiseMean.value = 12.0
        params.noiseStdDev.use = True
        params.noiseStdDev.value = 4.0

        vol = np.full((24, 24, 24), 80, dtype=np.uint8)
        noisy = FiberImage3D.apply_postprocessing_3d(vol, params)
        self.assertEqual(noisy.dtype, np.uint8)
        self.assertAlmostEqual(float(noisy.mean()), 92.0, delta=1.5)


if __name__ == "__main__":
    unittest.main()
