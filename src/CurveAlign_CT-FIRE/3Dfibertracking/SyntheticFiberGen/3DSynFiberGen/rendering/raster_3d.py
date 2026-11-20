from __future__ import annotations

import math

import numpy as np

from core.abort import _raise_if_aborted

_MAX_SEGMENT_CHUNK_LEN = 16.0
_MAX_FIBER_PATCH_VOXELS = 2_000_000


def get_rendered_tube_diameter_3d(width_value, min_diameter=1):
    try:
        diameter = float(width_value)
    except (TypeError, ValueError):
        diameter = float(min_diameter)
    return max(float(min_diameter), diameter)


def get_rendered_tube_radius_3d(width_value, min_diameter=1):
    diameter = get_rendered_tube_diameter_3d(width_value, min_diameter=min_diameter)
    return 0.5 * float(diameter)


def _rasterize_centerline_dda_3d(target, origin_zyx, start_xyz, end_xyz, value, z_range=None):
    """Exact 26-connected 1-voxel-thin 3D line rasterization into a local target array."""
    oz, oy, ox = origin_zyx
    z_dim, y_dim, x_dim = target.shape
    x0, y0, z0 = float(start_xyz[0]), float(start_xyz[1]), float(start_xyz[2])
    x1, y1, z1 = float(end_xyz[0]), float(end_xyz[1]), float(end_xyz[2])

    max_delta = max(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
    n_steps = max(1, int(math.ceil(max_delta * 2.0)))
    t = np.linspace(0.0, 1.0, n_steps + 1, dtype=np.float32)
    xs = np.rint(x0 + t * (x1 - x0)).astype(np.int32) - ox
    ys = np.rint(y0 + t * (y1 - y0)).astype(np.int32) - oy
    zs = np.rint(z0 + t * (z1 - z0)).astype(np.int32) - oz

    valid = (
        (zs >= 0) & (zs < z_dim)
        & (ys >= 0) & (ys < y_dim)
        & (xs >= 0) & (xs < x_dim)
    )
    if z_range is not None:
        z_lo, z_hi = z_range
        valid &= (zs + oz >= z_lo) & (zs + oz <= z_hi)
    if not np.any(valid):
        return
    zs_v, ys_v, xs_v = zs[valid], ys[valid], xs[valid]
    target[zs_v, ys_v, xs_v] = np.maximum(target[zs_v, ys_v, xs_v], value)


def _rasterize_subsegment_3d(target, origin_zyx, start_xyz, end_xyz, radius, value, binary=False, z_clip=None):
    """Rasterize one short 3D capsule into ``target`` using broadcasted 1D ranges
    and per-fiber ``np.maximum`` accumulation (no self-overlap beading).
    """
    oz, oy, ox = origin_zyx
    z_dim, y_dim, x_dim = target.shape
    x0, y0, z0 = float(start_xyz[0]), float(start_xyz[1]), float(start_xyz[2])
    x1, y1, z1 = float(end_xyz[0]), float(end_xyz[1]), float(end_xyz[2])
    radius = max(0.0, float(radius))

    if binary and radius <= 0.55:
        _rasterize_centerline_dda_3d(target, origin_zyx, start_xyz, end_xyz, 255.0, z_range=z_clip)
        return

    aa_pad = 0.0 if binary else 0.5
    reach = radius + aa_pad

    min_x = max(ox, int(math.floor(min(x0, x1) - reach)))
    max_x = min(ox + x_dim - 1, int(math.ceil(max(x0, x1) + reach)))
    min_y = max(oy, int(math.floor(min(y0, y1) - reach)))
    max_y = min(oy + y_dim - 1, int(math.ceil(max(y0, y1) + reach)))
    min_z = max(oz, int(math.floor(min(z0, z1) - reach)))
    max_z = min(oz + z_dim - 1, int(math.ceil(max(z0, z1) + reach)))
    if z_clip is not None:
        min_z = max(min_z, z_clip[0])
        max_z = min(max_z, z_clip[1])
    if min_x > max_x or min_y > max_y or min_z > max_z:
        return

    z_coords = np.arange(min_z, max_z + 1, dtype=np.float32)[:, np.newaxis, np.newaxis]
    y_coords = np.arange(min_y, max_y + 1, dtype=np.float32)[np.newaxis, :, np.newaxis]
    x_coords = np.arange(min_x, max_x + 1, dtype=np.float32)[np.newaxis, np.newaxis, :]

    sx = np.float32(x1 - x0)
    sy = np.float32(y1 - y0)
    sz = np.float32(z1 - z0)
    seg_len_sq = float(sx * sx + sy * sy + sz * sz)

    if seg_len_sq <= 1e-8:
        dist_sq = (x_coords - x0) ** 2 + (y_coords - y0) ** 2 + (z_coords - z0) ** 2
    else:
        inv_len_sq = np.float32(1.0 / seg_len_sq)
        t = ((x_coords - x0) * sx + (y_coords - y0) * sy + (z_coords - z0) * sz) * inv_len_sq
        t = np.clip(t, np.float32(0.0), np.float32(1.0))
        dx = x_coords - (x0 + t * sx)
        dy = y_coords - (y0 + t * sy)
        dz = z_coords - (z0 + t * sz)
        dist_sq = dx * dx + dy * dy + dz * dz

    region = target[
        min_z - oz : max_z - oz + 1,
        min_y - oy : max_y - oy + 1,
        min_x - ox : max_x - ox + 1,
    ]
    if binary:
        mask = dist_sq <= np.float32(radius * radius)
        if np.any(mask):
            region[mask] = np.float32(255.0)
    else:
        # Continuous, strictly monotonic anti-aliased tube coverage in [0, 1].
        # Core (dist <= radius - 0.5) receives exact intensity; rim transitions smoothly.
        outer_sq = np.float32(reach * reach)
        if not np.any(dist_sq < outer_sq):
            return
        dist = np.sqrt(np.minimum(dist_sq, outer_sq))
        coverage = np.clip(np.float32(reach) - dist, np.float32(0.0), np.float32(1.0))
        contrib = coverage * np.float32(value)
        np.maximum(region, contrib, out=region)


def _rasterize_segment_chunked_3d(target, origin_zyx, start_xyz, end_xyz, radius, value, binary=False, z_clip=None):
    """Split long segments into bounded chunks so diagonal AABBs stay small."""
    if binary and radius <= 0.55:
        _rasterize_centerline_dda_3d(target, origin_zyx, start_xyz, end_xyz, 255.0, z_range=z_clip)
        return
    seg = end_xyz - start_xyz
    seg_len = float(np.linalg.norm(seg))
    if seg_len <= _MAX_SEGMENT_CHUNK_LEN:
        _rasterize_subsegment_3d(target, origin_zyx, start_xyz, end_xyz, radius, value, binary=binary, z_clip=z_clip)
        return
    n_chunks = max(2, int(math.ceil(seg_len / _MAX_SEGMENT_CHUNK_LEN)))
    for i in range(n_chunks):
        c_start = start_xyz + seg * (i / n_chunks)
        c_end = start_xyz + seg * ((i + 1) / n_chunks)
        _rasterize_subsegment_3d(target, origin_zyx, c_start, c_end, radius, value, binary=binary, z_clip=z_clip)


def _rasterize_segment_3d(volume, start, end, radius, value, binary=False):
    """Compatibility helper that rasterizes a single segment directly into ``volume``."""
    start_arr = np.asarray(start, dtype=np.float32)
    end_arr = np.asarray(end, dtype=np.float32)
    _rasterize_segment_chunked_3d(volume, (0, 0, 0), start_arr, end_arr, radius, value, binary=binary)


def render_fibers_to_volume(
    fibers,
    shape,
    default_intensity=255.0,
    binary=False,
    centerline_only=False,
    line_width_override=None,
    abort_check=None,
):
    z_dim, y_dim, x_dim = (int(shape[0]), int(shape[1]), int(shape[2]))
    volume = np.zeros((z_dim, y_dim, x_dim), dtype=np.float32)

    for fiber_index, fiber in enumerate(fibers):
        if fiber_index % 4 == 0:
            _raise_if_aborted(abort_check)
        intensity = 255.0 if binary else getattr(fiber, "intensity", default_intensity)
        if intensity is None:
            intensity = default_intensity
        try:
            intensity = float(intensity)
        except (TypeError, ValueError):
            intensity = default_intensity
        if intensity <= 0:
            continue
        intensity = max(0.0, min(255.0, intensity))

        seg_records = []
        f_min_x = x_dim
        f_max_x = -1
        f_min_y = y_dim
        f_max_y = -1
        f_min_z = z_dim
        f_max_z = -1

        for segment_index, segment in enumerate(fiber):
            if segment_index % 32 == 0:
                _raise_if_aborted(abort_check)
            start = np.array([segment.start.x, segment.start.y, segment.start.z], dtype=np.float32)
            end = np.array([segment.end.x, segment.end.y, segment.end.z], dtype=np.float32)
            if line_width_override is not None:
                radius = get_rendered_tube_radius_3d(line_width_override, min_diameter=1)
            else:
                radius = 0.5 if centerline_only else get_rendered_tube_radius_3d(segment.width, min_diameter=1)
            pad = radius + (1.0 if binary else 1.5)
            f_min_x = min(f_min_x, max(0, int(math.floor(min(start[0], end[0]) - pad))))
            f_max_x = max(f_max_x, min(x_dim - 1, int(math.ceil(max(start[0], end[0]) + pad))))
            f_min_y = min(f_min_y, max(0, int(math.floor(min(start[1], end[1]) - pad))))
            f_max_y = max(f_max_y, min(y_dim - 1, int(math.ceil(max(start[1], end[1]) + pad))))
            f_min_z = min(f_min_z, max(0, int(math.floor(min(start[2], end[2]) - pad))))
            f_max_z = max(f_max_z, min(z_dim - 1, int(math.ceil(max(start[2], end[2]) + pad))))
            seg_records.append((start, end, radius))

        if not seg_records or f_min_x > f_max_x or f_min_y > f_max_y or f_min_z > f_max_z:
            continue

        if binary:
            # Binary mode is idempotent (sets 255.0), so we can write directly into volume.
            for start, end, radius in seg_records:
                _rasterize_segment_chunked_3d(
                    volume, (0, 0, 0), start, end, radius, 255.0, binary=True
                )
            continue

        # Grayscale fiber mode: rasterize each fiber into its own local patch using np.maximum
        # (zero intra-fiber beading), then add once into the global volume (inter-fiber additive).
        patch_y = f_max_y - f_min_y + 1
        patch_x = f_max_x - f_min_x + 1
        patch_z = f_max_z - f_min_z + 1
        xy_area = max(1, patch_y * patch_x)
        slab_z = patch_z if (patch_z * xy_area <= _MAX_FIBER_PATCH_VOXELS) else max(1, _MAX_FIBER_PATCH_VOXELS // xy_area)

        for z0 in range(f_min_z, f_max_z + 1, slab_z):
            z1 = min(f_max_z, z0 + slab_z - 1)
            local_patch = np.zeros((z1 - z0 + 1, patch_y, patch_x), dtype=np.float32)
            for start, end, radius in seg_records:
                pad = radius + 1.0
                if max(start[2], end[2]) + pad < z0 or min(start[2], end[2]) - pad > z1:
                    continue
                _rasterize_segment_chunked_3d(
                    local_patch,
                    (z0, f_min_y, f_min_x),
                    start,
                    end,
                    radius,
                    intensity,
                    binary=False,
                    z_clip=(z0, z1),
                )
            volume[z0 : z1 + 1, f_min_y : f_max_y + 1, f_min_x : f_max_x + 1] += local_patch

    return np.clip(volume, 0, 255).astype(np.uint8)


def draw_scale_bar_on_volume(volume, params, microns=None):
    if not hasattr(params, "scale") or not params.scale.use:
        return volume
    pixels_per_micron = float(params.scale.get_value())
    if pixels_per_micron <= 0:
        return volume
    output = np.array(volume, copy=True)
    if output.ndim != 3 or output.shape[0] == 0:
        return output

    z_dim, height, width = output.shape
    from PIL import Image, ImageDraw
    from rendering.raster_2d import compute_scale_bar_spec, format_scale_bar_label

    spec = compute_scale_bar_spec(width, height, pixels_per_micron)
    if microns is not None:
        length_px = max(1, int(round(float(microns) * pixels_per_micron)))
        spec["right"] = min(width - 1, spec["left"] + length_px)
        spec["label"] = format_scale_bar_label(float(microns))
    else:
        spec["right"] = min(width - 1, spec["right"])

    overlay = Image.new("L", (width, height), 0)
    draw = ImageDraw.Draw(overlay)
    bar_y = int(np.clip(spec["height"], 0, height - 1))
    cap = max(1, int(spec["cap_size"]))
    left_x = int(np.clip(spec["left"], 0, width - 1))
    right_x = int(np.clip(spec["right"], left_x, width - 1))
    draw.line((left_x, bar_y, right_x, bar_y), fill=255, width=max(1, min(2, height // 128)))
    draw.line((left_x, min(height - 1, bar_y + cap), left_x, max(0, bar_y - cap)), fill=255)
    draw.line((right_x, min(height - 1, bar_y + cap), right_x, max(0, bar_y - cap)), fill=255)
    text_y = max(0, min(height - 10, int(spec["text_y"])))
    draw.text((left_x, text_y), spec["label"], fill=255)

    mask_2d = np.asarray(overlay, dtype=np.uint8) > 0
    z_start = max(0, z_dim - 2)
    output[z_start:z_dim, mask_2d] = 255
    return output


__all__ = [
    'draw_scale_bar_on_volume',
    'get_rendered_tube_diameter_3d',
    'get_rendered_tube_radius_3d',
    'render_fibers_to_volume',
]
