"""Printer-free vision demo: A4 reference -> px/mm -> brick measurement.

No printed checkerboard is needed. The script generates two synthetic photos
(reference sheet and brick) with exact ground truth, calibrates from the sheet,
then measures the brick and compares it to the CAD nominal dimensions.

Run:
    .\\.venv\\Scripts\\python scripts\\run_no_print_demo.py

Writes (all local/gitignored):
    data/images/synthetic_reference_a4.png
    data/images/synthetic_part_brick.png
    configs/vision_demo.yaml
    exports/vision_noprint_report.json
    exports/vision_noprint_overlay.png
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vision.calibration import estimate_scale_from_known_rectangle, save_calibration  # noqa: E402
from vision.inspect_part import (  # noqa: E402
    compare_to_nominal,
    draw_overlay,
    load_nominal,
    measure_largest_part,
)
from vision.synthetic import make_reference_scene  # noqa: E402

TOLERANCE_MM = 0.5


def main() -> int:
    ref_path = ROOT / "data" / "images" / "synthetic_reference_a4.png"
    part_path = ROOT / "data" / "images" / "synthetic_part_brick.png"
    cal_path = ROOT / "configs" / "vision_demo.yaml"
    report_path = ROOT / "exports" / "vision_noprint_report.json"
    overlay_path = ROOT / "exports" / "vision_noprint_overlay.png"

    gt = make_reference_scene(ref_path, part_path)
    ref_img = cv2.imread(str(ref_path))
    part_img = cv2.imread(str(part_path))
    if ref_img is None or part_img is None:
        raise RuntimeError("Synthetic images could not be read back")

    cal = estimate_scale_from_known_rectangle(
        ref_img,
        width_mm=gt["reference_mm"]["width"],
        height_mm=gt["reference_mm"]["height"],
    )
    save_calibration(cal_path, cal, image_size=(part_img.shape[1], part_img.shape[0]))

    measured = measure_largest_part(part_img, cal["pixel_to_mm"])
    nominal = load_nominal("brick_ars_670")
    comparison = compare_to_nominal(measured["measured_mm"], nominal, TOLERANCE_MM)

    report = {
        "ground_truth": gt,
        "calibration": cal,
        "measurement": measured,
        "comparison": comparison,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    overlay_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(overlay_path), draw_overlay(part_img, measured))

    print("=== NO-PRINT VISION DEMO ===")
    print(json.dumps({
        "reference": "A4 sheet 297 x 210 mm",
        "expected_px_to_mm": gt["pixel_to_mm"],
        "estimated_px_to_mm": cal["pixel_to_mm"],
        "scale_error_pct": 100.0 * (cal["pixel_to_mm"] / gt["pixel_to_mm"] - 1.0),
        "anisotropy_pct": cal["anisotropy_pct"],
        "measured_mm": measured["measured_mm"],
        "nominal_mm": {k: nominal[k] for k in ("length", "width")},
        "pass": comparison["pass"],
    }, indent=2))
    print(f"Calibration: {cal_path}")
    print(f"Report:      {report_path}")
    print(f"Overlay:     {overlay_path}")
    return 0 if comparison["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
