"""End-to-end scan-vs-CAD demo with no scanner needed.

1. Export the ARS 670 brick mesh from FreeCAD (if not already present).
2. Simulate a 3D scan: sample the CAD surface, rotate/translate it slightly and
   add 0.3 mm Gaussian noise -> data/scans/synthetic_brick.ply.
3. Run Open3D ICP registration against the original CAD mesh.
4. Report mm deviations and verify the known transform was recovered.

Run:
    .\\.venv\\Scripts\\python scripts\\run_scan_compare_demo.py
"""
from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import open3d as o3d

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vision.scan_compare import compare_scan_to_cad  # noqa: E402

CAD_MESH = ROOT / "exports" / "Brique_ARS670_mesh.stl"
SCAN = ROOT / "data" / "scans" / "synthetic_brick.ply"
ALIGNED = ROOT / "exports" / "scan_brick_aligned.ply"
PROJECTION = ROOT / "exports" / "scan_compare_projection.png"
REPORT = ROOT / "exports" / "scan_compare_report.json"
TRUTH = ROOT / "exports" / "scan_ground_truth.json"

VOXEL_MM = 1.0
TOLERANCE_MM = 1.0
NOISE_MM = 0.3


def ensure_mesh(path: Path) -> None:
    if path.exists():
        return
    cmd = os.environ.get(
        "PRESS_FREECAD_CMD",
        r"C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe",
    )
    script = ROOT / "scripts" / "export_cad_mesh_freecad.py"
    env = os.environ.copy()
    env["PRESS_PROJECT_ROOT"] = str(ROOT)
    result = subprocess.run([cmd, str(script)], env=env, capture_output=True, text=True)
    if result.returncode != 0 or not path.exists():
        raise RuntimeError(f"CAD mesh export failed:\n{result.stdout}\n{result.stderr}")


def make_synthetic_scan(mesh: o3d.geometry.TriangleMesh, path: Path) -> tuple[o3d.geometry.PointCloud, np.ndarray]:
    clean = mesh.sample_points_uniformly(number_of_points=20000)
    centre = np.asarray(clean.get_center())

    angle = np.deg2rad(3.0)
    c, s = np.cos(angle), np.sin(angle)
    rotation = np.eye(4)
    rotation[:3, :3] = [[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]]
    to_centre = np.eye(4)
    to_centre[:3, 3] = centre
    from_centre = np.eye(4)
    from_centre[:3, 3] = -centre
    offset = np.eye(4)
    offset[:3, 3] = [12.0, -8.0, 5.0]
    known = offset @ to_centre @ rotation @ from_centre

    scan = copy.deepcopy(clean)
    scan.transform(known)
    points = np.asarray(scan.points)
    rng = np.random.default_rng(42)
    points = points + rng.normal(0.0, NOISE_MM, size=points.shape)
    scan.points = o3d.utility.Vector3dVector(points)

    path.parent.mkdir(parents=True, exist_ok=True)
    if not o3d.io.write_point_cloud(str(path), scan):
        raise RuntimeError(f"Could not write synthetic scan: {path}")
    TRUTH.parent.mkdir(parents=True, exist_ok=True)
    TRUTH.write_text(json.dumps({
        "rotation_deg_about_z": 3.0,
        "translation_mm": [12.0, -8.0, 5.0],
        "noise_sigma_mm": NOISE_MM,
        "transform": known.round(6).tolist(),
    }, indent=2), encoding="utf-8")
    return clean, known


def main() -> int:
    ensure_mesh(CAD_MESH)
    mesh = o3d.io.read_triangle_mesh(str(CAD_MESH))
    if mesh.is_empty():
        raise RuntimeError(f"Empty CAD mesh: {CAD_MESH}")

    clean, known = make_synthetic_scan(mesh, SCAN)
    report = compare_scan_to_cad(
        SCAN,
        CAD_MESH,
        voxel_size=VOXEL_MM,
        tolerance_mm=TOLERANCE_MM,
        num_cad_points=400000,
        out_ply=ALIGNED,
        out_png=PROJECTION,
        out_report=REPORT,
    )

    aligned = o3d.io.read_point_cloud(str(ALIGNED))
    recovery = float(np.mean(aligned.compute_point_cloud_distance(clean)))
    ok = report["pass"] and recovery < TOLERANCE_MM

    print("=== SCAN VS CAD DEMO ===")
    print(json.dumps({
        "cad_mesh": str(CAD_MESH),
        "synthetic_scan": str(SCAN),
        "known_rotation_deg": 3.0,
        "known_translation_mm": [12.0, -8.0, 5.0],
        "noise_sigma_mm": NOISE_MM,
        "icp_fitness": report["icp"]["fitness"],
        "icp_inlier_rmse_mm": report["icp"]["inlier_rmse_mm"],
        "deviation_p95_mm": report["deviation_mm"]["scan_to_cad"]["p95_mm"],
        "chamfer_mean_mm": report["deviation_mm"]["chamfer_mean_mm"],
        "tolerance_mm": TOLERANCE_MM,
        "transform_recovery_mean_mm": round(recovery, 4),
        "pass": ok,
    }, indent=2))
    print(f"Report:     {REPORT}")
    print(f"Aligned PLY:{ALIGNED}")
    print(f"Projection: {PROJECTION}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
