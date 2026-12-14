"""Camera scale calibration (mm per pixel), with or without a printer.

A single planar view is enough when the part and the reference lie in the same
plane. Two workflows are supported:

1. Printed checkerboard -- ``estimate_scale_from_checkerboard()`` (most accurate).
2. No printer -- an object already at hand:
   * A4/A5/Letter sheet or credit card on a contrasting background:
     ``estimate_scale_from_known_rectangle()``;
   * ruler span, coin diameter, LEGO stud pitch: click two points with
     ``interactive_two_point_scale()`` or ``calibrate_without_print()``.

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


# ---------------------------------------------------------------------------
# Printer-free calibration: use a reference object you already own.
# ---------------------------------------------------------------------------

REFERENCE_OBJECTS = {
    "a4": {"label": "A4 sheet", "mode": "rectangle", "width_mm": 297.0, "height_mm": 210.0},
    "a5": {"label": "A5 sheet", "mode": "rectangle", "width_mm": 210.0, "height_mm": 148.0},
    "us_letter": {"label": "US Letter sheet", "mode": "rectangle",
                  "width_mm": 279.4, "height_mm": 215.9},
    "credit_card": {"label": "Credit card (ID-1)", "mode": "rectangle",
                    "width_mm": 85.60, "height_mm": 53.98},
    "ruler_100mm": {"label": "Ruler, 100 mm span", "mode": "click", "known_mm": 100.0},
    "euro_1": {"label": "1 euro coin (23.25 mm)", "mode": "click", "known_mm": 23.25},
    "euro_2": {"label": "2 euro coin (25.75 mm)", "mode": "click", "known_mm": 25.75},
    "lego_stud_8mm": {"label": "LEGO stud pitch (8 mm)", "mode": "click", "known_mm": 8.0},
}


def list_reference_objects() -> dict:
    """Return the built-in printer-free reference presets."""
    return REFERENCE_OBJECTS


def estimate_scale_from_known_rectangle(
    image,
    width_mm: float,
    height_mm: float,
    threshold: float | None = None,
    aspect_tolerance: float = 0.20,
) -> dict:
    """Estimate px/mm from a photographed rectangle of known dimensions.

    Place the reference (A4 sheet, credit card, ...) alone on a contrasting
    background. The largest contour whose aspect ratio matches the known
    rectangle is used. ``threshold`` (0..255) can be set to isolate a dark
    object if the scene contains other shapes; ``None`` uses Otsu.
    """
    if image is None:
        raise ValueError("Empty image")
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    gray = cv2.GaussianBlur(gray, (5, 5), 0)
    if threshold is None:
        _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    else:
        _, mask = cv2.threshold(gray, float(threshold), 255, cv2.THRESH_BINARY_INV)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    target_ratio = float(width_mm) / float(height_mm)
    candidates = []
    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < 500.0:
            continue
        (_, _), (w, h), _ = cv2.minAreaRect(cnt)
        if w <= 0 or h <= 0:
            continue
        ratio = max(w, h) / min(w, h)
        error = abs(ratio / target_ratio - 1.0)
        if error <= aspect_tolerance:
            candidates.append((area, w, h, error))

    if not candidates:
        raise RuntimeError(
            f"No contour matching {width_mm} x {height_mm} mm (aspect "
            f"{target_ratio:.3f}) found. Use a contrasting background or set "
            "threshold/aspect_tolerance."
        )
    area, w, h, error = max(candidates, key=lambda item: item[0])
    long_side, short_side = max(w, h), min(w, h)
    # +1 px: OpenCV contours follow pixel centres, we want edge-to-edge extent.
    w_px, h_px = long_side + 1.0, short_side + 1.0

    px_per_mm_x = w_px / float(width_mm)
    px_per_mm_y = h_px / float(height_mm)
    px_per_mm = 0.5 * (px_per_mm_x + px_per_mm_y)
    return {
        "pixel_to_mm": 1.0 / px_per_mm,
        "px_per_mm": px_per_mm,
        "pixel_to_mm_x": 1.0 / px_per_mm_x,
        "pixel_to_mm_y": 1.0 / px_per_mm_y,
        "anisotropy_pct": 100.0 * abs(px_per_mm_x - px_per_mm_y) / px_per_mm,
        "method": "known_rectangle",
        "reference_object": {"width_mm": float(width_mm), "height_mm": float(height_mm)},
        "bbox_px": {"w": round(w_px, 2), "h": round(h_px, 2)},
        "contour_area_px": float(area),
        "aspect_error_pct": round(100.0 * error, 3),
    }


def estimate_scale_from_known_length(image, p1, p2, known_mm: float) -> dict:
    """Estimate px/mm from two image points separated by a known real distance."""
    a, b = np.asarray(p1, dtype=float), np.asarray(p2, dtype=float)
    distance_px = float(np.linalg.norm(b - a))
    if distance_px <= 0:
        raise ValueError("The two calibration points are identical.")
    if known_mm <= 0:
        raise ValueError("known_mm must be positive.")
    px_per_mm = distance_px / float(known_mm)
    return {
        "pixel_to_mm": 1.0 / px_per_mm,
        "px_per_mm": px_per_mm,
        "pixel_to_mm_x": 1.0 / px_per_mm,
        "pixel_to_mm_y": 1.0 / px_per_mm,
        "anisotropy_pct": 0.0,
        "method": "two_point",
        "reference_object": {"known_mm": float(known_mm)},
        "p1_px": a.round(2).tolist(),
        "p2_px": b.round(2).tolist(),
        "distance_px": round(distance_px, 3),
    }


def interactive_two_point_scale(image_path: Path, known_mm: float,
                                window: str = "calibration") -> dict:
    """Open a window, let the user click two points, return the px/mm scale.

    Typical use: click the 0 mm and 100 mm marks of a ruler lying in the same
    plane as the part. Press ESC to cancel.
    """
    image = cv2.imread(str(image_path))
    if image is None:
        raise FileNotFoundError(f"Could not read image: {image_path}")
    view = image.copy()
    clicks: list[tuple[int, int]] = []

    def on_mouse(event, x, y, _flags, _param):
        if event == cv2.EVENT_LBUTTONDOWN and len(clicks) < 2:
            clicks.append((x, y))
            cv2.circle(view, (x, y), 6, (0, 0, 255), -1)
            cv2.imshow(window, view)

    try:
        cv2.namedWindow(window, cv2.WINDOW_NORMAL)
        cv2.setMouseCallback(window, on_mouse)
        cv2.imshow(window, view)
    except cv2.error as exc:
        raise RuntimeError("Interactive calibration needs a GUI session.") from exc
    print(f"Click point 1 then point 2, separated by {known_mm} mm (ESC = cancel).")
    while len(clicks) < 2:
        if (cv2.waitKey(40) & 0xFF) == 27:
            cv2.destroyWindow(window)
            raise RuntimeError("Calibration cancelled by user.")
    cv2.line(view, clicks[0], clicks[1], (0, 255, 0), 2)
    cv2.imshow(window, view)
    cv2.waitKey(600)
    cv2.destroyWindow(window)
    cal = estimate_scale_from_known_length(view, clicks[0], clicks[1], known_mm)
    cal["image"] = str(image_path)
    return cal


def calibrate_without_print(
    image_path: Path,
    reference: str | None = "a4",
    mode: str | None = None,
    known_mm: float | None = None,
    width_mm: float | None = None,
    height_mm: float | None = None,
    threshold: float | None = None,
) -> dict:
    """Convenience dispatcher for printer-free calibration."""
    image = cv2.imread(str(image_path))
    if image is None:
        raise FileNotFoundError(f"Could not read image: {image_path}")
    ref = REFERENCE_OBJECTS.get(reference or "", {})
    mode = mode or ref.get("mode", "click")
    if mode == "rectangle":
        w = float(width_mm if width_mm is not None else ref["width_mm"])
        h = float(height_mm if height_mm is not None else ref["height_mm"])
        cal = estimate_scale_from_known_rectangle(image, w, h, threshold=threshold)
    elif mode in ("click", "two_point", "length"):
        known = float(known_mm if known_mm is not None else ref.get("known_mm", 100.0))
        cal = interactive_two_point_scale(image_path, known)
    else:
        raise ValueError(f"Unknown calibration mode: {mode}")
    cal["reference"] = reference or "custom"
    return cal
