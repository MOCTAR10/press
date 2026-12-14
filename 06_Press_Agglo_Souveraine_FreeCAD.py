"""Presse a parpaings (agglos) souveraine v7 - version animée FreeCAD.

Cycle mécanique complet, entraîné par la pédale actuelle :
  pédale (plateforme oscillante) -> bielle -> volant rapide
  -> réductions par courroie -> arbre à cames lent (1 tour = 1 bloc)
  -> boîte d'alimentation à palettes qui remplit en remuant
  -> tête de pressage à genouillère qui malaxe (va-et-vient horizontal
     sur excentrique réglable) puis presse à 5-7 tonnes
  -> levage du moule (démoulage), palette évacuée sur rails.

Produit : parpaing creux 400 x 150 x 200 mm (configurable 100/150/200).
Aucune vibration électrique, aucun engrenage taillé : fer plat, boulons,
courroies standard, chaîne vélo pour les palettes.

Lancer en GUI (animation) :
    & "C:\\Program Files\\FreeCAD 26.3\\bin\\freecad.exe" 06_Press_Agglo_Souveraine_FreeCAD.py
Lancer en headless (validation + export) :
    $env:PRESS_AGGLO_NO_EXPORT='1'; & "C:\\Program Files\\FreeCAD 26.3\\bin\\FreeCADCmd.exe" 06_Press_Agglo_Souveraine_FreeCAD.py

Variables d'environnement :
  PRESS_PROJECT_ROOT (défaut C:\\dev\\press)
  PRESS_AGGLO_STEP_OUT, PRESS_AGGLO_NO_EXPORT=1 pour sauter les exports.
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
    os.path.join(PROJECT_ROOT, "exports", "Press_Agglo_Souveraine_v7.step"),
)
NO_EXPORT = os.environ.get("PRESS_AGGLO_NO_EXPORT", "0").strip().lower() in ("1", "true", "yes", "on")
ANIMATE = os.environ.get("PRESS_AGGLO_ANIMATE", "1").strip().lower() not in ("0", "false", "no", "off")
os.makedirs(os.path.dirname(STEP_OUT), exist_ok=True)

CYCLE_S = 16.0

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


doc_name = "Press_Agglo_Souveraine_v7"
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
# rails de la boîte d'alimentation (X) + supports aux extrémités
for sy in (-210, 210):
    y0 = sy - 12
    P.append(B(1420, 24, 24, -710, y0, 631))
    for sx in (-660, 660):
        P.append(B(34, 34, 655, sx - 17, sy - 17, 0))
        P.append(B(90, 90, 20, sx - 45, sy - 45, 0))
# trémie fixe au-dessus de la pose d'attente de la boîte (x=+560)
for sy in (-210, 210):
    P.append(B(280, 30, 30, 450, sy - 15, 1015))
for sy in (-105, 105):
    P.append(B(330, 12, 210, 395, sy - 6, 830))
for sx in (395, 715):
    P.append(B(12, 210, 210, sx, -105, 830))
for bx in (405, 500, 595, 690):
    P.append(B(22, 210, 16, bx, -105, 820))
# tunnels palettes avant/arrière (masquent le changement de palette)
for sgn, cy in ((1, 610), (-1, -610)):
    P.append(B(660, 270, 16, -330, cy - 135, 498))
    for sx in (-322, 322):
        P.append(B(16, 270, 112, sx, cy - 135, 400))
# supports d'axe de pédale
for sx in (-300, 300):
    P.append(B(80, 80, 182, sx - 40, 390, 0))
    P.append(C(30, 86, sx - 43, 430, 180, 1, 0, 0))
# paliers d'arbres (rapide / intermédiaire / lent) côté arrière
for sx in (-300, 300):
    P.append(B(44, 44, 240, sx - 22, -272, 850))
    P.append(C(34, 46, sx - 23, -250, 910, 1, 0, 0))
for sx in (-460, 460):
    P.append(B(36, 110, 36, sx - 18, -300, 640))
    P.append(C(30, 40, sx - 20, -250, 670, 1, 0, 0))
for sx in (-300, 300):
    P.append(B(36, 100, 280, sx - 18, -300, 400))
    P.append(B(36, 90, 30, sx - 18, -295, 675))
    P.append(C(30, 40, sx - 20, -250, 430, 1, 0, 0))
# guides des suiveurs de came
for cx in (-250, 0, 250):
    P.append(B(54, 54, 84, cx - 27, -277, 1000))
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

# ------------------------- feed box -------------------------
FB = []
FB.append(B(460, 12, 150, -230, -101, 0))  # panneau arrière (l'avant est transparent, séparé)
for sgn in (1, -1):
    FB.append(B(12, 202, 150, sgn * 224 - 6, -101, 0))
FB.append(B(484, 26, 18, -242, -117, 150))
for sx in (-190, 190):
    for sgn in (1, -1):
        yb = 101 if sgn > 0 else -211
        FB.append(B(30, 110, 34, sx - 15, yb, 38))
for sy in (-95, 95):
    FB.append(B(36, 20, 44, -18, sy - 10, 58))
feedbox_obj = add_part("Boite_Alimentation", fuse(FB), pos=(560, 0, 640), color=(0.92, 0.68, 0.12))
# panneau avant de la boîte transparent : on voit le béton et les palettes dedans
feed_front = fuse([B(460, 12, 150, -230, 89, 0), B(484, 26, 18, -242, 91, 150),
                   B(30, 110, 34, -205, 101, 38), B(30, 110, 34, 175, 101, 38)])
feed_front_obj = add_part("Boite_Front_Transparent", feed_front, pos=(560, 0, 640),
                          color=(0.95, 0.82, 0.45), transp=55)

heap_obj = add_part("Beton_DansBoite", B(400, 160, 55, -200, -80, 0), pos=(560, 0, 735), color=(0.50, 0.47, 0.43))

# arbre à palettes (remue le béton pendant la translation)
shaft_parts = [C(14, 190, 0, -95, 0, 0, 1, 0)]
plate = B(8, 34, 72, -4, -17, 0)
for k in range(3):
    p = rot_copy(plate, (0, 1, 0), k * 120.0)
    for yy in (-62, 0, 62):
        shaft_parts.append(moved(p, 0, yy, 0))
paddle_obj = add_part("Arbre_Palettes_Racleur", fuse(shaft_parts), pos=(560, 0, 720), color=(0.55, 0.58, 0.62))

wheel_shape = fuse([C(35, 20, 0, -10, 0, 0, 1, 0),
                    B(58, 22, 12, -29, -11, -6),
                    C(11, 30, 0, -15, 0, 0, 1, 0)])
wheel_objs = []
for sx in (-190, 190):
    for sy in (-210, 210):
        wheel_objs.append(add_part(f"Roue_Boite_{sx}_{sy}", wheel_shape,
                                   pos=(560 + sx, sy, 690), color=(0.20, 0.20, 0.22)))

# ------------------------- press head + kneading -------------------------
CH = [B(780, 320, 70, -390, -160, 70),
      B(54, 540, 50, -367, -270, 85), B(54, 540, 50, 313, -270, 85),
      B(190, 92, 104, -95, 168, 108),
      B(12, 16, 32, -6, 116, 44),
      C(12, 34, 0, 252, 150, 0, 1, 0)]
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
slot_arm = B(120, 190, 64, -60, 95, 119).cut(B(80, 116, 54, -40, 190, 123))
PL.append(slot_arm)
platen_obj = add_part("Plateau_Malaxeur", fuse(PL), pos=(0, 0, 850), color=(0.32, 0.36, 0.42))

disc_shape = fuse([C(38, 22, 0, -11, 0, 0, 1, 0),
                   C(11, 36, 0, -18, 0, 0, 1, 0),
                   C(8, 72, 0, -20, 20, 0, 1, 0)])
disc_obj = add_part("Disque_Excentrique_Malaxage", disc_shape, pos=(0, 270, 1000), color=(0.85, 0.62, 0.10))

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

# repère rouge sur le plateau + voyant de phase (lisibilité de l'animation)
knead_marker = add_part("Repere_Malaxage_Rouge", B(36, 12, 22, -18, -6, 0), color=(0.95, 0.12, 0.10))
beacon_obj = add_part("Voyant_Phase", C(19, 34, 0, 0, 0), pos=(-460, 300, 1162), color=(0.95, 0.55, 0.0))

# ------------------------- shafts, pulleys, flywheel, cams -------------------------

def shaft_shape(length, r=18):
    return fuse([C(r, length, -length / 2, 0, 0, 1, 0, 0),
                 B(length * 0.9, 10, 8, -length * 0.45, -5, r - 2)])


def pulley_shape(r, width):
    parts = [C(r, width, -width / 2, 0, 0, 1, 0, 0),
             C(16, width + 18, -width / 2 - 9, 0, 0, 1, 0, 0),
             B(width * 0.7, r * 1.5, r * 0.22, -width * 0.35, -r * 0.75, -r * 0.11),
             B(width * 0.7, r * 0.22, r * 1.5, -width * 0.35, -r * 0.11, -r * 0.75)]
    return fuse(parts).cut(C(r * 0.62, width + 12, -width / 2 - 6, 0, 0, 1, 0, 0))


def belt_seg(x, y1, z1, y2, z2):
    ln = math.hypot(y2 - y1, z2 - z1)
    s = B(26, 9, ln, -13, -4.5, -ln / 2)
    ang = -math.degrees(math.atan2(y2 - y1, z2 - z1))
    return (s, (x, (y1 + y2) / 2, (z1 + z2) / 2), ang)


fast_shaft = add_part("Arbre_Rapide", shaft_shape(1120, 18), pos=(0, -250, 910), color=(0.55, 0.58, 0.62))
inter_shaft = add_part("Arbre_Intermediaire", shaft_shape(240, 16), pos=(460, -250, 670), color=(0.55, 0.58, 0.62))
slow_shaft = add_part("Arbre_Cames_Lent", shaft_shape(1080, 18), pos=(0, -250, 430), color=(0.55, 0.58, 0.62))

pul_fast = add_part("Poulie_Rapide_50", pulley_shape(50, 30), pos=(430, -250, 910), color=(0.30, 0.34, 0.42))
pul_inter_big = add_part("Poulie_Inter_Grande", pulley_shape(150, 30), pos=(430, -250, 670), color=(0.30, 0.34, 0.42))
pul_inter_small = add_part("Poulie_Inter_Petite", pulley_shape(50, 30), pos=(480, -250, 670), color=(0.30, 0.34, 0.42))
pul_slow = add_part("Poulie_Lente_150", pulley_shape(150, 30), pos=(480, -250, 430), color=(0.30, 0.34, 0.42))

for i, (seg, pos, ang) in enumerate([
        belt_seg(430, -300, 910, -400, 670), belt_seg(430, -200, 910, -100, 670),
        belt_seg(480, -300, 670, -400, 430), belt_seg(480, -200, 670, -100, 430)]):
    add_part(f"Courroie_{i+1}", seg, pos=pos, axis=(1, 0, 0), deg=ang, color=(0.12, 0.12, 0.13))

# volant (sur l'arbre rapide, côté droit)
fw_parts = [C(210, 46, -23, 0, 0, 1, 0, 0),
            C(46, 72, -36, 0, 0, 1, 0, 0),
            B(30, 336, 40, -15, -168, -20),
            B(30, 40, 336, -15, -20, -168),
            C(13, 48, 23, 0, 45, 1, 0, 0),
            B(34, 110, 56, -17, -55, -196)]
fw_shape = fuse(fw_parts).cut(C(168, 62, -31, 0, 0, 1, 0, 0))
flywheel_obj = add_part("Volant_Inertie", fw_shape, pos=(560, -250, 910), color=(0.16, 0.17, 0.20))

# cames + suiveurs sur l'arbre lent
cam_objs = []
roller_objs = []
rod_objs = []
for i, cx in enumerate((-250, 0, 250)):
    cam = C(58, 24, -12, 0, 0, 1, 0, 0)
    cam = moved(cam, 0, 0, 18)
    cam = fuse([cam, C(17, 34, -17, 0, 0, 1, 0, 0)])
    cam_objs.append((cx, add_part(f" Came_{i+1}".strip().replace(" ", "_"), cam, pos=(cx, -250, 430), color=(0.85, 0.62, 0.10))))
    roller = fuse([C(22, 30, -15, 0, 0, 1, 0, 0), B(10, 44, 12, -5, -22, -6)])
    roller_objs.append(add_part(f"Galet_Suiveur_{i+1}", roller, pos=(cx, -250, 540), color=(0.45, 0.48, 0.52)))
    rod = fuse([C(9, 540, 0, 0, 10, 0, 0, 1), B(30, 24, 30, -15, -12, 536)])
    rod_objs.append(add_part(f"Tige_Suiveur_{i+1}", rod, pos=(cx, -250, 540), color=(0.55, 0.58, 0.62)))

# ------------------------- pedal + pitman -------------------------
PED = [C(16, 1120, -560, 0, 0, 1, 0, 0),
       B(520, 300, 18, -260, 20, -28),
       B(520, 22, 64, -260, 298, -28),
       B(36, 320, 66, -268, 0, -70), B(36, 320, 66, 232, 0, -70),
       C(95, 24, 548, 0, 0, 1, 0, 0),
       C(13, 50, 560, -120, 75, 1, 0, 0),
       B(26, 110, 46, 547, 38, -118)]
for yy in (70, 150, 230):
    PED.append(B(500, 24, 8, -250, yy - 12, -12))
pedal_obj = add_part("Pedale_Ouvrier", fuse(PED), pos=(0, 430, 180), color=(0.20, 0.50, 0.80))

# bielle pédale<->volant : longueur figée par la position initiale
FLY_X, FLY_Y, FLY_Z = 560.0, -250.0, 910.0
PED_Y, PED_Z = 430.0, 180.0
PIN0_Y, PIN0_Z = PED_Y - 120.0, PED_Z + 75.0
ROD_L = math.hypot(-250.0 - PIN0_Y, (FLY_Z + 45.0) - PIN0_Z)
pit_shape = fuse([B(24, 30, ROD_L, -12, -15, -ROD_L / 2),
                  C(19, 36, -18, 0, -ROD_L / 2, 1, 0, 0),
                  C(19, 36, -18, 0, ROD_L / 2, 1, 0, 0)])
pitman_obj = add_part("Bielle_Pedale_Volant", pit_shape, color=(0.72, 0.74, 0.78))


def circle_pick(cx1, cy1, r1, cx2, cy2, r2, refx, refy):
    """Intersection de 2 cercles (coordonnées y,z) la plus proche de (refx,refy)."""
    dx, dy = cx2 - cx1, cy2 - cy1
    d = math.hypot(dx, dy)
    d = max(abs(r1 - r2) + 1e-4, min(r1 + r2 - 1e-4, d))
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, r1 * r1 - a * a))
    xm, ym = cx1 + a * dx / d, cy1 + a * dy / d
    rx, ry = -dy * (h / d), dx * (h / d)
    p1 = (xm - rx, ym - ry)
    p2 = (xm + rx, ym + ry)
    return p1 if (p1[0] - refx) ** 2 + (p1[1] - refy) ** 2 < (p2[0] - refx) ** 2 + (p2[1] - refy) ** 2 else p2


# ------------------------- kinematics -------------------------
# Chronologie lisible (cycle 16 s, étapes séquentielles sans chevauchement) :
#  0.0-1.2  palette en place (déjà centrée en début de cycle)
#  1.2-3.2  boîte d'alimentation : droite -> centre (béton visible dedans)
#  3.2-5.2  TRANSFERT : le béton descend de la boîte, les couches apparaissent
#  5.2-6.2  boîte vide : centre -> gauche
#  6.2-7.4  la tête descend jusqu'au béton
#  7.4-9.4  malaxage (va-et-vient) + pressage progressif
#  9.4-10.4 pressage final bloqué (maintien)
# 10.4-11.4 tête remonte
# 11.4-12.8 levage du moule (démoulage)
# 12.8-13.6 palette + bloc sortent par l'avant
# 13.6-14.4 moule redescend
# 14.4-15.6 palette vide entre par l'arrière + boîte revient à droite
# 15.6-16  pause de fin de cycle
FEED_KEYS = [(0, 560), (1.2, 560), (3.2, 0), (5.2, 0), (6.2, -560), (14.4, -560), (15.8, 560), (16, 560)]
HEAD_KEYS = [(0, 850), (6.2, 850), (7.4, 630), (9.4, 626), (10.4, 626), (11.4, 850), (16, 850)]
LIFT_KEYS = [(0, 0), (11.4, 0), (12.8, 230), (13.6, 230), (14.4, 0), (16, 0)]


def pallet_y(t):
    if t < 12.8:
        return 0.0
    if t < 13.6:
        return 650.0 * smooth((t - 12.8) / 0.8)
    if t < 14.4:
        return 650.0
    if t < 15.6:
        return -650.0 + 650.0 * smooth((t - 14.4) / 1.2)
    return 0.0


def place_agglo(t):
    t = t % CYCLE_S
    fast_deg = (t / CYCLE_S) * 360.0 * 9.0
    slow_deg = (t / CYCLE_S) * 360.0
    inter_deg = -fast_deg / 3.0

    feed_x = profile(t, FEED_KEYS)
    head_bottom = profile(t, HEAD_KEYS)
    lift = profile(t, LIFT_KEYS)
    p_y = pallet_y(t)

    # --- moule, noyaux, palette, bloc ---
    place(mould_obj, 0, 0, 425 + lift)
    place(mould_front, 0, 0, 425 + lift)
    for i, xc in enumerate(CORE_XS):
        place(core_objs[i], 0, 0, 425 + lift)
    place(pallet_obj, 0, p_y, 400)
    place(block_obj, 0, p_y, 425)
    # couches de béton frais : elles apparaissent pendant le transfert (3.2-5.2 s)
    transfer = smooth((t - 3.2) / 2.0) if 3.2 <= t < 5.2 else (1.0 if t >= 5.2 else 0.0)
    for i, layer in enumerate(fill_layers):
        place(layer, 0, 0, 425 + i * 67)
        set_vis(layer, transfer > (0.03 + i * 0.33) and t < 11.4)
    set_vis(block_obj, t >= 11.4)

    # --- boîte d'alimentation + palettes + roues ---
    place(feedbox_obj, feed_x, 0, 640)
    place(feed_front_obj, feed_x, 0, 640)
    # le tas de béton suit la boîte, puis descend dans le moule pendant le transfert
    heap_z = 735.0 - 165.0 * transfer if t < 5.2 else 735.0
    place(heap_obj, feed_x, 0, heap_z)
    set_vis(heap_obj, t < 5.2 or t >= 15.0)
    paddle_deg = -(feed_x / 50.0) * 57.2958 + 720.0 * transfer
    place(paddle_obj, feed_x, 0, 720, axis=(0, 1, 0), deg=paddle_deg)
    wheel_deg = -(feed_x / 35.0) * 57.2958
    wi = 0
    for sx in (-190, 190):
        for sy in (-210, 210):
            place(wheel_objs[wi], feed_x + sx, sy, 690, axis=(0, 1, 0), deg=wheel_deg)
            wi += 1

    # --- tête : descente, malaxage horizontal visible, pressage final ---
    if t < 7.4:
        disc_deg = 0.0
    elif t < 9.4:
        disc_deg = 1080.0 * smooth((t - 7.4) / 2.0)
    else:
        disc_deg = 1080.0
    knead_x = 20.0 * math.sin(math.radians(disc_deg)) if 7.4 <= t < 9.4 else 0.0
    place(crosshead_obj, 0, 0, head_bottom)
    place(platen_obj, knead_x, 0, head_bottom)
    place(disc_obj, 0, 270, head_bottom + 150, axis=(0, 1, 0), deg=disc_deg)
    place(knead_marker, knead_x, 112, head_bottom + 28)
    # voyant de phase : orange = remplissage/transfert, rouge = malaxage/pressage, vert = démoulage
    try:
        bvo = getattr(beacon_obj, "ViewObject", None)
        if bvo is not None:
            if t < 6.2:
                bvo.ShapeColor = (0.95, 0.55, 0.0)
            elif t < 10.4:
                bvo.ShapeColor = (0.92, 0.12, 0.08)
            else:
                bvo.ShapeColor = (0.15, 0.75, 0.25)
    except Exception:
        pass

    # --- genouillères (bras latéraux pilotés par la hauteur de tête) ---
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

    # --- transmission : volant, arbres, poulies, cames ---
    place(flywheel_obj, FLY_X, FLY_Y, FLY_Z, axis=(1, 0, 0), deg=fast_deg)
    place(fast_shaft, 0, -250, 910, axis=(1, 0, 0), deg=fast_deg)
    place(pul_fast, 430, -250, 910, axis=(1, 0, 0), deg=fast_deg)
    place(inter_shaft, 460, -250, 670, axis=(1, 0, 0), deg=inter_deg)
    place(pul_inter_big, 430, -250, 670, axis=(1, 0, 0), deg=inter_deg)
    place(pul_inter_small, 480, -250, 670, axis=(1, 0, 0), deg=inter_deg)
    place(slow_shaft, 0, -250, 430, axis=(1, 0, 0), deg=slow_deg)
    place(pul_slow, 480, -250, 430, axis=(1, 0, 0), deg=slow_deg)
    for i, (cx, cam) in enumerate(cam_objs):
        ph = i * 120.0
        place(cam, cx, -250, 430, axis=(1, 0, 0), deg=slow_deg + ph)
        roller_z = 530.0 + 18.0 * math.cos(math.radians(slow_deg + ph))
        place(roller_objs[i], cx, -250, roller_z, axis=(1, 0, 0), deg=slow_deg + ph)
        place(rod_objs[i], cx, -250, roller_z)

    # --- pédale + bielle (résolution du point mort par cercles) ---
    fr = math.radians(fast_deg)
    fy = FLY_Y - 45.0 * math.sin(fr)
    fz = FLY_Z + 45.0 * math.cos(fr)
    py, pz = circle_pick(PED_Y, PED_Z, 141.4, fy, fz, ROD_L, PIN0_Y, PIN0_Z)
    beta0 = math.atan2(PIN0_Y - PED_Y, PIN0_Z - PED_Z)
    beta = math.atan2(py - PED_Y, pz - PED_Z)
    pedal_deg = math.degrees(beta0 - beta)
    place(pedal_obj, 0, PED_Y, PED_Z, axis=(1, 0, 0), deg=pedal_deg)
    dy, dz = fy - py, fz - pz
    place(pitman_obj, 595, (py + fy) / 2, (pz + fz) / 2,
          axis=(1, 0, 0), deg=-math.degrees(math.atan2(dy, dz)))


# ------------------------- main -------------------------

def main():
    place_agglo(4.2)  # pose de départ : transfert de matière en cours, bien visible
    doc.recompute()
    valid = sum(1 for o in objs if hasattr(o, "Shape") and not o.Shape.isNull() and o.Shape.isValid())
    print(f"AGGLO v7: {len(objs)} objets, {valid} valides")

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
        state = {"t": 4.2}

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
