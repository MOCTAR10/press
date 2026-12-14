import copy

import numpy as np
import open3d as o3d

from vision.scan_compare import compare_scan_to_cad


def test_icp_recovers_known_scan_transform(tmp_path):
    mesh = o3d.geometry.TriangleMesh.create_box(width=100.0, height=60.0, depth=25.0)
    mesh.compute_vertex_normals()
    clean = mesh.sample_points_uniformly(number_of_points=12000)
    centre = np.asarray(clean.get_center())

    angle = np.deg2rad(7.0)
    c, s = np.cos(angle), np.sin(angle)
    rot = np.eye(4)
    rot[:3, :3] = [[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]]
    to_centre, from_centre, offset = np.eye(4), np.eye(4), np.eye(4)
    to_centre[:3, 3] = centre
    from_centre[:3, 3] = -centre
    offset[:3, 3] = [3.0, -2.0, 1.0]
    known = offset @ to_centre @ rot @ from_centre

    scan = copy.deepcopy(clean)
    scan.transform(known)
    points = np.asarray(scan.points)
    points += np.random.default_rng(7).normal(0.0, 0.2, size=points.shape)
    scan.points = o3d.utility.Vector3dVector(points)

    scan_path = tmp_path / "scan.ply"
    cad_path = tmp_path / "cad.ply"
    aligned_path = tmp_path / "aligned.ply"
    assert o3d.io.write_point_cloud(str(scan_path), scan)
    assert o3d.io.write_triangle_mesh(str(cad_path), mesh)

    # Tolerance is 1.0 mm (not 0.5): with 0.2 mm scan noise plus the spacing
    # of the uniform CAD surface samples, nearest-neighbour distances reach
    # ~0.56 mm at p95 even with a perfect alignment.
    report = compare_scan_to_cad(
        scan_path, cad_path, voxel_size=1.0, tolerance_mm=1.0,
        num_cad_points=80000, out_ply=aligned_path,
    )

    assert report["pass"], report
    assert report["icp"]["fitness"] > 0.95
    assert report["icp"]["inlier_rmse_mm"] < 0.5

    aligned = o3d.io.read_point_cloud(str(aligned_path))
    recovery = float(np.mean(aligned.compute_point_cloud_distance(clean)))
    assert recovery < 0.5, recovery
