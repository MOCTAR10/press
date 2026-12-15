# -*- coding: utf-8 -*-
"""
===========================================================================
PRESS LEGO v6.9 - ARCHITECTURE CLEAN (SANS ETRIER INUTILE, GEOMETRIE PURE)
Standard Gabon / CRATerre ARS 670 - Libreville (Brique 295 x 140 x 95 mm)

Corrections v6.9 :
  1. Suppression totale de l'etrier rigide parasite : les 4 facettes egales
     (160.00 mm) + le guidage lineaire du Piston Droit dans la cassette assurent
     naturellement la symetrie parfaite Haut/Bas (0 N de poussee laterale).
  2. Bielle de force excentrique (L = 175.0 mm) articulee directement sur l'axe
     du noeud superieur droit (11_Axe_Noeud_Sup_D).
  3. Butees physiques anti-inversion reglables a 2.50 deg (Z = 657.0 mm) sur
     les deux plaques d'appui pour securiser le point mort sous inertie.
  4. Multiplicateur 1:8.03 complet + Simulation temps reel + Export STEP nomme.
===========================================================================
"""
import os
import math
import FreeCAD as App
try:
    import FreeCADGui as Gui
except Exception:  # Headless (FreeCADCmd) mode
    Gui = None
import Part
import Import

QtCore = None
try:
    from PySide6 import QtCore
except Exception:
    try:
        from PySide2 import QtCore
    except Exception:
        QtCore = None

# Configurable outputs/behavior (for full CLI/control)
# - PRESS_PROJECT_ROOT: project workspace root (used for default export path)
# - PRESS_STEP_OUT: where to export the STEP (default: <project>/exports/...)
# - PRESS_SAVE_FCSTD: if set to 1, also saves a .FCStd next to the STEP
# - PRESS_ANIMATE: 1/0 to enable/disable GUI animation (default 1 in GUI)
PROJECT_ROOT = os.environ.get("PRESS_PROJECT_ROOT", r"C:\dev\press")
STEP_OUT = os.environ.get("PRESS_STEP_OUT", os.path.join(PROJECT_ROOT, "exports", "Press_Agglo20_BeltDrive_v22.step"))
SAVE_FCSTD = os.environ.get("PRESS_SAVE_FCSTD", "0").strip().lower() in ("1", "true", "yes", "on")
ANIMATE = os.environ.get("PRESS_ANIMATE", "1").strip().lower() not in ("0", "false", "no", "off")
os.makedirs(os.path.dirname(STEP_OUT), exist_ok=True)


def B(dx, dy, dz, x, y, z):
    return Part.makeBox(dx, dy, dz, App.Vector(x, y, z))


def C(r, h, x, y, z, dx=0, dy=0, dz=1):
    return Part.makeCylinder(r, h, App.Vector(x, y, z), App.Vector(dx, dy, dz))

# =========================================================================
# 1. PARAMETRES MAITRES VERROUILLES (MM)
# =========================================================================
BRICK_L, BRICK_W, BRICK_H = 295.0, 140.0, 95.0
TENON_H, TENON_R_BASE, TENON_R_TOP = 12.0, 38.0, 35.45
# PIN_LENGTH reduced from 110.0 to 95.0: the extra 15.0 mm protruded into the
# right compressor piston and caused the 40,720 mm3 left/right piston collision.
CHANNEL_R, PIN_CLEARANCE, PIN_LENGTH = 21.0, 0.2, 95.0
GROOVE_W, GROOVE_D = 24.0, 8.0
SHUTTER_THICKNESS, SHUTTER_FWD_LEN = 12.0, 145.0
# v6.9.1 anti-collision constants
PISTON_SEPARATION = 15.0
NODE_AXLE_R = 6.5          # reduced from 9.0: upper/lower right axes touched at lock
GEAR_BORE_CLEARANCE = 0.2
ROD_HOLE_CLEARANCE = 0.2
SHAFT_HOLE_CLEARANCE = 0.2
FLYWHEEL_Y = 325.0         # v22: jante elargie 50 mm (325..375), plan courroie
TIE_RODS = [(-172.0, 505.0), (172.0, 505.0), (-172.0, 795.0), (172.0, 795.0)]

def origami_facet_y(idx, j):
    """Distinct alternating Y planes for the 4 origami arms of one side."""
    planes = [-58.0, -46.0, -34.0, -22.0] if idx == 1 else [22.0, 34.0, 46.0, 58.0]
    return planes[j - 1]

def hub_pocket(x0, y, z, x_len=26.0):
    """Relief for an origami hub: 14 mm wide (10 mm hub + 2 mm/side) and tall
    enough to cover the arm box under rotation at the locked pose."""
    return Part.makeBox(x_len, 14.0, 80.0, App.Vector(x0, y - 7.0, z - 40.0))

L_ARM = 160.0            # Facette Origami unique standardisee (8 pieces identiques)
ANG_LOCK = 2.50          # Angle verrouillage fin de course (deg) -> Gain x22.90
ANG_OPEN_R = 31.07       # Angle dosage droit (deg)
ANG_EJECT_R = 22.60      # Angle degagement tenons droit (deg)
ANG_RETRACT_L = 75.00    # v14: recul augmenté pour retirer les noyaux du piston gauche (deg)

Z_AXIS = 650.0           # Axe de symetrie de poussee (mm)
Z_BOT = 580.0            # Fond chambre (mm)
Y_HOLE = 73.75           # Entraxe tenons/canaux (mm)

# Coordonnees X verrouillees
X_COMP_L = 173.10
X_APPUI_L = X_COMP_L - 100.0 - 2.0 * L_ARM * math.cos(math.radians(ANG_LOCK))  # -246.60 mm
X_COMP_R = 373.10
X_APPUI_R = X_COMP_R + 45.0 + 2.0 * L_ARM * math.cos(math.radians(ANG_LOCK))   # 737.80 mm

# Parametres Excentrique & Multiplicateur 1:8 (m = 2.5, Z = 68 / 24 -> ratio = 8.028)
ECC_R = 37.80            # Rayon excentrique (course 75.60 mm)
CONROD_L = 175.0         # Entraxe bielle force excentrique (mm)
X_ECC_SHAFT = 528.0      # Axe arbre excentrique (mm)
Z_ECC_SHAFT = 870.0      # Hauteur Z arbre excentrique (mm)

# v22 courroie 1 etage : arbre d'entree 420 mm SOUS l'arbre excentrique
# (le volant Ø480 fait office de grande poulie, petit tambour Ø60, rapport 8).
X_IN_SHAFT  = X_ECC_SHAFT
Z_IN_SHAFT  = Z_ECC_SHAFT - 420.0

# v6.9.1: node rise at the locked pose. Used to place the hub relief pockets;
# arm end hubs sit at z_axis +/- 2*dz on the mating plate / piston face.
DZ_L = L_ARM * math.sin(math.radians(ANG_LOCK))
def _lock_dz_r():
    rad = math.radians(180.0)
    xp = X_ECC_SHAFT + ECC_R * math.sin(rad)
    zp = Z_ECC_SHAFT + ECC_R * math.cos(rad)
    zn = zp - math.sqrt(max(0.0, CONROD_L**2 - (xp - 526.5)**2))
    return L_ARM * max(0.0436, min(0.65, (zn - Z_AXIS) / L_ARM))
DZ_R = _lock_dz_r()

# Pedale oscillante basse & tringle
X_PED_PIVOT = 560.0
Z_PED_PIVOT = 140.0
R_PED_PIN   = 180.0
R_IN_CRANK  = 45.0         # v22: manivelle raccourcie (couple d'entree reduit pour le petit tambour)
L_PED_ROD   = 375.0        # v22: tringle recalculee pour l'arbre d'entree en (528, 450)

# =========================================================================
# 1b. TRANSMISSION v6.9.2 : montage physique piece par piece (axes // Y)
# =========================================================================
# v22 chaine de puissance : PEDALE -> tringle -> bras cliquet (moyeu libre) ->
# rochet grossier 12 dents CLAVE sur l'arbre d'entree -> petit tambour Ø60 ->
# courroie plate 40 mm -> jante du VOLANT Ø480 (grande poulie) clavee sur
# l'arbre excentrique (maneton entre flasques, bielle de force). Rapport
# de vitesse x8 (480/60) : l'entree tourne lentement par coups de pedale,
# le volant/excentrique tournent 8x plus vite ; le volant accumule
# l'energie des coups et la rend pendant le pressage.
# Aucun engrenage a tailler ni a acheter : tambours en recuperation
# (tube Ø60 soude, jante du volant), courroie plate jonctionnee.
#
# Stations Y (mm) le long des arbres :
#   entree (528,450) : arbre y180..410 ; rochet y268..286 ; moyeu libre du
#     bras cliquet y288..306 (plan tringle 297) ; petit tambour y325..375
#   excentr. (528,870) : volant y325..375 sur arbre y-210..390
#     (paliers chassis y=+/-186 + palier de flanc arriere)
#   bielle excentrique : tete entre les 2 flasques (y-32..-10 / +10..+32),
#             maneton r12 y-32..+32 dans l'oeil de bielle (alésage r12,2)
# v22 : plus d'engrenages. Rapport courroie = volant Ø480 / petit tambour Ø60 = 8.0
RATIO_TOT = 480.0 / 60.0

def _dir_deg(x1, z1, x2, z2):
    """Angle (deg, rotation autour de +Y) de la direction centre1 -> centre2."""
    return math.degrees(math.atan2(x2 - x1, z2 - z1))

# v22 : courroie ouverte, meme sens de rotation entree/sortie, pas de phase
# d'engrenage a caler : PHI_IN = 0 (phase libre du rochet).
PHI_IN = 0.0

doc_name = "Press_Agglo20_BeltDrive_v22"
if doc_name in App.listDocuments():
    App.closeDocument(doc_name)
doc = App.newDocument(doc_name)

objs = []

def add_part(name, shape, pos=(0,0,0), rot=(0,1,0,0), color=(0.5,0.5,0.5), transp=0, export=True):
    obj = doc.addObject("Part::Feature", name)
    clean_s = shape.removeSplitter()
    obj.Shape = clean_s
    obj.Placement = App.Placement(App.Vector(*pos), App.Rotation(App.Vector(*rot[:3]), rot[3]))
    vo = getattr(obj, "ViewObject", None)
    if vo is not None:
        try:
            vo.ShapeColor = color
            vo.Transparency = transp
        except Exception:
            # Headless mode may expose a ViewObject stub without GUI attributes
            pass
    if export:
        objs.append(obj)
    return obj

def make_origami_facet():
    arm = Part.makeBox(L_ARM, 10.0, 44.0, App.Vector(0.0, -5.0, -22.0))
    c1 = Part.makeCylinder(22.0, 10.0, App.Vector(0.0, -5.0, 0.0), App.Vector(0,1,0))
    c2 = Part.makeCylinder(22.0, 10.0, App.Vector(L_ARM, -5.0, 0.0), App.Vector(0,1,0))
    # v6.9.1: pivot bores match the reduced NODE_AXLE_R pins (0.2 mm clearance).
    h1 = Part.makeCylinder(NODE_AXLE_R + 0.2, 20.0, App.Vector(0.0, -10.0, 0.0), App.Vector(0,1,0))
    h2 = Part.makeCylinder(NODE_AXLE_R + 0.2, 20.0, App.Vector(L_ARM, -10.0, 0.0), App.Vector(0,1,0))
    slot = Part.makeBox(76.0, 20.0, 14.0, App.Vector(42.0, -10.0, -7.0))
    return arm.fuse(c1).fuse(c2).cut(h1).cut(h2).cut(slot).removeSplitter()

def make_gear_wheel(pitch_r, width, n_teeth=24, bore_r=12.0):
    # v6.9.2: vraie denture module 2.5 - disque a la racine (pitch_r - 3),
    # dents de pitch_r - 3 a pitch_r + 2.2 (jeu radial ~0.8 mm entre pointe
    # et racine de la roue en prise), epaisseur 42 % du pas circonf. (jeu
    # lateral). Avant : racine pitch_r-2 => les pointes mordaient le disque
    # adverse (574 mm3 par engrenage).
    disk = Part.makeCylinder(pitch_r - 3.0, width, App.Vector(0, -width/2.0, 0), App.Vector(0,1,0))
    tooth_w = 0.42 * (2.0 * math.pi * pitch_r) / n_teeth
    tooth = Part.makeBox(tooth_w, width, 8.2, App.Vector(-tooth_w/2.0, -width/2.0, pitch_r - 6.0))
    if pitch_r > 50.0:
        rim_in = pitch_r - 12.0
        recess = Part.makeCylinder(rim_in, width + 4.0, App.Vector(0, -width/2.0 - 2.0, 0), App.Vector(0,1,0))
        hub = Part.makeCylinder(bore_r + 10.0, width, App.Vector(0, -width/2.0, 0), App.Vector(0,1,0))
        spoke1 = Part.makeBox(rim_in * 2.0, width * 0.7, 12.0, App.Vector(-rim_in, -width*0.35, -6.0))
        spoke2 = Part.makeBox(12.0, width * 0.7, rim_in * 2.0, App.Vector(-6.0, -width*0.35, -rim_in))
        base = disk.cut(recess).fuse(hub).fuse(spoke1).fuse(spoke2)
    else:
        base = disk
    # Central bore: gears rotate on shafts; avoid solid-on-solid overlap.
    bore = Part.makeCylinder(bore_r + GEAR_BORE_CLEARANCE, width + 4.0,
                             App.Vector(0, -width/2.0 - 2.0, 0), App.Vector(0,1,0))
    base = base.cut(bore)
    parts_g = [base]
    for i in range(n_teeth):
        ang = i * (360.0 / n_teeth)
        parts_g.append(tooth.transformed(App.Placement(App.Vector(0,0,0), App.Rotation(App.Vector(0,1,0), ang)).toMatrix()))
    return Part.makeCompound(parts_g)

def make_ratchet_wheel(n_teeth=24, width=18.0, bore_r=12.0):
    """Roue a rochet d'entree : dents inclinees (pentes douces dans un sens,
    faces raides dans l'autre), clavee sur l'arbre d'entree (clavette).
    Equivalent reel : roue libre de velo / treuil a cliquet."""
    rim = Part.makeCylinder(27.0, width, App.Vector(0, -width/2.0, 0), App.Vector(0,1,0))
    hub = Part.makeCylinder(19.0, width, App.Vector(0, -width/2.0, 0), App.Vector(0,1,0))
    base = rim.fuse(hub).cut(Part.makeCylinder(
        bore_r + GEAR_BORE_CLEARANCE, width + 4.0,
        App.Vector(0, -width/2.0 - 2.0, 0), App.Vector(0,1,0)))
    # v6.9.2: dents triangulaires en scie (face raide cote +X, pente douce
    # cote -X) extrudees selon Y. Avant : blocs inclines trop epais, aucun
    # creux libre pour la pointe du cliquet (>1 500 mm3 de collision).
    _pts = [App.Vector(-2.6, -width/2.0, 24.5), App.Vector(1.8, -width/2.0, 24.5),
            App.Vector(1.8, -width/2.0, 33.5), App.Vector(-2.6, -width/2.0, 24.5)]
    tooth = Part.Face(Part.makePolygon(_pts)).extrude(App.Vector(0, width, 0))
    parts_r = [base]
    for i in range(n_teeth):
        ang = i * (360.0 / n_teeth)
        parts_r.append(tooth.transformed(App.Placement(
            App.Vector(0,0,0), App.Rotation(App.Vector(0,1,0), ang)).toMatrix()))
    wheel = Part.makeCompound(parts_r)
    # Rainure de clavette a +Z local : le rochet est place avec le meme angle
    # PHI_IN que l'arbre d'entree (place_mechanisms), la clavette reste alignee.
    keyway = Part.makeBox(8.4, width + 2.0, 7.0, App.Vector(-4.2, -width/2.0 - 1.0, 9.0))
    return wheel.cut(keyway)

for side, y_flanc in [("01_Chassis_Flanc_Arriere", 225.0), ("01_Chassis_Flanc_Avant", -225.0)]:
    body = Part.makeBox(1060.0, 8.0, 435.0, App.Vector(-280.0, -4.0, 480.0))
    cut1 = Part.makeBox(200.0, 24.0, 190.0, App.Vector(-130.0, -12.0, 555.0))
    cut2 = Part.makeBox(160.0, 24.0, 180.0, App.Vector(520.0, -12.0, 540.0))
    leg_l = Part.makeBox(80.0, 8.0, 480.0, App.Vector(-210.0, -4.0, 0.0))
    leg_r = Part.makeBox(80.0, 8.0, 480.0, App.Vector(680.0, -4.0, 0.0))
    brace = Part.makeBox(980.0, 8.0, 45.0, App.Vector(-200.0, -4.0, 140.0))
    # v6.9.1: cut the eccentric shaft hole through the flange body itself.
    # Previously only the fused palier was drilled, so the shaft intersected
    # the solid plate (6,434 mm3 per flange).
    cut3 = Part.makeCylinder(16.0 + SHAFT_HOLE_CLEARANCE, 30.0,
                             App.Vector(X_ECC_SHAFT, -15.0, Z_ECC_SHAFT), App.Vector(0,1,0))
    slot_out = Part.makeBox(200.0, 24.0, 14.0, App.Vector(173.0, -12.0, 541.0))
    # v6.9.2: trou r10,2 pour l'axe de pivot de pedale dans la traverse (brace)
    cut_ped_pivot = Part.makeCylinder(10.2, 30.0,
                                      App.Vector(X_PED_PIVOT, -15.0, Z_PED_PIVOT), App.Vector(0,1,0))
    # cut_ped_pivot APRES la traverse : sinon la traverse soudee rebouche le trou
    flanc = body.cut(cut1).cut(cut2).cut(cut3).cut(slot_out).fuse(leg_l).fuse(leg_r).fuse(brace).cut(cut_ped_pivot)
    # v15 : fenêtre de sortie du bloc dans le flanc avant (le bloc glisse dehors)
    if "Avant" in side:
        flanc = flanc.cut(Part.makeBox(270.0, 24.0, 232.0, App.Vector(143.0, -12.0, 528.0)))
    # v6.9.1: bearing shortened to 16 mm so it stops at the gearbox housing
    # face (y=194) instead of intersecting it (9,570 mm3 on the rear flange).
    palier = Part.makeCylinder(32.0, 16.0, App.Vector(X_ECC_SHAFT, -8.0, Z_ECC_SHAFT), App.Vector(0,1,0)).cut(
             Part.makeCylinder(16.2, 22.0, App.Vector(X_ECC_SHAFT, -11.0, Z_ECC_SHAFT), App.Vector(0,1,0)))
    add_part(side, flanc.fuse(palier), pos=(0, y_flanc, 0), color=(0.18, 0.21, 0.26), transp=(78 if "Avant" in side else 15))

# v18 : pas de poutres de guidage — les pistons sont guidés par les losanges,
# leurs plaques dans le moule et les plaques d'appui (comme en v6). Aucun
# recouvrement avec les plaques, aucune pièce d'alignement supplémentaire.


for idx, (ty, tz) in enumerate(TIE_RODS, 1):
    rod = Part.makeCylinder(10.0, 1120.0, App.Vector(-320.0, ty, tz), App.Vector(1,0,0))
    add_part(f"02_Tirant_M20_{idx}", rod, color=(0.92, 0.35, 0.05))

def perforate_support_plate(plate, x_start):
    """Cut M20 rod holes through a support plate."""
    for ty, tz in TIE_RODS:
        plate = plate.cut(Part.makeCylinder(
            10.0 + ROD_HOLE_CLEARANCE, 34.0,
            App.Vector(x_start - 2.0, ty, tz), App.Vector(1,0,0)))
    return plate

# Plaque d'appui gauche + Butee anti-inversion a 2.50 deg
# v6.9.1: 360 mm width instead of 380 mm -> no overlap with side frames at y=+/-186.
plaque_G = Part.makeBox(30.0, 360.0, 320.0, App.Vector(X_APPUI_L - 30.0, -180.0, 490.0))
plaque_G = perforate_support_plate(plaque_G, X_APPUI_L - 30.0)
# v6.9.1: fixed-pivot relief for origami arms 1 and 3.
for idx in (1, 2):
    for j in (1, 3):
        plaque_G = plaque_G.cut(hub_pocket(X_APPUI_L - 24.0, origami_facet_y(idx, j), Z_AXIS))
chape_G1 = Part.makeBox(24.0, 14.0, 48.0, App.Vector(X_APPUI_L - 8.0, -78.0, Z_AXIS - 24.0))
chape_G2 = Part.makeBox(24.0, 14.0, 48.0, App.Vector(X_APPUI_L - 8.0,  64.0, Z_AXIS - 24.0))
butee_G  = Part.makeBox(175.0, 30.0, 16.0, App.Vector(X_APPUI_L, -15.0, Z_AXIS - 32.0))
appui_G_obj = add_part("03_Plaque_Appui_Gauche_Butee", plaque_G.fuse(chape_G1).fuse(chape_G2).fuse(butee_G).removeSplitter(), color=(0.25, 0.29, 0.35))

# Plaque d'appui droite + Butee physique anti-inversion a 2.50 deg (Z_node = 657.0 mm)
plaque_D = Part.makeBox(30.0, 360.0, 320.0, App.Vector(X_APPUI_R, -180.0, 490.0))
plaque_D = perforate_support_plate(plaque_D, X_APPUI_R)
# v6.9.1: relief for the far-end hubs of origami arms 2 and 4.
for idx in (1, 2):
    for j in (2, 4):
        z = Z_AXIS + (2.0 * DZ_R if j == 2 else -2.0 * DZ_R)
        plaque_D = plaque_D.cut(hub_pocket(X_APPUI_R - 1.0, origami_facet_y(idx, j), z))
chape_D1 = Part.makeBox(24.0, 14.0, 48.0, App.Vector(X_APPUI_R - 16.0, -78.0, Z_AXIS - 24.0))
chape_D2 = Part.makeBox(24.0, 14.0, 48.0, App.Vector(X_APPUI_R - 16.0,  64.0, Z_AXIS - 24.0))
butee_D  = Part.makeBox(175.0, 30.0, 16.0, App.Vector(X_APPUI_R - 175.0, -15.0, Z_AXIS - 32.0))
add_part("03_Plaque_Appui_Droite_Butee", plaque_D.fuse(chape_D1).fuse(chape_D2).fuse(butee_D).removeSplitter(), color=(0.25, 0.29, 0.35))

def B(dx, dy, dz, x, y, z):
    return Part.makeBox(dx, dy, dz, App.Vector(x, y, z))


def C(r, h, x, y, z, dx=0, dy=0, dz=1):
    return Part.makeCylinder(r, h, App.Vector(x, y, z), App.Vector(dx, dy, dz))


def fuse(parts):
    s = parts[0]
    for p in parts[1:]:
        s = s.fuse(p)
    return s.removeSplitter()


def place_between(obj, p1, p2):
    d = App.Vector(p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2])
    ln = d.Length
    if ln < 1e-6:
        return
    rot = App.Rotation(App.Vector(0, 0, 1), App.Vector(d.x / ln, d.y / ln, d.z / ln))
    mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2, (p1[2] + p2[2]) / 2)
    obj.Placement = App.Placement(App.Vector(*mid), rot)


# v21 : dessous du moule = plaque de fond PLATE de l'auge gauche, qui coulisse
# sur une tôle de translation fixe et horizontale (dessus a 538, tirants bas
# a 515 maximum : 15 mm libres dessous). Sortie du bloc : rampe inclinee
# devant uniquement, a travers la fenetre du flanc avant (bas a 528).
add_part("04_Tole_Translation_Auge", Part.makeBox(443.0, 420.0, 8.0, App.Vector(-70.0, -210.0, 530.0)),
         color=(0.60, 0.64, 0.70))
_trav = None
for _tx in (-40.0, 150.0, 340.0):
    _tb = Part.makeBox(30.0, 442.0, 14.0, App.Vector(_tx - 15.0, -221.0, 516.0))
    _trav = _tb if _trav is None else _trav.fuse(_tb)
add_part("04_Traverses_Tole_Translation", _trav, color=(0.30, 0.34, 0.40))
add_part("04_Rampe_Sortie_Avant", Part.makeBox(200.0, 490.0, 6.0, App.Vector(-100.0, -490.0, -6.0)),
         pos=(273.1, -210.0, 538.0), rot=(1, 0, 0, 1.15), color=(0.75, 0.78, 0.82))
_pattes = Part.makeBox(30.0, 8.0, 523.0, App.Vector(175.0, -664.0, 0.0)).fuse(
    Part.makeBox(30.0, 8.0, 523.0, App.Vector(341.0, -664.0, 0.0)))
add_part("04_Pattes_Rampe_Avant", _pattes, color=(0.30, 0.34, 0.40))
stream_obj = add_part("Flux_Beton_Tremie",
                      Part.makeCone(16.0, 52.0, 240.0, App.Vector(0, 0, -120), App.Vector(0, 0, 1)),
                      color=(0.55, 0.50, 0.42))

# =========================================================================
# 3. MODULE 1 (GAUCHE) : PISTON EXTRACTEUR + LOSANGE GAUCHE CHAPE ALTERNEE
# =========================================================================
pL_body, pL_W, pL_H = 100.0, 380.0, 220.0
# v13 étape 1 : piston plat agglo (plaque de face 400x230 + corps 380x220),
# plus d'obturateur ni de tenons — la face presse l'extrémité du parpaing.
corps_L = Part.makeBox(85.0, pL_W, pL_H, App.Vector(-pL_body, -190.0, 540.0)).fuse(
          Part.makeBox(20.0, 400.0, 227.0, App.Vector(-20.0, -200.0, 538.0)))
# v17 : piston uniforme "moule moderne" — plaque de face rigide nervurée,
# 4 tiges de guidage symétriques (haut/bas) dans les poutres du bâti.
for _ry in (-150.0, -50.0, 50.0, 150.0):
    corps_L = corps_L.fuse(Part.makeBox(15.0, 24.0, 200.0, App.Vector(-35.0, _ry - 12.0, 540.0)))
for _rz in (560.0, 700.0):
    corps_L = corps_L.fuse(Part.makeBox(15.0, 380.0, 24.0, App.Vector(-35.0, -190.0, _rz)))
# (v18 : tiges de guidage supprimées avec les poutres — guidage par losanges)
# v6.9.1: relief for the far-end hubs of the left origami arms 2 and 4.
for idx in (1, 2):
    for j in (2, 4):
        z = Z_AXIS + (2.0 * DZ_L if j == 2 else -2.0 * DZ_L)
        corps_L = corps_L.cut(hub_pocket(-pL_body - 2.0, origami_facet_y(idx, j), z))

# v14 : les noyaux creux sont PORTÉS PAR LE PISTON GAUCHE (protrusion +X).
# Ils pénètrent la matière pendant le pressage du piston droit et se retirent
# tout seuls quand le piston gauche recule — aucun pont ni guide nécessaire.
for _cy in (-125.0, 0.0, 125.0):
    corps_L = corps_L.fuse(Part.makeBox(200.0, 100.0, 150.0, App.Vector(0.0, _cy - 50.0, 575.0)))
# v21 : l'auge du piston gauche reste OUVERTE EN DESSUS en permanence.
# Parois avant/arriere arretees au niveau 750 (plus de levres 760-780 : la
# plaque de dessus du piston droit glisse 2 mm au-dessus), prolongees de
# 20 mm sur la face pour la soudure. Fond plat simple ep. 12 coule sur la
# tole de translation fixe (dessus 538, dessous du bloc 550).
corps_L = corps_L.fuse(Part.makeBox(220.0, 10.0, 200.0, App.Vector(-20.0, -210.0, 550.0))).fuse(
    Part.makeBox(220.0, 10.0, 200.0, App.Vector(-20.0, 200.0, 550.0))).fuse(
    Part.makeBox(200.0, 420.0, 12.0, App.Vector(0.0, -210.0, 538.0)))

# (v13 : plus de tenons ni de rainures de guidage — faces plates agglo)

chape_pL_1 = Part.makeBox(26.0, 14.0, 44.0, App.Vector(-pL_body - 16.0, -78.0, Z_AXIS - 22.0))
chape_pL_2 = Part.makeBox(26.0, 14.0, 44.0, App.Vector(-pL_body - 16.0,  64.0, Z_AXIS - 22.0))
p_left = add_part("05_Module1_Piston_Gauche", corps_L.fuse(chape_pL_1).fuse(chape_pL_2).removeSplitter(), pos=(X_COMP_L, 0, 0), color=(0.18, 0.55, 0.90))

facet_shape = make_origami_facet()
arms_L = {}
# v6.9.1: one distinct Y plane per arm. The old 2-plane layout stacked arms
# 1/3 and 2/4 on the same plane, producing ~48,000 mm3 self-intersections.
for idx in (1, 2):
    for j in range(1, 5):
        arms_L[(idx, j)] = add_part(f"06_Facette_Origami_G_{idx}_{j}", facet_shape,
                                    pos=(0, origami_facet_y(idx, j), 0), color=(0.95, 0.62, 0.10))

axe_top_L = add_part("06_Axe_Noeud_Sup_G", Part.makeCylinder(NODE_AXLE_R, 195.0, App.Vector(0, -97.5, 0), App.Vector(0,1,0)), color=(0.90, 0.90, 0.95))

fourche_1 = Part.makeBox(12.0, 10.0, 340.0, App.Vector(-6.0, -85.0, 0.0))
fourche_2 = Part.makeBox(12.0, 10.0, 340.0, App.Vector(-6.0,  75.0, 0.0))
poignee_H = Part.makeCylinder(14.0, 220.0, App.Vector(0.0, -110.0, 330.0), App.Vector(0,1,0))
levier_direct = add_part("07_Levier_Fourche_Module1", fourche_1.fuse(fourche_2).fuse(poignee_H).removeSplitter(), color=(0.62, 0.25, 0.88))

# =========================================================================
# 4. COURROIE 480/60 = x8 + EXCENTRIQUE + LOSANGE DROIT (GEOMETRIE PURE)
# =========================================================================
# v22 : plus de carter ni d'engrenages. L'arbre d'entree (528,450) est porte
# par deux paliers : equerre interieure soudee sous le flanc arriere (y195..221,
# sous le corps du flanc qui commence a z480) et pied exterieur au sol
# (y378..412, hors de la courroie 330..370) dont le logement coulissant
# sert de tendeur de courroie.
sup_in = Part.makeBox(60.0, 26.0, 80.0, App.Vector(X_IN_SHAFT - 30.0, 195.0, Z_IN_SHAFT)).fuse(
         Part.makeCylinder(28.0, 26.0, App.Vector(X_IN_SHAFT, 195.0, Z_IN_SHAFT), App.Vector(0,1,0))).cut(
         Part.makeCylinder(12.0 + SHAFT_HOLE_CLEARANCE, 40.0, App.Vector(X_IN_SHAFT, 190.0, Z_IN_SHAFT), App.Vector(0,1,0)))
add_part("08_Support_Interieur_ArbreEntree", sup_in, color=(0.30, 0.34, 0.40))
pied_in = Part.makeBox(120.0, 90.0, 10.0, App.Vector(X_IN_SHAFT - 60.0, 355.0, 0.0)).fuse(
          Part.makeBox(40.0, 30.0, Z_IN_SHAFT - 35.0, App.Vector(X_IN_SHAFT - 20.0, 380.0, 0.0))).fuse(
          Part.makeBox(70.0, 34.0, 70.0, App.Vector(X_IN_SHAFT - 35.0, 378.0, Z_IN_SHAFT - 35.0))).cut(
          Part.makeCylinder(12.0 + SHAFT_HOLE_CLEARANCE, 60.0, App.Vector(X_IN_SHAFT, 370.0, Z_IN_SHAFT), App.Vector(0,1,0)))
add_part("08_Pied_Palier_Exterieur_Entree", pied_in, color=(0.30, 0.34, 0.40))

# Arbre d'entree monobloc avec le PETIT TAMBOUR Ø60 (plan courroie y325..375,
# meme plan que la jante du volant) et la clavette du rochet (y268..286).
# Local : arbre y0..230 (-> global 180..410), tambour y145..195, moyeu y142..198.
shaft_in_shape = Part.makeCylinder(12.0, 230.0, App.Vector(0.0, 0.0, 0.0), App.Vector(0,1,0)).fuse(
                 Part.makeBox(8.0, 18.0, 6.0, App.Vector(-4.0, 88.0, 9.0)))
_drum = Part.makeCylinder(30.0, 50.0, App.Vector(0.0, 145.0, 0.0), App.Vector(0,1,0)).fuse(
        Part.makeCylinder(18.0, 56.0, App.Vector(0.0, 142.0, 0.0), App.Vector(0,1,0)))
for _hx, _hz in ((19.0, 0.0), (-9.5, 16.45), (-9.5, -16.45)):
    _drum = _drum.cut(Part.makeCylinder(9.0, 80.0, App.Vector(_hx, 135.0, _hz), App.Vector(0,1,0)))
shaft_in_shape = shaft_in_shape.fuse(_drum)
shaft_in_obj = add_part("08_ArbreEntree_Tambour60", shaft_in_shape.removeSplitter(),
                        pos=(X_IN_SHAFT, 180.0, Z_IN_SHAFT), color=(0.85, 0.55, 0.15))

# Bras cliquet : moyeu LIBRE sur l'arbre d'entree (alesage r12,2, PAS de
# clavette : il oscille via la pedale et entraine l'arbre uniquement via le
# cliquet pivotant sur son axe, comme la roue libre d'un velo). Extremite
# en FOURCHE (2 joues) pour la tringle, axe d'articulation scelle r6.
PAWL_LOCAL = (-34.0, 24.0)   # axe du cliquet, repere local du bras (x, z)
# Stations Y v6.9.2b (depuis la paroi avant du carter, y266) : rochet clavé
# y268..286, moyeu libre du bras y288..306 (plan tringle 297), joue du
# cliquet EN BOUT d'arbre y305..318 - elle ne traverse plus la roue a rochet.
# v22 : bras raccourci pour la manivelle de 45 mm (fourche resserree sur la goupille).
cliquet_shape = Part.makeBox(22.0, 14.0, 62.0, App.Vector(-11.0, -7.0, -12.0)).fuse(
                Part.makeCylinder(18.0, 18.0, App.Vector(0, -9.0, 0), App.Vector(0,1,0))).fuse(
                Part.makeBox(34.0, 15.4, 10.0, App.Vector(-17.0, -7.7, 62.0))).fuse(
                Part.makeBox(34.0, 8.0, 40.0, App.Vector(-17.0, -15.7, 28.0))).fuse(
                Part.makeBox(34.0, 8.0, 40.0, App.Vector(-17.0, 7.7, 28.0))).fuse(
                Part.makeCylinder(6.0, 44.0, App.Vector(0, -22.0, R_IN_CRANK), App.Vector(0,1,0))).fuse(
                Part.makeBox(42.0, 13.0, 18.0, App.Vector(-40.0, 8.0, 14.0))).fuse(
                Part.makeCylinder(5.0, 41.0, App.Vector(PAWL_LOCAL[0], -20.0, PAWL_LOCAL[1]), App.Vector(0,1,0))).cut(
                Part.makeCylinder(12.0 + SHAFT_HOLE_CLEARANCE, 30.0, App.Vector(0, -15.0, 0), App.Vector(0,1,0)))
cliquet_obj = add_part("08_Bras_Cliquet_Entree", cliquet_shape, pos=(X_IN_SHAFT, 297.0, Z_IN_SHAFT), color=(0.95, 0.35, 0.10))

# v22 : rochet GROSSIER 12 dents (decoupe dans une plaque, aucun usinage de precision).
ratchet_obj = add_part("08_Roue_Rochet_Entree", make_ratchet_wheel(n_teeth=12, width=18.0),
                       pos=(X_IN_SHAFT, 277.0, Z_IN_SHAFT), color=(0.75, 0.30, 0.55))

# Cliquet pivotant : axe sur le bras (r41,6 du centre d'entree), pointe qui
# mord les dents du rochet (rayon ~30) pendant la course motrice et glisse
# dessus au retour (inclinaison dynamique dans place_mechanisms).
# v6.9.2: corps etroit (6 mm) + pointe fine (2,5 mm) qui loge entre les dents
# du rochet (pas ~7,9 mm) ; rayon de pointe ~30 mm (mi-hauteur de dent).
pawl_shape = Part.makeBox(6.0, 10.0, 21.0, App.Vector(-3.0, -5.0, 0.0)).fuse(
             Part.makeBox(2.5, 10.0, 9.0, App.Vector(-1.25, -5.0, 19.0))).cut(
             Part.makeCylinder(5.2, 16.0, App.Vector(0, -8.0, 0), App.Vector(0,1,0)))
pawl_obj = add_part("08_Cliquet_Pivotant", pawl_shape, pos=(X_IN_SHAFT + PAWL_LOCAL[0], 277.0, Z_IN_SHAFT + PAWL_LOCAL[1]), color=(0.95, 0.65, 0.10))

# v22 : courroie plate 40 mm (y330..370) entre le petit tambour (r30, centre
# arbre d'entree) et la jante du volant (r240, centre arbre excentrique).
# Boucle fermee tangente (2 lignes + 2 arcs) extrudee sur 40 mm, en anneau
# epais de 4 mm : solide UNIQUE et continu (contrairement a un assemblage
# brins+secteurs qui se toucherait sans se recouvrir aux jonctions).
# La boucle des poulies rondes ne bouge pas geometriquement quand elles
# tournent : objet fixe. Angles OCC en normale (0,-1,0) : x = r cos(a),
# z = r sin(a), a = atan2(dz, dx) en degres (verifie experimentalement).
def _belt_solid(r_small, r_big, y0=330.0, w=40.0):
    _dx, _dz = X_ECC_SHAFT - X_IN_SHAFT, Z_ECC_SHAFT - Z_IN_SHAFT
    _dist = math.hypot(_dx, _dz)
    _base = math.degrees(math.atan2(_dz, _dx))
    _al = math.degrees(math.acos((r_small - r_big) / _dist))
    def _pt(cx, cz, r, ang):
        _a = math.radians(ang)
        return App.Vector(cx + r * math.cos(_a), y0, cz + r * math.sin(_a))
    _sP = _pt(X_IN_SHAFT, Z_IN_SHAFT, r_small, _base + _al)
    _bP = _pt(X_ECC_SHAFT, Z_ECC_SHAFT, r_big, _base + _al)
    _bM = _pt(X_ECC_SHAFT, Z_ECC_SHAFT, r_big, _base - _al)
    _sM = _pt(X_IN_SHAFT, Z_IN_SHAFT, r_small, _base - _al)
    _e1 = Part.makeLine(_sP, _bP)
    _e2 = Part.makeCircle(r_big, App.Vector(X_ECC_SHAFT, y0, Z_ECC_SHAFT), App.Vector(0, -1, 0),
                          _base - _al, _base + _al)
    _e3 = Part.makeLine(_bM, _sM)
    _e4 = Part.makeCircle(r_small, App.Vector(X_IN_SHAFT, y0, Z_IN_SHAFT), App.Vector(0, -1, 0),
                          _base + _al - 360.0, _base - _al)
    _wire = Part.Wire(Part.__sortEdges__([_e1, _e2, _e3, _e4]))
    return Part.Face(_wire).extrude(App.Vector(0.0, w, 0.0))

# Anneau interieur r30/r240 (au contact des tambours, +0,5 mm de clearance
# de modelisation via les rayons d'anneau : interieur 30.5/240.5 par le cut
# du tambour... ici boucles exactes 34/244 moins 30/240, contact tangent.
_belt = _belt_solid(34.0, 244.0).cut(_belt_solid(30.0, 240.0))
belt_obj = add_part("08_Courroie_Plate_40mm", _belt.removeSplitter(), color=(0.16, 0.14, 0.12))

# v6.9.2: la pedale a enfin un AXE de pivot (r10, y-195..290) tournant dans
# deux paliers fixes sur les montants du chassis, un plateau pour le pied et
# une MANIVELLE qui relie l'axe au plan de la tringle (y278) - avant, le bloc
# de liaison flottait dans le vide a y271 sans aucun raccord mecanique.
# L'extremite manivelle est en FOURCHE : l'oeil de la tringle (ep.14) loge
# entre les joues, axe r6 a travers l'alesage r6,2 de l'oeil (jeu 0,2).
pedale = Part.makeBox(260.0, 260.0, 10.0, App.Vector(-260.0, -130.0, -5.0)).fuse(
         Part.makeCylinder(10.0, 485.0, App.Vector(0, -195.0, 0), App.Vector(0,1,0))).fuse(
         Part.makeBox(160.0, 20.0, 34.0, App.Vector(-160.0, 287.0, -17.0))).fuse(
         Part.makeBox(48.0, 8.0, 34.0, App.Vector(-198.0, 281.3, -17.0))).fuse(
         Part.makeBox(48.0, 8.0, 34.0, App.Vector(-198.0, 304.7, -17.0))).fuse(
         Part.makeCylinder(6.0, 44.0, App.Vector(-R_PED_PIN, 275.0, 0), App.Vector(0,1,0)))
pedale_obj = add_part("09_Pedale_Oscillante_Basse", pedale, pos=(X_PED_PIVOT, 0.0, Z_PED_PIVOT), color=(0.92, 0.35, 0.05))

# Paliers fixes de l'axe de pedale : plaques en dedans des traverses du
# chassis (face y182), alesage r10,2 ; l'axe traverse aussi la traverse
# percee (cut_ped_pivot) - empilement palier 18 mm de chaque cote.
sup_ped = Part.makeBox(82.0, 10.0, 64.0, App.Vector(528.0, 172.0, 108.0)).fuse(
          Part.makeBox(82.0, 10.0, 64.0, App.Vector(528.0, -182.0, 108.0))).cut(
          Part.makeCylinder(10.2, 26.0, App.Vector(X_PED_PIVOT, 164.0, Z_PED_PIVOT), App.Vector(0,1,0))).cut(
          Part.makeCylinder(10.2, 26.0, App.Vector(X_PED_PIVOT, -190.0, Z_PED_PIVOT), App.Vector(0,1,0)))
add_part("09_Supports_Axe_Pedale", sup_ped, color=(0.30, 0.32, 0.36))

# Tringle : oeil plein aux 2 bouts (ep.14) avec alesage r6,2 sur les axes
# r6 des fourches pedale et cliquet - plus d'interpenetration (avant :
# 6 821 + 6 254 mm3 de blocs pleins qui se traversaient).
tringle_shape = Part.makeBox(16.0, 12.0, L_PED_ROD, App.Vector(-8.0, -6.0, 0.0)).fuse(
                Part.makeCylinder(12.0, 14.0, App.Vector(0, -7.0, 0), App.Vector(0,1,0))).fuse(
                Part.makeCylinder(12.0, 14.0, App.Vector(0, -7.0, L_PED_ROD), App.Vector(0,1,0))).cut(
                Part.makeCylinder(6.2, 20.0, App.Vector(0, -10.0, 0), App.Vector(0,1,0))).cut(
                Part.makeCylinder(6.2, 20.0, App.Vector(0, -10.0, L_PED_ROD), App.Vector(0,1,0)))
tringle_obj = add_part("09_Tringle_Pedale_Cliquet", tringle_shape, pos=(X_PED_PIVOT - R_PED_PIN, 297.0, Z_PED_PIVOT), color=(0.85, 0.55, 0.15))

# Piston Droit + Losange Droit (4 facettes egales 160 mm + guidage cassette = symetrie pure)
# v13 étape 1 : piston droit plat agglo (face 400x230 + corps 380x220 sur 30 mm)
corps_R = Part.makeBox(20.0, 400.0, 230.0, App.Vector(0.0, -200.0, 535.0)).fuse(
          Part.makeBox(25.0, 380.0, 220.0, App.Vector(20.0, -190.0, 540.0)))
# v17 : même face nervurée uniforme que le piston gauche (pièce miroir)
for _ry in (-150.0, -50.0, 50.0, 150.0):
    corps_R = corps_R.fuse(Part.makeBox(15.0, 24.0, 200.0, App.Vector(20.0, _ry - 12.0, 540.0)))
for _rz in (560.0, 700.0):
    corps_R = corps_R.fuse(Part.makeBox(15.0, 380.0, 24.0, App.Vector(20.0, -190.0, _rz)))
# v21 : plaque de dessus soudee au piston droit. Au verrouillage elle couvre
# tout le dessus du moule (X 174..373, 1 mm libre devant la face gauche) ;
# au repos (face a 460) son bord ouest est a 260, l'auge gauche reculee
# (est a 136) est donc entierement ouverte pour le remplissage dose.
# Dessous a 752 (2 mm au-dessus des parois a 750), ep. 16, dessus a 768
# (tirants hauts a 785 dessous : 17 mm libres). Nervures dessus a Y=+/-120,
# hors des tirants (Y=+/-172) ; pas de cornieres basses (collision flancs).
corps_R = corps_R.fuse(Part.makeBox(209.0, 420.0, 16.0, App.Vector(-199.0, -210.0, 752.0)))
for _ry in (-120.0, 120.0):
    corps_R = corps_R.fuse(Part.makeBox(180.0, 30.0, 12.0, App.Vector(-190.0, _ry - 15.0, 768.0)))
corps_R = corps_R.fuse(Part.makeBox(20.0, 420.0, 8.0, App.Vector(-199.0, -210.0, 768.0)))
# (v18 : tiges de guidage supprimées avec les poutres)
# v6.9.1: relief for the fixed-side hubs of the right origami arms 1 and 3.
for idx in (1, 2):
    for j in (1, 3):
        corps_R = corps_R.cut(hub_pocket(21.0, origami_facet_y(idx, j), Z_AXIS))
chape_pR_1 = Part.makeBox(26.0, 14.0, 44.0, App.Vector(35.0, -78.0, Z_AXIS - 22.0))
chape_pR_2 = Part.makeBox(26.0, 14.0, 44.0, App.Vector(35.0,  64.0, Z_AXIS - 22.0))
p_right = add_part("10_Piston_Compresseur_Droit", corps_R.fuse(chape_pR_1).fuse(chape_pR_2).removeSplitter(), pos=(X_COMP_R, 0, 0), color=(0.15, 0.45, 0.78))

arms_R = {}
# v6.9.1: same 4-plane separation as the left diamond.
for idx in (1, 2):
    for j in range(1, 5):
        arms_R[(idx, j)] = add_part(f"11_Facette_Origami_D_{idx}_{j}", facet_shape,
                                    pos=(0, origami_facet_y(idx, j), 0), color=(0.15, 0.75, 0.95))

axe_top_R = add_part("11_Axe_Noeud_Sup_D", Part.makeCylinder(NODE_AXLE_R, 195.0, App.Vector(0, -97.5, 0), App.Vector(0,1,0)), color=(0.90, 0.90, 0.95))
axe_bot_R = add_part("11_Axe_Noeud_Inf_D", Part.makeCylinder(NODE_AXLE_R, 195.0, App.Vector(0, -97.5, 0), App.Vector(0,1,0)), color=(0.90, 0.90, 0.95))

# Arbre principal + Excentrique + Volant 480 mm + Bielle de force directe sur Axe_Noeud_Sup_D
# v6.9.1: shaft extended from 510 to 600 mm so the outboard flywheel at
# y=330 stays mounted (shaft now reaches y=390).
# v6.9.2: arbre en 2 troncons (arriere y-210..-10, avant y10..390) comme un
# vrai vilebrequin : au centre, entre les flasques, il n'y a QUE le maneton
# excentre - la bielle oscille dans cette fenetre libre (avant : l'arbre
# continu r16 la traversait, 12 810 mm3 a exc=0).
arbre_exc = Part.makeCylinder(16.0, 230.0, App.Vector(0, -240.0, 0), App.Vector(0,1,0)).fuse(
            Part.makeCylinder(16.0, 380.0, App.Vector(0, 10.0, 0), App.Vector(0,1,0)))
flasque_exc = Part.makeCylinder(52.0, 22.0, App.Vector(0, -32.0, 0), App.Vector(0,1,0)).fuse(
              Part.makeCylinder(52.0, 22.0, App.Vector(0,  10.0, 0), App.Vector(0,1,0)))
maneton_exc = Part.makeCylinder(12.0, 64.0, App.Vector(0, -32.0, ECC_R), App.Vector(0,1,0))
# v22 : plus de pignon de sortie ni d'embrayage residuel ; seule la clavette
# du volant (y327..371) subsiste. Le maneton excentre (r12, y-32..+32)
# passe dans l'oeil de la bielle, coeur entre les 2 flasques (jeu 1 mm/cote).
clef_volant = Part.makeBox(10.0, 44.0, 7.0, App.Vector(-5.0, 327.0, 12.0))
arbre_obj = add_part("12_Arbre_Excentrique_37_8mm", arbre_exc.fuse(flasque_exc).fuse(maneton_exc).fuse(clef_volant).removeSplitter(), pos=(X_ECC_SHAFT, 0, Z_ECC_SHAFT), color=(0.85, 0.45, 0.12))

# v22 : jante elargie a 50 mm (325..375) pour recevoir la courroie plate de 40 mm.
fw_rim = Part.makeCylinder(240.0, 50.0, App.Vector(0, 0, 0), App.Vector(0,1,0)).cut(
         Part.makeCylinder(185.0, 56.0, App.Vector(0, -3.0, 0), App.Vector(0,1,0)))
fw_hub = Part.makeCylinder(45.0, 56.0, App.Vector(0, -3.0, 0), App.Vector(0,1,0)).cut(
         Part.makeCylinder(16.0 + SHAFT_HOLE_CLEARANCE, 60.0,
                           App.Vector(0, -10.0, 0), App.Vector(0,1,0)))
fw_spoke1 = Part.makeBox(420.0, 18.0, 24.0, App.Vector(-210.0, 16.0, -12.0))
fw_spoke2 = Part.makeBox(24.0, 18.0, 420.0, App.Vector(-12.0, 16.0, -210.0))
# v6.9.1: drill the shaft clearance through the whole fused wheel; the spokes
# used to cross the shaft centre (14,476 mm3 overlap).
fw = fw_rim.fuse(fw_hub).fuse(fw_spoke1).fuse(fw_spoke2)
# v6.9.2: alesage r16,2 + rainure de clavette pour la clavette de l'arbre
fw = fw.cut(Part.makeCylinder(16.0 + SHAFT_HOLE_CLEARANCE, 60.0,
                              App.Vector(0, -10.0, 0), App.Vector(0,1,0))).cut(
          Part.makeBox(10.4, 50.0, 9.0, App.Vector(-5.2, -6.0, 11.0))).removeSplitter()
volant_obj = add_part("13_Volant_Inertie_480mm", fw, pos=(X_ECC_SHAFT, FLYWHEEL_Y, Z_ECC_SHAFT), color=(0.14, 0.16, 0.20))

bielle_shape = Part.makeBox(28.0, 18.0, CONROD_L, App.Vector(-14.0, -9.0, 0.0)).fuse(
               Part.makeCylinder(18.0, 18.0, App.Vector(0, -9.0, 0), App.Vector(0,1,0))).fuse(
               Part.makeCylinder(20.0, 18.0, App.Vector(0, -9.0, CONROD_L), App.Vector(0,1,0))).cut(
               Part.makeCylinder(9.2, 24.0, App.Vector(0, -12.0, 0), App.Vector(0,1,0))).cut(
               Part.makeCylinder(12.2, 24.0, App.Vector(0, -12.0, CONROD_L), App.Vector(0,1,0))).removeSplitter()
bielle_obj = add_part("14_Bielle_Force_Excentrique", bielle_shape, color=(0.20, 0.80, 0.45))

# Parpaing agglo 20 : remplissage frais en 3 couches (dose jaugee versee dans
# l'auge du piston gauche recule, tassee au ras 750) + bloc fini creux.
# Aucun seau/brouette modelise : seul le flux de versement est anime.
fill_layers = []
for _li in range(3):
    fill_layers.append(add_part(f"Agglo_Couche{_li+1}",
                                Part.makeBox(196.0, 396.0, 67.0, App.Vector(2.0, -198.0, 550.0 + _li * 67.0)),
                                pos=(X_COMP_L, 0.0, 0.0), color=(0.48, 0.45, 0.40)))
brick_obj = fill_layers[0]  # compatibilite place_mechanisms

block_fini = Part.makeBox(200.0, 400.0, 200.0, App.Vector(0.0, -200.0, 550.0))
for _cy in (-125.0, 0.0, 125.0):
    block_fini = block_fini.cut(Part.makeBox(230.0, 100.0, 150.0, App.Vector(-15.0, _cy - 50.0, 575.0)))
block_final_obj = add_part("Agglo_Fini_20cm", block_fini.removeSplitter(), pos=(X_COMP_L, 0.0, 0.0), color=(0.78, 0.78, 0.76))

# =========================================================================
# 5. RESOLVEUR CINEMATIQUE FERME EXACT (v6.9)
# =========================================================================
def solve_circle_intersection(x1, z1, r1, x2, z2, r2, pick_left=True):
    dx, dz = x2 - x1, z2 - z1
    d = math.hypot(dx, dz)
    d = max(abs(r1 - r2) + 1e-4, min(r1 + r2 - 1e-4, d))
    a = (r1**2 - r2**2 + d**2) / (2.0 * d)
    h = math.sqrt(max(0.0, r1**2 - a**2))
    xm = x1 + a * dx / d
    zm = z1 + a * dz / d
    rx = -dz * (h / d)
    rz =  dx * (h / d)
    if pick_left:
        return (xm - rx, zm - rz) if (xm - rx) < (xm + rx) else (xm + rx, zm + rz)
    return (xm + rx, zm + rz) if (xm + rx) > (xm - rx) else (xm - rx, zm - rz)

def place_mechanisms(ang_L, exc_deg, y_brick, vis_brick, fw_deg, ped_deg, pour=0.0):
    # --- A. COTE DROIT : EXCENTRIQUE -> BIELLE DIRECTE -> ORIGAMI DROIT ---
    rad_exc = math.radians(exc_deg)
    x_pin_exc = X_ECC_SHAFT + ECC_R * math.sin(rad_exc)
    z_pin_exc = Z_ECC_SHAFT + ECC_R * math.cos(rad_exc)
    arbre_obj.Placement = App.Placement(App.Vector(X_ECC_SHAFT, 0, Z_ECC_SHAFT), App.Rotation(App.Vector(0,1,0), exc_deg))

    # v6.9.2: noeud haut droit par intersection exacte des 2 cercles (bras
    # 160 mm autour du pivot fixe, bielle 175 mm autour du maneton).
    # Avant : formule approchee a x fixe (526,5) -> oeil de bielle decale
    # jusqu'a ~1 mm du maneton hors position verrouillee.
    x_node_fix, z_node_fix = solve_circle_intersection(
        X_APPUI_R, Z_AXIS, L_ARM, x_pin_exc, z_pin_exc, CONROD_L, pick_left=True)
    dxR = X_APPUI_R - x_node_fix
    dzR = z_node_fix - Z_AXIS
    ang_R = math.degrees(math.atan2(dzR, dxR))
    radR = math.radians(ang_R)

    xPivR = X_APPUI_R - 2.0 * dxR
    xNodeR = xPivR + dxR
    zNodeTopR = Z_AXIS + dzR
    zNodeBotR = Z_AXIS - dzR

    tilt_bielle = math.degrees(math.atan2(x_pin_exc - xNodeR, z_pin_exc - zNodeTopR))
    bielle_obj.Placement = App.Placement(App.Vector(xNodeR, 0, zNodeTopR), App.Rotation(App.Vector(0,1,0), tilt_bielle))

    xR = xPivR - 45.0
    p_right.Placement.Base = App.Vector(xR, 0.0, 0.0)
    axe_top_R.Placement.Base = App.Vector(xNodeR, 0.0, zNodeTopR)
    axe_bot_R.Placement.Base = App.Vector(xNodeR, 0.0, zNodeBotR)

    for idx in (1, 2):
        ptsR = [
            (xPivR, origami_facet_y(idx, 1), Z_AXIS, -ang_R),
            (xNodeR, origami_facet_y(idx, 2), zNodeTopR, ang_R),
            (xPivR, origami_facet_y(idx, 3), Z_AXIS, ang_R),
            (xNodeR, origami_facet_y(idx, 4), zNodeBotR, -ang_R)
        ]
        for j, (px, py, pz, ra) in enumerate(ptsR, 1):
            arms_R[(idx, j)].Placement = App.Placement(App.Vector(px, py, pz), App.Rotation(App.Vector(0,1,0), ra))

    # --- B. COTE GAUCHE (MODULE 1) : LEVIER FOURCHE -> LOSANGE GAUCHE ---
    radL = math.radians(ang_L)
    dxL, dzL = L_ARM * math.cos(radL), L_ARM * math.sin(radL)
    xPivL = X_APPUI_L + 2.0 * dxL
    xL = xPivL + 100.0
    p_left.Placement.Base = App.Vector(xL, 0.0, 0.0)

    xNodeL = X_APPUI_L + dxL
    zNodeTopL = Z_AXIS + dzL
    zNodeBotL = Z_AXIS - dzL

    axe_top_L.Placement.Base = App.Vector(xNodeL, 0.0, zNodeTopL)
    ratio_L = (ang_L - ANG_LOCK) / (ANG_RETRACT_L - ANG_LOCK)
    lev_tilt = -32.0 * (1.0 - ratio_L)
    levier_direct.Placement = App.Placement(App.Vector(xNodeL, 0.0, zNodeTopL), App.Rotation(App.Vector(0,1,0), lev_tilt))

    for idx in (1, 2):
        ptsL = [
            (X_APPUI_L, origami_facet_y(idx, 1), Z_AXIS, -ang_L),
            (xNodeL, origami_facet_y(idx, 2), zNodeTopL, ang_L),
            (X_APPUI_L, origami_facet_y(idx, 3), Z_AXIS, ang_L),
            (xNodeL, origami_facet_y(idx, 4), zNodeBotL, -ang_L)
        ]
        for j, (px, py, pz, ra) in enumerate(ptsL, 1):
            arms_L[(idx, j)].Placement = App.Placement(App.Vector(px, py, pz), App.Rotation(App.Vector(0,1,0), ra))

    # --- C. PEDALE <-> TRINGLE <-> MULTIPLICATEUR 1:8.03 <-> VOLANT 480 mm ---
    pedale_obj.Placement = App.Placement(App.Vector(X_PED_PIVOT, 0.0, Z_PED_PIVOT), App.Rotation(App.Vector(0,1,0), ped_deg))
    rad_ped = math.radians(ped_deg)
    x_ped_att = X_PED_PIVOT - R_PED_PIN * math.cos(rad_ped)
    z_ped_att = Z_PED_PIVOT + R_PED_PIN * math.sin(rad_ped)

    x_clk_att, z_clk_att = solve_circle_intersection(X_IN_SHAFT, Z_IN_SHAFT, R_IN_CRANK, x_ped_att, z_ped_att, L_PED_ROD, pick_left=True)
    ang_clk = math.degrees(math.atan2(x_clk_att - X_IN_SHAFT, z_clk_att - Z_IN_SHAFT))
    cliquet_obj.Placement = App.Placement(App.Vector(X_IN_SHAFT, 297.0, Z_IN_SHAFT), App.Rotation(App.Vector(0,1,0), ang_clk))

    tilt_tringle = math.degrees(math.atan2(x_clk_att - x_ped_att, z_clk_att - z_ped_att))
    tringle_obj.Placement = App.Placement(App.Vector(x_ped_att, 297.0, z_ped_att), App.Rotation(App.Vector(0,1,0), tilt_tringle))

    # v6.9.2: UN SEUL maitre de rotation, l'angle excentrique exc_deg.
    # Avant, le volant et le pignon de sortie tournaient a fw_deg (vitesse
    # independante) pendant que l'arbre tournait a exc_deg : le volant
    # n'etait visiblement pas entraine par l'arbre sur lequel il est monte.
    # v22 chaine courroie : entree (+exc/8, meme sens que la sortie, courroie
    # ouverte) ; fw_deg conserve pour compatibilite mais inutilise.
    phi_ecc = exc_deg
    phi_in = exc_deg / RATIO_TOT + PHI_IN
    shaft_in_obj.Placement = App.Placement(App.Vector(X_IN_SHAFT, 180.0, Z_IN_SHAFT), App.Rotation(App.Vector(0,1,0), phi_in))
    ratchet_obj.Placement = App.Placement(App.Vector(X_IN_SHAFT, 277.0, Z_IN_SHAFT), App.Rotation(App.Vector(0,1,0), phi_in))
    volant_obj.Placement = App.Placement(App.Vector(X_ECC_SHAFT, FLYWHEEL_Y, Z_ECC_SHAFT), App.Rotation(App.Vector(0,1,0), phi_ecc))
    # Cliquet pivotant : axe solidaire du bras (repere PAWL_LOCAL tourne de
    # ang_clk), corps oriente vers la dent du rochet (79,5 deg dans le repere
    # du bras) + soulevement cyclique quand il glisse sur les dents au retour.
    _ca = math.radians(ang_clk)
    _px, _pz = PAWL_LOCAL
    pawl_x = X_IN_SHAFT + _px * math.cos(_ca) + _pz * math.sin(_ca)
    pawl_z = Z_IN_SHAFT - _px * math.sin(_ca) + _pz * math.cos(_ca)
    _phase = ((phi_in - ang_clk) % (360.0 / 12.0)) / (360.0 / 12.0)
    # soulevement NEGATIF : la pointe sort de la denture (r~35) au retour,
    # puis retombe dans un creux a chaque pas de rochet (phase en dents de scie)
    pawl_obj.Placement = App.Placement(App.Vector(pawl_x, 277.0, pawl_z),
                                       App.Rotation(App.Vector(0,1,0), ang_clk + 79.5 - 12.0 * _phase))

    # v21 : couches dans l'auge gauche (suivent xL, versees auge reculee puis
    # avancees au poste) ; bloc fini au poste apres pressage (exc>=175),
    # qui descend de 12 mm quand la plaque de fond de l'auge se retire.
    _tipE = xL + 200.0
    _u = max(0.0, min(1.0, (173.1 - _tipE) / 40.0))
    _drop = -12.0 * _u * _u * (3.0 - 2.0 * _u) if _tipE < 173.1 else 0.0
    _zoff = 0.02 * min(0.0, y_brick) + _drop
    _settled = exc_deg >= 175.0
    for _i, _layer in enumerate(fill_layers):
        _layer.Placement.Base = App.Vector(xL, 0.0, 0.0)
        _lvo = getattr(_layer, "ViewObject", None)
        if _lvo is not None:
            try:
                _lvo.Visibility = bool(vis_brick and not _settled and pour > 0.03 + _i * 0.33)
            except Exception:
                pass
    block_final_obj.Placement.Base = App.Vector(X_COMP_L, y_brick, _zoff)
    vo2 = getattr(block_final_obj, "ViewObject", None)
    if vo2 is not None:
        try:
            vo2.Visibility = bool(vis_brick and _settled)
        except Exception:
            pass
    place_between(stream_obj, (xL + 100.0, 0.0, 800.0), (xL + 100.0, 0.0, 758.0))
    svo = getattr(stream_obj, "ViewObject", None)
    if svo is not None:
        try:
            svo.Visibility = (0.0 < pour < 1.0)
        except Exception:
            pass

# Placement initial & Export STEP complet v6.9
place_mechanisms(ANG_LOCK, 180.0, 0.0, True, 0.0, 0.0)
doc.recompute()
Import.export(objs, STEP_OUT)
print(f"=== EXPORT STEP v6.9 TERMINE : {STEP_OUT} ===")

if SAVE_FCSTD:
    fcstd_out = os.path.splitext(STEP_OUT)[0] + ".FCStd"
    doc.saveAs(fcstd_out)
    print(f"=== FCSTD SAUVEGARDE : {fcstd_out} ===")

v1 = appui_G_obj.Shape.common(levier_direct.Shape).Volume
v2 = p_left.Shape.common(p_right.Shape).Volume
print(f"AUDIT COLLISION v6.9 -> Appui_G/Levier: {v1:.3f} mm3 | PistonG/PistonD: {v2:.3f} mm3")

if ANIMATE and App.GuiUp and Gui is not None:
    try:
        Gui.activeDocument().activeView().viewIsometric()
        Gui.activeDocument().activeView().fitAll()
    except Exception:
        pass

# =========================================================================
# 6. SIMULATION TEMPS REEL DU CYCLE COMPLET
# =========================================================================
state = {"t": 0.0, "fw": 0.0}
def smoothstep(p):
    p = max(0.0, min(1.0, p))
    return 0.5 - 0.5 * math.cos(math.pi * p)

def step_v69():
    try:
        t = state["t"]
        state["t"] = (t + 0.00175) % 1.0
        state["fw"] = (state["fw"] + 32.0) % 3600.0
        pour = 0.0

        # v21 : dose jaugee versee dans l'auge gauche reculee (dessus ouvert),
        # avance de l'auge sous la plaque du piston droit, pressage droit qui
        # ferme le haut, retraits demoulage, sortie avant sur la rampe.
        if t < 0.06:
            angL, exc_deg, yB, visB, ped = ANG_RETRACT_L, 0.0, 0.0, False, 0.0
        elif t < 0.28:
            angL, exc_deg, yB, visB, ped = ANG_RETRACT_L, 0.0, 0.0, True, 0.0
            pour = smoothstep((t - 0.06) / 0.22)
        elif t < 0.40:
            p = smoothstep((t - 0.28) / 0.12)
            angL = ANG_RETRACT_L - (ANG_RETRACT_L - ANG_LOCK) * p
            exc_deg, yB, visB, ped, pour = 0.0, 0.0, True, 0.0, 1.0
        elif t < 0.55:
            p = smoothstep((t - 0.40) / 0.15)
            angL, exc_deg, yB, visB, ped, pour = ANG_LOCK, 180.0 * p, 0.0, True, -18.0 * math.sin(p * math.pi), 1.0
        elif t < 0.62:
            angL, exc_deg, yB, visB, ped, pour = ANG_LOCK, 180.0, 0.0, True, 0.0, 1.0
        elif t < 0.74:
            p = smoothstep((t - 0.62) / 0.12)
            angL = ANG_LOCK + p * (ANG_RETRACT_L - ANG_LOCK)
            exc_deg, yB, visB, ped, pour = 180.0, 0.0, True, 0.0, 1.0
        elif t < 0.82:
            p = smoothstep((t - 0.74) / 0.08)
            angL, exc_deg, yB, visB, ped, pour = ANG_RETRACT_L, 180.0 + 180.0 * p, 0.0, True, 0.0, 1.0
        elif t < 0.92:
            p = smoothstep((t - 0.82) / 0.10)
            angL, exc_deg, yB, visB, ped, pour = ANG_RETRACT_L, 360.0, -335.0 * p, True, 0.0, 1.0
        else:
            p = smoothstep((t - 0.92) / 0.08)
            angL, exc_deg, yB, visB, ped, pour = ANG_RETRACT_L, 360.0, -335.0, (p < 0.35), 0.0, 1.0

        place_mechanisms(angL, exc_deg, yB, visB, exc_deg, ped, pour)
        doc.recompute()
        if Gui is not None:
            try:
                Gui.updateGui()
            except Exception:
                pass
    except Exception as e:
        App._v69_timer.stop()
        print("Arret animation v6.9:", e)

if ANIMATE and App.GuiUp and Gui is not None and QtCore is not None:
    if hasattr(App, "_v69_timer"):
        App._v69_timer.stop()
    App._v69_step = step_v69
    App._v69_timer = QtCore.QTimer(Gui.getMainWindow())
    App._v69_timer.timeout.connect(App._v69_step)
    App._v69_timer.start(35)
    print("SIMULATION v6.9 (ARCHITECTURE PROPRE + EXPORT STEP NOMME) DEMARREE !")
else:
    print("Mode headless / animation desactivee (build + export OK).")
