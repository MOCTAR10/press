"""Measure a part contour in millimetres using a saved px/mm calibration.

Usage:
    python vision/inspect_part.py \
        --image data/images/synthetic_brick.png \
        --calibration configs/vision.yaml \
        --part brick_ars_670 \
        --report exports/vision_report.json \
        --overlay exports/vision_overlay.png
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_nominal(part: str, config_path: Path | None = None) -> dict:
    path = config_path or ROOT / "configs" / "machine.yaml"
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    block = data.get(part)
    if not isinstance(block, dict):
        raise KeyError(f"Part '{part}' not found in {path}")
    return block


def measure_largest_part(
    image,
    pixel_to_mm: float,
    blur_kernel: int = 5,
    min_area_px: float = 500.0,
    pixel_center_correction: float = 1.0,
    threshold: float | None = None,
    aspect_ratio: float | None = None,
    aspect_tolerance: float = 0.15,
) -> dict:
    """Return the largest dark contour's rotated rectangle in mm.

    OpenCV contours follow pixel centres, so a 826 px wide shape measures
    825 px. ``pixel_center_correction`` converts centre-to-centre distance to
    true pixel extent (edge-to-edge).

    ``aspect_ratio`` filters contours by long/short side ratio (useful when a
    scale reference is present in the same photo). ``threshold`` (0..255)
    overrides Otsu to isolate the part by brightness.
    """
    if image is None:
        raise ValueError("Empty image")
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY) if image.ndim == 3 else image
    gray = cv2.GaussianBlur(gray, (blur_kernel, blur_kernel), 0)
    if threshold is None:
        _, mask = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    else:
        _, mask = cv2.threshold(gray, float(threshold), 255, cv2.THRESH_BINARY_INV)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    usable = [c for c in contours if cv2.contourArea(c) >= min_area_px]
    if aspect_ratio is not None:
        target = float(aspect_ratio)
        filtered = []
        for c in usable:
            w, h = cv2.minAreaRect(c)[1]
            if min(w, h) <= 0:
                continue
            ratio = max(w, h) / min(w, h)
            if abs(ratio / target - 1.0) <= aspect_tolerance:
                filtered.append(c)
        usable = filtered
    if not usable:
        raise RuntimeError("No usable contour found. Check lighting/threshold/min_area_px/aspect_ratio.")

    cnt = max(usable, key=cv2.contourArea)
    rect = cv2.minAreaRect(cnt)
    (cx, cy), (w_px, h_px), angle = rect
    w_px += pixel_center_correction
    h_px += pixel_center_correction
    if w_px < h_px:
        w_px, h_px = h_px, w_px
        angle += 90.0
    return {
        "pixel_to_mm": float(pixel_to_mm),
        "contour_area_px": float(cv2.contourArea(cnt)),
        "center_px": [round(float(cx), 2), round(float(cy), 2)],
        "angle_deg": round(float(angle), 3),
        "bbox_px": {"w": round(float(w_px), 2), "h": round(float(h_px), 2)},
        "measured_mm": {
            "length": round(float(w_px) * pixel_to_mm, 3),
            "width": round(float(h_px) * pixel_to_mm, 3),
        },
        "corners_px": np.round(cv2.boxPoints(rect), 2).tolist(),
    }


def compare_to_nominal(measured_mm: dict, nominal: dict, tolerance_mm: float,
                       length_key="length", width_key="width") -> dict:
    checks = []
    for axis, key in (("length", length_key), ("width", width_key)):
        if key not in nominal:
            continue
        target = float(nominal[key])
        actual = float(measured_mm[axis])
        error = actual - target
        checks.append({
            "axis": axis,
            "nominal_mm": target,
            "measured_mm": actual,
            "error_mm": round(error, 4),
            "tolerance_mm": tolerance_mm,
            "pass": abs(error) <= tolerance_mm,
        })
    return {"checks": checks, "pass": all(c["pass"] for c in checks)}


def draw_overlay(image, measurement: dict) -> np.ndarray:
    out = image.copy()
    pts = np.asarray(measurement["corners_px"], dtype=np.int32)
    cv2.polylines(out, [pts], True, (0, 0, 255), 3)
    cx, cy = measurement["center_px"]
    text = (f"{measurement['measured_mm']['length']:.2f} x "
            f"{measurement['measured_mm']['width']:.2f} mm")
    cv2.putText(out, text, (int(cx) - 130, int(cy)), cv2.FONT_HERSHEY_SIMPLEX,
                0.9, (0, 0, 255), 2, cv2.LINE_AA)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Measure a part in mm from a calibrated image.")
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--calibration", type=Path, default=ROOT / "configs" / "vision.yaml")
    parser.add_argument("--part", default="brick_ars_670")
    parser.add_argument("--machine-config", type=Path, default=ROOT / "configs" / "machine.yaml")
    parser.add_argument("--tolerance-mm", type=float, default=0.5)
    parser.add_argument("--threshold", type=float, default=None,
                        help="Gray threshold 0..255 instead of Otsu (isolate the part).")
    parser.add_argument("--aspect-ratio", type=float, default=None,
                        help="Long/short side ratio used to select the part contour.")
    parser.add_argument("--aspect-tolerance", type=float, default=0.15)
    parser.add_argument("--report", type=Path, default=ROOT / "exports" / "vision_report.json")
    parser.add_argument("--overlay", type=Path, default=ROOT / "exports" / "vision_overlay.png")
    args = parser.parse_args()

    image = cv2.imread(str(args.image))
    if image is None:
        raise FileNotFoundError(f"Could not read image: {args.image}")
    cal = yaml.safe_load(args.calibration.read_text(encoding="utf-8"))
    pixel_to_mm = float(cal["calibration"]["pixel_to_mm"])

    measured = measure_largest_part(
        image, pixel_to_mm, threshold=args.threshold,
        aspect_ratio=args.aspect_ratio, aspect_tolerance=args.aspect_tolerance,
    )
    nominal = load_nominal(args.part, args.machine_config)
    comparison = compare_to_nominal(measured["measured_mm"], nominal, args.tolerance_mm)
    report = {
        "image": str(args.image),
        "part": args.part,
        "measurement": measured,
        "comparison": comparison,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    args.overlay.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(args.overlay), draw_overlay(image, measured))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
