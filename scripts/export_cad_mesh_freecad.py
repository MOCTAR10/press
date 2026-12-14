"""Export the v6.9.1 FreeCAD assembly as a triangle mesh for scan comparison.

Open3D cannot read STEP directly, so this script re-runs the parametric source
headlessly and tessellates all visible parts into one STL file.

Run:
    & "C:\\Program Files\\FreeCAD 26.3\\bin\\FreeCADCmd.exe" scripts\\export_cad_mesh_freecad.py

Outputs (gitignored):
    exports/Press_Lego_v6_9_mesh.stl       (full assembly)
    exports/Brique_ARS670_mesh.stl         (single brick, for part-level scans)
"""
from __future__ import annotations

import os
import runpy
from pathlib import Path

ROOT = Path(os.environ.get("PRESS_PROJECT_ROOT", str(Path(__file__).resolve().parents[1])))
SOURCE = ROOT / "05_Press_Lego_v6_9_Clean_FreeCAD.txt"
OUT = ROOT / "exports" / "Press_Lego_v6_9_mesh.stl"
BRICK_OUT = ROOT / "exports" / "Brique_ARS670_mesh.stl"
BRICK_NAME = "_15_Brique_Autobloquante_ARS670"


def main() -> None:
    os.environ["PRESS_PROJECT_ROOT"] = str(ROOT)
    os.environ["PRESS_STEP_OUT"] = str(ROOT / "exports" / "Press_Lego_Complete_v6_9.step")
    os.environ["PRESS_SAVE_FCSTD"] = "0"
    os.environ["PRESS_ANIMATE"] = "0"

    ns = runpy.run_path(str(SOURCE), run_name="mesh_export")
    doc = ns["doc"]

    import Mesh  # FreeCAD's meshing module (available in FreeCADCmd)

    objects = [obj for obj in doc.Objects
               if hasattr(obj, "Shape") and not obj.Shape.isNull()]
    if not objects:
        raise RuntimeError("No exportable shapes found in the FreeCAD document")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    Mesh.export(objects, str(OUT))
    print(f"MESH EXPORT TERMINE -> {OUT} ({len(objects)} objects)")

    brick = doc.getObject(BRICK_NAME)
    if brick is not None and not brick.Shape.isNull():
        Mesh.export([brick], str(BRICK_OUT))
        print(f"MESH EXPORT TERMINE -> {BRICK_OUT} (single brick)")


main()
