"""Presse à parpaings origami souveraine v9 SIMPLE (rollback) - animée FreeCAD.

Version simplifiée au maximum pour la production locale gabonaise :
  - moule simple 400x150x200 sur palette, levage vertical au démoulage
  - tête de pressage verticale guidée, genouillères origami (avant/arrière)
  - grand levier opérateur (pivot arrière haut) + liaison télescopique
  - table vibrante suspendue sur ressorts, moteur Italvibras MVSI 15/400-S02
    modélisé aux cotes réelles (344x167x203, 4,04 kN, 300 W)
  - malaxeur local qui bascule et verse directement dans le moule
Aucune boîte d'alimentation, aucun engrenage, aucune courroie de transmission,
aucun volant, aucune dalle (patins caoutchouc, boucle de force fermée).

Cycle 20 s : malaxer -> basculer/verser (flux visible, couches dans le moule
transparent) -> presser + vibrer -> maintenir -> remonter -> lever le moule
-> palette pleine sort, palette vide entre.

GUI : & "C:\\Program Files\\FreeCAD 26.3\\bin\\freecad.exe" 08_Press_Agglo_Simple_v9_FreeCAD.py
Headless : & "C:\\Program Files\\FreeCAD 26.3\\bin\\FreeCADCmd.exe" 08_Press_Agglo_Simple_v9_FreeCAD.py
"""

from __future__ import annotations

import math
import os

import FreeCAD as App
import Part
import Import

try:
    import FreeCADGui as Gui
except Exception:  # headless
    Gui = None

QtCore = None
try:
    from PySide6 import QtCore
except Exception:
    try:
        from PySide2 import QtCore
    except Exception:
        QtCore = None

PROJECT_ROOT = os.environ.get("PRESS_PROJECT_ROOT", r"C:\dev\press")
STEP_OUT = os.environ.get(
    "PRESS_AGGLO_STEP_OUT",
    os.path.join(PROJECT_ROOT, "exports", "Press_Agglo_Simple_v9.step"),
)
NO_EXPORT = os.environ.get("PRESS_AGGLO_NO_EXPORT", "0").strip().lower() in ("1", "true", "yes", "on")
ANIMATE = os.environ.get("PRESS_AGGLO_ANIMATE", "1").strip().lower() not in ("0", "false", "no", "off")
os.makedirs(os.path.dirname(STEP_OUT), exist_ok=True)

CYCLE_S = 20.0

# ------------------------- helpers -------------------------

def B(dx, dy, dz, x, y, z):
    return Part.makeBox(dx, dy, dz, App.Vector(x, y, z))


def C(r, h, x, y, z, dx=0, dy=0, dz=1):
    return Part.makeCylinder(r, h, App.Vector(x, y, z), App.Vector(dx, dy, dz))


def fuse(parts):
    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s.removeSplitter()


def moved(shape, x, y, z):
    return shape.transformed(App.Placement(App.Vector(x, y, z), App.Rotation()).toMatrix())


def rot_copy(shape, axis, deg):
    return shape.transformed(
        App.Placement(App.Vector(0, 0, 0), App.Rotation(App.Vector(*axis), deg)).toMatrix()
    )


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def profile(t, keys):
    """Interpolation douce entre (temps, valeur)."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            if t1 - t0 <= 1e-9:
                return v1
            return v0 + (v1 - v0) * smooth((t - t0) / (t1 - t0))
    return keys[-1][1]


doc_name = "Press_Agglo_Simple_v9"
if doc_name in App.listDocuments():
    App.closeDocument(doc_name)
doc = App.newDocument(doc_name)
objs = []


def add_part(name, shape, pos=(0, 0, 0), axis=None, deg=0.0, color=(0.5, 0.5, 0.5), transp=0):
    obj = doc.addObject("Part::Feature", name)
    obj.Shape = shape.removeSplitter()
    rot = App.Rotation(App.Vector(*axis), deg) if axis else App.Rotation()
    obj.Placement = App.Placement(App.Vector(*pos), rot)
    vo = getattr(obj, "ViewObject", None)
    if vo is not None:
        try:
            vo.ShapeColor = color
            vo.Transparency = transp
        except Exception:
            pass
    objs.append(obj)
    return obj


def place(obj, x, y, z, axis=None, deg=0.0):
    rot = App.Rotation(App.Vector(*axis), deg) if axis else App.Rotation()
    obj.Placement = App.Placement(App.Vector(x, y, z), rot)


def set_vis(obj, on):
    vo = getattr(obj, "ViewObject", None)
    if vo is not None:
        try:
            vo.Visibility = bool(on)
        except Exception:
            pass


def set_color(obj, rgb):
    vo = getattr(obj, "ViewObject", None)
    if vo is not None:
        try:
            vo.ShapeColor = rgb
        except Exception:
            pass


def place_between(obj, p1, p2):
    """Place un objet allongé selon +Z entre deux points (barres, flux, liaisons)."""
    d = App.Vector(p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2])
    ln = d.Length
    if ln < 1e-6:
        return
    rot = App.Rotation(App.Vector(0, 0, 1), App.Vector(d.x / ln, d.y / ln, d.z / ln))
    mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, (p1[2] + p2[2]) / 2)
    obj.Placement = App.Placement(App.Vector(*mid), rot)


# ------------------------- static frame -------------------------
P = []
# pieds + bases
for sx in (-460, 460):
    for sy in (-300, 300):
        P.append(B(90, 90, 22, sx - 45, sy - 45, 0))
        P.append(B(36, 36, 400, sx - 18, sy - 18, 0))
# traverses basses et table
for sy in (-300, 300):
    P.append(B(950, 30, 44, -475, sy - 15, 80))
    P.append(B(950, 40, 42, -475, sy - 20, 358))
for sx in (-460, 460):
    P.append(B(40, 640, 44, sx - 20, -320, 80))
    P.append(B(42, 640, 42, sx - 21, -320, 358))
# convoyeur palettes (rails Y)
for sx in (-180, 180):
    P.append(B(30, 1560, 26, sx - 15, -780, 374))
# montant supérieurs + poutres hautes
for sx in (-460, 460):
    for sy in (-300, 300):
        P.append(B(36, 36, 1120, sx - 18, sy - 18, 0))
for sy in (-300, 300):
    P.append(B(980, 38, 82, -490, sy - 19, 1080))
for sx in (-460, 460):
    P.append(B(38, 640, 82, sx - 19, -320, 1080))
# colonnes de guidage de la tête
for sx in (-340, 340):
    for sy in (-230, 230):
        P.append(C(22, 740, sx, sy, 400))
        P.append(B(34, 90, 34, sx - 17, min(sy, sy + (90 if sy < 0 else 0)) - (0 if sy > 0 else 0), 1120))
# tunnels palettes avant/arrière (masquent le changement de palette)
for sgn, cy in ((1, 610), (-1, -610)):
    P.append(B(660, 270, 16, -330, cy - 135, 498))
    for sx in (-322, 322):
        P.append(B(16, 270, 112, sx, cy - 135, 400))
# supports du pivot du grand levier (arrière haut, axe X en y=-320, z=1150)
for sx in (-240, 240):
    P.append(B(54, 95, 175, sx - 27, -347, 990))
P.append(C(28, 560, -280, -320, 1150, 1, 0, 0))
# appuis du moule quand la palette est absente (échange en bout de cycle)
for sx in (-215, 215):
    for sy in (-80, 80):
        P.append(B(130, 44, 25, sx - 65, sy - 22, 400))
# bâti en composé (pas de fusion booléenne de dizaines de pièces qui se
# chevauchent : la fusion OCC produisait une forme invalide)
frame_obj = add_part("Frame_Static", Part.makeCompound(P), color=(0.16, 0.19, 0.23))

floor_obj = add_part("Floor", B(2700, 2100, 25, -1350, -1050, -25), color=(0.32, 0.32, 0.33))

guard_L = add_part("Guard_Left", B(8, 620, 600, -492, -310, 420), color=(0.7, 0.85, 0.9), transp=78)
guard_R = add_part("Guard_RightFront", B(8, 310, 600, 484, -5, 420), color=(0.7, 0.85, 0.9), transp=78)

# ------------------------- table vibrante + moteur MVSI 15/400 -------------------------
TB = [B(760, 560, 25, -380, -280, 0),
      B(760, 24, 60, -380, -292, -60), B(760, 24, 60, -380, 268, -60),
      B(24, 560, 60, -392, -280, -60), B(24, 560, 60, 368, -280, -60),
      B(340, 240, 18, -170, -120, -225),
      B(18, 220, 160, -150, -110, -225), B(18, 220, 160, 132, -110, -225)]
table_obj = add_part("Table_Vibrante", fuse(TB), pos=(0, 0, 375), color=(0.30, 0.34, 0.42))

MOT = [C(80, 190, -95, 0, 0, 1, 0, 0),
       C(68, 26, -121, 0, 0, 1, 0, 0), C(68, 26, 95, 0, 0, 1, 0, 0),
       C(88, 24, -149, 0, 0, 1, 0, 0), C(88, 24, 125, 0, 0, 1, 0, 0),
       B(24, 118, 52, -147, -59, 30), B(24, 118, 52, 125, -59, 30),
       C(14, 20, -169, 0, 0, 1, 0, 0), C(14, 20, 149, 0, 0, 1, 0, 0),
       B(118, 84, 56, -59, -42, 66),
       C(12, 34, 0, 42, 96, 0, 1, 0),
       B(64, 150, 16, -102, -75, -98), B(64, 150, 16, 38, -75, -98)]
for _bx in (-70, 70):
    for _by in (-55, 55):
        MOT.append(C(8, 12, _bx, _by, -104))
motor_obj = add_part("Moteur_Vibrant_MVSI15_400", fuse(MOT), pos=(0, 0, 266), color=(0.85, 0.62, 0.10))

spring_shape = fuse([B(92, 92, 12, -46, -46, 0), B(92, 92, 12, -46, -46, 66)] +
                    [Part.makeTorus(33, 8, App.Vector(0, 0, _zz), App.Vector(0, 0, 1)) for _zz in (20, 40, 60)])
spring_objs = []
for _sx in (-300, 300):
    for _sy in (-200, 200):
        spring_objs.append((_sx, _sy, add_part(f"Ressort_Table_{_sx}_{_sy}", spring_shape,
                                               pos=(_sx, _sy, 300), color=(0.25, 0.26, 0.28))))
add_part("Sieges_Ressorts", fuse([B(120, 120, 18, _sx - 60, _sy - 60, 282)
                                  for _sx in (-300, 300) for _sy in (-200, 200)]),
         color=(0.30, 0.34, 0.42))

# ------------------------- pallet / block -------------------------
pal_parts = []
for yy in (-190, -95, 0, 95, 190):
    pal_parts.append(B(530, 52, 20, -265, yy - 26, 5))
for xx in (-200, 0, 200):
    pal_parts.append(B(60, 440, 8, xx - 30, -220, 0))
pallet_obj = add_part("Palette", fuse(pal_parts), pos=(0, 0, 400), color=(0.72, 0.55, 0.32))

CORE_XS = (-125, 0, 125)
block_shape = B(400, 150, 200, -200, -75, 0)
for xc in CORE_XS:
    block_shape = block_shape.cut(B(85, 95, 230, xc - 42.5, -47.5, -15))
block_obj = add_part("Agglo_Final_15cm", block_shape, pos=(0, 0, 425), color=(0.78, 0.78, 0.76))

# béton frais en 3 couches visibles successivement pendant le transfert
fill_layers = []
for i in range(3):
    fill_layers.append(add_part(f"Beton_Frais_Couche{i+1}", B(394, 144, 67, -197, -72, 0),
                                 pos=(0, 0, 425 + i * 67), color=(0.48, 0.45, 0.40)))

# ------------------------- mould (lifted for stripping) -------------------------
M = []
M.append(B(430, 10, 210, -215, -85, 0))  # paroi arrière (la paroi avant est transparente, séparée)
for sgn in (1, -1):
    M.append(B(10, 150, 210, sgn * 210 - 5, -75, 0))
for sx in (-215, 215):
    for sy in (-80, 80):
        M.append(B(36, 36, 240, sx - 18, sy - 18, 0))
M.append(B(460, 26, 20, -230, -100, 210))
for sgn in (1, -1):
    M.append(B(26, 190, 20, sgn * 220 - 13, -95, 210))
for sx in (-250, 250):
    for sy in (-85, 85):
        M.append(B(46, 30, 24, sx - 23, sy - 15, 196))
        M.append(C(12, 320, sx, sy, 210))
mould_obj = add_part("Moule_Agglo_Souleve", fuse(M), pos=(0, 0, 425), color=(0.25, 0.42, 0.62))
# paroi avant transparente : on voit le béton et les noyaux pendant le remplissage et le pressage
mould_front = add_part("Moule_Front_Transparent",
                       fuse([B(430, 10, 210, -215, 75, 0), B(460, 26, 20, -230, 74, 210)]),
                       pos=(0, 0, 425), color=(0.55, 0.75, 0.95), transp=68)

core_objs = []
for i, xc in enumerate(CORE_XS):
    cshape = fuse([B(85, 95, 205, xc - 42.5, -47.5, 0),
                   B(26, 196, 14, xc - 13, -98, 200)])
    core_objs.append(add_part(f"Noyau_Creux_{i+1}", cshape, pos=(0, 0, 425), color=(0.35, 0.38, 0.42)))

# manchons de guidage des tiges du moule (fixes)
GS = []
for sx in (-250, 250):
    for sy in (-85, 85):
        GS.append(C(21, 70, sx, sy, 820))
        GS.append(B(46, 30, 18, sx - 23, sy - 15, 890))
guide_sleeves = add_part("Guides_Levage_Moule", fuse(GS), color=(0.30, 0.33, 0.38))

# (v9 : pas de boîte d'alimentation — le malaxeur bascule et verse directement
#  dans le moule, ajouté plus bas avec le malaxeur)

# ------------------------- press head + kneading -------------------------
CH = [B(780, 320, 70, -390, -160, 70),
      B(54, 540, 50, -367, -270, 85), B(54, 540, 50, 313, -270, 85),
      B(70, 70, 90, -35, -35, 140)]
for sx in (-340, 340):
    for sy in (-230, 230):
        CH.append(C(34, 150, sx, sy, 40))
for sgn in (1, -1):
    CH.append(B(76, 34, 84, 222, sgn * 285 - 17, 124))
crosshead_obj = add_part("Tete_Traverse_Presse", fuse(CH), pos=(0, 0, 850), color=(0.85, 0.42, 0.10))

PL = [B(440, 190, 28, -220, -95, 0),
      B(420, 26, 22, -210, 47, 28), B(420, 26, 22, -210, -73, 28)]
for sx in (-180, 180):
    for sy in (-60, 60):
        PL.append(C(11, 112, sx, sy, 50))
platen_obj = add_part("Plateau_Presse", fuse(PL), pos=(0, 0, 850), color=(0.32, 0.36, 0.42))

# genouillères (toggle) avant/arrière à droite
arm_shape = fuse([B(30, 22, 170, -15, -11, 0),
                  C(17, 34, 0, -17, 0, 0, 1, 0),
                  C(17, 34, 0, -17, 170, 0, 1, 0)])
toggle_low = []
toggle_up = []
knee_pins = []
for sgn in (1, -1):
    tag = "Av" if sgn > 0 else "Ar"
    toggle_low.append(add_part(f"Bras_Genouillere_Bas_{tag}", arm_shape, color=(0.85, 0.42, 0.10)))
    toggle_up.append(add_part(f"Bras_Genouillere_Haut_{tag}", arm_shape, color=(0.78, 0.38, 0.09)))
    knee_pins.append(add_part(f"Axe_Genouillere_{tag}", C(14, 56, 0, -28, 0, 0, 1, 0), color=(0.55, 0.58, 0.62)))
tie_rod = add_part("Barre_Liaison_Genouilleres", C(11, 570, 0, -285, 0, 0, 1, 0), color=(0.45, 0.48, 0.52))

# voyant de phase (lisibilité de l'animation)
beacon_obj = add_part("Voyant_Phase", C(19, 34, 0, 0, 0), pos=(-460, 300, 1162), color=(0.95, 0.55, 0.0))

# grand levier manuel de l'opérateur (pivot arrière haut, poignée avant)
lever_shape = fuse([B(36, 700, 44, -198, 0, -22), B(36, 700, 44, 162, 0, -22),
                    C(17, 460, -230, 700, 0, 1, 0, 0),
                    C(30, 520, -260, 0, 0, 1, 0, 0),
                    B(200, 150, 70, -100, -180, -35),
                    B(60, 44, 54, -30, 180, -52)])
lever_obj = add_part("Grand_Levier_Operateur", lever_shape, pos=(0, -320, 1150), color=(0.85, 0.42, 0.10))
link_barrel = add_part("Liaison_Levier_Fourreau", C(24, 190, 0, 0, -95), color=(0.30, 0.34, 0.42))
link_rod = add_part("Liaison_Levier_Tige", C(15, 190, 0, 0, -95), color=(0.72, 0.74, 0.78))

# ------------------------- malaxeur local (verse directement dans le moule) -------------------------
MX = [B(560, 60, 60, -280, -710, 0), B(560, 60, 60, -280, -600, 0),
      B(60, 300, 60, -260, -760, 0), B(60, 300, 60, 200, -760, 0),
      B(50, 50, 610, -85, -825, 0),
      B(170, 130, 130, -85, -865, 545),
      B(320, 300, 30, -160, -800, 165),
      B(50, 50, 700, -225, -475, 0), B(50, 50, 700, 175, -475, 0),
      B(56, 120, 26, -228, -510, 690), B(56, 120, 26, 172, -510, 690)]
mixer_stand = add_part("Malaxeur_Bati", fuse(MX), color=(0.55, 0.42, 0.18))

drum_parts = [Part.makeCone(120, 275, 420, App.Vector(0, 0, -210), App.Vector(0, 0, 1)),
              Part.makeCone(275, 150, 180, App.Vector(0, 0, 210), App.Vector(0, 0, 1)),
              Part.makeTorus(152, 14, App.Vector(0, 0, 392), App.Vector(0, 0, 1)),
              C(120, 26, 0, 0, -248, 0, 0, 1),
              B(40, 40, 120, -20, -20, 200)]
drum_obj = add_part("Malaxeur_Tambour", fuse(drum_parts), pos=(0, -650, 820), color=(0.85, 0.62, 0.10))

mixer_motor = add_part("Malaxeur_Moteur", fuse([C(95, 260, 0, -130, 0, 0, 1, 0),
                                                B(150, 110, 70, -75, -55, 60),
                                                C(55, 24, 0, 130, 0, 0, 1, 0)]),
                       pos=(0, -850, 300), color=(0.30, 0.34, 0.42))
add_part("Malaxeur_Garde_Courroie", B(90, 340, 110, -45, -170, -55),
         pos=(0, -790, 480), axis=(1, 0, 0), deg=-25, color=(0.16, 0.19, 0.23))

stream_obj = add_part("Flux_Beton_Versement",
                      Part.makeCone(16, 52, 240, App.Vector(0, 0, -120), App.Vector(0, 0, 1)),
                      color=(0.55, 0.50, 0.42))

pile_sand = add_part("Pile_Sable", Part.makeCone(200, 310, 150, App.Vector(0, 0, 0), App.Vector(0, 0, 1)),
                     pos=(-550, -600, 0), color=(0.76, 0.66, 0.45))
pile_gravel = add_part("Pile_Gravier", Part.makeCone(200, 310, 150, App.Vector(0, 0, 0), App.Vector(0, 0, 1)),
                       pos=(-950, -600, 0), color=(0.45, 0.44, 0.42))
bags = fuse([B(220, 140, 55, -110 + (i % 2) * 8, -70, (i // 2) * 56) for i in range(6)])
add_part("Sacs_Ciment", bags, pos=(-350, -850, 0), color=(0.80, 0.78, 0.72))



# ------------------------- kinematics -------------------------
# Chronologie v9 simple (cycle 20 s, étapes séquentielles sans chevauchement) :
#  0.0-2.2  malaxage (tambour incliné -35°, tourne)
#  2.2-3.0  le tambour bascule vers le moule
#  3.0-4.2  VERSEMENT DIRECT : flux visible, les couches apparaissent dans le moule
#  4.2-5.2  tambour revient en position de malaxage
#  5.2-7.5  la tête descend jusqu'au béton (levier + genouillères)
#  7.5-9.5  pressage progressif + vibration de la table
#  9.5-10.5 maintien à pression finale
# 10.5-11.5 tête remonte
# 11.5-13.0 levage du moule (démoulage)
# 13.0-14.0 palette + bloc sortent par l'avant
# 14.0-15.0 moule redescend
# 15.0-17.0 palette vide entre par l'arrière (tambour en malaxage)
# 17.0-20   pause / préparation de la fournée suivante
HEAD_KEYS = [(0, 850), (5.2, 850), (6.5, 700), (8.5, 630), (9.5, 626), (10.5, 626), (11.5, 850), (20, 850)]
LIFT_KEYS = [(0, 0), (11.5, 0), (13.0, 230), (14.0, 230), (15.0, 0), (20, 0)]
MIX_CENTRE = (0.0, -650.0, 820.0)


def pallet_y(t):
    if t < 13.0:
        return 0.0
    if t < 14.0:
        return 650.0 * smooth((t - 13.0) / 1.0)
    if t < 15.0:
        return 650.0
    if t < 17.0:
        return -650.0
    if t < 19.0:
        return -650.0 + 650.0 * smooth((t - 17.0) / 2.0)
    return 0.0


def mixer_tilt(t):
    if t < 2.2:
        return -35.0
    if t < 3.0:
        return -35.0 - 80.0 * smooth((t - 2.2) / 0.8)
    if t < 4.2:
        return -115.0
    if t < 5.2:
        return -115.0 + 80.0 * smooth((t - 4.2) / 1.0)
    return -35.0


def mixer_spin(t):
    if t < 2.2:
        return 90.0 * t
    if t < 5.2:
        return 198.0
    return 198.0 + 90.0 * (t - 5.2)


def place_agglo(t):
    t = t % CYCLE_S
    head_bottom = profile(t, HEAD_KEYS)
    lift = profile(t, LIFT_KEYS)
    p_y = pallet_y(t)

    # vibration de la table (7.5-10.5 s) : rouleau circulaire exagéré pour la démo
    if t < 7.0:
        vib_env, motor_deg = 0.0, 0.0
    elif t < 10.5:
        u = (t - 7.0) / 3.5
        vib_env = max(0.0, min(1.0, min(smooth(u / 0.15), smooth((1 - u) / 0.15))))
        motor_deg = 4320.0 * smooth(u)
    else:
        vib_env, motor_deg = 0.0, 4320.0
    vx = 3.0 * vib_env * math.sin(math.radians(motor_deg))
    vz = 3.0 * vib_env * math.cos(math.radians(motor_deg))

    # --- table vibrante, moteur, ressorts, palette, moule, béton ---
    place(table_obj, vx, 0, 375 + vz)
    place(motor_obj, vx, 0, 266 + vz, axis=(1, 0, 0), deg=motor_deg)
    for (sx, sy, spr) in spring_objs:
        place(spr, sx + vx * 0.5, sy, 300 + vz * 0.5)
    place(pallet_obj, vx, p_y, 400 + vz)
    place(mould_obj, vx, 0, 425 + lift + vz)
    place(mould_front, vx, 0, 425 + lift + vz)
    for i, xc in enumerate(CORE_XS):
        place(core_objs[i], vx, 0, 425 + lift + vz)
    pour = smooth((t - 3.0) / 1.2) if 3.0 <= t < 4.2 else (1.0 if t >= 4.2 else 0.0)
    for i, layer in enumerate(fill_layers):
        place(layer, vx, 0, 425 + i * 67 + vz)
        set_vis(layer, pour > 0.03 + i * 0.33 and t < 11.5)
    place(block_obj, vx, p_y, 425 + vz)
    set_vis(block_obj, t >= 11.5)

    # --- tête de pressage (verticale, montée par genouillères) ---
    place(crosshead_obj, 0, 0, head_bottom)
    place(platen_obj, 0, 0, head_bottom)

    # --- genouillères ---
    lug_z = head_bottom + 160.0
    top_z = 1090.0
    D = top_z - lug_z
    Larm = 170.0
    alpha = math.degrees(math.acos(max(-1.0, min(1.0, (D / 2.0) / Larm))))
    off = math.sqrt(max(0.0, Larm * Larm - (D / 2.0) ** 2))
    knee_x, knee_z = 260.0 + off, lug_z + D / 2.0
    for i, sgn in enumerate((1, -1)):
        place(toggle_low[i], 260, sgn * 285, lug_z, axis=(0, 1, 0), deg=alpha)
        place(toggle_up[i], knee_x, sgn * 285, knee_z, axis=(0, 1, 0), deg=-alpha)
        place(knee_pins[i], knee_x, sgn * 285, knee_z)
    place(tie_rod, knee_x, 0, knee_z)

    # --- grand levier opérateur + liaison télescopique vers la traverse ---
    psi = (850.0 - head_bottom) / 224.0 * 30.0
    place(lever_obj, 0, -320, 1150, axis=(1, 0, 0), deg=-psi)
    psr = math.radians(psi)
    lever_pt = (0.0, -320.0 + 200.0 * math.cos(psr), 1150.0 - 200.0 * math.sin(psr))
    lug_pt = (0.0, 0.0, head_bottom + 190.0)
    mid = ((lug_pt[0] + lever_pt[0]) / 2, (lug_pt[1] + lever_pt[1]) / 2, (lug_pt[2] + lever_pt[2]) / 2)
    place_between(link_barrel, lug_pt, mid)
    place_between(link_rod, mid, lever_pt)

    # --- malaxeur : inclinaison + rotation, flux de béton pendant le versement ---
    tilt = mixer_tilt(t)
    spin = mixer_spin(t)
    rot = App.Rotation(App.Vector(1, 0, 0), tilt).multiply(App.Rotation(App.Vector(0, 0, 1), spin))
    drum_obj.Placement = App.Placement(App.Vector(*MIX_CENTRE), rot)
    tr = math.radians(tilt)
    mouth = (MIX_CENTRE[0] + 390.0 * 0.0,
             MIX_CENTRE[1] - 390.0 * math.sin(tr),
             MIX_CENTRE[2] + 390.0 * math.cos(tr))
    place_between(stream_obj, mouth, (0.0, -140.0, 635.0))
    set_vis(stream_obj, 3.0 <= t < 4.2)

    # --- voyant de phase ---
    if t < 5.2:
        set_color(beacon_obj, (0.95, 0.55, 0.0))
    elif t < 11.5:
        set_color(beacon_obj, (0.92, 0.12, 0.08))
    else:
        set_color(beacon_obj, (0.15, 0.75, 0.25))



# ------------------------- main -------------------------

def main():
    place_agglo(4.2)  # pose de départ : transfert de matière en cours, bien visible
    doc.recompute()
    valid = sum(1 for o in objs if hasattr(o, "Shape") and not o.Shape.isNull() and o.Shape.isValid())
    print(f"AGGLO v9 simple: {len(objs)} objets, {valid} valides")

    if not NO_EXPORT:
        Import.export(objs, STEP_OUT)
        print(f"=== EXPORT STEP AGGLO TERMINE : {STEP_OUT} ===")
        fcstd_out = os.path.splitext(STEP_OUT)[0] + ".FCStd"
        doc.saveAs(fcstd_out)
        print(f"=== FCSTD SAUVEGARDE : {fcstd_out} ===")

    if ANIMATE and App.GuiUp and Gui is not None and QtCore is not None:
        def _fit_view():
            try:
                view = Gui.activeDocument().activeView()
                floor_vo = getattr(floor_obj, "ViewObject", None)
                if floor_vo is not None:
                    floor_vo.Visibility = False
                view.viewIsometric()
                view.fitAll()
                if floor_vo is not None:
                    floor_vo.Visibility = True
            except Exception:
                pass

        QtCore.QTimer.singleShot(1200, _fit_view)
        state = {"t": 3.6}

        def step():
            try:
                state["t"] = (state["t"] + 0.035) % CYCLE_S
                place_agglo(state["t"])
                doc.recompute()
                Gui.updateGui()
            except Exception as exc:
                App._agglo_timer.stop()
                print("Arrêt animation agglo:", exc)

        if hasattr(App, "_agglo_timer"):
            try:
                App._agglo_timer.stop()
            except Exception:
                pass
        App._agglo_step = step
        App._agglo_timer = QtCore.QTimer(Gui.getMainWindow())
        App._agglo_timer.timeout.connect(App._agglo_step)
        App._agglo_timer.start(35)
        print("SIMULATION AGGLO v7 (SEQUENCEUR A CAMES) DEMARREE !")


main()
