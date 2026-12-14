"""Bootstrap FreeCAD's Python API for use from this project's venv.

Usage (from repo root, with venv activated):
    from cad.freecad_bootstrap import configure
    configure()
    import FreeCAD, Part

This adds FreeCAD's bin/lib directories to sys.path and DLL search paths.
Default install path is configured for this machine but can be overridden via
the FREECAD_ROOT environment variable.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

DEFAULT_FREECAD_ROOT = Path(r"C:\Program Files\FreeCAD 26.3")


def get_freecad_root() -> Path:
    return Path(os.environ.get("FREECAD_ROOT", str(DEFAULT_FREECAD_ROOT)))


def configure(freecad_root: str | Path | None = None) -> dict[str, str]:
    """Configure sys.path/DLL paths so `import FreeCAD` works.

    Returns a dict with resolved paths for diagnostics.
    """
    root = Path(freecad_root) if freecad_root else get_freecad_root()
    bin_dir = root / "bin"
    lib_dir = root / "lib"
    mod_dir = root / "Mod"

    if not bin_dir.exists():
        raise FileNotFoundError(
            f"FreeCAD bin directory not found: {bin_dir}. "
            "Set FREECAD_ROOT to your FreeCAD install directory."
        )

    # Prepend FreeCAD paths (bin first: contains FreeCAD.pyd / DLLs).
    for p in (bin_dir, lib_dir):
        sp = str(p)
        if p.exists() and sp not in sys.path:
            sys.path.insert(0, sp)

    # Also expose common Mod locations (some FreeCAD modules live there).
    if mod_dir.exists():
        sp = str(mod_dir)
        if sp not in sys.path:
            sys.path.append(sp)

    # Windows: ensure DLL resolution finds FreeCAD's bundled libraries.
    if hasattr(os, "add_dll_directory"):
        for p in (bin_dir, lib_dir):
            if p.exists():
                try:
                    os.add_dll_directory(str(p))
                except OSError:
                    pass

    os.environ.setdefault("FREECAD_ROOT", str(root))
    os.environ.setdefault("FREECAD_BIN", str(bin_dir))

    return {
        "freecad_root": str(root),
        "freecad_bin": str(bin_dir),
        "freecad_lib": str(lib_dir),
        "python": sys.executable,
    }


def info() -> dict[str, str]:
    """Import FreeCAD and return version/build info (calls configure() first)."""
    cfg = configure()
    import FreeCAD  # type: ignore

    version = FreeCAD.Version()
    cfg.update(
        {
            "freecad_version": ".".join(version[:3]),
            "freecad_version_raw": str(version),
        }
    )
    return cfg
