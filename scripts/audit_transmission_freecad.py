"""Audit the pedal / multiplier / gear / flywheel transmission section.

Sweeps eccentric angle x pedal angle and reports the worst intersection
volume (mm3) for every transmission pair: gear meshes, clevis joints
(pedal-rod, ratchet arm-rod), ratchet/pawl, flywheel clearances, keyed
mountings (output pinion, flywheel), conrod big-end on the eccentric
journal, and the gearbox housing.

Run:
    & "C:\\Program Files\\FreeCAD 26.3\\bin\\FreeCADCmd.exe" scripts\\audit_transmission_freecad.py

Output: exports/transmission_audit.json (gitignored)
"""
from __future__ import annotations

import json
import os
import runpy
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(os.environ.get("PRESS_PROJECT_ROOT", str(Path(__file__).resolve().parents[1])))
SOURCE = ROOT / "05_Press_Lego_v6_9_Clean_FreeCAD.txt"
OUT = ROOT / "exports" / "transmission_audit.json"


def main() -> None:
    os.environ["PRESS_PROJECT_ROOT"] = str(ROOT)
    os.environ["PRESS_STEP_OUT"] = str(ROOT / "exports" / "_transmission_probe.step")
    os.environ["PRESS_SAVE_FCSTD"] = "0"
    os.environ["PRESS_ANIMATE"] = "0"

    ns = runpy.run_path(str(SOURCE), run_name="transmission_audit")
    doc = ns["doc"]
    place = ns["place_mechanisms"]
    ang_lock = ns["ANG_LOCK"]

    def by_name(name):
        return doc.getObject(name)

    parts = {
        "carter": by_name("_08_Carter_Multiplicateur_1_8"),
        "gear1_Z68": ns["gear1_obj"],
        "ratchet": ns["ratchet_obj"],
        "cliquet_arm": ns["cliquet_obj"],
        "pawl": ns["pawl_obj"],
        "gear23_compound": ns["gear23_obj"],
        "pinion_out_Z24": ns["gear4_obj"],
        "ecc_shaft": ns["arbre_obj"],
        "flywheel": ns["volant_obj"],
        "conrod": ns["bielle_obj"],
        "pedal": ns["pedale_obj"],
        "pedal_supports": by_name("_09_Supports_Axe_Pedale"),
        "chassis_front": by_name("_01_Chassis_Flanc_Avant"),
        "rod": ns["tringle_obj"],
    }
    pairs = [
        ("mesh_stage1_Z68_Z24", "gear1_Z68", "gear23_compound"),
        ("mesh_stage2_Z68_Z24", "gear23_compound", "pinion_out_Z24"),
        ("clevis_pedal_rod", "pedal", "rod"),
        ("clevis_cliquet_rod", "cliquet_arm", "rod"),
        ("pawl_ratchet", "pawl", "ratchet"),
        ("cliquet_arm_ratchet_hub", "cliquet_arm", "ratchet"),
        ("pawl_pin", "pawl", "cliquet_arm"),
        ("flywheel_cliquet", "flywheel", "cliquet_arm"),
        ("flywheel_ratchet", "flywheel", "ratchet"),
        ("flywheel_rod", "flywheel", "rod"),
        ("keyed_pinion_out", "ecc_shaft", "pinion_out_Z24"),
        ("keyed_flywheel", "ecc_shaft", "flywheel"),
        ("conrod_bigend_journal", "conrod", "ecc_shaft"),
        ("carter_gear1", "carter", "gear1_Z68"),
        ("carter_compound", "carter", "gear23_compound"),
        ("carter_pinion_out", "carter", "pinion_out_Z24"),
        ("pedal_shaft_bearings", "pedal", "pedal_supports"),
        ("pedal_supports_chassis", "pedal_supports", "chassis_front"),
        ("pedal_chassis", "pedal", "chassis_front"),
    ]

    excs = [float(a) for a in range(0, 360, 60)]
    peds = [0.0, -12.0, -25.0]
    results = {}
    for label, a_key, b_key in pairs:
        a, b = parts[a_key], parts[b_key]
        worst = {"volume_mm3": 0.0, "exc_deg": None, "ped_deg": None}
        over_10 = 0
        samples = 0
        for exc in excs:
            for ped in peds:
                place(ang_lock, exc, 0.0, True, 0.0, ped)
                vol = float(a.Shape.common(b.Shape).Volume)
                samples += 1
                if vol > 10.0:
                    over_10 += 1
                if vol > worst["volume_mm3"]:
                    worst = {"volume_mm3": round(vol, 3), "exc_deg": exc, "ped_deg": ped}
        results[label] = {
            "parts": [a_key, b_key],
            "samples": samples,
            "samples_over_10mm3": over_10,
            "worst": worst,
        }
        print(f"{label:28s} worst={worst['volume_mm3']:10.3f} mm3 "
              f"(exc={worst['exc_deg']}, ped={worst['ped_deg']}) over10={over_10}/{samples}")

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_script": str(SOURCE),
        "exc_deg_samples": excs,
        "ped_deg_samples": peds,
        "pairs": results,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"TRANSMISSION AUDIT TERMINE -> {OUT}")


main()
