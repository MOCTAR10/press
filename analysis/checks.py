"""Basic validation checks for the press project.

These checks are intentionally lightweight and environment-agnostic.
For true geometric interference checks, run inside FreeCAD and query shape volumes.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import math
import yaml


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str


def load_machine_config(path: str | Path = "configs/machine.yaml") -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def check_units_mm(cfg: dict) -> CheckResult:
    units = (cfg.get("project") or {}).get("units")
    return CheckResult("units_mm", units == "mm", f"units={units!r}")


def check_arm_geometry(cfg: dict) -> CheckResult:
    m = cfg.get("mechanism") or {}
    arm = float(m["arm_length"])
    ang = math.radians(float(m["angle_lock_deg"]))
    dx = 2.0 * arm * math.cos(ang)
    # sanity: arm projection should be physically plausible and positive
    ok = arm > 0 and 0 < ang < math.radians(20) and dx > 0
    return CheckResult(
        "arm_geometry",
        ok,
        f"arm_length={arm:.3f} mm, lock_angle={math.degrees(ang):.3f} deg, 2*L*cos={dx:.3f} mm",
    )


def check_brick_nominal_dimensions(cfg: dict) -> CheckResult:
    b = cfg.get("brick_ars_670") or {}
    l, w, h = float(b["length"]), float(b["width"]), float(b["height"])
    ok = (l, w, h) == (295.0, 140.0, 95.0)
    return CheckResult("brick_ars_670_nominal", ok, f"LxWxH={l:.1f}x{w:.1f}x{h:.1f} mm")


def run_basic_checks(config_path: str | Path = "configs/machine.yaml") -> list[CheckResult]:
    cfg = load_machine_config(config_path)
    return [
        check_units_mm(cfg),
        check_brick_nominal_dimensions(cfg),
        check_arm_geometry(cfg),
    ]
