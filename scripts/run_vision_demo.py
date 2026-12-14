"""End-to-end vision demo: synthetic scene -> calibration -> mm measurement.

Run:
    .\\.venv\\Scripts\\python scripts\\run_vision_demo.py

Writes (all local/gitignored):
    data/images/synthetic_brick.png
    configs/vision.yaml
    exports/vision_report.json
    exports/vision_overlay.png
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vision.calibration import estimate_scale_from_checkerboard, save_calibration  # noqa: E402
from vision.inspect_part import (  # noqa: E402
    compare_to_nominal,
    draw_overlay,
    load_nominal,
    measure_largest_part,
)
from vision.synthetic import make_synthetic_scene  # noqa: E402

TOLERANCE_MM = 0.5


def main() -> int:
    image_path = ROOT / "data" / "images" / "synthetic_brick.png"
    cal_path = ROOT / "configs" / "vision.yaml"
    report_path = ROOT / "exports" / "vision_report.json"
    overlay_path = ROOT / "exports" / "vision_overlay.png"

    ground_truth = make_synthetic_scene(image_path)
    image = cv2.imread(str(image_path))
    if image is None:
        raise RuntimeError("Synthetic image could not be read back")

    cal = estimate_scale_from_checkerboard(
        image, pattern=tuple(ground_truth["checkerboard"]["pattern"]),
        square_mm=ground_truth["checkerboard"]["square_mm"],
    )
    save_calibration(cal_path, cal, image_size=(image.shape[1], image.shape[0]))

    measured = measure_largest_part(image, cal["pixel_to_mm"])
    nominal = load_nominal("brick_ars_670")
    comparison = compare_to_nominal(measured["measured_mm"], nominal, TOLERANCE_MM)

    report = {
        "ground_truth": ground_truth,
        "calibration": {k: v for k, v in cal.items() if k != "corners_px"},
        "measurement": measured,
        "comparison": comparison,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    overlay_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(overlay_path), draw_overlay(image, measured))

    print("=== VISION DEMO ===")
    print(json.dumps({
        "expected_px_to_mm": ground_truth["pixel_to_mm"],
        "estimated_px_to_mm": cal["pixel_to_mm"],
        "scale_error_pct": 100.0 * (cal["pixel_to_mm"] / ground_truth["pixel_to_mm"] - 1.0),
        "anisotropy_pct": cal["anisotropy_pct"],
        "measured_mm": measured["measured_mm"],
        "nominal_mm": {k: nominal[k] for k in ("length", "width")},
        "pass": comparison["pass"],
    }, indent=2))
    print(f"Report:  {report_path}")
    print(f"Overlay: {overlay_path}")
    return 0 if comparison["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
