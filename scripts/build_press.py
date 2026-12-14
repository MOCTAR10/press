"""Headless build/export of the Press Lego v6.9 model.

Runs the FreeCAD script via FreeCADCmd and exports artifacts to ./exports.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "05_Press_Lego_v6_9_Clean_FreeCAD.txt"
FREECADCMD = Path(os.environ.get("FREECADCMD", r"C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe"))
RUNNER = ROOT / "cad" / "freecad_runner.py"


def main() -> int:
    env = os.environ.copy()
    env.setdefault("PRESS_PROJECT_ROOT", str(ROOT))
    env.setdefault("PRESS_STEP_OUT", str(ROOT / "exports" / "Press_Lego_Complete_v6_9.step"))
    env.setdefault("PRESS_SAVE_FCSTD", "1")
    env.setdefault("PRESS_ANIMATE", "0")  # no GUI animation in headless build

    cmd = [
        sys.executable,
        str(RUNNER),
        "--script",
        str(SCRIPT),
        "--freecadcmd",
        str(FREECADCMD),
    ]
    print("Building Press Lego v6.9 (headless)...")
    print("  script:", SCRIPT)
    print("  freecadcmd:", FREECADCMD)
    print("  step out:", env["PRESS_STEP_OUT"])
    completed = subprocess.run(cmd, env=env, cwd=str(ROOT))
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
