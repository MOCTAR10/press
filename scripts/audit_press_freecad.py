"""Audit the current Press Lego v6.9 mechanism through the FreeCAD API.

Runs the original v6.9 script in-process (GUI disabled), then reports:
- all part objects: validity, volume, bounding box, face/solid counts
- selected pairwise intersection volumes (the script's original collision audit)
- broad-phase bounding-box overlaps + exact common volume for overlapping pairs

Outputs:
  exports/audit_press_v6_9.json
  exports/audit_press_v6_9.md

Run:
  & "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" scripts\audit_press_freecad.py
"""
from __future__ import annotations

import json
import math
import os
import runpy
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import FreeCAD as App
import Part  # noqa: F401

ROOT = Path(os.environ.get("PRESS_PROJECT_ROOT", str(Path(__file__).resolve().parents[1])))
SOURCE = ROOT / "05_Press_Lego_v6_9_Clean_FreeCAD.txt"
EXPORT_DIR = ROOT / "exports"
JSON_OUT = EXPORT_DIR / "audit_press_v6_9.json"
MD_OUT = EXPORT_DIR / "audit_press_v6_9.md"

# Keep broad-phase audit bounded; exact volume checks are only done for bbox overlaps.
EXACT_VOLUME_MIN_MM3 = 10.0
MAX_EXACT_PAIRS = 1000


def bb_dict(bb):
    return {
        "x_min": round(bb.XMin, 3),
        "x_max": round(bb.XMax, 3),
        "y_min": round(bb.YMin, 3),
        "y_max": round(bb.YMax, 3),
        "z_min": round(bb.ZMin, 3),
        "z_max": round(bb.ZMax, 3),
        "length": round(bb.XLength, 3),
        "width": round(bb.YLength, 3),
        "height": round(bb.ZLength, 3),
    }


def bbox_overlap_volume(bb_a, bb_b) -> float:
    dx = min(bb_a.XMax, bb_b.XMax) - max(bb_a.XMin, bb_b.XMin)
    dy = min(bb_a.YMax, bb_b.YMax) - max(bb_a.YMin, bb_b.YMin)
    dz = min(bb_a.ZMax, bb_b.ZMax) - max(bb_a.ZMin, bb_b.ZMin)
    if dx <= 0 or dy <= 0 or dz <= 0:
        return 0.0
    return dx * dy * dz


def shape_info(obj) -> dict:
    shape = obj.Shape
    bb = shape.BoundBox
    return {
        "name": obj.Name,
        "label": obj.Label,
        "valid": bool(shape.isValid()),
        "volume_mm3": round(float(shape.Volume), 3),
        "solids": len(shape.Solids),
        "faces": len(shape.Faces),
        "edges": len(shape.Edges),
        "bbox_mm": bb_dict(bb),
    }


def find_obj(doc, name: str):
    return doc.getObject(name)


def exact_common_volume(obj_a, obj_b) -> float:
    try:
        return float(obj_a.Shape.common(obj_b.Shape).Volume)
    except Exception:
        return -1.0


def write_markdown(report: dict) -> None:
    s = report["summary"]
    lines = [
        "# Press Lego v6.9 Audit",
        "",
        f"Generated: {report['generated_at']}",
        "",
        "## Summary",
        "",
        f"- Source: `{report['source_script']}`",
        f"- Objects audited: **{s['objects']}**",
        f"- Valid shapes: **{s['valid_shapes']}/{s['objects']}**",
        f"- Total volume: **{s['total_volume_mm3']:.3f} mm³**",
        f"- Bounding box: **{s['bbox_mm']['length']:.1f} × {s['bbox_mm']['width']:.1f} × {s['bbox_mm']['height']:.1f} mm**",
        f"- Broad-phase bbox overlaps: **{s['bbox_overlap_pairs']}**",
        f"- Exact overlap pairs ≥ {EXACT_VOLUME_MIN_MM3:.1f} mm³: **{s['exact_overlap_pairs']}**",
        f"- Selected collisions: **{len(report['selected_collisions'])}**",
        "",
        "## Selected collisions (from original script)",
        "",
        "| Pair | Volume (mm³) |",
        "|---|---:|",
    ]
    for c in report["selected_collisions"]:
        lines.append(f"| {c['pair']} | {c['volume_mm3']:.6f} |")

    lines += [
        "",
        "## Exact overlaps ≥ threshold",
        "",
        "| Part A | Part B | Volume (mm³) |",
        "|---|---|---:|",
    ]
    for c in report["exact_overlaps"][:100]:
        lines.append(f"| {c['a']} | {c['b']} | {c['volume_mm3']:.3f} |")

    lines += [
        "",
        "## Parts",
        "",
        "| Part | Valid | Volume (mm³) | Solids | Faces | BBox (mm) |",
        "|---|---|---:|---:|---:|---|",
    ]
    for p in report["parts"]:
        bb = p["bbox_mm"]
        dims = f"{bb['length']:.1f}×{bb['width']:.1f}×{bb['height']:.1f}"
        lines.append(
            f"| {p['name']} | {p['valid']} | {p['volume_mm3']:.3f} | "
            f"{p['solids']} | {p['faces']} | {dims} |"
        )

    MD_OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    started = time.time()
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)

    # Run the model builder with GUI/animation disabled and exports enabled.
    os.environ["PRESS_PROJECT_ROOT"] = str(ROOT)
    os.environ["PRESS_STEP_OUT"] = str(EXPORT_DIR / "Press_Lego_Complete_v6_9.step")
    os.environ["PRESS_SAVE_FCSTD"] = "1"
    os.environ["PRESS_ANIMATE"] = "0"

    namespace = runpy.run_path(str(SOURCE), run_name="press_audit")
    doc = namespace["doc"]
    objs = namespace["objs"]
    appui_G_obj = namespace["appui_G_obj"]
    levier_direct = namespace["levier_direct"]
    p_left = namespace["p_left"]
    p_right = namespace["p_right"]

    parts = [shape_info(o) for o in objs]

    selected = [
        {
            "pair": "03_Plaque_Appui_Gauche_Butee / 07_Levier_Fourche_Module1",
            "volume_mm3": round(exact_common_volume(appui_G_obj, levier_direct), 6),
        },
        {
            "pair": "05_Module1_Piston_Gauche / 10_Piston_Compresseur_Droit",
            "volume_mm3": round(exact_common_volume(p_left, p_right), 6),
        },
    ]

    # Broad phase: bounding-box overlap, then exact common volume.
    overlap_candidates = []
    for i, a in enumerate(objs):
        for b in objs[i + 1:]:
            ov = bbox_overlap_volume(a.Shape.BoundBox, b.Shape.BoundBox)
            if ov > 0:
                overlap_candidates.append((ov, a, b))

    overlap_candidates.sort(key=lambda x: x[0], reverse=True)
    exact_overlaps = []
    for ov_bbox, a, b in overlap_candidates[:MAX_EXACT_PAIRS]:
        vol = exact_common_volume(a, b)
        if vol >= EXACT_VOLUME_MIN_MM3:
            exact_overlaps.append(
                {"a": a.Name, "b": b.Name, "volume_mm3": round(vol, 3), "bbox_overlap_mm3": round(ov_bbox, 3)}
            )
        if len(exact_overlaps) >= MAX_EXACT_PAIRS:
            break
    exact_overlaps.sort(key=lambda x: x["volume_mm3"], reverse=True)

    global_bb = None
    total_volume = 0.0
    valid_count = 0
    for p in parts:
        total_volume += p["volume_mm3"]
        valid_count += 1 if p["valid"] else 0
        bb = p["bbox_mm"]
        if global_bb is None:
            global_bb = dict(bb)
        else:
            for axis in ("x", "y", "z"):
                global_bb[f"{axis}_min"] = min(global_bb[f"{axis}_min"], bb[f"{axis}_min"])
                global_bb[f"{axis}_max"] = max(global_bb[f"{axis}_max"], bb[f"{axis}_max"])
            for key, dim in (("length", "x"), ("width", "y"), ("height", "z")):
                global_bb[key] = round(global_bb[f"{dim}_max"] - global_bb[f"{dim}_min"], 3)

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_script": str(SOURCE),
        "freecad_version": ".".join(App.Version()[:3]),
        "summary": {
            "objects": len(parts),
            "valid_shapes": valid_count,
            "total_volume_mm3": round(total_volume, 3),
            "bbox_mm": global_bb or {},
            "bbox_overlap_pairs": len(overlap_candidates),
            "exact_overlap_pairs": len(exact_overlaps),
            "elapsed_s": round(time.time() - started, 3),
        },
        "selected_collisions": selected,
        "exact_overlaps": exact_overlaps,
        "parts": parts,
    }

    JSON_OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_markdown(report)

    print("=== AUDIT TERMINE ===")
    print(json.dumps(report["summary"], indent=2))
    print(f"JSON: {JSON_OUT}")
    print(f"MD:   {MD_OUT}")


# FreeCADCmd executes files with a non-__main__ module name; run explicitly.
main()
