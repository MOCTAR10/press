# Collision fixes — v6.9 → v6.9.1

All changes are in `05_Press_Lego_v6_9_Clean_FreeCAD.txt`. Verified with FreeCAD 26.3 via
`scripts/audit_press_freecad.py` and `scripts/check_kinematic_sweep.py`.

## Before / after (locked pose)

| Metric | v6.9 baseline | v6.9.1 |
|---|---:|---:|
| Objects | 43 | 43 |
| Valid shapes | 43/43 | 43/43 |
| BBox overlap pairs | 130 | 115 |
| Exact overlaps ≥ 10 mm³ | 73 | **19** |
| Piston G / Piston D | 40,720.518 mm³ | **0.000 mm³** |
| Support G / fork lever | 0.000 mm³ | 0.000 mm³ |
| Assembly Y extent | 791 mm | 865 mm (flywheel moved outboard) |

The remaining 19 overlaps are all **pin-joint / gear-mesh interfaces** of the schematic
kinematic model (see below); none are the large material interpenetrations from the baseline.

## Fixes applied

| # | Defect | Change | Effect |
|---:|---|---|---|
| 1 | Left/right piston collision | `PIN_LENGTH` 110 → 95 mm (removed the 15 mm pin protrusion into the right piston) | 40,720 → 0 mm³ |
| 2 | Origami arms self-intersecting | 4 distinct Y planes per side via `origami_facet_y()` (12 mm pitch, 10 mm arm thickness) | 8 × ~48,000 → 0 mm³ |
| 3 | Left piston / brick | Shutter raised from z=707.8 to z=720 (brick top) with rear web; cassette hop hole widened to x=124 | 336,756 → 0 mm³ |
| 4 | Chassis / support plates | Plates narrowed 380 → 360 mm and M20 rod holes added | 4 × 76,800 → 0 mm³ |
| 5 | Gearbox housing clipping gears | Housing widened in +X (265 → 285) and cavity opened to y=199 | 10,178 + 5,614 → ~0 mm³ |
| 6 | Flywheel crossing cliquet/tringle | Flywheel moved y=275 → 330, shaft extended 510 → 600 mm | 10,377 + 9,969 → 0 mm³ |
| 7 | Flywheel spokes crossing shaft | Through-bore cut after fusing the wheel | 14,476 → 0 mm³ |
| 8 | Shaft through solid chassis flange | Shaft hole cut in the flange body; bearing shortened 24 → 16 mm | 2 × 6,434 + 9,570 → 0 mm³ |
| 9 | Gears pinched by shafts | Bores: gears +0.2 mm clearance, gear4 16 mm, cliquet 12.2 mm | 9,048 + 6,060 → 574 mm³ (mesh only) |
| 10 | Node axles touching each other | `NODE_AXLE_R` 9 → 6.5 mm, hub bores 6.7 mm | 5,138 → 0 mm³ |
| 11 | Arm hubs buried in plates/pistons | 14 × 80 mm relief pockets at each joint face | 16 × ~6,900 → 0 mm³ |
| 12 | Output tray through cassette/chassis | Tray shortened to y=-162.5; slot cut in front flange | 7,680 + 6,983 → 0 mm³ |
| 13 | Brick guide-tab sliver | Groove widened 1 mm inward | 912 → 0 mm³ |

## Remaining overlaps (classification: joint interface)

| Pair | Volume (mm³) | Interpretation |
|---|---:|---|
| Pedal / connecting rod | 6,821 | Pin joint at pedal crank |
| Cliquet arm / connecting rod | 6,254 | Pin joint at ratchet crank |
| Bottom node axle / conrod big end | 1,831 | Conrod big-end boss over adjacent node |
| Origami arm / node axle (12 pairs) | 1,327 each | Wide arm web over adjacent node axle |
| Left top axle / fork lever | 1,294 | Fork root over node axle |
| Meshing gear pairs (2) | 574 each | Simplified tooth overlap |
| Carter / intermediate shaft | 19 | Negligible residual |

These are inherent to a schematic linkage where pins and wide arm webs share a node only
14 mm apart at the 2.5° lock angle. They are not material-erasing defects and do not affect
the exported assembly envelope. If a manufacturing-ready model is needed later, slim the
arm webs to ~14 mm and add clevis ears at each pivot.

## Kinematic sweep

`scripts/check_kinematic_sweep.py` evaluates 216 poses (9 left angles × 24 eccentric angles):

All three critical pairs are collision-free in **216/216 poses** after fix #13:

- `left_piston / right_piston`: 0 collisions
- `left_piston / brick`: 0 collisions
- `right_piston / brick`: 0 collisions

## Verification commands

```powershell
.\scripts\build_press.ps1
& "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" scripts\inspect_step_freecad.py
& "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" scripts\audit_press_freecad.py
& "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" scripts\check_kinematic_sweep.py
.\.venv\Scripts\python scripts\run_checks.py
```
