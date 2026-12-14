"""Presse à parpaings origami souveraine v8 (rollback simplifié) - animée FreeCAD.

Retour au cœur origami de la v6.9 (losanges à facettes boulonnées), en version
radicalement simple pour la production locale gabonaise (500-1000 blocs/jour) :
  - un grand levier fourche tiré par l'opérateur pousse la barre qui relie les
    nœuds supérieurs des deux losanges -> les deux pistons serrent le moule double
  - table vibrante suspendue sur ressorts, moteur vibrant Italvibras
    MVSI 15/400-S02 modélisé aux cotes réelles (344x167x203, 4,04 kN, 300 W)
  - malaxeur local électrique à côté (tambour, moteur, courroie) pour le contexte
Aucune transmission compliquée : pas d'engrenages, pas de volant, pas de pédale.

Produit : parpaing creux 400(Y) x 150(X) x 200(Z) mm, 2 blocs par cycle.
Voir configs/machine.yaml (agglo_gabon) pour formats 10/15/20, dosage et KPI.

GUI (animation, cycle 20 s) :
    & "C:\\Program Files\\FreeCAD 26.3\\bin\\freecad.exe" 07_Press_Agglo_OrigamiRollback_FreeCAD.py
Headless (validation + export STEP/FCStd) :
    & "C:\\Program Files\\FreeCAD 26.3\\bin\\FreeCADCmd.exe" 07_Press_Agglo_OrigamiRollback_FreeCAD.py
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
    os.path.join(PROJECT_ROOT, "exports", "Press_Agglo_OrigamiRollback_v8.step"),
)
NO_EXPORT = os.environ.get("PRESS_AGGLO_NO_EXPORT", "0").strip().lower() in ("1", "true", "yes", "on")
ANIMATE = os.environ.get("PRESS_AGGLO_ANIMATE", "1").strip().lower() not in ("0", "false", "no", "off")
os.makedirs(os.path.dirname(STEP_OUT), exist_ok=True)

CYCLE_S = 20.0
L_ARM = 160.0
SUP_X = 475.0          # pivots fixes des losanges (x = ±SUP_X)
MID_Z = 525.0          # hauteur des pivots (mi-hauteur du bloc)
BLOCK_X = 85.0         # centres des 2 blocs (x = ±85)
CORE_XS = (-85.0, 85.0)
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


def moved(shape, x, y, z):
    return shape.transformed(App.Placement(App.Vector(x, y, z), App.Rotation()).toMatrix())


def rot_copy(shape, axis, deg):
    return shape.transformed(
        App.Placement(App.Vector(0, 0, 0), App.Rotation(App.Vector(*axis), deg)).toMatrix())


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


doc_name = "Press_Agglo_OrigamiRollback_v8"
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
    """Place un objet allongé selon +Z entre deux points (barres, sandows)."""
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


# ------------------------- static frame -------------------------
F = []
for sx in (-560, 560):
    for sy in (-320, 320):
        F.append(B(96, 96, 24, sx - 48, sy - 48, 0))
        F.append(B(40, 40, 1180, sx - 20, sy - 20, 0))
for sy in (-320, 320):
    F.append(B(1160, 34, 44, -580, sy - 17, 90))
    F.append(B(1160, 38, 84, -580, sy - 19, 1080))
for sx in (-560, 560):
    F.append(B(38, 680, 84, sx - 19, -340, 1080))
    F.append(B(38, 680, 40, sx - 19, -340, 120))
# joues de pivot des losanges (x=±475, z=525)
for sgn in (1, -1):
    for sy in (-118, 102):
        F.append(B(56, 18, 230, sgn * 475 - 28, sy, 410))
# rails de guidage des pistons
for sgn in (1, -1):
    for sy in (-150, 150):
        x0 = 175 if sgn > 0 else -505
        F.append(B(330, 24, 30, x0, sy - 12, 510))
# appuis du moule (quand la palette est absente)
for sx in (-215, 215):
    for sy in (-85, 85):
        F.append(B(130, 44, 25, sx - 65, sy - 22, 400))
# sièges des ressorts de table vibrante
for sx in (-300, 300):
    for sy in (-200, 200):
        F.append(B(120, 120, 20, sx - 60, sy - 60, 282))
# convoyeur palettes (Y) + supports d'extrémité
for sx in (-180, 180):
    F.append(B(30, 1600, 25, sx - 15, -800, 375))
    for sy in (-700, 700):
        F.append(B(36, 36, 375, sx - 18, sy - 18, 0))
# tunnels palettes avant/arrière
for cy in (610, -610):
    F.append(B(660, 280, 16, -330, cy - 140, 498))
    for sx in (-322, 322):
        F.append(B(16, 280, 112, sx, cy - 140, 400))
# rails de la boîte d'alimentation (X) + pieds
for sy in (-230, 230):
    F.append(B(1520, 24, 24, -760, sy - 12, 631))
    for sx in (-700, 700):
        F.append(B(34, 34, 655, sx - 17, sy - 17, 0))
        F.append(B(96, 96, 20, sx - 48, sy - 48, 0))
# trémie fixe au-dessus de la pose d'attente (x=+560)
for sy in (-210, 210):
    F.append(B(300, 30, 30, 440, sy - 15, 1012))
for sy in (-105, 105):
    F.append(B(330, 12, 210, 395, sy - 6, 830))
for sx in (395, 715):
    F.append(B(12, 210, 210, sx, -105, 830))
for bx in (405, 500, 595, 690):
    F.append(B(22, 210, 16, bx, -105, 820))
frame_obj = add_part("Frame_Static", Part.makeCompound(F), color=(0.16, 0.19, 0.23))
floor_obj = add_part("Floor", B(2600, 2000, 25, -1300, -1000, -25), color=(0.32, 0.32, 0.33))
guard_L = add_part("Guard_Left", B(8, 620, 600, -592, -310, 420), color=(0.7, 0.85, 0.9), transp=78)
guard_R = add_part("Guard_RightBack", B(8, 190, 600, 584, -300, 420), color=(0.7, 0.85, 0.9), transp=78)

# ------------------------- vibrating table + MVSI motor -------------------------
TB = [B(760, 560, 25, -380, -280, 0),
      B(760, 24, 60, -380, -292, -60), B(760, 24, 60, -380, 268, -60),
      B(24, 560, 60, -392, -280, -60), B(24, 560, 60, 368, -280, -60),
      B(340, 240, 18, -170, -120, -225),
      B(18, 220, 160, -150, -110, -225), B(18, 220, 160, 132, -110, -225)]
table_obj = add_part("Table_Vibrante", fuse(TB), pos=(0, 0, 375), color=(0.30, 0.34, 0.42))

# Moteur vibrant Italvibras MVSI 15/400-S02 (344x167x203, 4,04 kN, 300 W, 18,5 kg)
MOT = [C(80, 190, -95, 0, 0, 1, 0, 0),
       C(68, 26, -121, 0, 0, 1, 0, 0), C(68, 26, 95, 0, 0, 1, 0, 0),
       C(88, 24, -149, 0, 0, 1, 0, 0), C(88, 24, 125, 0, 0, 1, 0, 0),
       B(24, 118, 52, -147, -59, 30), B(24, 118, 52, 125, -59, 30),
       C(14, 20, -169, 0, 0, 1, 0, 0), C(14, 20, 149, 0, 0, 1, 0, 0),
       B(118, 84, 56, -59, -42, 66),
       C(12, 34, 0, 42, 96, 0, 1, 0),
       B(64, 150, 16, -102, -75, -98), B(64, 150, 16, 38, -75, -98)]
for bx in (-70, 70):
    for by in (-55, 55):
        MOT.append(C(8, 12, bx, by, -104))
motor_obj = add_part("Moteur_Vibrant_MVSI15_400", fuse(MOT), pos=(0, 0, 266), color=(0.85, 0.62, 0.10))

spring_shape = fuse([B(92, 92, 12, -46, -46, 0), B(92, 92, 12, -46, -46, 66)] +
                    [Part.makeTorus(33, 8, App.Vector(0, 0, zz), App.Vector(0, 0, 1)) for zz in (20, 40, 60)])
spring_objs = []
for sx in (-300, 300):
    for sy in (-200, 200):
        spring_objs.append((sx, sy, add_part(f"Ressort_Table_{sx}_{sy}", spring_shape, color=(0.25, 0.26, 0.28))))

# ------------------------- pallet, partition, mould, cores, blocks -------------------------
pal_parts = []
for yy in (-190, -95, 0, 95, 190):
    pal_parts.append(B(360, 46, 20, -180, yy - 23, 5))
for xx in (-130, 0, 130):
    pal_parts.append(B(52, 440, 6, xx - 26, -220, 0))
pallet_obj = add_part("Palette", fuse(pal_parts), pos=(0, 0, 400), color=(0.72, 0.55, 0.32))

partition_obj = add_part("Partition_Centrale_Moule", B(20, 400, 215, -10, -200, 0),
                         pos=(0, 0, 425), color=(0.35, 0.38, 0.42))

MB = [B(340, 10, 210, -170, -210, 0),
      B(460, 26, 18, -230, -212, 210),
      B(30, 420, 14, -100, -210, 200), B(30, 420, 14, 70, -210, 200)]
for sx in (-215, 215):
    for sy in (-205, 205):
        MB.append(B(34, 34, 235, sx - 17, sy - 17, 0))
for sx in (-250, 250):
    for sy in (-85, 85):
        MB.append(B(52, 30, 22, sx - 26, sy - 15, 196))
        MB.append(C(12, 320, sx, sy, 210))
mould_back = add_part("Moule_Arriere", fuse(MB), pos=(0, 0, 425), color=(0.25, 0.42, 0.62))
mould_front = add_part("Moule_Front_Transparent",
                       fuse([B(340, 10, 210, -170, 200, 0), B(460, 26, 18, -230, 186, 210)]),
                       pos=(0, 0, 425), color=(0.55, 0.75, 0.95), transp=68)

core_shape = fuse([B(95, 100, 205, -47.5, -50, 0), B(107, 112, 10, -53.5, -56, 200)])
core_objs = []
for bx in CORE_XS:
    for cy in CORE_YS:
        core_objs.append((bx, cy, add_part(f"Noyau_{int(bx)}_{int(cy)}", core_shape,
                                           pos=(bx, cy, 425), color=(0.35, 0.38, 0.42))))

fill_layers = []
for bx in CORE_XS:
    for li in range(3):
        fill_layers.append((bx, li, add_part(f"Beton_Couche_{int(bx)}_{li+1}",
                                             B(146, 396, 67, -73, -198, 0),
                                             pos=(bx, 0, 425 + li * 67), color=(0.48, 0.45, 0.40))))

def agglo_shape():
    s = B(150, 400, 200, -75, -200, 0)
    for cy in CORE_YS:
        s = s.cut(B(100, 100, 230, -50, cy - 50, -15))
    return s

block_objs = [add_part(f"Agglo_Fini_{int(bx)}", agglo_shape(), pos=(bx, 0, 425), color=(0.78, 0.78, 0.76))
              for bx in CORE_XS]

# ------------------------- diamonds (origami) + pistons + lever -------------------------
def facet_shape():
    s = fuse([B(160, 10, 56, 0, -5, -28),
              C(30, 10, 0, -5, 0, 0, 1, 0), C(30, 10, 160, -5, 0, 0, 1, 0)])
    s = s.cut(C(12.5, 26, 0, -13, 0, 0, 1, 0)).cut(C(12.5, 26, 160, -13, 0, 0, 1, 0))
    return s.cut(B(64, 22, 18, 48, -11, -9))


facet = facet_shape()
facet_objs = []  # (start_vertex_key, end_vertex_key, y_plane, obj)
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
                 C(14, 230, 42, -150, 0, 1, 0, 0), C(14, 230, 42, 150, 0, 1, 0, 0)]
    else:
        parts = [B(40, 420, 230, -42, -210, -115), B(120, 34, 54, -90, -150, -27),
                 B(120, 34, 54, -90, 116, -27), C(26, 70, 0, -35, 0, 0, 1, 0),
                 C(14, 230, -272, -150, 0, 1, 0, 0), C(14, 230, -272, 150, 0, 1, 0, 0)]
    return fuse(parts)


piston_L = add_part("Piston_Gauche", piston_shape(-1), color=(0.18, 0.55, 0.90))
piston_R = add_part("Piston_Droit", piston_shape(1), color=(0.15, 0.45, 0.78))

top_bar = add_part("Barre_Liaison_Noeuds_Hauts", B(680, 36, 36, -340, -18, -18), color=(0.85, 0.42, 0.10))
link_shape = B(26, 26, 86, -13, -13, -43)
link_L = add_part("Biellette_Gauche", link_shape, color=(0.30, 0.34, 0.42))
link_R = add_part("Biellette_Droite", link_shape, color=(0.30, 0.34, 0.42))

lever_shape = fuse([B(560, 18, 36, 0, -99, -18), B(560, 18, 36, 0, 81, -18),
                    C(26, 240, 0, -120, 0, 0, 1, 0), C(17, 300, 560, -150, 0, 0, 1, 0),
                    B(120, 200, 50, -130, -100, -25)])
lever_obj = add_part("Grand_Levier_Operateur", lever_shape, color=(0.85, 0.42, 0.10))

lockpin_obj = add_part("Goupille_Verrouillage", C(13, 250, 0, -125, 0, 0, 1, 0), color=(0.92, 0.15, 0.12))

spring_cord_shape = C(13, 340, 0, 0, -170)
sandow_L = add_part("Sandow_Retour_G", spring_cord_shape, color=(0.15, 0.15, 0.16))
sandow_R = add_part("Sandow_Retour_D", spring_cord_shape, color=(0.15, 0.15, 0.16))

beacon_obj = add_part("Voyant_Phase", C(19, 34, 0, 0, 0), pos=(-560, 320, 1196), color=(0.95, 0.55, 0.0))

# ------------------------- feed box -------------------------
FB = [B(352, 12, 150, -176, -221, 0),
      B(12, 430, 150, -182, -215, 0), B(12, 430, 150, 170, -215, 0),
      B(484, 26, 18, -242, -222, 150),
      B(30, 110, 34, -205, -211, 38), B(30, 110, 34, 175, -211, 38),
      B(36, 20, 44, -18, -105, 58), B(36, 20, 44, -18, 85, 58)]
feedbox_obj = add_part("Boite_Alimentation", fuse(FB), pos=(560, 0, 640), color=(0.92, 0.68, 0.12))
feed_front = fuse([B(352, 12, 150, -176, 209, 0), B(484, 26, 18, -242, 196, 150),
                   B(30, 110, 34, -205, 101, 38), B(30, 110, 34, 175, 101, 38)])
feed_front_obj = add_part("Boite_Front_Transparent", feed_front, pos=(560, 0, 640),
                          color=(0.95, 0.82, 0.45), transp=55)

heap_obj = add_part("Beton_DansBoite", B(320, 380, 55, -160, -190, 0), pos=(560, 0, 735),
                    color=(0.62, 0.55, 0.42))

paddle_plate = B(34, 8, 72, -17, -4, 0)
paddle_parts = [C(14, 360, -180, 0, 0, 1, 0, 0)]
for k in range(3):
    p = rot_copy(paddle_plate, (1, 0, 0), k * 120.0)
    for xx in (-85, 0, 85):
        paddle_parts.append(moved(p, xx, 0, 0))
paddle_obj = add_part("Arbre_Palettes", fuse(paddle_parts), pos=(560, 0, 720), color=(0.55, 0.58, 0.62))

wheel_shape = fuse([C(35, 20, 0, -10, 0, 0, 1, 0), B(58, 22, 12, -29, -11, -6), C(11, 30, 0, -15, 0, 0, 1, 0)])
wheel_objs = []
for sx in (-160, 160):
    for sy in (-230, 230):
        wheel_objs.append((sx, sy, add_part(f"Roue_Boite_{sx}_{sy}", wheel_shape,
                                            pos=(560 + sx, sy, 690), axis=(0, 1, 0), deg=0,
                                            color=(0.20, 0.20, 0.22))))

# ------------------------- local mixer (context, left side) -------------------------
MX = [B(700, 60, 60, -1330, -30, 0), B(60, 500, 60, -1010, -250, 0),
      B(50, 50, 430, -1005, -205, 0), B(50, 50, 430, -1115, 145, 0),
      B(220, 180, 24, -1170, -90, 330),
      B(300, 260, 90, -1130, -130, 180)]
mixer_stand = add_part("Malaxeur_Bati", fuse(MX), color=(0.55, 0.42, 0.18))

drum_parts = [Part.makeCone(120, 275, 420, App.Vector(0, 0, -210), App.Vector(0, 0, 1)),
              Part.makeCone(275, 150, 180, App.Vector(0, 0, 210), App.Vector(0, 0, 1)),
              Part.makeTorus(152, 14, App.Vector(0, 0, 392), App.Vector(0, 0, 1)),
              C(120, 26, 0, 0, -248, 0, 0, 1),
              B(40, 40, 120, -20, -20, 200)]
drum_obj = add_part("Malaxeur_Tambour", fuse(drum_parts), pos=(-980, 0, 560), color=(0.85, 0.62, 0.12))

mixer_motor = add_part("Malaxeur_Moteur", fuse([C(95, 260, 0, -130, 0, 0, 1, 0),
                                                B(150, 110, 70, -75, -55, 60),
                                                C(55, 24, 0, 130, 0, 0, 1, 0)]),
                       pos=(-980, -330, 300), color=(0.30, 0.34, 0.42))

pile_sand = add_part("Pile_Sable", Part.makeCone(200, 310, 150, App.Vector(0, 0, 0), App.Vector(0, 0, 1)),
                     pos=(-1050, -520, 0), color=(0.76, 0.66, 0.45))
pile_gravel = add_part("Pile_Gravier", Part.makeCone(200, 310, 150, App.Vector(0, 0, 0), App.Vector(0, 0, 1)),
                       pos=(-650, -560, 0), color=(0.45, 0.44, 0.42))
bags = fuse([B(220, 140, 55, -110 + (i % 2) * 8, -70, (i // 2) * 56) for i in range(6)])
add_part("Sacs_Ciment", bags, pos=(-700, -430, 0), color=(0.80, 0.78, 0.72))


# ------------------------- kinematics -------------------------
THETA_KEYS = [(0, 30), (6.2, 30), (11.0, 3), (12.5, 3), (13.5, 30), (20, 30)]
FEED_KEYS = [(0, 560), (1.2, 560), (3.2, 0), (5.2, 0), (6.2, -560), (17.0, -560), (18.6, 560), (20, 560)]
LIFT_KEYS = [(0, 0), (13.5, 0), (15.0, 230), (16.0, 230), (17.0, 0), (20, 0)]


def pallet_y(t):
    if t < 15.0:
        return 0.0
    if t < 16.0:
        return 650.0 * smooth((t - 15.0) / 1.0)
    if t < 18.6:
        return 650.0 if t < 17.0 else -650.0
    if t < 20.0:
        return -650.0 + 650.0 * smooth((t - 18.6) / 1.4)
    return 0.0


def place_v8(t):
    t = t % CYCLE_S
    theta_deg = profile(t, THETA_KEYS)
    th = math.radians(theta_deg)
    feed_x = profile(t, FEED_KEYS)
    lift = profile(t, LIFT_KEYS)
    p_y = pallet_y(t)

    # vibration envelope (8.5-11.5 s) : rouleau circulaire exagéré pour la démo
    if t < 8.0:
        vib_env, motor_deg = 0.0, 0.0
    elif t < 11.5:
        u = (t - 8.0) / 3.5
        vib_env = min(smooth(u / 0.15), smooth((1 - u) / 0.15)) if u < 0.85 else smooth((1 - u) / 0.15)
        vib_env = max(0.0, min(1.0, vib_env))
        motor_deg = 4320.0 * smooth(u)
    else:
        vib_env, motor_deg = 0.0, 4320.0
    vx = 3.0 * vib_env * math.sin(math.radians(motor_deg))
    vz = 3.0 * vib_env * math.cos(math.radians(motor_deg))

    # --- groupes vibrants (table + moteur + palette + moule + béton) ---
    place(table_obj, vx, 0, 375 + vz)
    place(motor_obj, vx, 0, 266 + vz, axis=(1, 0, 0), deg=motor_deg)
    for (sx, sy, spr) in spring_objs:
        place(spr, sx + vx * 0.5, sy, 300 + vz * 0.5)
    place(pallet_obj, vx, p_y, 400 + vz)
    place(partition_obj, vx, 0, 425 + vz)
    place(mould_back, vx, 0, 425 + lift + vz)
    place(mould_front, vx, 0, 425 + lift + vz)
    for (cx, cy, core) in core_objs:
        place(core, cx + vx, cy, 425 + lift + vz)

    transfer = smooth((t - 3.2) / 2.0) if 3.2 <= t < 5.2 else (1.0 if t >= 5.2 else 0.0)
    for (bx, li, layer) in fill_layers:
        place(layer, bx + vx, 0, 425 + li * 67 + vz)
        set_vis(layer, transfer > 0.03 + li * 0.33 and t < 13.5)
    for blk in block_objs:
        by = p_y
        bx = -BLOCK_X if blk == block_objs[0] else BLOCK_X
        place(blk, bx + vx, by, 425 + vz)
        set_vis(blk, t >= 13.5)

    # --- boîte d'alimentation ---
    place(feedbox_obj, feed_x, 0, 640)
    place(feed_front_obj, feed_x, 0, 640)
    heap_z = 735.0 - 165.0 * transfer if t < 5.2 else 735.0
    place(heap_obj, feed_x, 0, heap_z)
    set_vis(heap_obj, t < 5.2 or t >= 18.2)
    paddle_deg = -(feed_x / 50.0) * 57.2958 + 720.0 * transfer
    place(paddle_obj, feed_x, 0, 720, axis=(1, 0, 0), deg=paddle_deg)
    wheel_deg = -(feed_x / 35.0) * 57.2958
    for (sx, sy, wh) in wheel_objs:
        place(wh, feed_x + sx, sy, 690, axis=(1, 0, 0), deg=wheel_deg)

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

    # --- barre de liaison + biellettes + levier + goupille + sandows ---
    top_z = V["Ltop"][1]
    place(top_bar, 0, 0, top_z + 78)
    for link, key, sgn in ((link_L, "Ltop", -1), (link_R, "Rtop", 1)):
        nx_ = V[key][0]
        tilt = math.degrees(math.atan2(sgn * 340.0 - nx_, 78.0)) if sgn > 0 else \
            math.degrees(math.atan2(-340.0 - nx_, 78.0))
        place(link, nx_, 0, top_z + 39, axis=(0, 1, 0), deg=-tilt if sgn < 0 else tilt)
    lever_dir = 20.0 + (theta_deg - 3.0) * (35.0 / 27.0)
    place(lever_obj, V["Rtop"][0], 0, V["Rtop"][1], axis=(0, 1, 0), deg=-lever_dir)
    locked = 10.0 <= t < 13.5
    place(lockpin_obj, V["Rtop"][0] + (0 if locked else 140), 0, V["Rtop"][1] + 55)
    place_between(sandow_L, (-420, -170, 800), (V["Ltop"][0], -60, top_z))
    place_between(sandow_R, (420, -170, 800), (V["Rtop"][0], -60, top_z))

    # --- malaxeur (tambour continuel, lent)
    spin = 90.0 * t if t < 6.0 else (540.0 if t < 14.0 else 540.0 + 90.0 * (t - 14.0))
    rot = App.Rotation(App.Vector(1, 0, 0), -35.0).multiply(App.Rotation(App.Vector(0, 0, 1), spin))
    drum_obj.Placement = App.Placement(App.Vector(-980, 0, 560), rot)

    # --- voyant de phase ---
    if t < 6.2:
        set_color(beacon_obj, (0.95, 0.55, 0.0))
    elif t < 13.5:
        set_color(beacon_obj, (0.92, 0.12, 0.08))
    else:
        set_color(beacon_obj, (0.15, 0.75, 0.25))


# ------------------------- main -------------------------

def main():
    place_v8(4.2)  # départ : transfert de matière en cours, bien visible
    doc.recompute()
    valid = sum(1 for o in objs if hasattr(o, "Shape") and not o.Shape.isNull() and o.Shape.isValid())
    print(f"AGGLO v8 rollback: {len(objs)} objets, {valid} valides")

    if not NO_EXPORT:
        Import.export(objs, STEP_OUT)
        print(f"=== EXPORT STEP AGGLO v8 TERMINE : {STEP_OUT} ===")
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

        state = {"t": 4.2}

        def step():
            try:
                state["t"] = (state["t"] + 0.035) % CYCLE_S
                place_v8(state["t"])
                doc.recompute()
                Gui.updateGui()
            except Exception as exc:
                App._agglo8_timer.stop()
                print("Arrêt animation agglo v8:", exc)

        if hasattr(App, "_agglo8_timer"):
            try:
                App._agglo8_timer.stop()
            except Exception:
                pass
        App._agglo8_step = step
        App._agglo8_timer = QtCore.QTimer(Gui.getMainWindow())
        App._agglo8_timer.timeout.connect(App._agglo8_step)
        App._agglo8_timer.start(35)
        print("SIMULATION AGGLO v8 ROLLBACK ORIGAMI DEMARREE !")


main()
