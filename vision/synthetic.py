"""Generate a calibrated synthetic scene for vision-pipeline verification.

The scene contains a checkerboard of known square size and a black rectangle
whose pixel dimensions correspond exactly to the ARS 670 brick nominal size.
No camera/photo is needed to validate the px/mm -> mm measurement chain.

With square=70 px and square_mm=25 mm, scale = 25/70 = 0.357142857 mm/px:
    brick 295 mm -> 826 px, 140 mm -> 392 px (exact integers).
"""
from __future__ import annotations

import numpy as np
import cv2


def make_synthetic_scene(
    path,
    square_px: int = 70,
    square_mm: float = 25.0,
    pattern=(7, 5),
    brick_length_mm: float = 295.0,
    brick_width_mm: float = 140.0,
    image_size=(1920, 1080),
) -> dict:
    """Write a synthetic calibration image and return its known ground truth."""
    width, height = image_size
    scale = square_mm / float(square_px)  # mm per pixel
    img = np.full((height, width, 3), 255, dtype=np.uint8)

    cols, rows = int(pattern[0]) + 1, int(pattern[1]) + 1
    board_w, board_h = cols * square_px, rows * square_px
    bx, by = 80, 120
    for r in range(rows):
        for c in range(cols):
            if (r + c) % 2 == 0:
                x0, y0 = bx + c * square_px, by + r * square_px
                cv2.rectangle(img, (x0, y0), (x0 + square_px, y0 + square_px), (0, 0, 0), -1)
    # Thin frame makes the board easier to locate; corners stay on the grid.
    cv2.rectangle(img, (bx - 2, by - 2), (bx + board_w + 2, by + board_h + 2), (40, 40, 40), 2)

    px_w = int(round(brick_length_mm / scale))
    px_h = int(round(brick_width_mm / scale))
    px_x, px_y = 1000, 300
    cv2.rectangle(img, (px_x, px_y), (px_x + px_w - 1, px_y + px_h - 1), (0, 0, 0), -1)

    path = str(path)
    cv2.imwrite(path, img)
    return {
        "path": path,
        "image_size_px": [width, height],
        "pixel_to_mm": scale,
        "checkerboard": {"pattern": [cols - 1, rows - 1], "square_mm": square_mm,
                         "square_px": square_px, "origin_px": [bx, by]},
        "brick_px": {"x": px_x, "y": px_y, "w": px_w, "h": px_h},
        "brick_mm": {"length": px_w * scale, "width": px_h * scale},
    }


def make_reference_scene(
    reference_path,
    part_path,
    px_per_mm: float = 4.0,
    reference_mm=(297.0, 210.0),
    brick_length_mm: float = 295.0,
    brick_width_mm: float = 140.0,
    image_size=(1400, 1000),
) -> dict:
    """Write two synthetic photos for the printer-free calibration workflow.

    ``reference_path`` shows a black A4 rectangle on white (used to calibrate),
    ``part_path`` shows the black ARS 670 brick on white (used to measure).
    With 4 px/mm both rectangles have exact integer pixel sizes, so the
    calibration and measurement chain can be checked to sub-0.01 mm.

    This models the real workflow: one photo of a known reference object and
    one photo of the part, both taken in the same plane with the same camera.
    """
    width, height = image_size
    scale = 1.0 / float(px_per_mm)  # mm per pixel

    rw = int(round(float(reference_mm[0]) * px_per_mm))
    rh = int(round(float(reference_mm[1]) * px_per_mm))
    ref = np.full((height, width, 3), 255, dtype=np.uint8)
    cv2.rectangle(ref, (60, 60), (60 + rw - 1, 60 + rh - 1), (0, 0, 0), -1)

    pw = int(round(float(brick_length_mm) * px_per_mm))
    ph = int(round(float(brick_width_mm) * px_per_mm))
    part = np.full((height, width, 3), 255, dtype=np.uint8)
    cv2.rectangle(part, (90, 150), (90 + pw - 1, 150 + ph - 1), (0, 0, 0), -1)

    cv2.imwrite(str(reference_path), ref)
    cv2.imwrite(str(part_path), part)
    return {
        "reference_path": str(reference_path),
        "part_path": str(part_path),
        "image_size_px": [width, height],
        "pixel_to_mm": scale,
        "reference_mm": {"width": float(reference_mm[0]), "height": float(reference_mm[1])},
        "reference_px": {"w": rw, "h": rh},
        "brick_px": {"w": pw, "h": ph},
        "brick_mm": {"length": pw * scale, "width": ph * scale},
    }
