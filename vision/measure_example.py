"""Simple computer-vision measurement example (calibrated pixels -> mm).

This is a starter utility for inspecting a part photo against a known scale.
It detects external contours and reports bounding-box dimensions in mm.

Usage:
    python vision/measure_example.py --image data/images/part.jpg --pixel-to-mm 0.05
"""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2


def measure_largest_contour(image_path: Path, pixel_to_mm: float) -> dict:
    img = cv2.imread(str(image_path))
    if img is None:
        raise FileNotFoundError(f"Could not read image: {image_path}")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blur = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blur, 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        raise RuntimeError("No contours found. Check lighting/background/thresholds.")

    cnt = max(contours, key=cv2.contourArea)
    x, y, w_px, h_px = cv2.boundingRect(cnt)
    return {
        "image": str(image_path),
        "pixel_to_mm": pixel_to_mm,
        "bbox_px": {"x": int(x), "y": int(y), "w": int(w_px), "h": int(h_px)},
        "bbox_mm": {"w": w_px * pixel_to_mm, "h": h_px * pixel_to_mm},
        "contour_area_mm2": cv2.contourArea(cnt) * (pixel_to_mm**2),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure largest contour in an image (mm).")
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--pixel-to-mm", type=float, required=True, help="Calibration scale (mm per pixel)")
    args = parser.parse_args()

    result = measure_largest_contour(args.image, args.pixel_to_mm)
    print(result)


if __name__ == "__main__":
    main()
