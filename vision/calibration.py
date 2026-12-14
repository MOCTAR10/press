"""Camera scale calibration from a checkerboard (mm per pixel).

A single planar view is enough when the part and the target lie in the same
plane: the checkerboard pitch gives a direct px/mm scale. This is the intended
workflow for the press project (flat parts measured on a bench).

Usage:
    from vision.calibration import estimate_scale_from_checkerboard
    cal = estimate_scale_from_checkerboard(img, pattern=(7, 5), square_mm=25.0)
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import yaml

CRITERIA = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.001)


def estimate_scale_from_checkerboard(
    image,
    pattern=(7, 5),
    square_mm: float = 25.0,
) -> dict:
    """Return an isotropic px/mm scale estimated from checkerboard corners.

    ``pattern`` is (inner_corners_x, inner_corners_y) as expected by OpenCV,
    i.e. (squares_x - 1, squares_y - 1).
    """
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    cols, rows = int(pattern[0]), int(pattern[1])
    found, corners = cv2.findChessboardCorners(
        gray,
        (cols, rows),
        cv2.CALIB_CB_ADAPTIVE_THRESH + cv2.CALIB_CB_NORMALIZE_IMAGE + cv2.CALIB_CB_FAST_CHECK,
    )
    if not found or corners is None:
        raise RuntimeError(
            f"Checkerboard {cols}x{rows} not found. Check the pattern size, "
            "lighting and that the board is fully visible."
        )
    corners = cv2.cornerSubPix(gray, corners, (11, 11), (-1, -1), CRITERIA)
    pts = corners.reshape(rows, cols, 2).astype(float)

    dx_px = float(np.linalg.norm(pts[:, 1:, :] - pts[:, :-1, :], axis=2).mean())
    dy_px = float(np.linalg.norm(pts[1:, :, :] - pts[:-1, :, :], axis=2).mean())
    if dx_px <= 0 or dy_px <= 0:
        raise RuntimeError("Degenerate checkerboard geometry.")

    px_per_mm_x = dx_px / square_mm
    px_per_mm_y = dy_px / square_mm
    px_per_mm = 0.5 * (px_per_mm_x + px_per_mm_y)
    pixel_to_mm = 1.0 / px_per_mm
    anisotropy_pct = 100.0 * abs(px_per_mm_x - px_per_mm_y) / px_per_mm

    return {
        "pixel_to_mm": pixel_to_mm,
        "px_per_mm": px_per_mm,
        "pixel_to_mm_x": 1.0 / px_per_mm_x,
        "pixel_to_mm_y": 1.0 / px_per_mm_y,
        "anisotropy_pct": anisotropy_pct,
        "pitch_x_px": dx_px,
        "pitch_y_px": dy_px,
        "square_mm": square_mm,
        "pattern": [cols, rows],
        "corners_px": corners.reshape(-1, 2).round(2).tolist(),
    }


def save_calibration(path: Path, calibration: dict, image_size=None) -> dict:
    """Persist a calibration to YAML (local file, ignored by Git)."""
    data = {
        "calibration": calibration,
        "image_size": list(image_size) if image_size else None,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")
    return data


def load_calibration(path: Path) -> dict:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    cal = data.get("calibration") if isinstance(data, dict) else None
    if not cal or "pixel_to_mm" not in cal:
        raise ValueError(f"Invalid calibration file: {path}")
    return data
