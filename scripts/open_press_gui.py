"""Launch the Press Lego v6.9 model inside FreeCAD GUI.

This file is meant to be executed by freecad.exe (GUI mode):
    "C:\Program Files\FreeCAD 26.3\bin\freecad.exe" C:\dev\press\scripts\open_press_gui.py
"""
from __future__ import annotations

import os
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "05_Press_Lego_v6_9_Clean_FreeCAD.txt"

# Defaults for GUI session (can be overridden by environment)
os.environ.setdefault("PRESS_PROJECT_ROOT", str(ROOT))
os.environ.setdefault("PRESS_STEP_OUT", str(ROOT / "exports" / "Press_Lego_Complete_v6_9.step"))
os.environ.setdefault("PRESS_SAVE_FCSTD", "1")
os.environ.setdefault("PRESS_ANIMATE", "1")

runpy.run_path(str(SCRIPT), run_name="__main__")
