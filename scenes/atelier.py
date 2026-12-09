"""Décor du héros : l'atelier d'expédition d'une boutique en ligne, dans un loft.

Tout ce qui se voit autour du bureau vient de scans réels (Poly Haven, CC0,
assets/ph_models et assets/ph) : rayonnages acier et bois, plantes, fauteuil,
lampes, cartons, fournitures. Les matières des murs, du sol et du plafond sont
des photos scannées (brique peinte, béton ciré, plâtre), recolorées ici. Dehors,
une vraie photo 360° (HDRI) d'une rue de Londres, vue par les verrières ; le
soleil entre par la verrière du fond et pose ses carreaux de lumière au sol.

Les colis Resolvfy (lib.make_parcel) remplissent les étagères : leurs hauteurs
sont mesurées par lancer de rayons sur les modèles scannés, pour que chaque colis
repose exactement sur sa tablette.

build(floor, desk, desk_z, hinge_y, oak, steel) ; lighting(sun) ; repère de summit.py (caméra vers +y).
"""
import math
import random

import bpy
from mathutils import Vector

import lib

MODELS = lib.ASSETS / 'ph_models'
PH = lib.ASSETS / 'ph'
HDRI = lib.ASSETS / 'bethnal_green_entrance_4k.exr'
# Vue de la verrière : Midtown Manhattan photographié en hauteur (Pexels n° 27100687, licence Pexels :
# usage commercial libre, sans attribution), 6000 × 4000, horizon à 37 % du haut, champ horizontal ≈ 66°.
CITY = lib.ASSETS / 'vue' / 'nyc_27100687.jpg'
CITY_HFOV, CITY_HORIZON, CITY_AIM = 50.0, 0.37, 7.0  # photo un peu resserrée ; centre à 7° à droite de l'axe
CITY_RISE = 6.5  # horizon 6,5° au-dessus de l'œil : les tours dépassent la ligne d'horizon, on est à leur hauteur

ROOM_X0, ROOM_X1 = -5.4, 5.6
BACK_Y, FRONT_Y = 8.0, -2.4
CEIL = 4.1
WALL_T = 0.34

WIN_X0, WIN_X1, WIN_Z0, WIN_Z1 = -0.95, 2.75, 0.82, 3.55   # verrière du fond
SIDE_Y0, SIDE_Y1 = 2.4, 6.9                                  # verrière du mur gauche (hors champ : lumière)
FRONT_X0, FRONT_X1 = -2.6, 2.6                               # baie derrière la caméra (lumière d'appoint)
WORLD_ROT = 90.0


# ----------------------------------------------------------------------------- matières scannées
def _maps(t, folder, vec):
    name = folder.name
    out = {}
    for key, cs in (('Diffuse', 'sRGB'), ('nor_gl', 'Non-Color'), ('Rough', 'Non-Color'), ('AO', 'Non-Color')):
        p = folder / f'{name}_{key}.jpg'
        if not p.exists():
            continue
        img = lib.node(t, 'ShaderNodeTexImage')
        img.image = lib.load_image(p, cs)
        img.projection = 'BOX'
        img.projection_blend = 0.15
        t.links.new(vec, img.inputs['Vector'])
        out[key] = img.outputs['Color']
    p = folder / f'{name}_Displacement.png'
    if p.exists():
        img = lib.node(t, 'ShaderNodeTexImage')
        img.image = lib.load_image(p, 'Non-Color')
        img.projection = 'BOX'
        img.projection_blend = 0.15
        t.links.new(vec, img.inputs['Vector'])
        out['Displacement'] = img.outputs['Color']
    return out


def _vec(t, size_m, offset=(0, 0, 0)):
    """Coordonnées objet (en mètres, transformations appliquées) ramenées à la taille réelle du scan."""
    tc = lib.node(t, 'ShaderNodeTexCoord')
    mp = lib.node(t, 'ShaderNodeMapping')
    mp.inputs['Location'].default_value = offset
    mp.inputs['Scale'].default_value = (1 / size_m,) * 3
    t.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    return mp.outputs['Vector'], tc


def _ramp(t, fac, c0, c1, p0=0.0, p1=1.0):
    r = lib.node(t, 'ShaderNodeValToRGB')
    r.color_ramp.elements[0].position = p0
    r.color_ramp.elements[1].position = p1
    r.color_ramp.elements[0].color = lib.srgb(c0)
    r.color_ramp.elements[1].color = lib.srgb(c1)
    t.links.new(fac, r.inputs['Fac'])
    return r.outputs['Color']


def _lum(t, color):
    bw = lib.node(t, 'ShaderNodeRGBToBW')
    t.links.new(color, bw.inputs['Color'])
    return bw.outputs['Val']


def _normal(t, m, b, strength, bump_from=None, bump_strength=0.0, distance=0.003):
    nm = lib.node(t, 'ShaderNodeNormalMap')
    nm.inputs['Strength'].default_value = strength
    t.links.new(m['nor_gl'], nm.inputs['Color'])
    out = nm.outputs['Normal']
    if bump_from is not None:
        bp = lib.node(t, 'ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump_strength
        bp.inputs['Distance'].default_value = distance
        t.links.new(bump_from, bp.inputs['Height'])
        t.links.new(out, bp.inputs['Normal'])
        out = bp.outputs['Normal']
    t.links.new(out, b.inputs['Normal'])


def painted_brick(name, offset=(0, 0, 0)):
    """Brique peinte (scan Poly Haven, peinture bleue) repeinte en blanc cassé : la peinture garde
    ses irrégularités, les joints restent creusés et plus sombres."""
    mat, t, b = lib.new_material(name)
    vec, _ = _vec(t, 1.8, offset)
    m = _maps(t, PH / 'painted_brick', vec)
    lum = _lum(t, m['Diffuse'])
    col = _ramp(t, lum, '#b9b4aa', '#f6f4ef', 0.08, 0.5)
    mix, fac, a, c, out = lib.mix_rgb(t, 'MULTIPLY')
    fac.default_value = 0.35
    t.links.new(col, a)
    t.links.new(m['AO'], c)
    t.links.new(out, b.inputs['Base Color'])
    rr = lib.node(t, 'ShaderNodeMapRange')
    rr.inputs['To Min'].default_value = 0.62
    rr.inputs['To Max'].default_value = 0.92
    t.links.new(m['Rough'], rr.inputs['Value'])
    t.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    _normal(t, m, b, 1.0, m.get('Displacement'), 0.5, 0.012)
    return mat


def polished_concrete():
    """Béton ciré gris chaud : scan de sol béton, désaturé et éclairci, rugosité basse et variable
    (reflets flous des verrières), grandes nuances qui cassent la répétition du motif."""
    mat, t, b = lib.new_material('beton_cire')
    vec, tc = _vec(t, 2.0)
    m = _maps(t, PH / 'concrete_floor_02', vec)
    hsv = lib.node(t, 'ShaderNodeHueSaturation')
    hsv.inputs['Saturation'].default_value = 0.45
    hsv.inputs['Value'].default_value = 1.6
    flat, ffac, fa, fc, fout = lib.mix_rgb(t, 'MIX')
    ffac.default_value = 0.55
    t.links.new(m['Diffuse'], fa)
    fc.default_value = lib.srgb('#77736c')
    t.links.new(fout, hsv.inputs['Color'])
    big = lib.node(t, 'ShaderNodeTexNoise')
    big.inputs['Scale'].default_value = 0.22
    big.inputs['Detail'].default_value = 3.0
    t.links.new(tc.outputs['Object'], big.inputs['Vector'])
    shade = _ramp(t, big.outputs['Fac'], '#c9c6c0', '#ffffff', 0.3, 0.7)
    mix, fac, a, c, out = lib.mix_rgb(t, 'MULTIPLY')
    fac.default_value = 1.0
    t.links.new(hsv.outputs['Color'], a)
    t.links.new(shade, c)
    t.links.new(out, b.inputs['Base Color'])
    rr = lib.node(t, 'ShaderNodeMapRange')
    rr.inputs['To Min'].default_value = 0.13
    rr.inputs['To Max'].default_value = 0.46
    t.links.new(m['Rough'], rr.inputs['Value'])
    t.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    _normal(t, m, b, 0.35)
    b.inputs['Coat Weight'].default_value = 0.35
    b.inputs['Coat Roughness'].default_value = 0.18
    return mat


def plaster():
    mat, t, b = lib.new_material('platre')
    vec, _ = _vec(t, 1.0)
    m = _maps(t, PH / 'white_plaster_02', vec)
    col = _ramp(t, _lum(t, m['Diffuse']), '#d9d6cf', '#f4f2ee', 0.2, 0.8)
    t.links.new(col, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.92
    _normal(t, m, b, 0.6)
    return mat


def glass():
    mat, t, b = lib.new_material('vitre')
    b.inputs['Base Color'].default_value = (0.96, 0.98, 0.98, 1)
    b.inputs['Roughness'].default_value = 0.0
    b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['IOR'].default_value = 1.52
    return mat


# ----------------------------------------------------------------------------- modèles scannés
_LIB = {}


def asset(name, scale=1.0, anchor='bottom'):
    """Importe un modèle glTF une seule fois dans une collection cachée ; renvoie (collection, taille).
    L'origine de l'instance est le centre du dessous (ou du dessus pour une suspension)."""
    if name in _LIB:
        return _LIB[name]
    coll = bpy.data.collections.new('lib_' + name)
    bpy.context.scene.collection.children.link(coll)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(next((MODELS / name).glob('*.gltf'))))
    new = [o for o in bpy.data.objects if o not in before]
    for o in new:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
        if o.parent is None:
            o.location *= scale
            o.scale *= scale
        if o.type == 'MESH':
            for p in o.data.polygons:
                p.use_smooth = True
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == 'MESH' for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    coll.instance_offset = ((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, hi.z if anchor == 'top' else lo.z)
    bpy.context.view_layer.layer_collection.children[coll.name].exclude = True
    _LIB[name] = (coll, hi - lo)
    return _LIB[name]


def put(name, loc, rot=0.0, scale=1.0, lib_scale=1.0, anchor='bottom'):
    coll, size = asset(name, lib_scale, anchor)
    e = bpy.data.objects.new(name, None)
    e.instance_type = 'COLLECTION'
    e.instance_collection = coll
    lib.link(e)
    e.location = loc
    e.rotation_euler.z = math.radians(rot)
    e.scale = (scale,) * 3
    return e, size * scale


def levels_at(x, y, top, floor):
    """Hauteurs des tablettes sous (x, y) : lancers de rayons verticaux successifs."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    sc = bpy.context.scene
    out, z = [], top
    while z > floor + 0.02:
        hit, loc, nor, _i, _o, _m = sc.ray_cast(dg, Vector((x, y, z)), Vector((0, 0, -1)))
        if not hit:
            break
        if nor.z > 0.8:
            out.append(loc.z)
        z = loc.z - 0.045
    return sorted(out)


# ----------------------------------------------------------------------------- géométrie
def box(name, size, center, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        bv = o.modifiers.new('bevel', 'BEVEL')
        bv.width = bevel
        bv.segments = 2
        bv.limit_method = 'ANGLE'
    o.data.materials.append(mat)
    return o


def wall(name, axis, fixed, a0, a1, z0, z1, hole, mat):
    """Mur de a0 à a1 (le long de x ou y), percé de hole = (h0, h1, hz0, hz1) ou None."""
    def piece(p0, p1, q0, q1, tag):
        if p1 - p0 < 1e-4 or q1 - q0 < 1e-4:
            return
        c = (p0 + p1) / 2, (q0 + q1) / 2
        if axis == 'x':
            box(f'{name}_{tag}', (p1 - p0, WALL_T, q1 - q0), (c[0], fixed, c[1]), mat)
        else:
            box(f'{name}_{tag}', (WALL_T, p1 - p0, q1 - q0), (fixed, c[0], c[1]), mat)
    if not hole:
        piece(a0, a1, z0, z1, 'plein')
        return
    h0, h1, hz0, hz1 = hole
    piece(a0, h0, z0, z1, 'g')
    piece(h1, a1, z0, z1, 'd')
    piece(h0, h1, z0, hz0, 'bas')
    piece(h0, h1, hz1, z1, 'haut')


def steel_window(axis, fixed, h0, h1, z0, z1, steel, glass_mat, sill, cols, rows):
    """Verrière d'atelier : cadre et petits bois en T d'acier noir, vitrage simple, appui en béton."""
    def bar(p, q, lp, lq, depth, off=0.0):
        if axis == 'x':
            box('verriere', (lp, depth, lq), (p, fixed + off, q), steel, bevel=0.002)
        else:
            box('verriere', (depth, lp, lq), (fixed + off, p, q), steel, bevel=0.002)
    for k in range(cols + 1):
        p = h0 + (h1 - h0) * k / cols
        edge = k in (0, cols)
        bar(p, (z0 + z1) / 2, 0.06 if edge else 0.032, z1 - z0, 0.07 if edge else 0.05)
        if not edge:
            bar(p, (z0 + z1) / 2, 0.012, z1 - z0, 0.085)  # âme du T
    for k in range(rows + 1):
        q = z0 + (z1 - z0) * k / rows
        edge = k in (0, rows)
        bar((h0 + h1) / 2, q, h1 - h0, 0.06 if edge else 0.032, 0.07 if edge else 0.05)
        if not edge:
            bar((h0 + h1) / 2, q, h1 - h0, 0.012, 0.085)
    if axis == 'x':
        g = box('vitre', (h1 - h0, 0.006, z1 - z0), ((h0 + h1) / 2, fixed + 0.012, (z0 + z1) / 2), glass_mat)
        box('appui', (h1 - h0 + 0.1, WALL_T + 0.06, 0.05), ((h0 + h1) / 2, fixed - 0.03, z0 - 0.025), sill, bevel=0.004)
    else:
        g = box('vitre', (0.006, h1 - h0, z1 - z0), (fixed, (h0 + h1) / 2, (z0 + z1) / 2), glass_mat)
    # La vitre reflète la pièce mais laisse passer le soleil et la lumière du jour.
    g.visible_shadow = False
    g.visible_diffuse = False
    g.visible_volume_scatter = False


def portal(name, loc, size, rot):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = 'RECTANGLE'
    ld.size, ld.size_y = size
    for owner in (ld, getattr(ld, 'cycles', None)):
        if owner is not None and hasattr(owner, 'is_portal'):
            owner.is_portal = True
    o = lib.link(bpy.data.objects.new(name, ld))
    o.location = loc
    o.rotation_euler = rot
    return o


def i_beam(y, x0, x1, z_top, steel):
    """Poutre IPE en acier sous le plafond."""
    L, cx = x1 - x0, (x0 + x1) / 2
    box('ipe_haut', (L, 0.16, 0.012), (cx, y, z_top - 0.006), steel)
    box('ipe_ame', (L, 0.008, 0.276), (cx, y, z_top - 0.15), steel)
    box('ipe_bas', (L, 0.16, 0.012), (cx, y, z_top - 0.294), steel)


def cable(points, radius, mat, name='cable'):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = 4
    cu.resolution_u = 24
    sp = cu.splines.new('BEZIER')
    sp.bezier_points.add(len(points) - 1)
    for bp, p in zip(sp.bezier_points, points):
        bp.co = p
        bp.handle_left_type = bp.handle_right_type = 'AUTO'
    cu.materials.append(mat)
    return lib.link(bpy.data.objects.new(name, cu))


# ----------------------------------------------------------------------------- rayonnages chargés
PARCEL_SIZES = [(0.40, 0.30, 0.26), (0.32, 0.24, 0.20), (0.30, 0.22, 0.17), (0.44, 0.32, 0.30), (0.25, 0.19, 0.14),
                (0.36, 0.27, 0.22), (0.28, 0.28, 0.28)]


def fill_level(x0, x1, y, z, room, depth, rng, tag, front_y, density=1.0):
    """Range des colis Resolvfy de x0 à x1 sur une tablette (z), sous une hauteur libre room."""
    x = x0 + rng.uniform(0.0, 0.05)
    n = 0
    while True:
        cands = [s for s in PARCEL_SIZES if s[2] < room - 0.015 and min(s[0], s[1]) < depth - 0.04]
        if not cands:
            return
        w, d, h = rng.choice(cands)
        if d > depth - 0.04 or (rng.random() < 0.4 and w < depth - 0.04):  # parfois posé de côté
            w, d = d, w
        if x + w > x1:
            return
        if rng.random() < 0.07 * (2 - density) ** 2:  # un vide, comme sur une vraie étagère
            x += rng.uniform(0.12, 0.25)
            continue
        n += 1
        yy = front_y + d / 2 + rng.uniform(0.01, 0.05)
        lib.make_parcel(W=w, D=d, H=h, name=f'p_{tag}_{n}', seed=(hash((tag, n)) % 997) + 1,
                        label=(0.03, 0.02, 90) if rng.random() < 0.6 else None,
                        location=(x + w / 2, yy, z), rotation=rng.uniform(-3.5, 3.5),
                        tone=rng.uniform(0.9, 1.07), logo_face='-Y')
        if room - h > 0.2 and rng.random() < 0.6:
            w2, d2, h2 = w * rng.uniform(0.7, 0.85), d * 0.85, min(0.16, room - h - 0.04)
            n += 1
            lib.make_parcel(W=w2, D=d2, H=h2, name=f'p_{tag}_{n}', seed=(hash((tag, n)) % 997) + 1, label=None,
                            location=(x + w / 2 + rng.uniform(-0.02, 0.02), yy, z + h), rotation=rng.uniform(-9, 9),
                            tone=rng.uniform(0.9, 1.07), logo_face='-Y')
        x += w + rng.uniform(0.025, 0.06)


def shelving_left(floor, rng):
    """Trois rayonnages acier noir et bois clair côte à côte, à gauche de la verrière."""
    xs = [-4.42, -3.31, -2.20]
    shelf_y = BACK_Y - 0.27
    for x in xs:
        e, size = put('steel_frame_shelves_01', (x, shelf_y, floor), lib_scale=0.1)
    w, d = size.x, size.y
    front = shelf_y - d / 2 + 0.02
    report = []
    for i, x in enumerate(xs):
        lv = [z for z in levels_at(x, shelf_y, floor + 2.6, floor) if z > floor + 0.05]
        report.append([round(z, 3) for z in lv])
        for k, z in enumerate(lv):
            room = (lv[k + 1] - z - 0.035) if k + 1 < len(lv) else 0.36
            if k + 1 == len(lv):  # dessus du rayonnage
                if i == 0:
                    put('potted_plant_02', (x + 0.05, shelf_y, z), rot=200, scale=0.8)
                elif i == 1:
                    fill_level(x - w / 2 + 0.08, x + 0.15, shelf_y, z, room, d, rng, f'top{i}', front, density=0.6)
                    put('ceramic_vase_01', (x + 0.33, shelf_y, z), rot=30, scale=0.85)
                continue
            if k == 0 and i == 0:  # tablette basse : caisse et vieux carton
                put('plastic_crate_01', (x - 0.25, shelf_y + 0.02, z), rot=90)
                put('cardboard_box_01', (x + 0.22, shelf_y, z), rot=88, scale=0.82)
                continue
            if k == 0 and i == 2:
                put('cardboard_box_01', (x - 0.2, shelf_y, z), rot=-92, scale=0.78)
                fill_level(x + 0.05, x + w / 2 - 0.05, shelf_y, z, room, d, rng, f's{i}{k}', front)
                continue
            fill_level(x - w / 2 + 0.05, x + w / 2 - 0.05, shelf_y, z, room, d, rng, f's{i}{k}', front)
    print('TABLETTES gauche', report, 'taille', tuple(round(v, 3) for v in size))


def shelving_right(floor, rng):
    """Grand rayonnage acier et bois à tiroirs, à droite de la verrière."""
    x, y = 4.36, BACK_Y - 0.38
    e, size = put('steel_frame_shelves_03', (x, y, floor))
    front = y - size.y / 2 + 0.03
    x0 = x - size.x / 2
    bays = [(x0 + 0.05, x0 + 0.78), (x0 + 0.86, x0 + 1.52), (x0 + 1.60, x0 + size.x - 0.05)]
    report = []
    for b, (a0, a1) in enumerate(bays):
        lv = [z for z in levels_at((a0 + a1) / 2, y, floor + 2.6, floor) if z > floor + 0.05]
        report.append([round(z, 3) for z in lv])
        for k, z in enumerate(lv):
            room = (lv[k + 1] - z - 0.035) if k + 1 < len(lv) else 0.32
            if k + 1 == len(lv) and b == 2:
                put('potted_plant_04', (a1 - 0.2, y, z), rot=40, scale=1.4)
                fill_level(a0, a1 - 0.36, y, z, room, size.y, rng, f'r{b}{k}', front, density=0.5)
                continue
            if room < 0.16:
                continue
            fill_level(a0, a1, y, z, room, size.y, rng, f'r{b}{k}', front)
    print('TABLETTES droite', report, 'taille', tuple(round(v, 3) for v in size))


def pendants(desk_x, desk_y, top, ceiling):
    """Deux suspensions industrielles au-dessus du bureau, ampoules chaudes allumées."""
    for x in (desk_x - 0.55, desk_x + 0.85):
        e, size = put('hanging_industrial_lamp', (x, desk_y + 0.55, top), rot=20, anchor='top', scale=0.9)
        lamp = bpy.data.lights.new('ampoule', 'POINT')
        lamp.energy = 35.0
        lamp.shadow_soft_size = 0.04
        lamp.color = lib.srgb('#ffcb8a')[:3]
        o = lib.link(bpy.data.objects.new('ampoule', lamp))
        o.location = (x, desk_y + 0.55, top - size.z + 0.09)
        # Câble textile noir du plafond jusqu'au haut de la suspension.
        cord = lib.simple_material('cable_textile', '#121213', rough=0.7)
        cable([(x, desk_y + 0.55, ceiling - 0.005), (x, desk_y + 0.55, top - 0.01)], 0.0035, cord, 'cable_suspension')


def desk_dressing(desk, desk_z, hinge_y, floor):
    """Le bureau d'un marchand qui travaille : lampe, crayons, plante grasse, câble MagSafe."""
    y = desk.y
    put('desk_lamp_arm_01', (0.82, y + 0.24, desk_z), rot=-120, scale=0.8)
    put('stationery_supplies', (0.63, y - 0.04, desk_z), rot=-35)
    put('potted_plant_04', (0.56, y + 0.24, desk_z), rot=10)
    # Câble MagSafe (tressé, argent) : du flanc gauche du portable vers l'arrière du bureau, puis au sol.
    port = (-0.1563, hinge_y - 0.028, desk_z + 0.0058)
    braid = lib.simple_material('cable_tresse', '#d4d4d1', rough=0.62)
    alu = lib.simple_material('magsafe', '#bfc1c4', rough=0.28, metal=1.0)
    box('magsafe', (0.016, 0.0055, 0.0045), (port[0] - 0.008, port[1], port[2]), alu, bevel=0.0012)
    back = y + 0.35
    cable([(port[0] - 0.016, port[1], port[2]), (-0.21, port[1] + 0.01, desk_z + 0.0018),
           (-0.235, hinge_y + 0.12, desk_z + 0.0018), (-0.22, back - 0.03, desk_z + 0.0018),
           (-0.21, back + 0.02, desk_z - 0.04), (-0.18, back + 0.09, floor + 0.35),
           (-0.12, back + 0.2, floor + 0.003), (0.15, back + 0.9, floor + 0.003), (0.5, BACK_Y - 0.06, floor + 0.003)],
          0.0017, braid, 'cable_magsafe')


def floor_props(floor, rng):
    """Coin lecture à gauche (fauteuil, grande plante) et chariot d'envois du jour à droite."""
    put('modern_arm_chair_01', (-1.95, 4.75, floor), rot=-55)
    put('potted_plant_01', (-2.75, 5.35, floor), rot=70, scale=1.15)
    put('potted_plant_01', (-1.25, BACK_Y - 0.5, floor), rot=160, scale=1.25)
    # Envois du jour, empilés au sol à droite du bureau.
    stack = [(2.15, 5.55, 0.0, 0.46, 0.34, 0.32, 8), (2.62, 5.5, 0.0, 0.44, 0.32, 0.30, -4), (2.4, 5.95, 0.0, 0.5, 0.36, 0.34, 3),
             (2.2, 5.56, 0.32, 0.38, 0.29, 0.26, 12), (2.6, 5.52, 0.30, 0.36, 0.27, 0.22, -9), (2.38, 5.6, 0.58, 0.30, 0.22, 0.18, 4),
             (2.42, 5.95, 0.34, 0.40, 0.30, 0.24, -6)]
    for i, (x, y, z, w, d, h, r) in enumerate(stack):
        lib.make_parcel(W=w, D=d, H=h, name=f'p_pile_{i}', seed=520 + i, label=(0.04, 0.03, 90) if i % 2 == 0 else None,
                        location=(x, y, floor + z), rotation=r + rng.uniform(-2, 2), tone=rng.uniform(0.94, 1.05),
                        logo_face='-Y')


def city_view(eye_z, dist=68.0, strength=0.35):
    """La ville derrière les vitres : la photo sur un grand panneau lointain, à l'échelle angulaire de
    l'objectif qui l'a prise, horizon à hauteur d'œil (on est dans une tour, au même niveau que les toits).
    Vue seulement par la caméra et dans les reflets ; la lumière du jour reste celle de l'HDRI."""
    W = 2 * dist * math.tan(math.radians(CITY_HFOV / 2))
    H = W * 4000 / 6000
    cx = dist * math.tan(math.radians(CITY_AIM))
    cz = eye_z + dist * math.tan(math.radians(CITY_RISE)) - (0.5 - CITY_HORIZON) * H
    mat, t, b = lib.new_material('vue_manhattan')
    for n in list(t.nodes):
        if n.type == 'BSDF_PRINCIPLED':
            t.nodes.remove(n)
    out = next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL')
    img = lib.node(t, 'ShaderNodeTexImage')
    img.image = lib.load_image(CITY, 'sRGB')
    img.extension = 'EXTEND'
    em = lib.node(t, 'ShaderNodeEmission')
    em.inputs['Strength'].default_value = strength
    t.links.new(img.outputs['Color'], em.inputs['Color'])
    t.links.new(em.outputs['Emission'], out.inputs['Surface'])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(cx, BACK_Y + dist, cz), rotation=(math.radians(90), 0, 0))
    o = bpy.context.active_object
    o.name = 'vue_manhattan'
    o.scale = (W, H, 1)
    o.data.materials.append(mat)
    o.visible_diffuse = False
    o.visible_shadow = False
    o.visible_volume_scatter = False
    return o


# ----------------------------------------------------------------------------- pièce et lumière
def lighting(sun_strength=4.5):
    """Jour réel : HDRI d'une rue de Londres (vue par les verrières, éclaire la pièce) et soleil
    derrière à gauche qui traverse la verrière du fond."""
    lib.world_hdri(HDRI, strength=1.0, rotation=WORLD_ROT)
    return lib.sun_light(32.0, -22.0, strength=sun_strength, color='#fff0dc', angle=0.55)


def build(floor, desk, desk_z, hinge_y, eye_z=None):
    rng = random.Random(7)
    brick = painted_brick('brique_peinte')
    brick_side = painted_brick('brique_peinte_cote', offset=(0.37, 0.11, 0.0))
    ceiling = plaster()
    win_steel = lib.simple_material('acier_verriere', '#141517', rough=0.38, metal=0.6)
    beam_steel = lib.simple_material('acier_poutre', '#1b1c1e', rough=0.5, metal=0.55)
    gl = glass()

    bpy.ops.mesh.primitive_plane_add(size=1, location=((ROOM_X0 + ROOM_X1) / 2, (FRONT_Y + BACK_Y) / 2, floor))
    fl = bpy.context.active_object
    fl.name = 'sol'
    fl.scale = (ROOM_X1 - ROOM_X0 + 1, BACK_Y - FRONT_Y + 1, 1)
    bpy.ops.object.transform_apply(scale=True)
    fl.data.materials.append(polished_concrete())

    top = floor + CEIL
    wall('mur_fond', 'x', BACK_Y + WALL_T / 2, ROOM_X0 - WALL_T, ROOM_X1 + WALL_T, floor, top,
         (WIN_X0, WIN_X1, floor + WIN_Z0, floor + WIN_Z1), brick)
    wall('mur_gauche', 'y', ROOM_X0 - WALL_T / 2, FRONT_Y, BACK_Y, floor, top,
         (SIDE_Y0, SIDE_Y1, floor + WIN_Z0, floor + WIN_Z1), brick_side)
    wall('mur_droit', 'y', ROOM_X1 + WALL_T / 2, FRONT_Y, BACK_Y, floor, top, None, brick_side)
    wall('mur_avant', 'x', FRONT_Y - WALL_T / 2, ROOM_X0 - WALL_T, ROOM_X1 + WALL_T, floor, top,
         (FRONT_X0, FRONT_X1, floor + WIN_Z0, floor + WIN_Z1), brick_side)
    box('plafond', (ROOM_X1 - ROOM_X0 + 2 * WALL_T, BACK_Y - FRONT_Y + 2 * WALL_T, 0.2),
        ((ROOM_X0 + ROOM_X1) / 2, (FRONT_Y + BACK_Y) / 2, top + 0.1), ceiling)
    for y in (0.6, 3.4, 6.2):
        i_beam(y, ROOM_X0, ROOM_X1, top, beam_steel)

    sill = lib.simple_material('appui_beton', '#b9b5ad', rough=0.7)
    steel_window('x', BACK_Y + 0.05, WIN_X0, WIN_X1, floor + WIN_Z0, floor + WIN_Z1, win_steel, gl, sill, cols=6, rows=4)
    steel_window('y', ROOM_X0 - 0.05, SIDE_Y0, SIDE_Y1, floor + WIN_Z0, floor + WIN_Z1, win_steel, gl, sill, cols=7, rows=4)
    steel_window('x', FRONT_Y - 0.05, FRONT_X0, FRONT_X1, floor + WIN_Z0, floor + WIN_Z1, win_steel, gl, sill, cols=8, rows=4)
    zc = floor + (WIN_Z0 + WIN_Z1) / 2
    portal('portail_fond', ((WIN_X0 + WIN_X1) / 2, BACK_Y + WALL_T + 0.02, zc), (WIN_X1 - WIN_X0, WIN_Z1 - WIN_Z0),
           (math.radians(-90), 0, 0))
    portal('portail_gauche', (ROOM_X0 - WALL_T - 0.02, (SIDE_Y0 + SIDE_Y1) / 2, zc), (WIN_Z1 - WIN_Z0, SIDE_Y1 - SIDE_Y0),
           (0, math.radians(-90), 0))
    portal('portail_avant', ((FRONT_X0 + FRONT_X1) / 2, FRONT_Y - WALL_T - 0.02, zc), (FRONT_X1 - FRONT_X0, WIN_Z1 - WIN_Z0),
           (math.radians(90), 0, 0))

    city_view(floor + 1.555 if eye_z is None else eye_z)
    shelving_left(floor, rng)
    shelving_right(floor, rng)
    floor_props(floor, rng)
    pendants(desk.x, desk.y, top - 0.78, top)  # bas des abat-jour vers 2,2 m
    desk_dressing(desk, desk_z, hinge_y, floor)
