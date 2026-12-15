"""Presse à parpaings v10 ULTRA SIMPLE - animée FreeCAD.

Trois mouvements seulement, construisibles par un chaudronnier gabonais :
  1. le grand levier (pivot arrière haut) tire une liaison télescopique qui
     pousse le plateau guidé entre 2 barres -> pressage vertical
  2. la table vibrante (moteur Italvibras MVSI 15/400-S02, cotes réelles)
     suspendue sur 4 ressorts vibre pendant le pressage
  3. le moule (avec les noyaux) se soulève à la main pour démouler,
     le bloc reste sur la palette qui sort sur rails

Le malaxeur local bascule et verse le béton directement dans le moule.
Aucune boîte d'alimentation, aucun engrenage, aucune courroie de transmission,
aucun volant, aucune dalle. Produit : parpaing creux 400x150x200 (voir
configs/machine.yaml -> agglo_gabon, inserts 10/15/20 prévus en v10.1).

GUI :    & "C:\\Program Files\\FreeCAD 26.3\\bin\\freecad.exe" 09_Press_Agglo_UltraSimple_v10_FreeCAD.py
Headless:& "C:\\Program Files\\FreeCAD 26.3\\bin\\FreeCADCmd.exe" 09_Press_Agglo_UltraSimple_v10_FreeCAD.py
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
    os.path.join(PROJECT_ROOT, "exports", "Press_Agglo_UltraSimple_v10.step"),
)
NO_EXPORT = os.environ.get("PRESS_AGGLO_NO_EXPORT", "0").strip().lower() in ("1", "true", "yes", "on")
ANIMATE = os.environ.get("PRESS_AGGLO_ANIMATE", "1").strip().lower() not in ("0", "false", "no", "off")
os.makedirs(os.path.dirname(STEP_OUT), exist_ok=True)

CYCLE_S = 18.0
CORE_XS = (-125.0, 0.0, 125.0)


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


doc_name = "Press_Agglo_UltraSimple_v10"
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


# ------------------------- bâti simple (4 montants, aucun système caché) -------------------------
F = []
for sx in (-260, 260):
    for sy in (-230, 230):
        F.append(B(110, 110, 20, sx - 55, sy - 55, 0))
        F.append(B(50, 50, 1020, sx - 25, sy - 25, 0))
for sy in (-230, 230):
    F.append(B(570, 40, 40, -285, sy - 20, 200))
    F.append(B(570, 40, 60, -285, sy - 20, 980))
for sx in (-260, 260):
    F.append(B(40, 510, 40, sx - 20, -255, 200))
    F.append(B(40, 510, 60, sx - 20, -255, 980))
    F.append(C(18, 800, sx, 0, 240))  # barres de guidage du plateau
# traverses basses pour les ressorts de table
for sy in (-180, 180):
    F.append(B(600, 40, 24, -300, sy - 20, 200))
for sx in (-280, 280):
    for sy in (-180, 180):
        F.append(B(110, 110, 18, sx - 55, sy - 55, 224))
# rails de sortie palette (avant/arrière) + pieds
for sx in (-180, 180):
    F.append(B(30, 1500, 25, sx - 15, -750, 315))
    for sy in (-700, 700):
        F.append(B(36, 36, 315, sx - 18, sy - 18, 0))
# tunnels palettes
for cy in (610, -610):
    F.append(B(660, 280, 15, -330, cy - 140, 575))
    for sx in (-322, 322):
        F.append(B(16, 280, 235, sx, cy - 140, 340))
# supports du pivot du grand levier (haut arrière)
for sx in (-240, 240):
    F.append(B(54, 95, 175, sx - 27, -347, 990))
F.append(C(28, 560, -280, -230, 1020, 1, 0, 0))
frame_obj = add_part("Bati", Part.makeCompound(F), color=(0.16, 0.19, 0.23))
floor_obj = add_part("Sol_Atelier", B(2400, 1800, 25, -1200, -900, -25), color=(0.32, 0.32, 0.33))
guard_L = add_part("Garde_Gauche", B(8, 460, 500, -292, -230, 420), color=(0.7, 0.85, 0.9), transp=78)
guard_R = add_part("Garde_Droite_Arriere", B(8, 230, 500, 284, -230, 420), color=(0.7, 0.85, 0.9), transp=78)

# ------------------------- table vibrante + moteur MVSI 15/400 -------------------------
TB = [B(700, 520, 20, -350, -260, 0),
      B(700, 24, 55, -350, -272, -55), B(700, 24, 55, -350, 248, -55),
      B(20, 240, 14, 350, -120, -138),
      C(30, 34, -260, 0, -10), C(30, 34, 260, 0, -10),
      C(38, 34, -260, -230, -10), C(38, 34, -260, 230, -10),
      C(38, 34, 260, -230, -10), C(38, 34, 260, 230, -10)]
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

# ------------------------- palette, moule (soulèvement manuel), noyaux, blocs -------------------------
pal_parts = []
for yy in (-190, -95, 0, 95, 190):
    pal_parts.append(B(360, 44, 17, -180, yy - 22, 8))
for xx in (-130, 0, 130):
    pal_parts.append(B(52, 440, 8, xx - 26, -220, 0))
pallet_obj = add_part("Palette", fuse(pal_parts), pos=(0, 0, 340), color=(0.72, 0.55, 0.32))

MB = [B(430, 10, 215, -215, -210, 0),
      B(10, 400, 215, -215, -200, 0), B(10, 400, 215, 205, -200, 0),
      B(460, 26, 20, -230, -212, 215)]
for sx in (-215, 215):
    for sy in (-205, 205):
        MB.append(B(34, 34, 240, sx - 17, sy - 17, 0))
for sgn in (1, -1):  # bras vers les montants + manchons coulissants
    for sy in (-230, 230):
        MB.append(B(90, 28, 24, sgn * 215 - (90 if sgn < 0 else 0), sy - 14, 190))
        MB.append(C(28, 95, sgn * 260, sy, 165))
    MB.append(B(30, 490, 26, sgn * 260 - 15, -245, 218))
MB.append(B(560, 30, 30, -280, -245, 218))
MB.append(C(17, 430, -215, 252, 222, 1, 0, 0))
mould_obj = add_part("Moule_QuatreParois", fuse(MB), pos=(0, 0, 365), color=(0.25, 0.42, 0.62))
mould_front = add_part("Moule_Front_Transparent", B(430, 10, 215, -215, 200, 0),
                       pos=(0, 0, 365), color=(0.55, 0.75, 0.95), transp=68)

core_shape = fuse([B(85, 95, 205, -42.5, -47.5, 0), B(105, 110, 12, -52.5, -55, 198)])
core_objs = []
for xc in CORE_XS:
    core_objs.append((xc, add_part(f"Noyau_{int(xc)}", core_shape, pos=(xc, 0, 365), color=(0.35, 0.38, 0.42))))

fill_layers = []
for li in range(3):
    fill_layers.append(add_part(f"Beton_Couche{li+1}", B(394, 144, 67, -197, -72, 0),
                                pos=(0, 0, 365 + li * 67), color=(0.48, 0.45, 0.40)))

block_shape = B(400, 150, 200, -200, -75, 0)
for xc in CORE_XS:
    block_shape = block_shape.cut(B(85, 95, 230, xc - 42.5, -47.5, -15))
block_obj = add_part("Agglo_Fini_15cm", block_shape, pos=(0, 0, 365), color=(0.78, 0.78, 0.76))

# ------------------------- plateau presseur (grille autour des noyaux) + guides -------------------------
PL = [B(390, 26, 25, -195, 47, 0), B(390, 26, 25, -195, -73, 0),
      B(40, 120, 25, -82.5, -60, 0), B(40, 120, 25, 42.5, -60, 0),
      B(90, 30, 30, -285, -15, 25), B(90, 30, 30, 195, -15, 25),
      C(27, 80, -260, 0, 20), C(27, 80, 260, 0, 20),
      B(70, 70, 80, -35, -35, 40)]
platen_obj = add_part("Plateau_Presseur", fuse(PL), pos=(0, 0, 790), color=(0.32, 0.36, 0.42))

# grand levier opérateur + liaison télescopique vers le plateau
lever_shape = fuse([B(36, 700, 44, -198, 0, -22), B(36, 700, 44, 162, 0, -22),
                    C(17, 460, -230, 700, 0, 1, 0, 0),
                    C(30, 520, -260, 0, 0, 1, 0, 0),
                    B(200, 150, 70, -100, -180, -35),
                    B(60, 44, 54, -30, 180, -52)])
lever_obj = add_part("Grand_Levier_Operateur", lever_shape, pos=(0, -230, 1020), color=(0.85, 0.42, 0.10))
link_barrel = add_part("Liaison_Fourreau", C(24, 190, 0, 0, -95), color=(0.30, 0.34, 0.42))
link_rod = add_part("Liaison_Tige", C(15, 190, 0, 0, -95), color=(0.72, 0.74, 0.78))

beacon_obj = add_part("Voyant_Phase", C(19, 34, 0, 0, 0), pos=(-260, 230, 1052), color=(0.95, 0.55, 0.0))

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


# ------------------------- kinematics (cycle 18 s, étapes nettes) -------------------------
#  0.0-2.0  malaxage (tambour incliné, tourne)
#  2.0-3.0  le tambour bascule vers le moule
#  3.0-4.5  VERSEMENT : flux visible, les 3 couches apparaissent dans le moule
#  4.5-5.5  tambour revient en malaxage
#  5.5-7.0  descente du plateau (levier tiré)
#  7.0-10.0 pressage + vibration de la table
# 10.0-11.0 maintien, vibration arrêtée
# 11.0-12.0 plateau remonte (levier relâché)
# 12.0-13.5 levage du moule (démoulage, noyaux restent dans le bloc)
# 13.5-14.5 palette + bloc sortent par l'avant
# 14.5-15.5 moule redescend ; palette vide entre par l'arrière (15.5-17.0)
# 17.0-18   pause, malaxage de la fournée suivante
HEAD_KEYS = [(0, 790), (5.5, 790), (7.0, 600), (9.0, 565), (10.0, 565), (11.0, 790), (18, 790)]
LIFT_KEYS = [(0, 0), (12.0, 0), (13.5, 230), (14.5, 230), (15.5, 0), (18, 0)]
MIX_CENTRE = (0.0, -650.0, 820.0)


def pallet_y(t):
    if t < 13.5:
        return 0.0
    if t < 14.5:
        return 650.0 * smooth((t - 13.5) / 1.0)
    if t < 15.5:
        return 650.0
    if t < 17.0:
        return -650.0 + 650.0 * smooth((t - 15.5) / 1.5)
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


def place_v10(t):
    t = t % CYCLE_S
    head_bottom = profile(t, HEAD_KEYS)
    lift = profile(t, LIFT_KEYS)
    p_y = pallet_y(t)

    # vibration de la table (7.0-10.0 s)
    if t < 7.0:
        vib_env, motor_deg = 0.0, 0.0
    elif t < 10.0:
        u = (t - 7.0) / 3.0
        vib_env = max(0.0, min(1.0, min(smooth(u / 0.15), smooth((1 - u) / 0.15))))
        motor_deg = 4320.0 * smooth(u)
    else:
        vib_env, motor_deg = 0.0, 4320.0
    vx = 3.0 * vib_env * math.sin(math.radians(motor_deg))
    vz = 3.0 * vib_env * math.cos(math.radians(motor_deg))

    # --- table vibrante, moteur, ressorts, palette, moule, noyaux, béton ---
    place(table_obj, vx, 0, 320 + vz)
    place(motor_obj, 430 + vx, 0, 300 + vz, axis=(1, 0, 0), deg=motor_deg)
    for (sx, sy, spr) in spring_objs:
        place(spr, sx + vx * 0.5, sy, 242 + vz * 0.5)
    place(pallet_obj, vx, p_y, 340 + vz)
    place(mould_obj, vx, 0, 365 + lift + vz)
    place(mould_front, vx, 0, 365 + lift + vz)
    for (cx, core) in core_objs:
        place(core, cx + vx, 0, 365 + vz)
    pour = smooth((t - 3.0) / 1.5) if 3.0 <= t < 4.5 else (1.0 if t >= 4.5 else 0.0)
    for i, layer in enumerate(fill_layers):
        place(layer, vx, 0, 365 + i * 67 + vz)
        set_vis(layer, pour > 0.03 + i * 0.33 and t < 12.0)
    place(block_obj, vx, p_y, 365 + vz)
    set_vis(block_obj, t >= 12.0)

    # --- plateau presseur guidé + grand levier ---
    place(platen_obj, 0, 0, head_bottom)
    psi = (790.0 - head_bottom) / 225.0 * 30.0
    place(lever_obj, 0, -230, 1020, axis=(1, 0, 0), deg=-psi)
    psr = math.radians(psi)
    lever_pt = (0.0, -230.0 + 200.0 * math.cos(psr), 1020.0 - 200.0 * math.sin(psr))
    lug_pt = (0.0, 0.0, head_bottom + 130.0)
    mid = ((lug_pt[0] + lever_pt[0]) / 2, (lug_pt[1] + lever_pt[1]) / 2, (lug_pt[2] + lever_pt[2]) / 2)
    place_between(link_barrel, lug_pt, mid)
    place_between(link_rod, mid, lever_pt)

    # --- malaxeur : inclinaison + rotation, flux pendant le versement ---
    tilt = mixer_tilt(t)
    spin = mixer_spin(t)
    rot = App.Rotation(App.Vector(1, 0, 0), tilt).multiply(App.Rotation(App.Vector(0, 0, 1), spin))
    drum_obj.Placement = App.Placement(App.Vector(*MIX_CENTRE), rot)
    tr = math.radians(tilt)
    mouth = (0.0, MIX_CENTRE[1] - 390.0 * math.sin(tr), MIX_CENTRE[2] + 390.0 * math.cos(tr))
    place_between(stream_obj, mouth, (0.0, -60.0, 570.0))
    set_vis(stream_obj, 3.0 <= t < 4.5)

    # --- voyant de phase ---
    if t < 5.5:
        set_color(beacon_obj, (0.95, 0.55, 0.0))
    elif t < 12.0:
        set_color(beacon_obj, (0.92, 0.12, 0.08))
    else:
        set_color(beacon_obj, (0.15, 0.75, 0.25))


# ------------------------- main -------------------------

def main():
    place_v10(3.6)  # départ : versement du malaxeur en cours, bien visible
    doc.recompute()
    valid = sum(1 for o in objs if hasattr(o, "Shape") and not o.Shape.isNull() and o.Shape.isValid())
    print(f"AGGLO v10 ultra simple: {len(objs)} objets, {valid} valides")

    if not NO_EXPORT:
        Import.export(objs, STEP_OUT)
        print(f"=== EXPORT STEP AGGLO v10 TERMINE : {STEP_OUT} ===")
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
                place_v10(state["t"])
                doc.recompute()
                Gui.updateGui()
            except Exception as exc:
                App._agglo10_timer.stop()
                print("Arrêt animation agglo v10:", exc)

        if hasattr(App, "_agglo10_timer"):
            try:
                App._agglo10_timer.stop()
            except Exception:
                pass
        App._agglo10_step = step
        App._agglo10_timer = QtCore.QTimer(Gui.getMainWindow())
        App._agglo10_timer.timeout.connect(App._agglo10_step)
        App._agglo10_timer.start(35)
        print("SIMULATION AGGLO v10 ULTRA SIMPLE DEMARREE !")


main()
