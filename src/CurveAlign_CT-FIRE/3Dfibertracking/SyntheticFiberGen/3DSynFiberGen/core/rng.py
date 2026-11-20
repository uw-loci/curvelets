
from __future__ import annotations

from functools import lru_cache
import math
import random

import numpy as np
from scipy.special import dawsn

from core.abort import _raise_if_aborted
from core.geometry import Circle, Vector

class RngUtility:
    """Utility class for generating random numbers and randomized point distributions."""

    rng = random.Random()

    @staticmethod
    def next_point(x_min: float, x_max: float, y_min: float, y_max: float):
        """
        Generates a random 2D point within the specified bounds.
        :return: A Vector representing the random point.
        """
        return Vector(RngUtility.next_double(x_min, x_max), RngUtility.next_double(y_min, y_max))

    @staticmethod
    def next_int(min_val: int, max_val: int) -> int:
        """
        Returns a random integer within the given range.\
        :raises ValueError: If min_val is greater than max_val or the range has zero size.
        """
        if min_val > max_val:
            raise ValueError("Random bounds are inverted")
        if min_val == max_val:
            raise ValueError("Random range must have nonzero size")
        return RngUtility.rng.randint(min_val, max_val)

    @staticmethod
    def next_double(min_val: float, max_val: float) -> float:
        """
        Returns a random floating-point number in the given range.
        :raises ValueError: If min_val is greater than max_val.
        """
        if min_val > max_val:
            raise ValueError("Random bounds are inverted")
        return RngUtility.rng.uniform(min_val, max_val)

    @staticmethod
    def random_chain(start, end, n_steps: int, step_size: float) -> list:
        """
        Generates a randomized sequence of points forming a chain between two endpoints.
        Uses midpoint displacement to create a jagged, non-linear path.
        :raises ValueError: If n_steps is <= 0 or step_size is <= 0.
        :return: A list of Vector points forming the random chain.
        """
        if n_steps <= 0:
            raise ValueError("Must have at least one step")
        if step_size <= 0.0:
            raise ValueError("Step size must be positive")

        points = [None] * (n_steps + 1)
        points[0], points[n_steps] = start, end  # Fix endpoints

        RngUtility.random_chain_recursive(points, 0, n_steps, step_size)
        return points

    @staticmethod
    def random_chain_recursive(points: list, i_start: int, i_end: int, step_size: float):
        """
        Recursively generates a random chain of points using midpoint displacement.
        Each midpoint is displaced within an area defined by two intersecting circles 
        (one centered at each neighboring endpoint).
        :param points: List of Vector points (modified in place).
        """
        if i_end - i_start <= 1:
            return  # No further division needed

        i_bridge = (i_start + i_end) // 2  # Midpoint index
        circle1 = Circle(points[i_start], step_size * (i_bridge - i_start))
        circle2 = Circle(points[i_end], step_size * (i_end - i_bridge))

        # Determine midpoint displacement based on different intersection cases
        if i_bridge > i_start + 1 and i_bridge < i_end - 1:
            bridge = Circle.disk_disk_intersect(circle1, circle2)
        elif i_bridge == i_start + 1 and i_bridge == i_end - 1:
            bridge_candidates = Circle.circle_circle_intersect(circle1, circle2)
            bridge = RngUtility.rng.choice(bridge_candidates) if bridge_candidates else None
        else:
            bridge = Circle.disk_circle_intersect(circle2, circle1) if i_bridge == i_start + 1 else Circle.disk_circle_intersect(circle1, circle2)

        # Ensure bridge is a valid Vector
        if not isinstance(bridge, Vector):
            raise TypeError(f"Expected bridge to be a Vector, got {type(bridge)}")

        points[i_bridge] = bridge  # Set midpoint

        # Recursively apply the process to both halves
        RngUtility.random_chain_recursive(points, i_start, i_bridge, step_size)
        RngUtility.random_chain_recursive(points, i_bridge, i_end, step_size)


class RngUtility3D(RngUtility):
    """Utility class for generating random 3D point chains with directional constraints."""

    @staticmethod
    def random_chain_3d(start, end, n_segments: int, segment_length: float, min_angle_change: float, max_angle_change: float):
        """
        Generates a random 3D chain of vectors with angle constraints between segments.
        :return: A list of Vector points forming the random 3D chain.
        """
        points = [start]
        direction = (end - start).normalize()

        # Convert angle limits from degrees to radians
        min_angle_change_rad = math.radians(min_angle_change)
        max_angle_change_rad = math.radians(max_angle_change)

        for _ in range(n_segments):
            random_dir = RngUtility3D.random_vector_3d()

            # Ensure the new direction respects the angle constraints
            dot_val = float(np.clip(direction.dot_product(random_dir), -1.0, 1.0))
            angle = math.acos(dot_val)
            if angle < min_angle_change_rad or angle > max_angle_change_rad:
                random_dir = RngUtility3D.constrain_angle(random_dir, direction, min_angle_change_rad, max_angle_change_rad)

            new_point = points[-1] + random_dir.scalar_multiply(segment_length)
            points.append(new_point)
            direction = random_dir  # Update direction for the next segment

        return points

    @staticmethod
    def random_vector_3d():
        """
        Generates a random 3D unit vector.
        Uses uniform spherical distribution for isotropic sampling.
        """
        theta = np.random.uniform(0, 2 * np.pi)  # Azimuthal angle
        z = np.random.uniform(-1, 1)  # Uniform sampling along Z-axis
        r = math.sqrt(1 - z**2)  # Radius in XY-plane
        return Vector(r * math.cos(theta), r * math.sin(theta), z)

    @staticmethod
    def orthonormal_basis(direction):
        direction_array = direction.normalize().to_array()
        reference = np.array([0.0, 0.0, 1.0], dtype=float)
        if abs(np.dot(direction_array, reference)) > 0.9:
            reference = np.array([0.0, 1.0, 0.0], dtype=float)
        basis_u = np.cross(direction_array, reference)
        basis_u_norm = np.linalg.norm(basis_u)
        if basis_u_norm <= 1e-8:
            reference = np.array([1.0, 0.0, 0.0], dtype=float)
            basis_u = np.cross(direction_array, reference)
            basis_u_norm = np.linalg.norm(basis_u)
        basis_u /= basis_u_norm
        basis_v = np.cross(direction_array, basis_u)
        basis_v /= np.linalg.norm(basis_v)
        return Vector(*basis_u), Vector(*basis_v)

    @staticmethod
    def polyline_length(points):
        if len(points) < 2:
            return 0.0
        diffs = np.diff(points, axis=0)
        return float(np.linalg.norm(diffs, axis=1).sum())

    @staticmethod
    def resample_polyline(points, n_segments):
        if len(points) <= 1:
            return points
        if n_segments <= 0:
            return points[[0, -1], :]

        diffs = np.diff(points, axis=0)
        segment_lengths = np.linalg.norm(diffs, axis=1)
        cumulative = np.concatenate(([0.0], np.cumsum(segment_lengths)))
        total_length = cumulative[-1]
        if total_length <= 1e-8:
            return np.repeat(points[:1], n_segments + 1, axis=0)

        targets = np.linspace(0.0, total_length, n_segments + 1)
        output = np.zeros((n_segments + 1, points.shape[1]), dtype=float)
        for axis in range(points.shape[1]):
            output[:, axis] = np.interp(targets, cumulative, points[:, axis])
        return output

    @staticmethod
    def _watson_nematic_order(kappa: float) -> float:
        """Expected 3D nematic order S = 0.5*(3*<cos^2(theta)> - 1) for Dimroth-Watson(kappa >= 0)."""
        if kappa <= 1e-8:
            return (2.0 / 15.0) * kappa
        root_k = math.sqrt(kappa)
        dawson_val = float(dawsn(root_k))
        if dawson_val <= 1e-15:
            return 1.0 - 1.5 / kappa
        cos2_mean = (root_k / dawson_val - 1.0) / (2.0 * kappa)
        return float(np.clip(0.5 * (3.0 * cos2_mean - 1.0), 0.0, 1.0))

    @staticmethod
    @lru_cache(maxsize=256)
    def _kappa_for_nematic_order(target_s_rounded: float) -> float:
        """Invert S(kappa) = target_s for kappa >= 0 via bracketed bisection."""
        target_s = float(np.clip(target_s_rounded, 0.0, 1.0))
        if target_s <= 1e-6:
            return 0.0
        if target_s >= 1.0 - 1e-6:
            return float("inf")

        low = 0.0
        high = max(1.0, 1.5 / max(1.0 - target_s, 1e-6))
        while RngUtility3D._watson_nematic_order(high) < target_s and high < 1e7:
            high *= 2.0
        for _ in range(48):
            mid = 0.5 * (low + high)
            if RngUtility3D._watson_nematic_order(mid) < target_s:
                low = mid
            else:
                high = mid
        return 0.5 * (low + high)

    @staticmethod
    def sample_oriented_direction(mean_direction, alignment):
        """Sample a 3D axial unit vector from a Dimroth-Watson distribution calibrated
        so that the expected 3D nematic order parameter S = 0.5*(3*<cos^2(theta)> - 1)
        matches ``alignment`` in [0, 1].
        """
        if mean_direction.is_zero():
            return RngUtility3D.random_vector_3d()

        alignment = float(np.clip(alignment, 0.0, 1.0))
        if alignment <= 1e-6:
            return RngUtility3D.random_vector_3d()

        mean_array = mean_direction.normalize().to_array()
        sign = -1.0 if np.random.uniform() < 0.5 else 1.0
        if alignment >= 1.0 - 1e-6:
            return Vector(*(sign * mean_array))

        kappa = RngUtility3D._kappa_for_nematic_order(round(alignment, 5))
        # Exact rejection sampling for |u| in [0, 1] with pdf proportional to exp(kappa * u^2).
        # Let w = 1 - u in [0, 1]; proposal TruncExp(kappa) has density proportional to exp(-kappa * w),
        # and acceptance ratio is exp(-kappa * w * (1 - w)) <= 1 for all w in [0, 1].
        one_minus_exp = -math.expm1(-kappa)
        while True:
            q = float(np.random.uniform())
            w = -math.log1p(-q * one_minus_exp) / kappa
            if float(np.random.uniform()) <= math.exp(-kappa * w * (1.0 - w)):
                u = 1.0 - w
                break

        cos_theta = sign * float(np.clip(u, 0.0, 1.0))
        sin_theta = math.sqrt(max(0.0, 1.0 - cos_theta * cos_theta))
        phi = float(np.random.uniform(0.0, 2.0 * math.pi))
        basis_u, basis_v = RngUtility3D.orthonormal_basis(Vector(*mean_array))
        vec = (
            cos_theta * mean_array
            + sin_theta * (math.cos(phi) * basis_u.to_array() + math.sin(phi) * basis_v.to_array())
        )
        norm = float(np.linalg.norm(vec))
        if norm <= 1e-12:
            return Vector(*(sign * mean_array))
        return Vector(*(vec / norm))

    @staticmethod
    def _polyline_turn_angles_deg(points: np.ndarray) -> np.ndarray:
        if len(points) < 3:
            return np.zeros(0, dtype=float)
        diffs = np.diff(points, axis=0)
        norms = np.linalg.norm(diffs, axis=1)
        valid = (norms[:-1] > 1e-8) & (norms[1:] > 1e-8)
        if not np.any(valid):
            return np.zeros(0, dtype=float)
        u = diffs[:-1][valid] / norms[:-1][valid, np.newaxis]
        v = diffs[1:][valid] / norms[1:][valid, np.newaxis]
        dots = np.clip(np.sum(u * v, axis=1), -1.0, 1.0)
        return np.degrees(np.arccos(dots))

    @staticmethod
    def _solve_curve_scale(line: np.ndarray, offset_field: np.ndarray, n_segments: int, target_length: float, chord_length: float, abort_check=None) -> np.ndarray:
        def _resampled(scale: float) -> np.ndarray:
            candidate = line + scale * offset_field
            resampled = RngUtility3D.resample_polyline(candidate, n_segments)
            resampled[0] = line[0]
            resampled[-1] = line[-1]
            return resampled

        low_scale = 0.0
        high_scale = max(chord_length * 0.25, 1.0)
        max_scale = max(chord_length * 200.0, 500.0)
        while RngUtility3D.polyline_length(_resampled(high_scale)) < target_length and high_scale < max_scale:
            _raise_if_aborted(abort_check)
            high_scale *= 2.0

        for _ in range(24):
            _raise_if_aborted(abort_check)
            mid_scale = 0.5 * (low_scale + high_scale)
            if RngUtility3D.polyline_length(_resampled(mid_scale)) < target_length:
                low_scale = mid_scale
            else:
                high_scale = mid_scale

        return _resampled(0.5 * (low_scale + high_scale))

    @staticmethod
    def generate_endpoint_constrained_curve_3d(
        start,
        end,
        n_segments: int,
        segment_length: float,
        straightness: float,
        max_angle_change: float,
        curvature_scale: float = 1.0,
        min_angle_change: float = 0.0,
        volume_bounds=None,
        abort_check=None,
    ):
        _raise_if_aborted(abort_check)
        if n_segments <= 0:
            return [start, end]

        start_arr = start.to_array().astype(float)
        end_arr = end.to_array().astype(float)
        chord = end_arr - start_arr
        chord_length = float(np.linalg.norm(chord))
        if chord_length <= 1e-8:
            line = np.repeat(start_arr[np.newaxis, :], n_segments + 1, axis=0)
            return [Vector(*point) for point in line]

        straightness = float(np.clip(straightness, 0.05, 1.0))
        target_length = max(
            chord_length,
            chord_length / straightness,
            float(n_segments) * float(segment_length),
        )
        if n_segments == 1 or (straightness >= 0.9999 and min_angle_change <= 0.0):
            line = np.linspace(start_arr, end_arr, n_segments + 1)
            return [Vector(*point) for point in line]

        main_direction = Vector(*chord).normalize()
        basis_u, basis_v = RngUtility3D.orthonormal_basis(main_direction)
        basis_u = basis_u.to_array()
        basis_v = basis_v.to_array()

        sample_count = max(24, n_segments * 4)
        t_values = np.linspace(0.0, 1.0, sample_count + 1)
        line = start_arr[np.newaxis, :] + t_values[:, np.newaxis] * chord[np.newaxis, :]

        # Higher curvature_scale shifts spectral energy toward higher Fourier modes
        # (tighter bends at the same target straightness).
        curvature_factor = max(0.0, float(curvature_scale))
        max_modes = min(6, max(1, n_segments - 1))
        if curvature_factor <= 1e-6:
            mode_indices = (1,)
            decay_exp = 3.0
        else:
            mode_indices = tuple(range(1, max_modes + 1))
            decay_exp = float(np.clip(2.4 - 0.75 * curvature_factor, 0.35, 2.8))

        raw_u = np.zeros((len(mode_indices), len(t_values)), dtype=float)
        raw_v = np.zeros((len(mode_indices), len(t_values)), dtype=float)
        for idx, mode in enumerate(mode_indices):
            _raise_if_aborted(abort_check)
            weight = 1.0 / (float(mode) ** decay_exp)
            sin_term = np.sin(np.pi * mode * t_values)
            raw_u[idx] = np.random.normal(0.0, weight) * sin_term
            raw_v[idx] = np.random.normal(0.0, weight) * sin_term

        def _combine_modes(high_mode_damping: float) -> np.ndarray:
            ou = np.zeros_like(t_values)
            ov = np.zeros_like(t_values)
            for idx, mode in enumerate(mode_indices):
                factor = 1.0 if mode == 1 else (high_mode_damping ** (mode - 1))
                ou += factor * raw_u[idx]
                ov += factor * raw_v[idx]
            field = ou[:, np.newaxis] * basis_u[np.newaxis, :] + ov[:, np.newaxis] * basis_v[np.newaxis, :]
            rms = float(np.sqrt(np.mean(np.sum(field * field, axis=1))))
            if rms <= 1e-8:
                phi = float(np.random.uniform(0.0, 2.0 * math.pi))
                sin1 = np.sin(np.pi * t_values)[:, np.newaxis]
                field = sin1 * (math.cos(phi) * basis_u + math.sin(phi) * basis_v)[np.newaxis, :]
                rms = float(np.sqrt(np.mean(np.sum(field * field, axis=1))))
            return field / max(rms, 1e-8)

        max_ang = float(np.clip(max_angle_change, 0.0, 180.0))
        min_ang = float(np.clip(min_angle_change, 0.0, max_ang))

        # Iteratively damp high-frequency modes if segment turn angles exceed max_angle_change.
        resampled_curve = None
        for damping in (1.0, 0.5, 0.25, 0.1, 0.0):
            offset_field = _combine_modes(damping)
            candidate = RngUtility3D._solve_curve_scale(
                line, offset_field, n_segments, target_length, chord_length, abort_check=abort_check
            )
            resampled_curve = candidate
            turns = RngUtility3D._polyline_turn_angles_deg(candidate)
            if turns.size == 0 or float(np.max(turns)) <= max_ang + 1e-3:
                break

        assert resampled_curve is not None

        # If min_angle_change > 0 and turns fall below min_angle_change, inject a small
        # alternating transverse perturbation along the local normal while respecting max_ang.
        if min_ang > 0.0 and n_segments >= 2:
            turns = RngUtility3D._polyline_turn_angles_deg(resampled_curve)
            if turns.size > 0 and float(np.mean(turns)) < min_ang:
                seg_len_est = chord_length / float(n_segments)
                half_angle_rad = math.radians(min(min_ang, max_ang)) * 0.5
                zig_amp = 0.5 * seg_len_est * math.tan(min(half_angle_rad, math.radians(75.0)))
                phi = float(np.random.uniform(0.0, 2.0 * math.pi))
                zig_dir = math.cos(phi) * basis_u + math.sin(phi) * basis_v
                for k in range(1, n_segments):
                    sign = 1.0 if (k % 2 == 1) else -1.0
                    resampled_curve[k] = resampled_curve[k] + sign * zig_amp * zig_dir

        # Final relaxation pass if max_angle_change is still exceeded (e.g., geometrically tight
        # straightness + small max_angle_change).
        if max_ang < 180.0 and n_segments >= 2:
            for _ in range(32):
                turns = RngUtility3D._polyline_turn_angles_deg(resampled_curve)
                if turns.size == 0 or float(np.max(turns)) <= max_ang + 0.5:
                    break
                updated = resampled_curve.copy()
                for k in range(1, n_segments):
                    updated[k] = 0.7 * resampled_curve[k] + 0.15 * (resampled_curve[k - 1] + resampled_curve[k + 1])
                resampled_curve = updated

        # Keep interior vertices inside volume bounds when endpoints are inside the volume.
        if volume_bounds is not None and len(volume_bounds) == 3:
            upper = np.array([max(0.0, float(v) - 1.0) for v in volume_bounds], dtype=float)
            lower = np.zeros(3, dtype=float)
            if np.all(start_arr >= lower) and np.all(start_arr <= upper) and np.all(end_arr >= lower) and np.all(end_arr <= upper):
                resampled_curve[1:-1] = np.clip(resampled_curve[1:-1], lower, upper)

        resampled_curve[0] = start_arr
        resampled_curve[-1] = end_arr
        _raise_if_aborted(abort_check)
        return [Vector(*point) for point in resampled_curve]

    @staticmethod
    def constrain_angle(random_dir, current_dir, min_angle: float, max_angle: float):
        """
        Constrains a randomly generated vector to fall within a specified angle range.
        If the generated direction is outside the allowed range, it is adjusted accordingly.
        """
        dot_val = float(np.clip(current_dir.normalize().dot_product(random_dir.normalize()), -1.0, 1.0))
        angle = math.acos(dot_val)

        # Adjust the angle if it is outside the allowed range
        if angle < min_angle:
            return RngUtility3D.adjust_angle(random_dir, current_dir, min_angle)
        if angle > max_angle:
            return RngUtility3D.adjust_angle(random_dir, current_dir, max_angle)

        return random_dir.normalize()

    @staticmethod
    def adjust_angle(random_dir, current_dir, target_angle: float):
        """
        Adjusts a direction vector so the angle between it and current_dir equals target_angle.
        Rotates current_dir toward random_dir around the axis perpendicular to both vectors.
        """
        current_unit = current_dir.normalize()
        random_unit = random_dir.normalize()
        axis_arr = np.cross(current_unit.to_array(), random_unit.to_array())
        axis_norm = float(np.linalg.norm(axis_arr))
        if axis_norm <= 1e-8:
            axis_vec, _ = RngUtility3D.orthonormal_basis(current_unit)
        else:
            axis_vec = Vector(*(axis_arr / axis_norm))
        rotation_matrix = RngUtility3D.rotation_matrix(axis_vec, target_angle)
        adjusted_dir = np.dot(rotation_matrix, current_unit.to_array())
        return Vector(float(adjusted_dir[0]), float(adjusted_dir[1]), float(adjusted_dir[2])).normalize()

    @staticmethod
    def rotation_matrix(axis, angle: float):
        """
        Generates a 3D rotation matrix for rotating a vector by a given angle around an axis.
        Uses Rodrigues' rotation formula.
        """
        axis = axis.normalize().to_array()  # Ensure the axis is a unit vector
        cos_angle = np.cos(angle)
        sin_angle = np.sin(angle)
        one_minus_cos = 1 - cos_angle
        x, y, z = axis

        # Construct the 3D rotation matrix using Rodrigues' formula
        return np.array([
            [cos_angle + x * x * one_minus_cos,
             x * y * one_minus_cos - z * sin_angle,
             x * z * one_minus_cos + y * sin_angle],
            [y * x * one_minus_cos + z * sin_angle,
             cos_angle + y * y * one_minus_cos,
             y * z * one_minus_cos - x * sin_angle],
            [z * x * one_minus_cos - y * sin_angle,
             z * y * one_minus_cos + x * sin_angle,
             cos_angle + z * z * one_minus_cos]
        ])
