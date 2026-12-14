import cv2

from vision.calibration import estimate_scale_from_checkerboard
from vision.inspect_part import (
    compare_to_nominal,
    load_nominal,
    measure_largest_part,
)
from vision.synthetic import make_synthetic_scene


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
