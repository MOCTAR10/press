"""Presse à parpaings ORIGAMI v11 (rollback épuré) - animée FreeCAD.

Retour au système d'origine : deux losanges origami horizontaux (facettes
plates boulonnées, comme la v6.9), dont les pistons serrent le moule à
parpaing par les deux côtés. Un seul geste opérateur : tirer le grand
levier (pivot arrière haut) qui pousse la barre reliant les nœuds
supérieurs des deux losanges.

Modules simples, tous boulonnés :
  - bâti 4 montants, aucun ancrage au sol (boucle de force fermée)
  - cassette/moule 400x150x200 avec noyaux creux, levée par 4 tiges guides
  - table vibrante sur ressorts + moteur Italvibras MVSI 15/400-S02
    modélisé aux cotes réelles (option boulonnée, désactivable)
  - malaxeur local arrière qui bascule et verse directement dans le moule
Aucun engrenage, aucune courroie de transmission, aucun volant, aucun
séquenceur, aucune boîte d'alimentation. Cycle animé 20 s.

GUI :    & "C:\\Program Files\\FreeCAD 26.3\\bin\\freecad.exe" 10_Press_Agglo_Origami_v11_FreeCAD.py
Headless:& "C:\\Program Files\\FreeCAD 26.3\\bin\\FreeCADCmd.exe" 10_Press_Agglo_Origami_v11_FreeCAD.py
"""
from __future__ import annotations

import math
import os

import FreeCAD as App
import Part
import Import

try:
    import FreeCADGui as Gui
except Exception:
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
    os.path.join(PROJECT_ROOT, "exports", "Press_Agglo_Origami_v11.step"),
)
NO_EXPORT = os.environ.get("PRESS_AGGLO_NO_EXPORT", "0").strip().lower() in ("1", "true", "yes", "on")
ANIMATE = os.environ.get("PRESS_AGGLO_ANIMATE", "1").strip().lower() not in ("0", "false", "no", "off")
os.makedirs(os.path.dirname(STEP_OUT), exist_ok=True)

CYCLE_S = 20.0
L_ARM = 160.0
SUP_X = 392.0       # pivots fixes des losanges (x = ±SUP_X)
MID_Z = 465.0       # mi-hauteur du bloc (365..565)
CORE_YS = (-125.0, 0.0, 125.0)


def B(dx, dy, dz, x, y, z):
    return Part.makeBox(dx, dy, dz, App.Vector(x, y, z))


def C(r, h, x, y, z, dx=0, dy=0, dz=1):
    return Part.makeCylinder(r, h, App.Vector(x, y, z), App.Vector(dx, dy, dz))


def fuse(parts):
    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s.removeSplitter()


def smooth(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3.0 - 2.0 * u)


def profile(t, keys):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            if t1 - t0 <= 1e-9:
                return v1
            return v0 + (v1 - v0) * smooth((t - t0) / (t1 - t0))
    return keys[-1][1]


doc_name = "Press_Agglo_Origami_v11"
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


def place_between(obj, p1, p2):
    d = App.Vector(p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2])
    ln = d.Length
    if ln < 1e-6:
        return
    rot = App.Rotation(App.Vector(0, 0, 1), App.Vector(d.x / ln, d.y / ln, d.z / ln))
    mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, (p1[2] + p2[2]) / 2)
    obj.Placement = App.Placement(App.Vector(*mid), rot)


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


# ------------------------- bâti (4 montants, boucle de force fermée) -------------------------
F = []
for sx in (-430, 430):
    for sy in (-280, 280):
        F.append(B(110, 110, 20, sx - 55, sy - 55, 0))
        F.append(B(50, 50, 1020, sx - 25, sy - 25, 0))
for sy in (-280, 280):
    F.append(B(910, 40, 40, -455, sy - 20, 200))
    F.append(B(910, 40, 60, -455, sy - 20, 980))
for sx in (-430, 430):
    F.append(B(40, 600, 40, sx - 20, -300, 200))
    F.append(B(40, 600, 60, sx - 20, -300, 980))
    F.append(B(40, 600, 60, sx - 20, -300, 980))
# joues des pivots de losanges (x=±392, z=465)
for sgn in (1, -1):
    for sy in (-118, 100):
        F.append(B(56, 18, 230, sgn * SUP_X - 28, sy, 350))
# rails de guidage des pistons (X, y=±150, z=465)
for sgn in (1, -1):
    for sy in (-150, 150):
        x0 = 180 if sgn > 0 else -510
        F.append(B(330, 24, 30, x0, sy - 12, 450))
# barres de guidage du plateau (x=±260, y=0) + traverses hautes
for sx in (-260, 260):
    F.append(C(18, 800, sx, 0, 240))
    F.append(B(40, 600, 60, sx - 20, -300, 980))
# supports des ressorts de table
for sy in (-180, 180):
    F.append(B(700, 40, 24, -350, sy - 20, 200))
for sx in (-280, 280):
    for sy in (-180, 180):
        F.append(B(110, 110, 18, sx - 55, sy - 55, 224))
# rails palettes (Y) + pieds d'extrémité
for sx in (-180, 180):
    F.append(B(30, 1500, 25, sx - 15, -750, 315))
    for sy in (-700, 700):
        F.append(B(36, 36, 315, sx - 18, sy - 18, 0))
# tunnels palettes avant/arrière (au-dessus de la hauteur du bloc)
for cy in (610, -610):
    F.append(B(660, 280, 15, -330, cy - 140, 640))
    for sx in (-322, 322):
        F.append(B(16, 280, 300, sx, cy - 140, 340))
# supports du pivot du grand levier (haut arrière, axe X en y=-230, z=1020)
for sx in (-240, 240):
    F.append(B(54, 95, 175, sx - 27, -320, 990))
F.append(C(28, 560, -280, -230, 1020, 1, 0, 0))
# manchons guides des tiges de levage du moule (bras depuis les montants)
for sx in (-300, 300):
    for sy in (-260, 260):
        F.append(B(180, 30, 30, min(sx, sx - 180) if sx < 0 else sx - 180, sy - 15, 800))
        F.append(C(21, 70, sx, sy, 820))
frame_obj = add_part("Bati", Part.makeCompound(F), color=(0.16, 0.19, 0.23))
floor_obj = add_part("Sol_Atelier", B(2400, 1800, 25, -1200, -900, -25), color=(0.32, 0.32, 0.33))
guard_L = add_part("Garde_Gauche", B(8, 560, 500, -468, -280, 420), color=(0.7, 0.85, 0.9), transp=78)
guard_R = add_part("Garde_Droite_Arriere", B(8, 120, 500, 460, -280, 420), color=(0.7, 0.85, 0.9), transp=78)

# ------------------------- table vibrante + MVSI 15/400 -------------------------
TB = [B(700, 520, 20, -350, -260, 0),
      B(700, 24, 55, -350, -272, -55), B(700, 24, 55, -350, 248, -55),
      B(180, 240, 14, 350, -120, -138),
      C(30, 34, -260, 0, -10), C(30, 34, 260, 0, -10)]
table_obj = add_part("Table_Vibrante", fuse(TB), pos=(0, 0, 320), color=(0.30, 0.34, 0.42))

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
motor_obj = add_part("Moteur_Vibrant_MVSI15_400", fuse(MOT), pos=(430, 0, 300), color=(0.85, 0.62, 0.10))

spring_shape = fuse([B(92, 92, 12, -46, -46, 0), B(92, 92, 12, -46, -46, 66)] +
                    [Part.makeTorus(33, 8, App.Vector(0, 0, _zz), App.Vector(0, 0, 1)) for _zz in (20, 40, 60)])
spring_objs = []
for _sx in (-280, 280):
    for _sy in (-180, 180):
        spring_objs.append((_sx, _sy, add_part(f"Ressort_Table_{_sx}_{_sy}", spring_shape,
                                               pos=(_sx, _sy, 242), color=(0.25, 0.26, 0.28))))

# ------------------------- palette, moule levé au démoulage, noyaux, béton, bloc -------------------------
pal_parts = []
for yy in (-190, -95, 0, 95, 190):
    pal_parts.append(B(360, 44, 17, -180, yy - 22, 8))
for xx in (-130, 0, 130):
    pal_parts.append(B(52, 440, 8, xx - 26, -220, 0))
pallet_obj = add_part("Palette", fuse(pal_parts), pos=(0, 0, 340), color=(0.72, 0.55, 0.32))

MB = [B(340, 10, 215, -170, -210, 0),
      B(460, 26, 20, -230, -212, 215),
      B(34, 34, 240, -202, -222, 0), B(34, 34, 240, 168, -222, 0),
      B(30, 440, 20, -185, -220, 0), B(30, 440, 20, 155, -220, 0),
      B(30, 440, 16, -15, -220, 200)]
for sx in (-300, 300):
    for sy in (-260, 260):
        MB.append(B(130, 28, 26, min(sx - 130, sx) if sx < 0 else sx - 130, sy - 14, 190))
        MB.append(C(12, 430, sx, sy, 210))
MB.append(B(560, 30, 30, -280, -275, 218))
mould_back = add_part("Moule_Arriere_Et_Pont_Noyaux", fuse(MB), pos=(0, 0, 365), color=(0.25, 0.42, 0.62))
mould_front = add_part("Moule_Front_Transparent",
                       fuse([B(340, 10, 215, -170, 200, 0), B(460, 26, 20, -230, 186, 215)]),
                       pos=(0, 0, 365), color=(0.55, 0.75, 0.95), transp=68)

core_shape = fuse([B(95, 100, 205, -47.5, -50, 0), B(107, 112, 12, -53.5, -56, 198)])
core_objs = []
for cy in CORE_YS:
    core_objs.append((cy, add_part(f"Noyau_{int(cy)}", core_shape, pos=(0, cy, 365), color=(0.35, 0.38, 0.42))))

fill_layers = []
for li in range(3):
    fill_layers.append(add_part(f"Beton_Couche{li+1}", B(146, 396, 67, -73, -198, 0),
                                pos=(0, 0, 365 + li * 67), color=(0.48, 0.45, 0.40)))

block_shape = B(150, 400, 200, -75, -200, 0)
for cy in CORE_YS:
    block_shape = block_shape.cut(B(95, 100, 230, -47.5, cy - 50, -15))
block_obj = add_part("Agglo_Fini_15cm", block_shape, pos=(0, 0, 365), color=(0.78, 0.78, 0.76))

# ------------------------- losanges origami + pistons + levier -------------------------
def facet_shape():
    s = fuse([B(160, 10, 56, 0, -5, -28),
              C(30, 10, 0, -5, 0, 0, 1, 0), C(30, 10, 160, -5, 0, 0, 1, 0)])
    s = s.cut(C(12.5, 26, 0, -13, 0, 0, 1, 0)).cut(C(12.5, 26, 160, -13, 0, 0, 1, 0))
    return s.cut(B(64, 22, 18, 48, -11, -9))


facet = facet_shape()
facet_objs = []
for side in ("L", "R"):
    for seg in (("sup", "top"), ("top", "in"), ("sup", "bot"), ("bot", "in")):
        for yy in (-55, 55):
            facet_objs.append((side, seg, yy,
                               add_part(f"Facette_{side}_{seg[0]}{seg[1]}_{yy}", facet, color=(0.92, 0.62, 0.12))))

pin_shape = C(12, 230, 0, -115, 0, 0, 1, 0)
pin_objs = {}
for key in ("Lsup", "Rsup", "Ltop", "Rtop", "Lbot", "Rbot", "Lin", "Rin"):
    pin_objs[key] = add_part(f"Axe_{key}", pin_shape, color=(0.55, 0.58, 0.62))

def piston_shape(sgn):
    if sgn > 0:
        parts = [B(40, 420, 230, 2, -210, -115), B(120, 34, 54, -30, -150, -27),
                 B(120, 34, 54, -30, 116, -27), C(26, 70, 0, -35, 0, 0, 1, 0),
                 C(14, 240, 42, -150, 0, 1, 0, 0), C(14, 240, 42, 150, 0, 1, 0, 0)]
    else:
        parts = [B(40, 420, 230, -42, -210, -115), B(120, 34, 54, -90, -150, -27),
                 B(120, 34, 54, -90, 116, -27), C(26, 70, 0, -35, 0, 0, 1, 0),
                 C(14, 240, -282, -150, 0, 1, 0, 0), C(14, 240, -282, 150, 0, 1, 0, 0)]
    return fuse(parts)


piston_L = add_part("Piston_Gauche", piston_shape(-1), color=(0.18, 0.55, 0.90))
piston_R = add_part("Piston_Droit", piston_shape(1), color=(0.15, 0.45, 0.78))

top_bar = add_part("Barre_Liaison_Noeuds_Hauts", B(520, 36, 36, -260, -18, -18), color=(0.85, 0.42, 0.10))
link_shape = B(26, 26, 92, -13, -13, -46)
link_L = add_part("Biellette_Gauche", link_shape, color=(0.30, 0.34, 0.42))
link_R = add_part("Biellette_Droite", link_shape, color=(0.30, 0.34, 0.42))

lever_shape = fuse([B(560, 18, 36, 0, -99, -18), B(560, 18, 36, 0, 81, -18),
                    C(17, 300, 560, -150, 0, 0, 1, 0),
                    C(26, 230, 0, -115, 0, 0, 1, 0),
                    B(120, 200, 50, -130, -100, -25)])
lever_obj = add_part("Grand_Levier_Operateur", lever_shape, color=(0.85, 0.42, 0.10))

lockpin_obj = add_part("Goupille_Verrouillage", C(13, 250, 0, -125, 0, 0, 1, 0), color=(0.92, 0.15, 0.12))

sandow_shape = C(13, 340, 0, 0, -170)
sandows = []
for sgn in (1, -1):
    for yy in (-120, 120):
        sandows.append((sgn, yy, add_part(f"Sandow_{sgn}_{yy}", sandow_shape, color=(0.15, 0.15, 0.16))))

beacon_obj = add_part("Voyant_Phase", C(19, 34, 0, 0, 0), pos=(-430, 280, 1052), color=(0.95, 0.55, 0.0))

# ------------------------- plateau presseur guidé (grille autour des noyaux) -------------------------
PL = [B(25, 390, 25, -75, -195, 0), B(25, 390, 25, 50, -195, 0),
      B(150, 25, 25, -75, -75, 0), B(150, 25, 25, -75, 50, 0),
      B(150, 50, 25, -75, 150, 0), B(150, 50, 25, -75, -200, 0),
      B(90, 30, 30, -285, -15, 25), B(90, 30, 30, 195, -15, 25),
      C(27, 80, -260, 0, 20), C(27, 80, 260, 0, 20),
      B(70, 70, 80, -35, -35, 40)]
platen_obj = add_part("Plateau_Presseur", fuse(PL), pos=(0, 0, 790), color=(0.32, 0.36, 0.42))

# ------------------------- malaxeur local (verse directement dans le moule) -------------------------
MX = [B(560, 60, 60, -280, -710, 0), B(560, 60, 60, -280, -860, 0),
      B(60, 300, 60, -260, -800, 0), B(60, 300, 60, 200, -800, 0),
      B(50, 50, 610, -85, -825, 0),
      B(170, 130, 130, -85, -865, 545),
      B(320, 300, 30, -160, -800, 165),
      B(50, 50, 720, -225, -475, 0), B(50, 50, 720, 175, -475, 0),
      B(56, 120, 26, -228, -510, 690), B(56, 120, 26, 172, -510, 690)]
mixer_stand = add_part("Malaxeur_Bati", fuse(MX), color=(0.55, 0.42, 0.18))

drum_parts = [Part.makeCone(120, 275, 420, App.Vector(0, 0, -210), App.Vector(0, 0, 1)),
              Part.makeCone(275, 150, 180, App.Vector(0, 0, 210), App.Vector(0, 0, 1)),
              Part.makeTorus(152, 14, App.Vector(0, 0, 392), App.Vector(0, 0, 1)),
              C(120, 26, 0, 0, -248, 0, 0, 1)]
drum_obj = add_part("Malaxeur_Tambour", fuse(drum_parts), pos=(0, -650, 820), color=(0.85, 0.62, 0.12))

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


# ------------------------- kinematics (cycle 20 s, étapes nettes) -------------------------
#  0.0-2.0  malaxage (tambour incliné, tourne)
#  2.0-3.0  le tambour bascule vers le moule
#  3.0-4.5  VERSEMENT : flux visible, les 3 couches apparaissent dans le moule
#  4.5-5.5  tambour revient en malaxage
#  5.5-9.5  levier tiré : pistons convergent (θ 30°->3°), plateau descend sur le béton
#  7.5-10.5 vibration de la table pendant le serrage
#  9.5-11.0 maintien sous pression (goupille en place)
# 11.0-12.5 levier relâché : pistons rouvrent, plateau remonte
# 12.5-14.0 levage du moule + noyaux (démoulage)
# 14.0-15.0 palette + bloc sortent par l'avant
# 15.0-16.0 moule redescend ; palette vide entre par l'arrière (16.0-17.5)
# 17.5-20   pause, malaxage de la fournée suivante
THETA_KEYS = [(0, 30), (5.5, 30), (9.5, 3), (11.0, 3), (12.5, 30), (20, 30)]
HEAD_KEYS = [(0, 790), (5.5, 790), (7.0, 600), (9.5, 565), (11.0, 565), (12.5, 790), (20, 790)]
LIFT_KEYS = [(0, 0), (12.5, 0), (14.0, 230), (15.0, 230), (16.0, 0), (20, 0)]
MIX_CENTRE = (0.0, -650.0, 820.0)


def pallet_y(t):
    if t < 14.0:
        return 0.0
    if t < 15.0:
        return 650.0 * smooth((t - 14.0) / 1.0)
    if t < 16.0:
        return 650.0
    if t < 17.5:
        return -650.0 + 650.0 * smooth((t - 16.0) / 1.5)
    return 0.0


def mixer_tilt(t):
    if t < 2.0:
        return -35.0
    if t < 3.0:
        return -35.0 - 80.0 * smooth((t - 2.0) / 1.0)
    if t < 4.5:
        return -115.0
    if t < 5.5:
        return -115.0 + 80.0 * smooth((t - 4.5) / 1.0)
    return -35.0


def mixer_spin(t):
    if t < 2.0:
        return 90.0 * t
    if t < 5.5:
        return 180.0
    return 180.0 + 90.0 * (t - 5.5)


def place_v11(t):
    t = t % CYCLE_S
    theta_deg = profile(t, THETA_KEYS)
    th = math.radians(theta_deg)
    head_bottom = profile(t, HEAD_KEYS)
    lift = profile(t, LIFT_KEYS)
    p_y = pallet_y(t)

    # vibration (7.5-10.5 s)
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

    # --- groupe vibrant : table, moteur, ressorts, palette, moule, noyaux, béton ---
    place(table_obj, vx, 0, 320 + vz)
    place(motor_obj, 430 + vx, 0, 300 + vz, axis=(1, 0, 0), deg=motor_deg)
    for (sx, sy, spr) in spring_objs:
        place(spr, sx + vx * 0.5, sy, 242 + vz * 0.5)
    place(pallet_obj, vx, p_y, 340 + vz)
    place(mould_back, vx, 0, 365 + lift + vz)
    place(mould_front, vx, 0, 365 + lift + vz)
    for (cy, core) in core_objs:
        place(core, vx, cy, 365 + lift + vz)
    pour = smooth((t - 3.0) / 1.5) if 3.0 <= t < 4.5 else (1.0 if t >= 4.5 else 0.0)
    for i, layer in enumerate(fill_layers):
        place(layer, vx, 0, 365 + i * 67 + vz)
        set_vis(layer, pour > 0.03 + i * 0.33 and t < 12.5)
    place(block_obj, vx, p_y, 365 + vz)
    set_vis(block_obj, t >= 12.5)

    # --- losanges origami ---
    c, s = math.cos(th), math.sin(th)
    V = {
        "Lsup": (-SUP_X, MID_Z), "Rsup": (SUP_X, MID_Z),
        "Ltop": (-SUP_X + L_ARM * c, MID_Z + L_ARM * s),
        "Rtop": (SUP_X - L_ARM * c, MID_Z + L_ARM * s),
        "Lbot": (-SUP_X + L_ARM * c, MID_Z - L_ARM * s),
        "Rbot": (SUP_X - L_ARM * c, MID_Z - L_ARM * s),
        "Lin": (-SUP_X + 2 * L_ARM * c, MID_Z),
        "Rin": (SUP_X - 2 * L_ARM * c, MID_Z),
    }
    for (side, seg, yy, obj) in facet_objs:
        p1 = V[side + seg[0]]
        p2 = V[side + seg[1]]
        ang = -math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))
        place(obj, p1[0], yy, p1[1], axis=(0, 1, 0), deg=ang)
    for key, pin in pin_objs.items():
        place(pin, V[key][0], 0, V[key][1])

    # --- pistons ---
    place(piston_L, V["Lin"][0], 0, MID_Z)
    place(piston_R, V["Rin"][0], 0, MID_Z)

    # --- barre de liaison des nœuds hauts + biellettes ---
    top_z = V["Ltop"][1]
    place(top_bar, 0, 0, top_z + 72)
    for link, key, sgn in ((link_L, "Ltop", -1), (link_R, "Rtop", 1)):
        nx_ = V[key][0]
        dx = (sgn * 260.0) - nx_
        tilt = math.degrees(math.atan2(dx, 72.0))
        place(link, (nx_ + sgn * 260.0) / 2, 0, top_z + 36, axis=(0, 1, 0), deg=tilt)

    # --- grand levier (sur le nœud haut droit) + sandows + goupille ---
    lever_dir = 18.0 + (theta_deg - 3.0) * (37.0 / 27.0)
    place(lever_obj, V["Rtop"][0], 0, V["Rtop"][1], axis=(0, 1, 0), deg=-lever_dir)
    locked = theta_deg < 5.0
    place(lockpin_obj, V["Rin"][0] + 150 + (0 if locked else 130), 150, MID_Z)
    for (sgn, yy, snd) in sandows:
        place_between(snd, (sgn * 380.0, yy * 1.5, 760.0),
                      (V["Ltop" if sgn < 0 else "Rtop"][0], yy * 0.46, top_z))

    # --- plateau presseur guidé ---
    place(platen_obj, 0, 0, head_bottom)

    # --- malaxeur : inclinaison + rotation, flux pendant le versement ---
    tilt = mixer_tilt(t)
    spin = mixer_spin(t)
    rot = App.Rotation(App.Vector(1, 0, 0), tilt).multiply(App.Rotation(App.Vector(0, 0, 1), spin))
    drum_obj.Placement = App.Placement(App.Vector(*MIX_CENTRE), rot)
    tr = math.radians(tilt)
    mouth = (0.0, MIX_CENTRE[1] - 390.0 * math.sin(tr), MIX_CENTRE[2] + 390.0 * math.cos(tr))
    place_between(stream_obj, mouth, (0.0, -120.0, 570.0))
    set_vis(stream_obj, 3.0 <= t < 4.5)

    # --- voyant de phase ---
    if t < 5.5:
        set_color(beacon_obj, (0.95, 0.55, 0.0))
    elif t < 12.5:
        set_color(beacon_obj, (0.92, 0.12, 0.08))
    else:
        set_color(beacon_obj, (0.15, 0.75, 0.25))


# ------------------------- main -------------------------

def main():
    place_v11(3.6)  # départ : versement du malaxeur en cours, bien visible
    doc.recompute()
    valid = sum(1 for o in objs if hasattr(o, "Shape") and not o.Shape.isNull() and o.Shape.isValid())
    print(f"AGGLO v11 origami simple: {len(objs)} objets, {valid} valides")

    if not NO_EXPORT:
        Import.export(objs, STEP_OUT)
        print(f"=== EXPORT STEP AGGLO v11 TERMINE : {STEP_OUT} ===")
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
                place_v11(state["t"])
                doc.recompute()
                Gui.updateGui()
            except Exception as exc:
                App._agglo11_timer.stop()
                print("Arrêt animation agglo v11:", exc)

        if hasattr(App, "_agglo11_timer"):
            try:
                App._agglo11_timer.stop()
            except Exception:
                pass
        App._agglo11_step = step
        App._agglo11_timer = QtCore.QTimer(Gui.getMainWindow())
        App._agglo11_timer.timeout.connect(App._agglo11_step)
        App._agglo11_timer.start(35)
        print("SIMULATION AGGLO v11 ORIGAMI SIMPLE DEMARREE !")


main()
