# Audit baseline — Press Lego v6.9

Generated from the current source script `05_Press_Lego_v6_9_Clean_FreeCAD.txt` using FreeCAD 26.3 API.

Raw report (ignored by Git because `exports/*` is transient):
- `exports/audit_press_v6_9.json`
- `exports/audit_press_v6_9.md`

## Summary

- Objects audited: **43**
- Valid shapes: **43/43**
- Total part volume: **40,613,513.890 mm³**
- Assembly bounding box: **1048 × 791 × 1110 mm**
- Bounding-box overlap pairs: **130**
- Exact overlap pairs ≥ 10 mm³: **73**
- Build + audit time: **~9 s**

## Original script collision audit

The source script itself checks two critical pairs:

| Pair | Volume (mm³) | Status |
|---|---:|---|
| `03_Plaque_Appui_Gauche_Butee` / `07_Levier_Fourche_Module1` | 0.000 | OK |
| `05_Module1_Piston_Gauche` / `10_Piston_Compresseur_Droit` | 40,720.518 | **Collision** |

Interpretation:
- No collision between left support stop and the fork lever in the initial locked pose.
- There is a significant intersection between the left and right pistons. This is the first concrete issue to investigate.

## Largest exact overlaps

These are geometry intersections detected by exact `Shape.common()` on bounding-box candidate pairs. Some may be intentional fit/contact assemblies, but they need review.

| Rank | Part A | Part B | Volume (mm³) |
|---:|---|---|---:|
| 1 | `_05_Module1_Piston_Gauche` | `_15_Brique_Autobloquante_ARS670` | 336,756.000 |
| 2 | `_01_Chassis_Flanc_Arriere` | `_03_Plaque_Appui_Gauche_Butee` | 76,800.000 |
| 3 | `_01_Chassis_Flanc_Arriere` | `_03_Plaque_Appui_Droite_Butee` | 76,800.000 |
| 4 | `_01_Chassis_Flanc_Avant` | `_03_Plaque_Appui_Gauche_Butee` | 76,800.000 |
| 5 | `_01_Chassis_Flanc_Avant` | `_03_Plaque_Appui_Droite_Butee` | 76,800.000 |
| 6 | `_10_Piston_Compresseur_Droit` | `_15_Brique_Autobloquante_ARS670` | 68,354.636 |
| 7 | `_06_Facette_Origami_G_1_1` | `_06_Facette_Origami_G_1_3` | 48,268.686 |
| 8 | `_06_Facette_Origami_G_1_2` | `_06_Facette_Origami_G_1_4` | 48,268.686 |
| 9 | `_06_Facette_Origami_G_2_1` | `_06_Facette_Origami_G_2_3` | 48,268.686 |
| 10 | `_06_Facette_Origami_G_2_2` | `_06_Facette_Origami_G_2_4` | 48,268.686 |
| 11 | `_11_Facette_Origami_D_1_1` | `_11_Facette_Origami_D_1_3` | 47,674.943 |
| 12 | `_11_Facette_Origami_D_2_1` | `_11_Facette_Origami_D_2_3` | 47,674.943 |
| 13 | `_05_Module1_Piston_Gauche` | `_10_Piston_Compresseur_Droit` | 40,720.518 |
| 14 | `_12_Arbre_Excentrique_37_8mm` | `_13_Volant_Inertie_480mm_22kg` | 20,422.166 |
| 15 | `_08_Carter_Multiplicateur_1_8` | `_12_Arbre_Excentrique_37_8mm` | 18,522.830 |

## Next recommended audit refinement

The raw overlap list mixes:
- intentional press-fit / axle-through-bearing intersections,
- contact surfaces,
- true unwanted collisions.

Before changing geometry, classify each overlap into:
1. `intentional_fit` (shaft in bearing, keyed wheel on shaft),
2. `contact` (desired touch/compression),
3. `unwanted_collision`.

Priority investigation:
1. `05_Module1_Piston_Gauche` vs `10_Piston_Compresseur_Droit`
2. piston vs brick overlaps (could be intended forming contact or excessive penetration)
3. origami facet pairs overlapping each other
4. chassis/frame overlaps (could be structural connection or duplicated material)
