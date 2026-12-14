"""Point-cloud to CAD-mesh comparison starter (requires open3d).

Compares a scanned point cloud (PLY/PCD) to a reference mesh (STL/PLY) using ICP
after an initial scaling/translation step you may customize.

Usage:
    python vision/scan_compare_example.py --scan data/scans/part.ply --cad exports/part.stl
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import open3d as o3d


def compare_scan_to_mesh(scan_path: Path, mesh_path: Path, voxel_size: float = 1.0) -> dict:
    pcd = o3d.io.read_point_cloud(str(scan_path))
    mesh = o3d.io.read_triangle_mesh(str(mesh_path))
    if pcd.is_empty():
        raise FileNotFoundError(f"Empty/unreadable point cloud: {scan_path}")
    if mesh.is_empty():
        raise FileNotFoundError(f"Empty/unreadable mesh: {mesh_path}")

    pcd = pcd.voxel_down_sample(voxel_size)
    pcd.estimate_normals()
    ref = mesh.sample_points_uniformly(number_of_points=max(5000, len(pcd.points)))
    ref.estimate_normals()

    threshold = voxel_size * 2.0
    trans_init = np.eye(4)
    reg = o3d.pipelines.registration.registration_icp(
        pcd, ref, threshold, trans_init, o3d.pipelines.registration.TransformationEstimationPointToPlane()
    )
    dists = pcd.compute_point_cloud_distance(ref)
    dists = np.asarray(dists)
    return {
        "scan": str(scan_path),
        "cad_mesh": str(mesh_path),
        "icp_fitness": float(reg.fitness),
        "icp_rmse_mm": float(reg.inlier_rmse),
        "mean_distance_mm": float(dists.mean()) if len(dists) else None,
        "p95_distance_mm": float(np.percentile(dists, 95)) if len(dists) else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare a scan point cloud to a CAD mesh.")
    parser.add_argument("--scan", type=Path, required=True)
    parser.add_argument("--cad", type=Path, required=True)
    parser.add_argument("--voxel-size", type=float, default=1.0)
    args = parser.parse_args()
    print(compare_scan_to_mesh(args.scan, args.cad, args.voxel_size))


if __name__ == "__main__":
    main()
