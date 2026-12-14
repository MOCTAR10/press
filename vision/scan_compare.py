"""3D scan vs CAD comparison with Open3D ICP.

The scan (PLY/PCD point cloud) is registered to the CAD mesh (STL/PLY), then
per-point deviations are reported in mm and written as a colored PLY plus a
2D projection PNG. Everything is mm if the scan is in mm.

Workflow:
   Noise/outlier removal -> voxel downsampling -> centre alignment
    -> coarse point-to-point ICP -> fine point-to-plane ICP
    -> scan->CAD nearest-neighbour distances -> pass/fail vs tolerance

Run:
    python scripts/compare_scan_to_cad.py --scan data/scans/part.ply \
        --cad exports/Press_Lego_v6_9_mesh.stl
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np
import open3d as o3d


def _as_matrix(value) -> np.ndarray:
    if value is None:
        return np.eye(4)
    arr = np.asarray(value, dtype=float)
    if arr.shape != (4, 4):
        raise ValueError("A transform must be a 4x4 matrix.")
    return arr


def _load_transform(path: Path | None) -> np.ndarray | None:
    if path is None:
        return None
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):
        data = data.get("matrix", data.get("transformation"))
    if data is None:
        raise ValueError(f"No 4x4 matrix found in {path}")
    return _as_matrix(data)


def _center_alignment(source, target) -> np.ndarray:
    """Move the source bounding-box centre onto the target's."""
    s = np.asarray(source.get_center())
    t = np.asarray(target.get_center())
    matrix = np.eye(4)
    matrix[:3, 3] = t - s
    return matrix


def _distance_stats(distances: np.ndarray) -> dict:
    d = np.asarray(distances, dtype=float)
    if d.size == 0:
        return {"mean_mm": None, "median_mm": None, "p95_mm": None,
                "max_mm": None, "pct_under_0_5mm": None, "pct_under_1mm": None}
    return {
        "mean_mm": round(float(np.mean(d)), 4),
        "median_mm": round(float(np.median(d)), 4),
        "p95_mm": round(float(np.percentile(d, 95)), 4),
        "max_mm": round(float(np.max(d)), 4),
        "pct_under_0_5mm": round(float(100.0 * np.mean(d <= 0.5)), 2),
        "pct_under_1mm": round(float(100.0 * np.mean(d <= 1.0)), 2),
    }


def _exact_distances_to_mesh(points, mesh) -> np.ndarray | None:
    """Point-to-surface distances via Open3D raycasting (exact, no sampling bias).

    Falls back to ``None`` on any failure so callers can use sampled distances.
    """
    try:
        scene = o3d.t.geometry.RaycastingScene()
        scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
        tensor = o3d.core.Tensor(np.asarray(points, dtype=np.float32))
        return np.asarray(scene.compute_distance(tensor).numpy(), dtype=float).ravel()
    except Exception:
        return None


def _distance_colors(distances: np.ndarray, tolerance_mm: float) -> np.ndarray:
    d = np.nan_to_num(np.asarray(distances, dtype=float), nan=0.0)
    t = np.clip(d / max(float(tolerance_mm), 1e-6), 0.0, 1.0)
    colors = np.zeros((d.size, 3), dtype=float)
    colors[:, 0] = t                     # red grows with deviation
    colors[:, 1] = 1.0 - 0.5 * t         # green fades
    colors[:, 2] = 0.12
    return colors


def _save_projection(aligned, cad, distances: np.ndarray, path: Path,
                     tolerance_mm: float) -> bool:
    """Save a headless 2D deviation map (top + front) using matplotlib."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return False

    pts = np.asarray(aligned.points)
    ref = np.asarray(cad.points)
    d = np.nan_to_num(np.asarray(distances, dtype=float), nan=0.0)

    fig, axes = plt.subplots(2, 1, figsize=(11, 9), layout="constrained")
    for ax, (ix, iy), title in zip(
        axes, ((0, 1), (0, 2)), ("Top view (X-Y, mm)", "Front view (X-Z, mm)")
    ):
        ax.scatter(ref[:, ix], ref[:, iy], s=0.4, c="#bbbbbb", alpha=0.25,
                   linewidths=0, label="CAD mesh")
        sc = ax.scatter(pts[:, ix], pts[:, iy], s=3, c=d,
                        cmap="RdYlGn_r", vmin=0.0, vmax=2.0 * tolerance_mm,
                        linewidths=0, label="aligned scan")
        ax.set_title(title)
        ax.set_xlabel("X (mm)")
        ax.set_ylabel("Y (mm)" if iy == 1 else "Z (mm)")
        ax.set_aspect("equal", adjustable="datalim")
        ax.grid(alpha=0.2)
    fig.colorbar(sc, ax=axes, fraction=0.03, label="deviation to CAD (mm)")
    fig.suptitle(f"Scan vs CAD — tolerance {tolerance_mm:g} mm")
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)
    return True


def compare_scan_to_cad(
    scan_path: Path,
    cad_path: Path,
    voxel_size: float = 1.0,
    tolerance_mm: float = 1.0,
    init_transform=None,
    init_transform_path: Path | None = None,
    auto_scale: bool = False,
    max_iterations: int = 200,
    num_cad_points: int = 200000,
    remove_outliers: bool = True,
    out_ply: Path | None = None,
    out_png: Path | None = None,
    out_report: Path | None = None,
) -> dict:
    """Register a scan to a CAD mesh and return a JSON-serialisable report."""
    scan = o3d.io.read_point_cloud(str(scan_path))
    mesh = o3d.io.read_triangle_mesh(str(cad_path))
    if scan.is_empty():
        raise FileNotFoundError(f"Empty/unreadable point cloud: {scan_path}")
    if mesh.is_empty() or not mesh.has_triangles():
        raise FileNotFoundError(f"Empty/unreadable CAD mesh: {cad_path}")
    if voxel_size <= 0:
        raise ValueError("voxel_size must be positive.")

    original_points = len(scan.points)
    outliers_removed = 0
    if remove_outliers:
        scan, _ = scan.remove_statistical_outlier(nb_neighbors=20, std_ratio=2.0)
        outliers_removed = original_points - len(scan.points)
    scan = scan.voxel_down_sample(voxel_size)
    if len(scan.points) < 50:
        raise RuntimeError("Too few scan points after filtering; reduce voxel_size.")
    normal_param = o3d.geometry.KDTreeSearchParamHybrid(
        radius=max(voxel_size * 3.0, 1.0), max_nn=30)
    scan.estimate_normals(search_param=normal_param)

    cad = mesh.sample_points_uniformly(number_of_points=max(5000, int(num_cad_points)))
    cad.estimate_normals(search_param=o3d.geometry.KDTreeSearchParamHybrid(
        radius=max(voxel_size * 3.0, 1.0), max_nn=30))

    scale_applied = 1.0
    if auto_scale:
        scan_diag = float(np.linalg.norm(scan.get_axis_aligned_bounding_box().get_extent()))
        cad_diag = float(np.linalg.norm(cad.get_axis_aligned_bounding_box().get_extent()))
        if scan_diag <= 0:
            raise RuntimeError("Cannot auto-scale a degenerate scan.")
        scale_applied = cad_diag / scan_diag
        centre = np.asarray(scan.get_center())
        scale_matrix = np.eye(4)
        scale_matrix[:3, :3] = np.eye(3) * scale_applied
        scale_matrix[:3, 3] = centre - scale_applied * centre
        scan.transform(scale_matrix)

    init = _load_transform(init_transform_path)
    if init is None:
        init = _as_matrix(init_transform) if init_transform is not None else _center_alignment(scan, cad)

    criteria = o3d.pipelines.registration.ICPConvergenceCriteria(
        max_iteration=int(max_iterations), relative_fitness=1e-7, relative_rmse=1e-7)
    reg_coarse = o3d.pipelines.registration.registration_icp(
        scan, cad, voxel_size * 5.0, init,
        o3d.pipelines.registration.TransformationEstimationPointToPoint(), criteria)
    reg = o3d.pipelines.registration.registration_icp(
        scan, cad, voxel_size * 2.0, reg_coarse.transformation,
        o3d.pipelines.registration.TransformationEstimationPointToPlane(), criteria)

    aligned = copy.deepcopy(scan)
    aligned.transform(reg.transformation)
    # Prefer exact point-to-mesh distances: nearest-neighbour distances to a
    # *sampled* CAD cloud are inflated by the sample spacing (0.58 mm mean on
    # the brick demo vs 0.24 mm exact). The reverse direction has no mesh and
    # stays sampled.
    exact = _exact_distances_to_mesh(np.asarray(aligned.points), mesh)
    if exact is not None and exact.size == len(aligned.points):
        distances = exact
        distance_mode = "exact_point_to_mesh"
    else:
        distances = np.asarray(aligned.compute_point_cloud_distance(cad), dtype=float)
        distance_mode = "sampled_points"
    cad_distances = np.asarray(cad.compute_point_cloud_distance(aligned), dtype=float)
    stats = _distance_stats(distances)
    chamfer = 0.5 * (float(np.mean(distances)) + float(np.mean(cad_distances)))

    aligned.colors = o3d.utility.Vector3dVector(_distance_colors(distances, tolerance_mm))
    ply_written = False
    if out_ply is not None:
        out_ply = Path(out_ply)
        out_ply.parent.mkdir(parents=True, exist_ok=True)
        ply_written = bool(o3d.io.write_point_cloud(str(out_ply), aligned))
    png_written = False
    if out_png is not None:
        png_written = _save_projection(aligned, cad, distances, Path(out_png), tolerance_mm)

    report = {
        "scan": str(scan_path),
        "cad_mesh": str(cad_path),
        "scan_points_original": original_points,
        "scan_points_outliers_removed": outliers_removed,
        "scan_points_used": len(scan.points),
        "cad_points": len(cad.points),
        "voxel_size_mm": float(voxel_size),
        "auto_scale": bool(auto_scale),
        "scale_applied": round(float(scale_applied), 6),
        "icp": {
            "coarse_fitness": round(float(reg_coarse.fitness), 6),
            "fitness": round(float(reg.fitness), 6),
            "inlier_rmse_mm": round(float(reg.inlier_rmse), 6),
            "transformation": np.asarray(reg.transformation).round(6).tolist(),
        },
        "distance_mode": distance_mode,
        "deviation_mm": {
            "scan_to_cad": stats,
            "cad_to_scan_mean_mm": round(float(np.mean(cad_distances)), 4),
            "chamfer_mean_mm": round(float(chamfer), 4),
        },
        "tolerance_mm": float(tolerance_mm),
        "pass": stats["p95_mm"] is not None and stats["p95_mm"] <= float(tolerance_mm),
        "outputs": {
            "aligned_ply": str(out_ply) if ply_written else None,
            "projection_png": str(out_png) if png_written else None,
        },
    }
    if out_report is not None:
        out_report = Path(out_report)
        out_report.parent.mkdir(parents=True, exist_ok=True)
        out_report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
