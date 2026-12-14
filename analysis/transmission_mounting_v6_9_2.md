# Transmission v6.9.2 — audit et montage pièce par pièce

Section refaite : pédale, tringle, bras cliquet, rochet, multiplicateur 1:8,03,
pignon de sortie, arbre excentrique, volant, bielle de force.
Vérifié par `scripts/audit_transmission_freecad.py` (18 poses : excentrique
0–300° × pédale 0/−12/−25°) et par l’audit statique complet (46 objets valides,
14 overlaps restants = interfaces de nœuds origami, **aucun dans la transmission**).

## Comment le système démarre (course de pédale)

1. Le pied presse le plateau → la pédale tourne autour de son **axe r10**
   (paliers fixes sur les traverses du châssis).
2. La **manivelle** de pédale (rayon 180 mm) tire la **tringle** vers le bas.
3. La tringle tire l’extrémité du **bras cliquet** (rayon d’entrée 110 mm) :
   le bras oscille autour de l’arbre d’entrée. Son moyeu est **libre** sur
   l’arbre (alésage r12,2, pas de clavette) — comme la manivelle d’un vélo.
4. Le **cliquet pivotant**, monté sur le bras, mord une dent de la **roue à
   rochet clavée** sur l’arbre d’entrée : il l’entraîne dans un seul sens.
   Au retour, la pointe glisse sur les pentes douces des dents (roue libre).
   *Exemple réel : roue libre de vélo, treuil à cliquet.*
5. L’arbre d’entrée (monobloc avec la roue **Z68**) tourne → le **pignon Z24**
   de l’arbre intermédiaire tourne en sens inverse ×2,833 →
   la **roue Z68** du même arbre intermédiaire (monobloc, type countershaft
   de boîte de vitesses) entraîne le **pignon de sortie Z24** dans le sens
   d’origine ×2,833. Total : couple ×8,028, vitesse ÷8,028.
6. Le pignon de sortie, **clavé** sur l’arbre excentrique, fait tourner
   l’ensemble d’un seul bloc : arbre, embrayage, **volant clavé** (qui a
   emmagasiné l’énergie des coups de pédale et franchit les points morts),
   flasques et **maneton excentré** (37,8 mm).
7. La **bielle de force** est prise entre les deux flasques : son œil
   (alésage r12,2) tourne sur le maneton (r12) dans la fenêtre libre du
   vilebrequin — *comme une tête de bielle de locomotive entre les manivelles*.

## Sens de rotation (l’incohérence signalée)

Chaque engrenage externe inverse le sens : les signes étaient déjà +, −, +
pour les roues. Le vrai défaut : le **volant et le pignon tournaient à
`fw_deg` pendant que l’arbre tournait à `exc_deg`** — deux vitesses
indépendantes pour des pièces clavées sur le même arbre, et l’animation
faisait « pomper » la pédale arbre bloqué à 0°. Corrigé : **un seul maître**,
l’angle excentrique ; l’étage 1 tourne à `exc/8,028`, l’intermédiaire à
`−exc/2,833`, la sortie/volant/arbre à `exc`. La pédale pompe maintenant
pendant que l’excentrique avance réellement (0→36° puis 36→180° en phase 2).

## Stations de montage le long des arbres (Y, mm)

| Arbre | Station | Pièce | Liaison |
|---|---|---|---|
| Entrée (x528, z715) | 190–313 | arbre + roue Z68 monobloc | paliers carter r12,2 |
| | 268–286 | roue à rochet | **clavette** (+ rainure) |
| | 288–306 | moyeu du bras cliquet | **libre** (roue libre) |
| | 305–318 | joue du cliquet + axe de cliquet | sur le bras |
| Intermédiaire (x613, z792) | 209–227 | pignon Z24 | monobloc |
| | 233–251 | roue Z68 | monobloc |
| Excentrique (x528, z870) | −210..−10 / 10..390 | arbre en 2 tronçons | paliers châssis y±186, carter r16,2 |
| | −32..−10 / +10..+32 | flasques du vilebrequin | monobloc, fenêtre centrale libre |
| | −32..+32 | maneton excentré r12 @37,8 | monobloc |
| | 200–228 | embrayage (tambour) | monobloc |
| | 233–251 | pignon de sortie Z24 | **clavette** |
| | 327–371 | volant Ø480 | **clavette**, bout d’arbre à 390 |
| Pédale (x560, z140) | −195..290 | axe r10 + manivelle | paliers traverse+paliers r10,2 |
| Liaison | 297 | plan tringle / fourches / axes r6 | chapes + œils alésés r6,2 |

## Défauts trouvés et corrigés

| # | Défaut | Volume avant | Après |
|---:|---|---:|---:|
| 1 | Volant/pignon à vitesse indépendante de l’arbre (`fw_deg` ≠ `exc_deg`) | incohérence visuelle totale | 0,000 mm³ (clavettes) |
| 2 | Dentures dessinées 48/20 dents pour des rapports 68/24 (phases impossibles) | 574 mm³ ×2 | étage 1 : 1,8 · étage 2 : **0,000** |
| 3 | Dents en surplomb sur les disques adverses (racine −2 au lieu de −3) | inclus ci-dessus | racine −3, pointe +2,2, jeu 0,8 |
| 4 | Bloc de liaison pédale flottant (aucun axe, aucun raccord au plateau) | trou dans le montage | axe + paliers + manivelle |
| 5 | Articulations pédale/tringle et cliquet/tringle : blocs pleins qui se traversent | 6 821 + 6 254 mm³ | **0,000 / 0,007 mm³** (fourche + œil + axe) |
| 6 | Aucun rochet ni cliquet modélisé (le bras tournait dans le vide) | — | rochet clavé + cliquet pivotant ; contact pointe/dent ≤ 51 mm³ (engagement voulu) |
| 7 | Arbre excentrique continu au centre : la bielle le traversait | 12 810 mm³ à exc=0° | **0,000 mm³** (vilebrequin à fenêtre, solveur nœud exact) |
| 8 | Arbre d’entrée sans appui arrière (fin à y203, carter dès 194) | flottant | prolongé à y190 dans le palier |
| 9 | Alésages carter r16,2 pour arbres r12 | jeu 4,2 mm | r12,2 / r16,2 selon l’arbre |
| 10 | Clavettes absentes (pignon sortie, volant, rochet « posés ») | — | clavettes + rainures, 0,000 mm³ |

## Limites restantes (assumées)

- Le contact pointe du cliquet / flanc de dent (≤ 51 mm³ sur les poses
  arbitraires de l’audit) est l’engagement réel du rochet ; le ressort de
  rappel du cliquet n’est pas modélisé.
- Le sens « multiplicateur » retenu est le rapport de **couple** ×8,03
  (presse = couple élevé, vitesse lente). Pour un multiplicateur de vitesse,
  il faudrait inverser les tailles (Z24 en entrée / Z68 en sortie).
- L’animation pilote l’excentrique par phases ; la phase exacte
  pédale→rochet→arbre est représentée par la synchronisation des angles
  (cliquet suit la pédale, rochet suit l’entrée, soulèvement cyclique du
  cliquet à chaque pas de dent).

## Vérification

```powershell
& "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" scripts\audit_transmission_freecad.py
& "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" scripts\audit_press_freecad.py
& "C:\Program Files\FreeCAD 26.3\bin\FreeCADCmd.exe" scripts\check_kinematic_sweep.py
.\scripts\build_press.ps1
```
