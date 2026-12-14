"""Sweep the press mechanism through its motion range and check key collisions.

Runs the v6.9 source script once, then calls place_mechanisms() over a grid of
left-diamond angles and eccentric angles. Reports the worst intersection for
the three piston/brick pairs that matter mechanically.

Run:
  & "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" scripts\check_kinematic_sweep.py

Output: exports/kinematic_sweep.json (ignored by Git)
"""
from __future__ import annotations

import json
import os
import runpy
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("PRESS_PROJECT_ROOT", str(Path(__file__).resolve().parents[1])))
SOURCE = ROOT / "05_Press_Lego_v6_9_Clean_FreeCAD.txt"
OUT = ROOT / "exports" / "kinematic_sweep.json"

PAIRS = [
    ("left_piston / right_piston", "p_left", "p_right"),
    ("left_piston / brick", "p_left", "brick_obj"),
    ("right_piston / brick", "p_right", "brick_obj"),
]


def main() -> None:
    os.environ["PRESS_PROJECT_ROOT"] = str(ROOT)
    os.environ["PRESS_STEP_OUT"] = str(ROOT / "exports" / "_sweep.step")
    os.environ["PRESS_SAVE_FCSTD"] = "0"
    os.environ["PRESS_ANIMATE"] = "0"

    ns = runpy.run_path(str(SOURCE), run_name="sweep")
    place = ns["place_mechanisms"]
    ang_lock = ns["ANG_LOCK"]
    ang_retract = ns["ANG_RETRACT_L"]

    left_angles = [ang_lock + i * (ang_retract - ang_lock) / 8.0 for i in range(9)]
    exc_angles = list(range(0, 360, 15))

    worst = {name: {"volume_mm3": 0.0, "ang_L": None, "exc": None} for name, _, _ in PAIRS}
    collisions = {name: 0 for name, _, _ in PAIRS}
    samples = 0

    for ang_l in left_angles:
        for exc in exc_angles:
            place(ang_l, float(exc), 0.0, True, 0.0, 0.0)
            samples += 1
            for name, a_key, b_key in PAIRS:
                a = ns[a_key]
                b = ns[b_key]
                vol = float(a.Shape.common(b.Shape).Volume)
                if vol > 10.0:
                    collisions[name] += 1
                if vol > worst[name]["volume_mm3"]:
                    worst[name] = {
                        "volume_mm3": round(vol, 3),
                        "ang_L": round(ang_l, 3),
                        "exc": exc,
                    }

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_script": str(SOURCE),
        "samples": samples,
        "ang_L_range_mm": [round(left_angles[0], 2), round(left_angles[-1], 2)],
        "exc_deg_samples": exc_angles,
        "collision_samples_gt_10mm3": collisions,
        "worst": worst,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("=== SWEEP TERMINE ===")
    print(json.dumps(report, indent=2))
    print(f"JSON: {OUT}")


main()
