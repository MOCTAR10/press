"""Presse à parpaings ORIGAMI v11 (rollback v6 épuré) - animée FreeCAD.

Base : la presse v6.9 d'origine (losanges origami + pistons + cassette),
simplifiée au maximum pour la production locale gabonaise :
  - les 2 losanges (facettes plates boulonnées, 160 mm, comme en v6.9)
    sont synchronisés par une barre reliant leurs nœuds supérieurs
  - 1 grand levier fourche tiré par l'opérateur pousse le nœud haut droit
  - les pistons serrent le parpaing creux 400x150x200 des deux côtés
    (double action, comme la brique ARS d'origine entre ses pistons)
  - cassette adaptée : parois avant/arrière à évents, noyaux creux sur pont
    levé au démoulage, palette qui sort par l'avant sur rails
  - table vibrante suspendue (ressorts) + moteur Italvibras MVSI 15/400-S02
    aux cotes réelles, boulonné sur le côté : module optionnel
  - remplissage manuel à la brouette/seau, en 3 couches visibles
Aucun engrenage, aucun volant, aucune courroie, aucune boîte d'alimentation,
aucune dalle. Cycle animé 20 s.

GUI :    & "C:\\Program Files\\FreeCAD 26.3\\bin\\freecad.exe" 12_Press_Agglo_Origami_v11_FreeCAD.py
Headless:& "C:\\Program Files\\FreeCAD 26.3\\bin\\FreeCADCmd.exe" 12_Press_Agglo_Origami_v11_FreeCAD.py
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
SUP_X = 392.0
MID_Z = 465.0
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


# ------------------------- bâti -------------------------
F = []
for sx in (-640, 640):
    for sy in (-280, 280):
        F.append(B(110, 110, 20, sx - 55, sy - 55, 0))
        F.append(B(50, 50, 1020, sx - 25, sy - 25, 0))
for sy in (-280, 280):
    F.append(B(1330, 40, 40, -665, sy - 20, 200))
    F.append(B(1330, 40, 60, -665, sy - 20, 980))
for sx in (-640, 640):
    F.append(B(40, 600, 40, sx - 20, -300, 200))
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
# traverses basses + sièges de ressorts
for sy in (-180, 180):
    F.append(B(600, 40, 24, -300, sy - 20, 200))
for sx in (-280, 280):
    for sy in (-180, 180):
        F.append(B(110, 110, 18, sx - 55, sy - 55, 224))
# rails palette avant (sortie) + pieds
for sx in (-180, 180):
    F.append(B(30, 1100, 25, sx - 15, -200, 315))
    F.append(B(36, 36, 315, sx - 18, 682, 0))
# tunnel avant (masque le retour de palette vide)
F.append(B(660, 280, 15, -330, 475, 640))
for sx in (-322, 322):
    F.append(B(16, 280, 300, sx, 475, 340))
# bras des manchons guides du moule (depuis les montants, z=800)
for sx in (-300, 300):
    for sy in (-260, 260):
        F.append(B(180, 30, 30, min(sx - 180, sx) if sx < 0 else sx - 180, sy - 15, 800))
        F.append(C(21, 70, sx, sy, 820))
# ancrages sandows (bras hauts depuis les montants)
for sx in (-500, 500):
    for sy in (-120, 120):
        F.append(B(30, 190, 30, sx - 15, (sy - 95) if sy > 0 else (sy - 95), 745))
frame_obj = add_part("Bati", Part.makeCompound(F), color=(0.16, 0.19, 0.23))
floor_obj = add_part("Sol_Atelier", B(2600, 1900, 25, -1300, -950, -25), color=(0.32, 0.32, 0.33))
guard_L = add_part("Garde_Gauche", B(8, 560, 500, -678, -280, 420), color=(0.7, 0.85, 0.9), transp=78)

# ------------------------- table vibrante + MVSI -------------------------
TB = [B(700, 520, 20, -350, -260, 0),
      B(700, 24, 55, -350, -272, -55), B(700, 24, 55, -350, 248, -55),
      B(180, 240, 14, 350, -120, -138)]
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

# ------------------------- palette, moule, noyaux, béton, bloc -------------------------
pal_parts = []
for yy in (-190, -95, 0, 95, 190):
    pal_parts.append(B(360, 44, 17, -180, yy - 22, 8))
for xx in (-130, 0, 130):
    pal_parts.append(B(52, 440, 8, xx - 26, -220, 0))
pallet_obj = add_part("Palette", fuse(pal_parts), pos=(0, 0, 340), color=(0.72, 0.55, 0.32))

MB = [B(340, 10, 215, -170, -210, 0),
      B(460, 26, 20, -230, -212, 215),
      B(34, 34, 240, -202, -222, 0), B(34, 34, 240, 168, -222, 0),
      B(30, 440, 20, -200, -220, 0), B(30, 440, 20, 170, -220, 0),
      B(30, 440, 16, -15, -220, 200)]
for sx in (-300, 300):
    for sy in (-260, 260):
        MB.append(B(130, 28, 26, min(sx - 130, sx) if sx < 0 else sx - 130, sy - 14, 190))
        MB.append(C(12, 430, sx, sy, 210))
MB.append(B(560, 30, 30, -280, -275, 218))
MB.append(C(17, 430, -215, 252, 222, 1, 0, 0))
mould_back = add_part("Moule_Arriere_Et_Pont_Noyaux", fuse(MB), pos=(0, 0, 365), color=(0.25, 0.42, 0.62))
mould_front = add_part("Moule_Front_Transparent",
                       fuse([B(340, 10, 215, -170, 200, 0), B(460, 26, 20, -230, 186, 215),
                             B(34, 34, 240, -202, 188, 0), B(34, 34, 240, 168, 188, 0)]),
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

# ------------------------- losanges origami (un plan) + pistons + levier -------------------------
def facet_shape():
    s = fuse([B(160, 14, 56, 0, -7, -28),
              C(30, 14, 0, -7, 0, 0, 1, 0), C(30, 14, 160, -7, 0, 0, 1, 0)])
    s = s.cut(C(12.5, 30, 0, -15, 0, 0, 1, 0)).cut(C(12.5, 30, 160, -15, 0, 0, 1, 0))
    return s.cut(B(64, 26, 18, 48, -13, -9))


facet = facet_shape()
facet_objs = []
for side in ("L", "R"):
    for seg in (("sup", "top"), ("top", "in"), ("sup", "bot"), ("bot", "in")):
        facet_objs.append((side, seg, add_part(f"Facette_{side}_{seg[0]}{seg[1]}", facet, color=(0.92, 0.62, 0.12))))

pin_shape = C(12, 230, 0, -115, 0, 0, 1, 0)
pin_objs = {}
for key in ("Lsup", "Rsup", "Ltop", "Rtop", "Lbot", "Rbot", "Lin", "Rin"):
    pin_objs[key] = add_part(f"Axe_{key}", pin_shape, color=(0.55, 0.58, 0.62))

def piston_shape(sgn):
    if sgn > 0:
        parts = [B(40, 420, 230, 2, -210, -115), B(120, 34, 54, -30, -150, -27),
                 B(120, 34, 54, -30, 116, -27), C(26, 70, 0, -35, 0, 0, 1, 0),
                 C(14, 340, 42, -150, 0, 1, 0, 0), C(14, 340, 42, 150, 0, 1, 0, 0)]
    else:
        parts = [B(40, 420, 230, -42, -210, -115), B(120, 34, 54, -90, -150, -27),
                 B(120, 34, 54, -90, 116, -27), C(26, 70, 0, -35, 0, 0, 1, 0),
                 C(14, 340, -382, -150, 0, 1, 0, 0), C(14, 340, -382, 150, 0, 1, 0, 0)]
    return fuse(parts)


piston_L = add_part("Piston_Gauche", piston_shape(-1), color=(0.18, 0.55, 0.90))
piston_R = add_part("Piston_Droit", piston_shape(1), color=(0.15, 0.45, 0.78))

top_bar = add_part("Barre_Noeuds_Hauts", B(520, 36, 36, -260, -18, -18), color=(0.85, 0.42, 0.10))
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

beacon_obj = add_part("Voyant_Phase", C(19, 34, 0, 0, 0), pos=(-640, 280, 1052), color=(0.95, 0.55, 0.0))

# ------------------------- brouette + seau (remplissage manuel) -------------------------
BR = [B(700, 420, 160, -350, -210, 180),
      B(700, 30, 200, -350, -210, 180), B(700, 30, 200, -350, 180, 180),
      B(30, 420, 200, -350, -210, 180), B(30, 420, 200, 320, -210, 180),
      C(85, 40, 380, -20, 85, 0, 1, 0),
      B(500, 34, 30, -650, -160, 300), B(500, 34, 30, -650, 126, 300),
      B(34, 34, 200, -320, -180, 0), B(34, 34, 200, -320, 146, 0)]
brouette_obj = add_part("Brouette", fuse(BR), pos=(-450, 350, 0), color=(0.85, 0.42, 0.10))
heap_brouette = add_part("Beton_Dans_Brouette",
                         Part.makeCone(150, 230, 150, App.Vector(0, 0, 0), App.Vector(0, 0, 1)),
                         pos=(-450, 350, 330), color=(0.55, 0.50, 0.42))
bucket_obj = add_part("Seau_Operateur",
                      fuse([Part.makeCone(72, 98, 240, App.Vector(0, 0, 0), App.Vector(0, 0, 1)),
                            Part.makeTorus(98, 9, App.Vector(0, 0, 242), App.Vector(0, 0, 1))]),
                      pos=(-420, 350, 520), color=(0.25, 0.42, 0.62))


# ------------------------- kinematics (cycle 20 s) -------------------------
THETA_KEYS = [(0, 30), (7.5, 30), (10.5, 3), (11.5, 3), (12.5, 30), (20, 30)]
LIFT_KEYS = [(0, 0), (12.5, 0), (14.0, 230), (15.0, 230), (16.0, 0), (20, 0)]
BUCKET_KEYS = [
    (0.0, -420, 350, 520), (1.5, -420, 350, 520),
    (2.2, 0, 180, 820), (2.8, 0, 60, 710), (3.6, -420, 350, 520),
    (4.4, 0, 180, 820), (5.2, 0, 60, 710), (6.0, -420, 350, 520),
    (6.8, 0, 180, 820), (7.5, 0, 60, 710), (8.3, -420, 350, 520), (20, -420, 350, 520),
]


def pallet_y(t):
    if t < 14.0:
        return 0.0
    if t < 15.0:
        return 650.0 * smooth((t - 14.0) / 1.0)
    if t < 16.0:
        return 650.0
    if t < 17.5:
        return 650.0 * (1.0 - smooth((t - 16.0) / 1.5))
    return 0.0


def bucket_pos(t):
    for (t0, x0, y0, z0), (t1, x1, y1, z1) in zip(BUCKET_KEYS, BUCKET_KEYS[1:]):
        if t <= t1:
            u = smooth((t - t0) / (t1 - t0)) if t1 > t0 else 0.0
            return (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, z0 + (z1 - z0) * u)
    return BUCKET_KEYS[-1][1:]


def volume_overlap(a, b):
    try:
        return float(a.Shape.common(b.Shape).Volume)
    except Exception:
        return -1.0


def place_v11(t):
    t = t % CYCLE_S
    theta_deg = profile(t, THETA_KEYS)
    th = math.radians(theta_deg)
    lift = profile(t, LIFT_KEYS)
    p_y = pallet_y(t)

    # vibration (9.0-10.8 s, pendant le serrage final)
    if t < 8.5:
        vib_env, motor_deg = 0.0, 0.0
    elif t < 10.8:
        u = (t - 8.5) / 2.3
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
    pour = smooth((t - 2.8) / 4.4) if t >= 2.8 else 0.0
    for i, layer in enumerate(fill_layers):
        place(layer, vx, 0, 365 + i * 67 + vz)
        set_vis(layer, pour > 0.03 + i * 0.33 and t < 12.5)
    place(block_obj, vx, p_y, 365 + vz)
    set_vis(block_obj, 12.5 <= t < 15.5)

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
    for (side, seg, obj) in facet_objs:
        p1 = V[side + seg[0]]
        p2 = V[side + seg[1]]
        ang = -math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0]))
        place(obj, p1[0], 0, p1[1], axis=(0, 1, 0), deg=ang)
    for key, pin in pin_objs.items():
        place(pin, V[key][0], 0, V[key][1])

    # --- pistons, barre de liaison, biellettes, levier, goupille, sandows ---
    place(piston_L, V["Lin"][0], 0, MID_Z)
    place(piston_R, V["Rin"][0], 0, MID_Z)
    top_z = V["Ltop"][1]
    place(top_bar, 0, 0, top_z + 72)
    for link, key, sgn in ((link_L, "Ltop", -1), (link_R, "Rtop", 1)):
        nx_ = V[key][0]
        dx = (sgn * 260.0) - nx_
        tilt = math.degrees(math.atan2(dx, 72.0))
        place(link, (nx_ + sgn * 260.0) / 2, 0, top_z + 36, axis=(0, 1, 0), deg=tilt)
    lever_dir = 18.0 + (theta_deg - 3.0) * (37.0 / 27.0)
    place(lever_obj, V["Rtop"][0], 0, V["Rtop"][1], axis=(0, 1, 0), deg=-lever_dir)
    locked = theta_deg < 5.0
    place(lockpin_obj, V["Rin"][0] + 150 + (0 if locked else 130), 150, MID_Z)
    for (sgn, yy, snd) in sandows:
        place_between(snd, (sgn * 500.0, yy * 1.5, 760.0),
                      (V["Ltop" if sgn < 0 else "Rtop"][0], yy * 0.46, top_z))

    # --- seau de remplissage ---
    bx, by, bz = bucket_pos(t)
    place(bucket_obj, bx, by, bz)

    # --- voyant de phase ---
    if t < 7.5:
        set_color(beacon_obj, (0.95, 0.55, 0.0))
    elif t < 12.5:
        set_color(beacon_obj, (0.92, 0.12, 0.08))
    else:
        set_color(beacon_obj, (0.15, 0.75, 0.25))


# ------------------------- main -------------------------

def main():
    place_v11(3.2)  # départ : première pelletée en cours
    doc.recompute()
    valid = sum(1 for o in objs if hasattr(o, "Shape") and not o.Shape.isNull() and o.Shape.isValid())
    print(f"AGGLO v11 origami: {len(objs)} objets, {valid} valides")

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
        state = {"t": 3.2}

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
        print("SIMULATION AGGLO v11 ORIGAMI DEMARREE !")


main()
