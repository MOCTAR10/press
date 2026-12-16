# Press / Machine Project (FreeCAD + Python + Vision)

This workspace is set up for a **programmatic machine-design pipeline**:

- **Parametric CAD** (FreeCAD Python / CadQuery / build123d)
- **Assembly & checks** (clearance/interference, dimensions, BOM/export)
- **Analysis** (basic FEM/simulation hooks)
- **Computer vision** (inspection, measurement, CAD-vs-scan comparison)
- **Reproducible configs** (mm units, tolerances, machine parameters)

The current machine script is:
- `05_Press_Lego_v6_9_Clean_FreeCAD.txt` (FreeCAD macro/script, mm units)

**Rollback note (Dec 2026):** the reference machine is back to the **v6 origami press**
(diamond linkages, pistons, cassette — v6.9.2 state, commit `21b227a`). The agglo
experiments v7–v12 (`06_…` to `11_…` numbered scripts) are kept in the repo as
archived experiments, not mainline; evolution will resume from the v6 origami core.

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

No printer needed: calibrate with an object you already own, placed **in the same plane**
as the part (flat on the bench, camera as perpendicular as possible).

### 4a) Without a printer (default workflow)

Two options:

**A. Known rectangle** — photograph an A4/A5/Letter sheet or a credit card alone on a
contrasting background. Its contour is detected automatically (aspect-ratio matched):

```powershell
.\.venv\Scripts\python scripts\calibrate_no_print.py --image data/images/a4.jpg --reference a4
.\.venv\Scripts\python scripts\calibrate_no_print.py --image data/images/card.jpg --reference credit_card
```

**B. Two clicks** — for a ruler span, a coin, or LEGO stud pitch, the script opens the
photo; click the two points separated by the known distance (ESC cancels):

```powershell
.\.venv\Scripts\python scripts\calibrate_no_print.py --image data/images/ruler.jpg --reference ruler_100mm
.\.venv\Scripts\python scripts\calibrate_no_print.py --image data/images/lego.jpg --reference lego_stud_8mm
```

Built-in presets: `a4`, `a5`, `us_letter`, `credit_card`, `ruler_100mm`, `euro_1`,
`euro_2`, `lego_stud_8mm`. Custom objects: `--reference custom --mode rectangle
--width-mm W --height-mm H` or `--mode click --known-mm D`.

Then measure the part against the CAD nominal dimensions:

```powershell
.\.venv\Scripts\python vision\inspect_part.py --image data/images/part.jpg --part brick_ars_670 --tolerance-mm 0.5
```

If the reference is visible in the same photo as the part, isolate the part with
`--threshold 100` and/or `--aspect-ratio 2.107` (brick 295/140).

### 4b) With a printed checkerboard (optional, most accurate)

```powershell
.\.venv\Scripts\python -c "import cv2; from vision.calibration import estimate_scale_from_checkerboard, save_calibration; from pathlib import Path; img=cv2.imread('data/images/part.jpg'); cal=estimate_scale_from_checkerboard(img, pattern=(7,5), square_mm=25.0); save_calibration(Path('configs/vision.yaml'), cal, (img.shape[1],img.shape[0])); print(cal['pixel_to_mm'])"
```

### 4c) Verify without any photo or printer

```powershell
# Checkerboard chain
.\.venv\Scripts\python scripts\run_vision_demo.py

# Printer-free chain (A4 reference -> brick)
.\.venv\Scripts\python scripts\run_no_print_demo.py
```

Outputs (local/gitignored):
- `data/images/synthetic_brick.png`, `synthetic_reference_a4.png`, `synthetic_part_brick.png`
- `configs/vision.yaml` (real calibration), `configs/vision_demo.yaml` (synthetic)
- `exports/vision_report.json`, `exports/vision_noprint_report.json` — mm, error, pass/fail
- `exports/vision_overlay.png`, `exports/vision_noprint_overlay.png` — annotated images

Key modules:
- `vision/calibration.py` — checkerboard, known-rectangle and two-point scale; anisotropy check
- `vision/inspect_part.py` — rotated-contour measurement, nominal comparison, overlay
- `vision/synthetic.py` — ground-truth scene generators (both workflows)
- `vision/scan_compare.py` — Open3D ICP scan-vs-CAD comparison (see §5); `vision/scan_compare_example.py` is the original minimal starter

Both synthetic demos measure the ARS 670 brick **295.0 × 140.0 mm** exactly; the
checkerboard chain has 0.00003 % scale error, the A4 chain is exact at 4 px/mm.

## 5) 3D scan vs CAD comparison (Open3D ICP)

A scan (`.ply` / `.pcd` / `.xyz` point cloud, in mm) is registered onto the CAD mesh
with ICP, then per-point deviations to the CAD surface are reported in mm.

```powershell
# 1) Export CAD meshes from FreeCAD (Open3D cannot read STEP)
& "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" scripts\export_cad_mesh_freecad.py
#    -> exports/Press_Lego_v6_9_mesh.stl  (full assembly)
#    -> exports/Brique_ARS670_mesh.stl   (single brick)

# 2) Verify without a scanner: synthetic scan with a known transform + 0.3 mm noise
.\.venv\Scripts\python scripts\run_scan_compare_demo.py

# 3) Real scan
.\.venv\Scripts\python scripts\compare_scan_to_cad.py --scan data\scans\brick.ply --cad exports\Brique_ARS670_mesh.stl --tolerance-mm 1.0
```

How it works (`vision/scan_compare.py`):
1. Remove statistical outliers, voxel-downsample (1 mm), estimate normals.
2. Sample the CAD mesh uniformly; centre-align, then coarse point-to-point ICP
   (5 mm correspondences) followed by fine point-to-plane ICP (2 mm).
3. Deviations are computed **exactly point-to-mesh** (Open3D raycasting), not to the
   sampled points — sampled distances are inflated by the sample spacing
   (0.58 mm mean vs 0.24 mm exact on the brick demo).
4. Pass/fail: the p95 deviation must be ≤ the tolerance.

Outputs (local/gitignored):
- `data/scans/synthetic_brick.ply` — synthetic scan (known transform, σ = 0.3 mm noise)
- `exports/scan_brick_aligned.ply` — scan aligned on the CAD, coloured by deviation
- `exports/scan_compare_projection.png` — top/front deviation map (green = ok, red = off)
- `exports/scan_compare_report.json` — ICP fitness/RMSE, mean/median/p95/max, % under tol.

Demo result: the known transform (3° rotation, +12/−8/+5 mm) is recovered with ICP
fitness 1.0; deviation mean 0.24 mm, p95 0.58 mm ≤ 1.0 mm tolerance → pass.
For a scan captured in a different scale, add `--auto-scale`; if the scan is already
roughly aligned, drop a 4×4 JSON matrix via `--init-transform`.

### Transmission audit (pedal, gears, flywheel)

The pedal→rod→ratchet→1:8 reducer→eccentric shaft→flywheel drive chain is modelled
piece-by-piece (keyed pinions/flywheel/ratchet, freewheel ratchet arm, clevis joints,
crankshaft window for the conrod). Sweep-audit it with:

```powershell
& "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" scripts\audit_transmission_freecad.py
```

See `analysis/transmission_mounting_v6_9_2.md` for the mounting stations and directions.

### Agglo sovereign press v7 (animated prototype)

`06_Press_Agglo_Souveraine_FreeCAD.py` is a separate animated FreeCAD model of a
Gabonese hollow concrete block (agglo 400×150×200 mm) pondeuse: current treadle pedal →
pitman rod → fast flywheel → belt reductions → slow camshaft sequencer → sliding feed
box with rotating paddles → kneading press head (toggle + eccentric horizontal
oscillation) → mould lifting for stripping → pallet evacuation. No electric vibrator,
no cut gears. A 16 s loop shows the full cycle in clearly separated stages: the feed
box front panel and the mould front wall are transparent so the concrete transfer
(heap lowering into the mould, three layers appearing) is visible at 3.2–5.2 s.

### Agglo20 adaptation from v6 (step 1, current work)

`13_Press_Agglo20_FromV6_FreeCAD.py` is a copy of the v6.9 script with **only step 1**
applied: the ARS cassette/brick is replaced by an agglo-20 mould (400×200 cavity,
front/back walls, 3 cores on a lift bridge), flat piston faces, diamond supports
moved out to ±580 mm with the original 160 mm facets unchanged, and a lengthened
frame. Transmission, lever and animation cycle are untouched.

`14_Press_Agglo20_Horizontal_v14_FreeCAD.py` is step 1b: the lift bridge and its
guides are gone. The **mould is formed between the two pistons** (horizontal system,
as in v6): the 3 cores are carried by the **left piston** and withdraw when it
retracts (left retract angle raised to 75°), material **descends from a fixed top
hopper** into the cavity, the right piston presses and forms the block, and the
exit wall hinges open at the bottom to let the block slide out. Transmission and
animation cycle otherwise untouched.

```powershell
& "C:\Program Files\FreeCAD 26.3\bin\freecad.exe" 14_Press_Agglo20_Horizontal_v14_FreeCAD.py
& "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" 14_Press_Agglo20_Horizontal_v14_FreeCAD.py
```

`15_Press_Agglo20_SimpleMould_v15_FreeCAD.py` is step 1c: the hinged exit wall and
the fixed hopper are gone too. The mould is simply **the space between the two
pistons**, closed at the back by the chassis rear flange itself and open at the
front (exit window cut in the front flange); material falls from above by gravity
(no hopper structure), the right piston presses it against the left piston + cores,
the left piston retracts to withdraw the cores, and the block slides out the front
window onto the tray.

`16_Press_Agglo20_PistonWalls_v16_FreeCAD.py` is step 1d: the two mould side walls
(200 mm) are **carried by the left piston** together with its cores — they close the
mould fully at lock and withdraw with it on retract (237 mm travel, 37 mm clear).
Both chassis flanges are widened to ±225 mm and the block is recentred on Y=0:
piston/flange overlaps measure **0.0 mm³** front and back at lock/mid/open poses.

`17_Press_Agglo20_Portails_v17_FreeCAD.py` is step 1e: the chassis stays the simple
v16 **flanges ±225 mm** (a portal-frame experiment was reverted — too complex for
nothing); both pistons get uniform ribbed faces (homogeneous pressure; guided by the
linkages and mould walls — no guide beams or guide rods), the left piston
carries the mould walls + cores as one bolted insert, and the exit tray is inclined
2% so the block slides out by gravity.

`18_Press_Agglo20_BottomPlate_v18_FreeCAD.py` is step 1f: the mould is now closed on
**all six faces** with no extra mechanism — a bottom plate welded to the left piston
slides in a groove cut in the tray (the block settles 12 mm onto the fixed floor plate
when it withdraws), and a top lid on a rear hinge is open during gravity filling and
closed during pressing.

`21_Press_Agglo20_RightLid_v21_FreeCAD.py` is step 1g (v19 layered-fill and v20
fixed-mould experiments archived): the mould is an **open-top trough carried by
the left piston** (face + 3 horizontal cores + side walls ending exactly at
Z=750 + a flat 12 mm bottom plate sliding on a fixed translation plate, top at
538); the **measured bucket dose is external** (explained, not modelled) —
poured and tamped level into the retracted trough, whose top is 100% open
because the right piston's welded top lid (199×420×16 at Z=752) only reaches
X=260 at rest while the retracted trough ends at X=136. The left piston then
advances under the lid (237 mm, 2 mm clear), and the right piston presses
(compression stroke 460→373 = 87 mm) while its lid sweeps the last 87 mm of
top closed — the mould is sealed on all six faces at lock with **no cassette,
hopper, hinged lid or feed mechanism**. Demoulding: left retracts first (cores
withdraw guided, lid + right face hold the block; it settles 12 mm when the
bottom plate slides out), then the right piston retracts, and the block exits
front onto an inclined ramp. Overlap probes measure **0.000 mm³** at 8 poses
(pistons / translation plate / flanges / block). Next step: centred MVSI
vibrating table under the station, then dosage trials (bucket calibration by
block weighing, density and ≥3 MPa at 28 days).

`22_Press_Agglo20_BeltDrive_v22_FreeCAD.py` is step 1h: the same machine with the
gear train replaced by a **single-stage flat-belt drive** (version B) — the
existing Ø480 flywheel rim *is* the large pulley, driven by a welded Ø60 drum
on the input shaft (480/60 = ×8, same ratio as the deleted 68/24 × 68/24
gears; no intermediate shaft, no carter, no gear teeth to cut or buy). The
input shaft moves to (528, 450), 420 mm below the eccentric shaft, with a
shortened 45 mm crank and 375 mm link rod (~97° of input rotation per pedal
stroke); the input ratchet becomes a coarse 12-tooth wheel cut from plate
with a flat-bar pawl, supported by an inner bracket and an outboard floor
pedestal that also tensions the belt (~1 796 mm loop, 40 mm wide). Overlap
probes measure **0.000 mm³** at 8 poses including belt/drum/flywheel/support
pairs; the belt loop is a single solid. Next step unchanged: centred MVSI
vibrating table under the station, then dosage trials.

`23_Press_Agglo20_Treadle_v23_FreeCAD.py` is step 1i: the ratchet wheel and pawl
(which are hard to source, even as scrap) are **deleted**. The pedal becomes a
sewing-machine-style **treadle**: foot platform west, drive arm east (+180 mm,
offset plate with cantilever pin), the existing 375 mm link rod as pitman rod
to a plain offset crank web (45 mm throw, keyed to the input shaft) — the
treadle rocks −18.8°…+16.5° and the input shaft makes full turns (4 treadle
cycles per 180° press, verified by circle-intersection kinematics at every
angle). A Ø400×30 inertia disc cut from plate on the input shaft carries the
crank through its two dead centres per revolution (the flywheel alone reflects
only 0.016 kg·m² to the input side). This step also fixes the v22 animation
ratio: the Ø60 drum → Ø480 flywheel belt *reduces* speed, so the input shaft
turns at **exc × 8** (1 440° per press), not exc/8. Overlap probes measure
**0.000 mm³** at 12 poses including intermediate treadle angles (rod/crank/
pedal/disc pairs); two fork-collision defects found by the probes were fixed
by offsetting both crank web and treadle arm out of the rod plane. Next step
unchanged: centred MVSI vibrating table under the station, then dosage trials
(bucket calibration by block weighing, density, ≥3 MPa at 28 days) — the
prototype treadle effort/energy margins (foot work ≈540 J vs ~470 J estimated
compaction work) must be confirmed on the bench.

`24_Press_Agglo20_VBelt_v24_FreeCAD.py` is step 1j: three corrections audited by
calculation and overlap probes. (1) **Belt**: the flat conveyor belt is not
sourced in Gabon, replaced by **two standard A-section V-belts** (drum Ø90
double groove → flywheel Ø480 rim groove, ratio 480/90 = 5.33; second groove
→ Ø480 pulley on a second eccentric shaft; standard A73/A85 lengths absorbed
by the sliding bearing pedestals; belt tension ~740 N per belt instead of
~3.9 kN flat). Canonical input centre moves to (528, 435), treadle rod to
360 mm (platform lowest point 69 mm). (2) **Top pressure**: the passive lid on
the right piston is replaced by a **vertical origami press head** — portal
frame, 4 guide rods, guided platen shoe (200×420) driven by the second
eccentric in the same phase as the horizontal diamond, compressing the heaped
fill (washed to Z=771) down to 750 at lock: direct, uniform top pressure
instead of the ~0.35× lateral pressure a passive lid sees. (3) **Reinforcements**:
external vertical ribs on both mould side walls (lateral pressure would yield
the plain 10 mm walls), left lock stop shimmed to 1 mm, and a **166° index
peg on the flywheel** with a fixed pointer (the horizontal advantage peaks
near 166°; treadling past it only spikes force). Overlap probes measure
**0.000 mm³** at 11 poses including intermediate treadle/head angles; the
probe caught and fixed a connecting-rod/shaft interference (second eccentric
shaft split in two, like the main one) and a pointer/peg clash. Next step
unchanged: prototype measurements (tamped mass ≥13.3 kg target, treadle
effort, block density/strength ≥3 MPa at 28 days), then the centred MVSI
vibrating table if density still falls short at the weak corner.

### Agglo origami press v11 (archived experiment — mainline is back to v6 above)

`12_Press_Agglo_Origami_v11_FreeCAD.py` returns to the original origami system,
stripped to the bone: two horizontal **diamond linkages** (160 mm bolted flat
facets, single plane) whose pistons squeeze one hollow block (400×150×200, inserts
10/15/20 in `configs/machine.yaml` → `agglo_gabon`) from both sides; one long
operator lever on the right upper node plus a bar linking both upper nodes;
sandow return springs; mould + cores lift off by hand; suspended vibrating table
with parametric Italvibras **MVSI 15/400-S02** (344×167×203 mm, 4,04 kN, 300 W);
filling by wheelbarrow bucket trips (3 visible scoops, layers appearing through
the transparent mould front wall). No feed box, gearbox, flywheel, belt drive,
cams, pedal, mixer or slab. 20 s animated cycle, 50 objects.

```powershell
& "C:\Program Files\FreeCAD 26.3\bin\freecad.exe" 12_Press_Agglo_Origami_v11_FreeCAD.py
& "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" 12_Press_Agglo_Origami_v11_FreeCAD.py
```

The v7–v10 and v12 files are kept as experiments in the repo history.

```powershell
# GUI animation
& "C:\Program Files\FreeCAD 26.3\bin\freecad.exe" 06_Press_Agglo_Souveraine_FreeCAD.py

# Headless validation + STEP/FCStd export (exports/Press_Agglo_Souveraine_v7.*)
& "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" 06_Press_Agglo_Souveraine_FreeCAD.py
```

## 6) Typical workflow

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
