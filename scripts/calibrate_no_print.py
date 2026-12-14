"""Calibrate a real photo without printing anything.

Two modes:
  rectangle -- photograph a known rectangle (A4, credit card, ...) alone on a
               contrasting background; the contour is detected automatically.
  click     -- open the image and click two points separated by a known real
               distance (e.g. 0 and 100 mm marks of a ruler, a coin diameter,
               or two LEGO studs 8 mm apart).

Examples:
    python scripts/calibrate_no_print.py --image data/images/a4.jpg --reference a4
    python scripts/calibrate_no_print.py --image data/images/card.jpg --reference credit_card
    python scripts/calibrate_no_print.py --image data/images/ruler.jpg --reference ruler_100mm
    python scripts/calibrate_no_print.py --image data/images/lego.jpg --reference lego_stud_8mm

Writes configs/vision.yaml (local/gitignored), then measure with:
    python vision/inspect_part.py --image data/images/part.jpg --part brick_ars_670
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vision.calibration import (  # noqa: E402
    REFERENCE_OBJECTS,
    calibrate_without_print,
    save_calibration,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Printer-free camera scale calibration.")
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--reference", default="a4",
                        help="Preset name or 'custom'. Built-in: "
                             + ", ".join(sorted(REFERENCE_OBJECTS)))
    parser.add_argument("--mode", choices=["rectangle", "click"], default=None,
                        help="Override the preset's default mode.")
    parser.add_argument("--known-mm", type=float, default=None,
                        help="Real distance between the two clicked points.")
    parser.add_argument("--width-mm", type=float, default=None,
                        help="Known rectangle width (custom references).")
    parser.add_argument("--height-mm", type=float, default=None,
                        help="Known rectangle height (custom references).")
    parser.add_argument("--threshold", type=float, default=None,
                        help="Gray threshold 0..255 to isolate the reference.")
    parser.add_argument("--output", type=Path, default=ROOT / "configs" / "vision.yaml")
    args = parser.parse_args()

    image = cv2.imread(str(args.image))
    if image is None:
        raise FileNotFoundError(f"Could not read image: {args.image}")

    cal = calibrate_without_print(
        args.image,
        reference=args.reference,
        mode=args.mode,
        known_mm=args.known_mm,
        width_mm=args.width_mm,
        height_mm=args.height_mm,
        threshold=args.threshold,
    )
    save_calibration(args.output, cal, image_size=(image.shape[1], image.shape[0]))
    print(json.dumps({
        "reference": cal.get("reference"),
        "method": cal.get("method"),
        "pixel_to_mm": cal["pixel_to_mm"],
        "px_per_mm": cal["px_per_mm"],
        "anisotropy_pct": cal["anisotropy_pct"],
        "output": str(args.output),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
