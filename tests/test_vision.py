import cv2

from vision.calibration import (
    estimate_scale_from_checkerboard,
    estimate_scale_from_known_length,
    estimate_scale_from_known_rectangle,
)
from vision.inspect_part import (
    compare_to_nominal,
    load_nominal,
    measure_largest_part,
)
from vision.synthetic import make_reference_scene, make_synthetic_scene


def test_synthetic_brick_measured_to_nominal_mm(tmp_path):
    gt = make_synthetic_scene(tmp_path / "scene.png")
    img = cv2.imread(gt["path"])
    assert img is not None

    cal = estimate_scale_from_checkerboard(
        img,
        pattern=tuple(gt["checkerboard"]["pattern"]),
        square_mm=gt["checkerboard"]["square_mm"],
    )
    assert abs(cal["pixel_to_mm"] / gt["pixel_to_mm"] - 1.0) < 1e-3
    assert cal["anisotropy_pct"] < 0.1

    measured = measure_largest_part(img, cal["pixel_to_mm"])
    nominal = load_nominal("brick_ars_670")
    result = compare_to_nominal(measured["measured_mm"], nominal, 0.5)

    assert result["pass"], result
    for check in result["checks"]:
        assert abs(check["error_mm"]) < 0.1


def test_printer_free_a4_calibration_measures_brick(tmp_path):
    gt = make_reference_scene(tmp_path / "a4.png", tmp_path / "brick.png")
    ref = cv2.imread(gt["reference_path"])
    part = cv2.imread(gt["part_path"])
    assert ref is not None and part is not None

    cal = estimate_scale_from_known_rectangle(
        ref,
        width_mm=gt["reference_mm"]["width"],
        height_mm=gt["reference_mm"]["height"],
    )
    assert cal["method"] == "known_rectangle"
    assert abs(cal["pixel_to_mm"] / gt["pixel_to_mm"] - 1.0) < 1e-3
    assert cal["anisotropy_pct"] < 0.1

    measured = measure_largest_part(part, cal["pixel_to_mm"])
    nominal = load_nominal("brick_ars_670")
    result = compare_to_nominal(measured["measured_mm"], nominal, 0.5)
    assert result["pass"], result
    for check in result["checks"]:
        assert abs(check["error_mm"]) < 0.1


def test_two_point_scale_matches_known_distance():
    cal = estimate_scale_from_known_length(None, (100, 200), (500, 200), 100.0)
    assert cal["method"] == "two_point"
    assert abs(cal["pixel_to_mm"] - 0.25) < 1e-12
    assert cal["distance_px"] == 400.0
