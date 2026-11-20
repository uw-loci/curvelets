import importlib.util
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from core.geometry import Vector
from generation.sample_3d import FiberImage3D


def _load_module_direct(rel_path: str, module_name: str):
    root = Path(__file__).resolve().parents[2]
    path = root / rel_path
    spec = importlib.util.spec_from_file_location(module_name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _FakeLayer:
    def __init__(self, data, **kwargs):
        self.data = data
        self.visible = True
        self.rendering = kwargs.get("rendering", "mip")
        self.interpolation3d = kwargs.get("interpolation3d", "linear")
        self.blending = kwargs.get("blending", "translucent")
        self.iso_threshold = kwargs.get("iso_threshold", 1.0)
        self.kwargs = dict(kwargs)


class _FakeLayers(dict):
    def clear(self):
        super().clear()


class _FakeCamera:
    def __init__(self):
        self.center = (16.0, 16.0, 16.0)
        self.zoom = 2.5
        self.angles = (10.0, 20.0, 30.0)
        self.perspective = 0.0


class _FakeDims:
    def __init__(self):
        self.ndisplay = 3


class _FakeViewer:
    def __init__(self, reject_border_color=False):
        self.layers = _FakeLayers()
        self.camera = _FakeCamera()
        self.dims = _FakeDims()
        self.reset_view_calls = 0
        self.reject_border_color = reject_border_color

    def add_image(self, data, name="3D Image", **kwargs):
        layer = _FakeLayer(data, **kwargs)
        self.layers[name] = layer
        return layer

    def add_shapes(self, data, name="Shapes", **kwargs):
        layer = _FakeLayer(data, **kwargs)
        self.layers[name] = layer
        return layer

    def add_points(self, data, name="Points", **kwargs):
        if self.reject_border_color and "border_color" in kwargs:
            raise TypeError("unexpected keyword argument 'border_color'")
        layer = _FakeLayer(data, **kwargs)
        self.layers[name] = layer
        return layer

    def reset_view(self):
        self.reset_view_calls += 1


class ThreeDUIOverlaysAndCachingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.overlays_mod = _load_module_direct("app/preview/overlays.py", "_test_overlays_mod")
        cls.OverlayMixin = cls.overlays_mod.OverlayMixin

    def _make_sample(self, depth=32, height=32, width=32):
        params = FiberImage3D.Params()
        params.imageDepth.value = depth
        params.imageHeight.value = height
        params.imageWidth.value = width
        params.nFibers.value = 4
        params.branchingProbability.value = 1.0
        sample = FiberImage3D(params)
        sample.generate_fibers_3d()
        return sample

    def test_centerline_and_joints_3d_overlay_scaling(self):
        sample = self._make_sample(64, 64, 64)
        sample.joint_points = [Vector(32.0, 16.0, 48.0), Vector(64.0, 0.0, 8.0)]
        display_shape = (48, 48, 48)

        paths = self.OverlayMixin.get_centerline_paths_3d(sample, display_shape=display_shape)
        self.assertGreater(len(paths), 0)
        for p in paths:
            self.assertEqual(p.ndim, 2)
            self.assertEqual(p.shape[1], 3)
            self.assertTrue(np.all(p >= 0.0))
            self.assertTrue(np.all(p <= 47.0 + 1e-6))

        joints = self.OverlayMixin.get_joint_points_3d(sample, display_shape=display_shape)
        self.assertEqual(joints.shape, (2, 3))
        # (z, y, x) scaled by 48/64 = 0.75
        np.testing.assert_allclose(joints[0], [36.0, 12.0, 24.0], atol=1e-6)
        # x=64*0.75=48 clamped to 47.0
        np.testing.assert_allclose(joints[1], [6.0, 0.0, 47.0], atol=1e-6)

        width_3d = self.OverlayMixin.get_centerline_overlay_width_3d(display_shape=display_shape, fiber_image=sample)
        self.assertGreaterEqual(width_3d, 1.5)

    def test_render_volume_caches_even_with_abort_check(self):
        sample = self._make_sample(24, 24, 24)
        self.assertTrue(sample.render_dirty)
        self.assertIsNone(sample._cached_fiber_volume_3d)

        with mock.patch.object(sample, "render_fibers_to_volume", wraps=sample.render_fibers_to_volume) as spy:
            vol1 = sample.render_fiber_volume_3d(abort_check=lambda: False)
            self.assertEqual(spy.call_count, 1)
            self.assertFalse(sample.render_dirty)
            self.assertIsNotNone(sample._cached_fiber_volume_3d)

            vol2 = sample.render_fiber_volume_3d()
            self.assertEqual(spy.call_count, 1)
            np.testing.assert_array_equal(vol1, vol2)

        with mock.patch.object(sample, "render_fibers_to_volume", wraps=sample.render_fibers_to_volume) as spy_cl:
            cl1 = sample.render_centerline_volume_3d(abort_check=lambda: False)
            self.assertEqual(spy_cl.call_count, 1)
            self.assertFalse(sample.centerline_render_dirty)
            cl2 = sample.render_centerline_volume_3d()
            self.assertEqual(spy_cl.call_count, 1)
            np.testing.assert_array_equal(cl1, cl2)

    def test_napari_bridge_in_place_view_mode_camera_and_joints(self):
        fake_napari = types.ModuleType("napari")
        fake_napari.Viewer = _FakeViewer
        with mock.patch.dict(sys.modules, {"napari": fake_napari}):
            bridge_mod = _load_module_direct("app/preview/napari_bridge.py", "_test_napari_bridge_mod")

        class _Harness(bridge_mod.NapariPreviewMixin, self.OverlayMixin):
            def __init__(self, sample, reject_border_color=False):
                self.is_3d_mode = True
                self.viewer = _FakeViewer(reject_border_color=reject_border_color)
                self.collection = None
                self.display_index = 0
                self._view_mode = "projection"
                self._preview_target = "fiber_image"
                self._suspend_redraw = False
                self.redraw_calls = 0
                self.show_centerline_checkbox = types.SimpleNamespace(isChecked=lambda: True)
                self.show_joints_checkbox = types.SimpleNamespace(isChecked=lambda: True)
                self.centerline_color_combo = types.SimpleNamespace(currentText=lambda: "Neon Green")
                self._sample = sample

            def show_3d_viewer(self):
                pass

            def get_3d_view_mode(self):
                return self._view_mode

            def get_active_preview_target(self):
                return self._preview_target

            def refresh_preview_export_summary(self):
                pass

            def redraw_image(self):
                self.redraw_calls += 1

        sample = self._make_sample(24, 24, 24)
        sample.joint_points = [Vector(12.0, 12.0, 12.0)]
        vol = sample.render_fiber_volume_3d()

        harness = _Harness(sample, reject_border_color=True)
        harness.display_image_3d(vol, fiber_image=sample)

        self.assertIn("3D Image", harness.viewer.layers)
        self.assertEqual(harness.viewer.layers["3D Image"].interpolation3d, "linear")
        self.assertIn("Centerline Overlay", harness.viewer.layers)
        self.assertEqual(harness.viewer.layers["Centerline Overlay"].blending, "additive")
        self.assertIn("Joint Points", harness.viewer.layers)
        self.assertEqual(harness.viewer.reset_view_calls, 1)

        # In-place view mode switch must NOT trigger full redraw_image()
        harness._view_mode = "isosurface"
        harness.on_3d_view_mode_changed()
        self.assertEqual(harness.redraw_calls, 0)
        self.assertEqual(harness.viewer.layers["3D Image"].rendering, "iso")

        # Same-shape redraw preserves camera instead of resetting view
        harness.viewer.camera.zoom = 4.25
        harness.viewer.camera.angles = (45.0, 15.0, 5.0)
        harness.display_image_3d(vol, fiber_image=sample)
        self.assertEqual(harness.viewer.reset_view_calls, 1)
        self.assertAlmostEqual(harness.viewer.camera.zoom, 4.25)
        self.assertEqual(harness.viewer.camera.angles, (45.0, 15.0, 5.0))

        # Binary centerline mask preview uses nearest interpolation
        harness._preview_target = "centerline_mask"
        harness.display_image_3d((vol > 0).astype(np.uint8) * 255, fiber_image=sample)
        self.assertEqual(harness.viewer.layers["3D Image"].interpolation3d, "nearest")

        # 2D RGB input is safely guarded (not misrendered as a 3-slice Z volume)
        rgb_2d = np.zeros((32, 32, 3), dtype=np.uint8)
        harness.populate_3d_viewer(harness.viewer, rgb_2d, fiber_image=None)
        self.assertEqual(harness.viewer.layers["3D Image"].data.shape, (1, 32, 32))


if __name__ == "__main__":
    unittest.main()
