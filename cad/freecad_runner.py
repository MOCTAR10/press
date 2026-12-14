"""Helpers for running FreeCAD scripts.

Notes:
- The existing machine model is defined in `05_Press_Lego_v6_9_Clean_FreeCAD.txt`.
- Best run mode is inside FreeCAD (GUI macro) or via `FreeCADCmd.exe` (headless).
- This module provides a small CLI wrapper for headless execution on Windows.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
from pathlib import Path

DEFAULT_SCRIPT = Path("05_Press_Lego_v6_9_Clean_FreeCAD.txt")


def find_freecadcmd() -> str | None:
    """Return FreeCADCmd executable path if found on PATH or common locations."""
    env_root = os.environ.get("FREECAD_ROOT")
    if env_root:
        p = Path(env_root) / "bin" / "FreeCADCmd.exe"
        if p.exists():
            return str(p)

    from_path = shutil.which("FreeCADCmd") or shutil.which("FreeCADCmd.exe")
    if from_path:
        return from_path
    candidates = [
        r"C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe",
        r"C:\Program Files\FreeCAD 1.0\bin\FreeCADCmd.exe",
        r"C:\Program Files\FreeCAD 0.21\bin\FreeCADCmd.exe",
        r"C:\Program Files\FreeCAD 0.20\bin\FreeCADCmd.exe",
    ]
    for c in candidates:
        if Path(c).exists():
            return c
    return None


def run_script(script: Path, freecadcmd: str | None = None) -> int:
    exe = freecadcmd or find_freecadcmd()
    if not exe:
        raise FileNotFoundError(
            "FreeCADCmd.exe not found. Install FreeCAD or run the script inside FreeCAD GUI."
        )
    script = script.resolve()
    if not script.exists():
        raise FileNotFoundError(f"Script not found: {script}")

    # FreeCAD selects import handlers by extension; .txt can be mis-detected.
    # Run via a temp .py copy when needed.
    script_to_run = script
    if script.suffix.lower() != ".py":
        tmp_dir = Path(os.environ.get("TEMP", r"C:\Users\user\AppData\Local\Temp\opencode"))
        tmp_dir.mkdir(parents=True, exist_ok=True)
        script_to_run = tmp_dir / (script.stem + ".py")
        script_to_run.write_text(script.read_text(encoding="utf-8"), encoding="utf-8")

    cmd = [exe, str(script_to_run)]
    print("Running:", " ".join(cmd))
    completed = subprocess.run(cmd, check=False)
    return completed.returncode


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a FreeCAD Python script headlessly.")
    parser.add_argument("--script", type=Path, default=DEFAULT_SCRIPT, help="Path to FreeCAD script")
    parser.add_argument("--freecadcmd", type=str, default=None, help="Path to FreeCADCmd.exe")
    args = parser.parse_args()
    raise SystemExit(run_script(args.script, args.freecadcmd))


if __name__ == "__main__":
    main()
