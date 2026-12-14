"""CLI: register a 3D scan point cloud to a CAD mesh and report deviations (mm).

Example:
    python scripts/compare_scan_to_cad.py \
        --scan data/scans/brick.ply \
        --cad exports/Brique_ARS670_mesh.stl \
        --tolerance-mm 0.5

For a scan in a different unit/scale, add --auto-scale. If the scan is already
roughly aligned, nothing else is needed: the tool centre-aligns then runs ICP.
A known initial 4x4 transform can be supplied as JSON via --init-transform.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from vision.scan_compare import compare_scan_to_cad  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare a 3D scan to a CAD mesh (Open3D ICP).")
    parser.add_argument("--scan", type=Path, required=True,
                        help="Point cloud: .ply / .pcd / .xyz")
    parser.add_argument("--cad", type=Path, default=ROOT / "exports" / "Brique_ARS670_mesh.stl",
                        help="CAD mesh: .stl / .ply / .obj")
    parser.add_argument("--voxel-size", type=float, default=1.0,
                        help="Downsampling voxel and ICP correspondence scale (mm).")
    parser.add_argument("--tolerance-mm", type=float, default=0.5)
    parser.add_argument("--init-transform", type=Path, default=None,
                        help="Optional JSON file containing a 4x4 matrix.")
    parser.add_argument("--auto-scale", action="store_true",
                        help="Rescale the scan by the CAD/scan bbox diagonal ratio.")
    parser.add_argument("--max-iterations", type=int, default=200)
    parser.add_argument("--num-cad-points", type=int, default=200000,
                        help="Denser sampling reduces nearest-neighbour bias.")
    parser.add_argument("--no-outlier-removal", action="store_true")
    parser.add_argument("--aligned-ply", type=Path,
                        default=ROOT / "exports" / "scan_aligned.ply")
    parser.add_argument("--projection-png", type=Path,
                        default=ROOT / "exports" / "scan_compare_projection.png")
    parser.add_argument("--report", type=Path,
                        default=ROOT / "exports" / "scan_compare_report.json")
    args = parser.parse_args()

    report = compare_scan_to_cad(
        args.scan,
        args.cad,
        voxel_size=args.voxel_size,
        tolerance_mm=args.tolerance_mm,
        init_transform_path=args.init_transform,
        auto_scale=args.auto_scale,
        max_iterations=args.max_iterations,
        num_cad_points=args.num_cad_points,
        remove_outliers=not args.no_outlier_removal,
        out_ply=args.aligned_ply,
        out_png=args.projection_png,
        out_report=args.report,
    )
    print(json.dumps(report, indent=2))
    return 0 if report["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
