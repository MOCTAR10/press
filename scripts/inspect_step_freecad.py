"""Inspect a STEP file using FreeCAD API and emit a text report.

Usage (headless via FreeCADCmd):
    FreeCADCmd.exe scripts/inspect_step_freecad.py

Override STEP with environment variable PRESS_STEP_IN / PRESS_STEP_REPORT.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import FreeCAD as App  # provided by FreeCADCmd
import Part  # noqa: F401  (ensures Part module loaded)

ROOT = Path(os.environ.get("PRESS_PROJECT_ROOT", str(Path(__file__).resolve().parents[1])))
STEP = Path(os.environ.get("PRESS_STEP_IN", str(ROOT / "exports" / "Press_Lego_Complete_v6_9.step")))
REPORT = Path(os.environ.get("PRESS_STEP_REPORT", str(ROOT / "exports" / "step_report.json")))


def main() -> None:
    if not STEP.exists():
        raise FileNotFoundError(f"STEP not found: {STEP}")

    doc = App.newDocument("InspectStep")
    # Import without GUI (Part.read works for STEP/IGES/BREP)
    shape = Part.read(str(STEP))
    obj = doc.addObject("Part::Feature", "Model")
    obj.Shape = shape
    doc.recompute()

    bb = obj.Shape.BoundBox
    report = {
        "step": str(STEP),
        "valid": bool(obj.Shape.isValid()),
        "solids": len(obj.Shape.Solids),
        "faces": len(obj.Shape.Faces),
        "volume_mm3": float(obj.Shape.Volume),
        "bbox_mm": {
            "x_min": bb.XMin, "x_max": bb.XMax,
            "y_min": bb.YMin, "y_max": bb.YMax,
            "z_min": bb.ZMin, "z_max": bb.ZMax,
            "length": bb.XLength, "width": bb.YLength, "height": bb.ZLength,
        },
    }
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


# FreeCADCmd executes files with a non-__main__ module name; run explicitly.
main()
