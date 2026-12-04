"""Approximate vehicle colour classifier using center-cropped HSV histograms."""

import colorsys
from statistics import median
from typing import Any, Tuple

try:
    import numpy as np  # type: ignore
except ImportError:  # pragma: no cover - optional in backend-only dev environments
    np = None  # type: ignore


ALLOWED_COLORS = ("white", "black", "silver", "grey", "red", "blue", "green", "yellow", "orange", "brown", "other")


def extract_inner_crop(image_rgb: Any, bbox: Tuple[int, int, int, int]) -> Any:
    """Crop the central 60% of a vehicle bounding box to exclude road/background pixels."""
    if np is not None and isinstance(image_rgb, np.ndarray):
        h_img, w_img = image_rgb.shape[:2]
    else:
        h_img = len(image_rgb)
        w_img = len(image_rgb[0]) if h_img > 0 else 0

    if h_img == 0 or w_img == 0:
        return []

    x1, y1, x2, y2 = [int(v) for v in bbox]
    x1 = max(0, min(x1, w_img - 1))
    x2 = max(x1 + 1, min(x2, w_img))
    y1 = max(0, min(y1, h_img - 1))
    y2 = max(y1 + 1, min(y2, h_img))

    bw = x2 - x1
    bh = y2 - y1
    cx1 = x1 + int(bw * 0.20)
    cx2 = max(cx1 + 1, x2 - int(bw * 0.20))
    cy1 = y1 + int(bh * 0.20)
    cy2 = max(cy1 + 1, y2 - int(bh * 0.20))

    if np is not None and isinstance(image_rgb, np.ndarray):
        return image_rgb[cy1:cy2, cx1:cx2]
    return [row[cx1:cx2] for row in image_rgb[cy1:cy2]]


def _rgb_to_hsv_stats_numpy(crop_rgb: "np.ndarray") -> Tuple[float, float, float]:
    arr = crop_rgb.astype(np.float32) / 255.0
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]

    cmax = np.max(arr, axis=-1)
    cmin = np.min(arr, axis=-1)
    delta = cmax - cmin

    sat = np.where(cmax > 1e-6, delta / np.maximum(cmax, 1e-6), 0.0)
    val = cmax

    hue = np.zeros_like(cmax)
    mask = delta > 1e-6
    r_max = mask & (cmax == r)
    g_max = mask & (cmax == g)
    b_max = mask & (cmax == b)

    hue[r_max] = 60.0 * (((g[r_max] - b[r_max]) / delta[r_max]) % 6.0)
    hue[g_max] = 60.0 * (((b[g_max] - r[g_max]) / delta[g_max]) + 2.0)
    hue[b_max] = 60.0 * (((r[b_max] - g[b_max]) / delta[b_max]) + 4.0)

    valid = (val > 0.04) & (val < 0.99)
    if np.count_nonzero(valid) >= 16:
        med_s = float(np.median(sat[valid]))
        med_v = float(np.median(val[valid]))
        chromatic = valid & (sat > 0.22)
        med_h = float(np.median(hue[chromatic])) if np.count_nonzero(chromatic) >= 8 else 0.0
        return med_h, med_s, med_v

    return float(np.median(hue)), float(np.median(sat)), float(np.median(val))


def _rgb_to_hsv_stats_python(crop_rgb: Any) -> Tuple[float, float, float]:
    sats = []
    vals = []
    chrom_hues = []
    all_hues = []

    for row in crop_rgb:
        for px in row:
            r, g, b = px[0] / 255.0, px[1] / 255.0, px[2] / 255.0
            h, s, v = colorsys.rgb_to_hsv(r, g, b)
            h_deg = h * 360.0
            all_hues.append(h_deg)
            if 0.04 < v < 0.99:
                sats.append(s)
                vals.append(v)
                if s > 0.22:
                    chrom_hues.append(h_deg)

    if not vals:
        return 0.0, 0.0, 0.0

    med_s = float(median(sats))
    med_v = float(median(vals))
    med_h = float(median(chrom_hues)) if chrom_hues else float(median(all_hues))
    return med_h, med_s, med_v


def classify_vehicle_color(
    image_rgb: Any,
    bbox: Tuple[int, int, int, int],
) -> str:
    """Classify approximate vehicle paint colour from an RGB image and bounding box."""
    if image_rgb is None:
        return "other"

    crop = extract_inner_crop(image_rgb, bbox)
    if np is not None and isinstance(crop, np.ndarray):
        if crop.size == 0:
            return "other"
        hue, sat, val = _rgb_to_hsv_stats_numpy(crop)
    else:
        if not crop or not crop[0]:
            return "other"
        hue, sat, val = _rgb_to_hsv_stats_python(crop)

    if sat < 0.22:
        if val >= 0.75:
            return "white"
        if val >= 0.52:
            return "silver"
        if val >= 0.24:
            return "grey"
        return "black"

    
    if hue <= 10.0 or hue >= 345.0:
        return "red"
    if 10.0 < hue <= 25.0:
        return "orange"
    if 25.0 < hue <= 40.0:
        return "brown" if val < 0.55 else "yellow"
    if 40.0 < hue <= 85.0:
        return "green"
    if 190.0 <= hue <= 255.0:
        return "blue"
    return "other"

