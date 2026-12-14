# Press / Machine Project (FreeCAD + Python + Vision)

This workspace is set up for a **programmatic machine-design pipeline**:

- **Parametric CAD** (FreeCAD Python / CadQuery / build123d)
- **Assembly & checks** (clearance/interference, dimensions, BOM/export)
- **Analysis** (basic FEM/simulation hooks)
- **Computer vision** (inspection, measurement, CAD-vs-scan comparison)
- **Reproducible configs** (mm units, tolerances, machine parameters)

The current machine script is:
- `05_Press_Lego_v6_9_Clean_FreeCAD.txt` (FreeCAD macro/script, mm units)

## Project layout

```text
cad/         CAD generation scripts (FreeCAD/CadQuery/build123d)
analysis/    Interference/clearance/FEM/validation scripts
vision/      Image/point-cloud inspection and measurement tools
scripts/     CLI entry points and automation helpers
tests/       Automated checks (pytest)
configs/     Machine/material/tolerance parameters (YAML/JSON)
data/        Images/scans for vision workflows
exports/     Generated STEP/STL/reports
```

## 1) Python environment (Windows / PowerShell)

> Note: FreeCAD has its **own embedded Python**. For running scripts *inside* FreeCAD, use FreeCAD's Python/Macro system.
> For the vision/analysis toolchain, use a regular local venv (this folder).

Create and activate a venv:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Optional dev tools:

```powershell
pip install -r requirements-dev.txt
```

## 2) FreeCAD (programmatic CAD)

FreeCAD 26.3 is installed at `C:\Program Files\FreeCAD 26.3` and configured for this project.

### Full-control GUI open (recommended)
PowerShell:
```powershell
.\scripts\open_press_gui.ps1
```
This opens FreeCAD GUI and builds the model via the Python script, then exports:
- `exports/Press_Lego_Complete_v6_9.step`
- `exports/Press_Lego_Complete_v6_9.FCStd`

GUI animation is enabled by default (`PRESS_ANIMATE=1`).

### Headless build/export (scripted, no GUI)
```powershell
.\scripts\build_press.ps1
```
This runs the FreeCAD API via `FreeCADCmd.exe`, with animation disabled (`PRESS_ANIMATE=0`).

### Inspect the exported STEP with FreeCAD API
```powershell
& "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" scripts\inspect_step_freecad.py
```
Writes `exports/step_report.json` (validity, solids/faces, volume, bounding box).

### FreeCAD API from the project venv
```powershell
.\.venv\Scripts\python -c "from cad.freecad_bootstrap import info; import pprint; pprint.pprint(info())"
```
This configures FreeCAD paths/DLLs and imports `FreeCAD` from the local venv.

### Low-level/direct (alternative)
```powershell
& "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" "C:\dev\press\05_Press_Lego_v6_9_Clean_FreeCAD.txt"
```
Note: passing `.txt` directly can be mis-detected by FreeCAD's import handlers; prefer the scripts above.

## 3) CAD libraries (code-first)

Installed via `requirements-cad.txt` (optional, choose what fits your workflow):
- **cadquery**: parametric mechanical modeling (great for parts/assemblies)
- **build123d**: modern code-first OpenCascade modeling
- **numpy-stl / trimesh**: mesh handling and quick geometric checks

```powershell
pip install -r requirements-cad.txt
```

## 4) Computer vision: calibrated mm measurement

The pipeline is checkerboard-based: print a target with a known square size (e.g. 25 mm),
place it next to the part in the same plane, then measure in millimetres.

```powershell
# 1) Verify the whole chain on a synthetic calibrated scene (no photo needed)
.\.venv\Scripts\python scripts\run_vision_demo.py

# 2) Real photo: calibrate (writes configs/vision.yaml)
.\.venv\Scripts\python -c "import cv2; from vision.calibration import estimate_scale_from_checkerboard, save_calibration; from pathlib import Path; img=cv2.imread('data/images/part.jpg'); cal=estimate_scale_from_checkerboard(img, pattern=(7,5), square_mm=25.0); save_calibration(Path('configs/vision.yaml'), cal, (img.shape[1],img.shape[0])); print(cal['pixel_to_mm'])"

# 3) Measure the part against the CAD nominal dimensions
.\.venv\Scripts\python vision\inspect_part.py --image data/images/part.jpg --part brick_ars_670 --tolerance-mm 0.5
```

Outputs (local/gitignored):
- `data/images/synthetic_brick.png` — synthetic verification scene
- `configs/vision.yaml` — saved px/mm calibration
- `exports/vision_report.json` — measured mm, error vs nominal, pass/fail
- `exports/vision_overlay.png` — annotated measurement image

Key modules:
- `vision/calibration.py` — checkerboard corner detection, isotropic px/mm scale, anisotropy check
- `vision/inspect_part.py` — rotated-contour measurement, nominal comparison, overlay
- `vision/synthetic.py` — ground-truth scene generator
- `vision/scan_compare_example.py` — Open3D ICP for scan-vs-mesh comparison (later step)

The demo currently measures the ARS 670 brick **295.0 × 140.0 mm** exactly on the
synthetic scene (scale error 0.00003 %, anisotropy 0.000002 %).

## 5) Typical workflow

1. Define parameters in `configs/machine.yaml`
2. Generate/update CAD (FreeCAD macro or CadQuery/build123d script)
3. Export STEP/STL to `exports/`
4. Run validation checks (`scripts/run_checks.py`)
5. Capture photo/scan of prototype and compare (`vision/*`)
6. Iterate parameters based on deviations (mm)

## Notes for millimeter machine parts
- Keep **units explicit (mm)** everywhere.
- Model **nominal geometry** but track **tolerances/clearances** in config.
- Calibrate vision measurements (pixel/mm) before trusting dimensions.
- Prefer STEP for CAD interchange, STL for printing/mesh checks.
