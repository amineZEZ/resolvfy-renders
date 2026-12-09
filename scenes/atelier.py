"""Décor du héros : l'atelier d'expédition d'une boutique en ligne, dans un loft.

Ce que fait Resolvfy (suivre les colis, prévenir les clients) se voit autour du
bureau : étagères de colis Resolvfy prêts à partir, palette d'envois du jour,
lumière du jour par une verrière d'atelier. Tout est procédural (aucun
téléchargement) : brique peinte, béton ciré à joints sciés, acier noir.

build(floor_z, desk_y, sun_rot, sun_elev) ; repère de summit.py (caméra vers +y).
"""
import math
import random

import bpy
from mathutils import Vector

import lib

ROOM_X0, ROOM_X1 = -5.4, 5.6
BACK_Y = 8.0
FRONT_Y = -2.2
CEIL = 4.2
WALL_T = 0.3

WIN_X0, WIN_X1, WIN_Z0, WIN_Z1 = -0.4, 3.6, 0.9, 3.55        # verrière du mur du fond (au-dessus du plancher)
SIDE_Y0, SIDE_Y1 = 2.6, 7.2                                    # baie du mur gauche, même hauteur


# ----------------------------------------------------------------------------- matériaux
def _coords(t, horizontal):
    """Vecteur (horizontal, z) d'un mur : horizontal = 'x' ou 'y' (coordonnées objet)."""
    tc = lib.node(t, 'ShaderNodeTexCoord')
    sep = lib.node(t, 'ShaderNodeSeparateXYZ')
    t.links.new(tc.outputs['Object'], sep.inputs[0])
    comb = lib.node(t, 'ShaderNodeCombineXYZ')
    t.links.new(sep.outputs['X' if horizontal == 'x' else 'Y'], comb.inputs['X'])
    t.links.new(sep.outputs['Z'], comb.inputs['Y'])
    return comb.outputs[0], tc


def brick_wall(name, horizontal):
    """Brique peinte en blanc : joints légèrement en creux, peinture irrégulière."""
    mat, t, b = lib.new_material(name)
    vec, tc = _coords(t, horizontal)
    br = lib.node(t, 'ShaderNodeTexBrick')
    br.offset = 0.5
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Brick Width'].default_value = 0.225
    br.inputs['Row Height'].default_value = 0.075
    br.inputs['Mortar Size'].default_value = 0.011
    br.inputs['Mortar Smooth'].default_value = 0.35
    br.inputs['Color1'].default_value = lib.srgb('#ecebe6')
    br.inputs['Color2'].default_value = lib.srgb('#e2e0da')
    br.inputs['Mortar'].default_value = lib.srgb('#cfccc4')
    br.inputs['Bias'].default_value = 0.0
    t.links.new(vec, br.inputs['Vector'])
    noise = lib.node(t, 'ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 9.0
    noise.inputs['Detail'].default_value = 8.0
    t.links.new(tc.outputs['Object'], noise.inputs['Vector'])
    m, fac, a, c, out = lib.mix_rgb(t, 'MULTIPLY')
    fac.default_value = 0.16
    t.links.new(br.outputs['Color'], a)
    t.links.new(noise.outputs['Color'], c)
    t.links.new(out, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.86
    bump = lib.node(t, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.55
    bump.inputs['Distance'].default_value = 0.004
    h = lib.math_node(t, 'ADD', br.outputs['Fac'], lib.math_node(t, 'MULTIPLY', noise.outputs['Fac'], 0.25))
    t.links.new(h, bump.inputs['Height'])
    t.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return mat


def concrete_floor():
    """Béton ciré gris clair : nuances, joints sciés tous les 3 m, rugosité qui varie (reflets doux)."""
    mat, t, b = lib.new_material('beton')
    tc = lib.node(t, 'ShaderNodeTexCoord')
    n1 = lib.node(t, 'ShaderNodeTexNoise')
    n1.inputs['Scale'].default_value = 0.35
    n1.inputs['Detail'].default_value = 10.0
    n1.inputs['Roughness'].default_value = 0.62
    t.links.new(tc.outputs['Object'], n1.inputs['Vector'])
    ramp = lib.node(t, 'ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = lib.srgb('#8f8a82')
    ramp.color_ramp.elements[1].color = lib.srgb('#cfcac1')
    t.links.new(n1.outputs['Fac'], ramp.inputs['Fac'])
    joints = lib.node(t, 'ShaderNodeTexBrick')
    joints.offset = 0.0
    joints.inputs['Scale'].default_value = 1.0
    joints.inputs['Brick Width'].default_value = 3.0
    joints.inputs['Row Height'].default_value = 3.0
    joints.inputs['Mortar Size'].default_value = 0.0025
    joints.inputs['Color1'].default_value = (1, 1, 1, 1)
    joints.inputs['Color2'].default_value = (1, 1, 1, 1)
    joints.inputs['Mortar'].default_value = (0.55, 0.55, 0.55, 1)
    shift = lib.node(t, 'ShaderNodeMapping')
    shift.inputs['Location'].default_value = (1.15, 0.6, 0.0)  # aucun joint dans l'axe de la caméra
    t.links.new(tc.outputs['Object'], shift.inputs['Vector'])
    t.links.new(shift.outputs['Vector'], joints.inputs['Vector'])
    m, fac, a, c, out = lib.mix_rgb(t, 'MULTIPLY')
    fac.default_value = 1.0
    t.links.new(ramp.outputs['Color'], a)
    t.links.new(joints.outputs['Color'], c)
    t.links.new(out, b.inputs['Base Color'])
    n2 = lib.node(t, 'ShaderNodeTexNoise')
    n2.inputs['Scale'].default_value = 1.6
    n2.inputs['Detail'].default_value = 6.0
    t.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    rr = lib.node(t, 'ShaderNodeMapRange')
    rr.inputs['To Min'].default_value = 0.16
    rr.inputs['To Max'].default_value = 0.42
    t.links.new(n2.outputs['Fac'], rr.inputs['Value'])
    t.links.new(rr.outputs['Result'], b.inputs['Roughness'])
    bump = lib.node(t, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.08
    t.links.new(n1.outputs['Fac'], bump.inputs['Height'])
    t.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    return mat


def plant_material():
    """Feuille de sansevieria : vert profond à bandes claires, bord jaune pâle."""
    mat, t, b = lib.new_material('feuille')
    tc = lib.node(t, 'ShaderNodeTexCoord')
    wave = lib.node(t, 'ShaderNodeTexWave')
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'Z'
    wave.inputs['Scale'].default_value = 26.0
    wave.inputs['Distortion'].default_value = 6.0
    wave.inputs['Detail'].default_value = 4.0
    t.links.new(tc.outputs['Object'], wave.inputs['Vector'])
    ramp = lib.node(t, 'ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = lib.srgb('#1d3b22')
    ramp.color_ramp.elements[1].color = lib.srgb('#5c7f4a')
    t.links.new(wave.outputs['Fac'], ramp.inputs['Fac'])
    edge = lib.node(t, 'ShaderNodeSeparateXYZ')
    t.links.new(tc.outputs['UV'], edge.inputs[0])
    d = lib.math_node(t, 'ABSOLUTE', lib.math_node(t, 'SUBTRACT', edge.outputs['X'], 0.5))
    e = lib.math_node(t, 'GREATER_THAN', d, 0.43)
    m, fac, a, c, out = lib.mix_rgb(t)
    t.links.new(e, fac)
    t.links.new(ramp.outputs['Color'], a)
    c.default_value = lib.srgb('#c9c27a')
    t.links.new(out, b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.38
    b.inputs['Coat Weight'].default_value = 0.2
    b.inputs['Subsurface Weight'].default_value = 0.08
    return mat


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


def wall_with_opening(name, axis, fixed, a0, a1, z0, z1, hole, mat):
    """Mur plein de a0 à a1 (le long de x ou y), de z0 à z1, percé de hole = (h0, h1, hz0, hz1) ou None."""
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


def steel_window(axis, fixed, h0, h1, z0, z1, steel, cols, rows):
    """Verrière d'atelier : cadre et petits bois en acier noir, sans vitre (la baie reste ouverte au jour)."""
    prof, depth = 0.045, 0.07

    def bar(p, q, lp, lq):
        if axis == 'x':
            box('verriere', (lp, depth, lq), (p, fixed, q), steel)
        else:
            box('verriere', (depth, lp, lq), (fixed, p, q), steel)
    for k in range(cols + 1):
        p = h0 + (h1 - h0) * k / cols
        bar(p, (z0 + z1) / 2, prof * (1.6 if k in (0, cols) else 1), z1 - z0)
    for k in range(rows + 1):
        q = z0 + (z1 - z0) * k / rows
        bar((h0 + h1) / 2, q, h1 - h0, prof * (1.6 if k in (0, rows) else 1))
    # Appui de fenêtre en acier, un peu en saillie.
    if axis == 'x':
        box('appui', (h1 - h0 + 0.12, 0.16, 0.03), ((h0 + h1) / 2, fixed - 0.05, z0 - 0.015), steel)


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


def shelving(x0, x1, y_back, floor, oak, steel, rng):
    """Rayonnage acier et chêne contre le mur du fond, chargé de colis Resolvfy."""
    depth, top = 0.46, 2.25
    y0, y1 = y_back - depth, y_back
    bays = 2
    for k in range(bays + 1):
        x = x0 + (x1 - x0) * k / bays
        for y in (y0 + 0.02, y1 - 0.02):
            box('montant', (0.035, 0.035, top), (x, y, floor + top / 2), steel, bevel=0.003)
    levels = [0.12, 0.68, 1.24, 1.80, 2.22]
    for z in levels:
        box('tablette', (x1 - x0 + 0.04, depth, 0.026), ((x0 + x1) / 2, (y0 + y1) / 2, floor + z), oak, bevel=0.003)
    sizes = [(0.40, 0.30, 0.26), (0.32, 0.24, 0.20), (0.30, 0.22, 0.18), (0.44, 0.33, 0.30), (0.24, 0.18, 0.14),
             (0.36, 0.28, 0.22)]
    n = 0
    for li, z in enumerate(levels[:-1]):
        room = levels[li + 1] - z - 0.04
        for bay in range(bays):
            bx0 = x0 + (x1 - x0) * bay / bays + 0.06
            bx1 = x0 + (x1 - x0) * (bay + 1) / bays - 0.06
            x = bx0
            while True:
                w, d, h = rng.choice(sizes)
                if h > room:
                    w, d, h = 0.30, 0.22, min(0.18, room - 0.02)
                if x + w > bx1:
                    break
                n += 1
                lib.make_parcel(W=w, D=d, H=h, name=f'p_shelf_{n}', seed=100 + n,
                                label=(0.03, 0.02, 90) if rng.random() < 0.55 else None,
                                location=(x + w / 2, y0 + depth / 2 + rng.uniform(-0.03, 0.03), floor + z + 0.013),
                                rotation=rng.uniform(-4, 4), tone=rng.uniform(0.92, 1.06), logo_face='-Y')
                # Parfois un second colis, plus petit, posé dessus.
                if room - h > 0.2 and rng.random() < 0.4:
                    n += 1
                    lib.make_parcel(W=w * 0.8, D=d * 0.8, H=0.14, name=f'p_shelf_{n}', seed=100 + n, label=None,
                                    location=(x + w / 2 + rng.uniform(-0.02, 0.02), y0 + depth / 2, floor + z + 0.013 + h),
                                    rotation=rng.uniform(-8, 8), tone=rng.uniform(0.92, 1.06), logo_face='-Y')
                x += w + rng.uniform(0.03, 0.07)


def pallet_stack(cx, cy, floor, oak, rng):
    """Palette des envois du jour : colis empilés, étiquettes face à la caméra."""
    pine = lib.simple_material('pin', '#b8946a', rough=0.8)
    for dy in (-0.5, 0.0, 0.5):
        box('palette_planche', (1.2, 0.1, 0.022), (cx, cy + dy * 0.75, floor + 0.133), pine, bevel=0.002)
    for dx in (-0.55, 0.0, 0.55):
        box('palette_bloc', (0.1, 0.8, 0.1), (cx + dx, cy, floor + 0.05 + 0.011), pine, bevel=0.003)
    for dy in (-0.33, 0.33):
        box('palette_dessous', (1.2, 0.1, 0.022), (cx, cy + dy, floor + 0.011), pine, bevel=0.002)
    z = floor + 0.144
    layout = [
        [(-0.31, -0.18, 0.56, 0.40, 0.36), (0.30, -0.18, 0.58, 0.40, 0.36), (-0.3, 0.22, 0.56, 0.36, 0.36), (0.3, 0.22, 0.56, 0.36, 0.36)],
        [(-0.29, -0.16, 0.52, 0.38, 0.32), (0.28, -0.12, 0.50, 0.40, 0.32), (0.0, 0.24, 0.6, 0.32, 0.30)],
        [(-0.12, -0.10, 0.46, 0.34, 0.28)],
    ]
    n = 0
    for layer in layout:
        hmax = 0
        for dx, dy, w, d, h in layer:
            n += 1
            lib.make_parcel(W=w, D=d, H=h, name=f'p_pal_{n}', seed=300 + n, label=(0.04, 0.03, 90) if dy < 0 else None,
                            location=(cx + dx, cy + dy, z), rotation=rng.uniform(-3, 3), tone=rng.uniform(0.94, 1.05),
                            logo_face='-Y')
            hmax = max(hmax, h)
        z += hmax


def snake_plant(cx, cy, floor, scale=1.0, seed=0):
    """Sansevieria en pot : feuilles en lame, dressées, légèrement vrillées."""
    import bmesh
    rng = random.Random(seed)
    pot = lib.simple_material('pot', '#d9d4cb', rough=0.7)
    soil = lib.simple_material('terre', '#2b2119', rough=1.0)
    r, h = 0.17 * scale, 0.36 * scale
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r, depth=h, location=(cx, cy, floor + h / 2))
    p = bpy.context.active_object
    p.data.materials.append(pot)
    bv = p.modifiers.new('bevel', 'BEVEL')
    bv.width = 0.008
    bv.segments = 3
    for f in p.data.polygons:
        f.use_smooth = True
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r * 0.93, depth=0.01, location=(cx, cy, floor + h - 0.02))
    bpy.context.active_object.data.materials.append(soil)
    leaf_mat = plant_material()
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap')
    for k in range(15):
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.0, r * 0.7)
        bx, by = cx + rr * math.cos(a), cy + rr * math.sin(a)
        L = rng.uniform(0.55, 0.95) * scale
        W = rng.uniform(0.045, 0.07) * scale
        lean = rng.uniform(0.04, 0.22)
        yaw = rng.uniform(0, 2 * math.pi)
        twist = rng.uniform(-0.8, 0.8)
        segs = 14
        rows = []
        for i in range(segs + 1):
            s = i / segs
            width = W * (math.sin(math.pi * min(s * 1.05, 1.0)) ** 0.6 * (1 - 0.15 * s)) + 0.002
            if s > 0.92:
                width *= (1 - s) / 0.08
            z = floor + h - 0.02 + L * s
            off = lean * L * s * s
            ang = yaw + twist * s
            ox, oy = bx + off * math.cos(yaw), by + off * math.sin(yaw)
            tx, ty = -math.sin(ang), math.cos(ang)
            cup = 0.012 * scale
            row = []
            for j, u in enumerate((-1.0, -0.5, 0.0, 0.5, 1.0)):
                nx, ny = math.cos(ang), math.sin(ang)
                bend = cup * (1 - u * u)
                row.append(bm.verts.new((ox + tx * u * width / 2 + nx * bend, oy + ty * u * width / 2 + ny * bend, z)))
            rows.append(row)
        for i in range(segs):
            for j in range(4):
                f = bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
                for loop, (uu, vv) in zip(f.loops, ((j / 4, i / segs), ((j + 1) / 4, i / segs),
                                                    ((j + 1) / 4, (i + 1) / segs), (j / 4, (i + 1) / segs))):
                    loop[uv].uv = (uu, vv)
    me = bpy.data.meshes.new('sansevieria')
    bm.to_mesh(me)
    bm.free()
    o = lib.link(bpy.data.objects.new('sansevieria', me))
    me.materials.append(leaf_mat)
    for f in me.polygons:
        f.use_smooth = True
    sol = o.modifiers.new('epaisseur', 'SOLIDIFY')
    sol.thickness = 0.003


def pendant(x, y, z, ceil, steel):
    """Suspension industrielle : abat-jour conique en acier noir, ampoule chaude."""
    bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=0.21, radius2=0.04, depth=0.2, end_fill_type='NOTHING',
                                    location=(x, y, z + 0.1))
    shade = bpy.context.active_object
    shade.data.materials.append(steel)
    sol = shade.modifiers.new('epaisseur', 'SOLIDIFY')
    sol.thickness = 0.002
    for f in shade.data.polygons:
        f.use_smooth = True
    inner = lib.simple_material('abat_jour_int', '#f2efe8', rough=0.5)
    shade.data.materials.append(inner)
    sol.material_offset = 1
    bulb = lib.simple_material('ampoule', '#fff1d6', emission='#ffd9a0', strength=40.0)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(x, y, z + 0.03))
    bpy.context.active_object.data.materials.append(bulb)
    for f in bpy.context.active_object.data.polygons:
        f.use_smooth = True
    cord = lib.simple_material('cable', '#111112', rough=0.6)
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.004, depth=ceil - z - 0.2, location=(x, y, (ceil + z + 0.2) / 2))
    bpy.context.active_object.data.materials.append(cord)
    lamp = bpy.data.lights.new('suspension', 'POINT')
    lamp.energy = 60.0
    lamp.shadow_soft_size = 0.05
    lamp.color = lib.srgb('#ffcf94')[:3]
    o = lib.link(bpy.data.objects.new('suspension', lamp))
    o.location = (x, y, z + 0.02)


def rug(cx, cy, w, d, floor):
    """Tapis en jute tissé sous le bureau, bord en sergé plus foncé."""
    mat, t, b = lib.new_material('jute')
    tc = lib.node(t, 'ShaderNodeTexCoord')
    wave = lib.node(t, 'ShaderNodeTexWave')
    wave.inputs['Scale'].default_value = 160.0
    wave.inputs['Distortion'].default_value = 1.2
    wave.inputs['Detail'].default_value = 3.0
    t.links.new(tc.outputs['Object'], wave.inputs['Vector'])
    noise = lib.node(t, 'ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 40.0
    t.links.new(tc.outputs['Object'], noise.inputs['Vector'])
    ramp = lib.node(t, 'ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = lib.srgb('#8c7656')
    ramp.color_ramp.elements[1].color = lib.srgb('#c9b28c')
    mixv = lib.math_node(t, 'MULTIPLY', wave.outputs['Fac'], noise.outputs['Fac'])
    t.links.new(lib.math_node(t, 'ADD', mixv, 0.25), ramp.inputs['Fac'])
    t.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.95
    b.inputs['Sheen Weight'].default_value = 0.4
    bump = lib.node(t, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.6
    bump.inputs['Distance'].default_value = 0.002
    t.links.new(wave.outputs['Fac'], bump.inputs['Height'])
    t.links.new(bump.outputs['Normal'], b.inputs['Normal'])
    box('tapis', (w, d, 0.008), (cx, cy, floor + 0.004), mat, bevel=0.003)
    border = lib.simple_material('tapis_bord', '#5b4a35', rough=0.95)
    for sx in (-1, 1):
        box('tapis_bord', (0.05, d, 0.0085), (cx + sx * (w / 2 - 0.025), cy, floor + 0.0043), border)
    for sy in (-1, 1):
        box('tapis_bord', (w, 0.05, 0.0085), (cx, cy + sy * (d / 2 - 0.025), floor + 0.0043), border)


def exterieur(y, floor):
    """Dehors, surexposé comme sur une photo d'intérieur : un fond chaud très clair derrière les verrières."""
    mat = lib.simple_material('dehors', '#fbf6ee', rough=1.0, emission='#fff4e4', strength=6.0)
    box('dehors_fond', (60.0, 0.5, 40.0), (0.0, y, floor + 10.0), mat)
    box('dehors_gauche', (0.5, 40.0, 40.0), (ROOM_X0 - 14.0, 4.0, floor + 10.0), mat)
    for o in [bpy.data.objects['dehors_fond'], bpy.data.objects['dehors_gauche']]:
        o.visible_shadow = False
        o.visible_diffuse = False


def facade(y, floor):
    """Immeuble de brique rouge en face de la verrière, fenêtres sombres en grille."""
    mat, t, b = lib.new_material('facade')
    vec, tc = _coords(t, 'x')
    br = lib.node(t, 'ShaderNodeTexBrick')
    br.inputs['Scale'].default_value = 1.0
    br.inputs['Brick Width'].default_value = 0.23
    br.inputs['Row Height'].default_value = 0.08
    br.inputs['Mortar Size'].default_value = 0.012
    br.inputs['Color1'].default_value = lib.srgb('#6c3527')
    br.inputs['Color2'].default_value = lib.srgb('#7d4232')
    br.inputs['Mortar'].default_value = lib.srgb('#b9ab98')
    t.links.new(vec, br.inputs['Vector'])
    win = lib.node(t, 'ShaderNodeTexBrick')
    win.offset = 0.0
    win.inputs['Scale'].default_value = 1.0
    win.inputs['Brick Width'].default_value = 2.2
    win.inputs['Row Height'].default_value = 3.1
    win.inputs['Mortar Size'].default_value = 0.42
    win.inputs['Color1'].default_value = lib.srgb('#1c232b')
    win.inputs['Color2'].default_value = lib.srgb('#26303a')
    win.inputs['Mortar'].default_value = (1, 1, 1, 1)
    t.links.new(vec, win.inputs['Vector'])
    m, fac, a, c, out = lib.mix_rgb(t, 'MULTIPLY')
    fac.default_value = 1.0
    t.links.new(br.outputs['Color'], a)
    t.links.new(win.outputs['Color'], c)
    t.links.new(out, b.inputs['Base Color'])
    rough = lib.math_node(t, 'MULTIPLY_ADD', win.outputs['Fac'], 0.7)
    rough.node.inputs[2].default_value = 0.15
    t.links.new(rough, b.inputs['Roughness'])
    box('facade', (40.0, 1.0, 30.0), (1.0, y, floor - 6.0 + 15.0), mat)


# ----------------------------------------------------------------------------- pièce
def build(floor, desk_y, oak, steel):
    rng = random.Random(7)
    wall_back = brick_wall('brique_fond', 'x')
    wall_side = brick_wall('brique_cote', 'y')
    plaster = lib.simple_material('plafond', '#efeee9', rough=0.9)
    win_steel = lib.simple_material('acier_verriere', '#18191b', rough=0.45, metal=0.7)

    bpy.ops.mesh.primitive_plane_add(size=1, location=((ROOM_X0 + ROOM_X1) / 2, (FRONT_Y + BACK_Y) / 2, floor))
    fl = bpy.context.active_object
    fl.name = 'sol'
    fl.scale = (ROOM_X1 - ROOM_X0 + 1, BACK_Y - FRONT_Y + 1, 1)
    fl.data.materials.append(concrete_floor())

    top = floor + CEIL
    wall_with_opening('mur_fond', 'x', BACK_Y + WALL_T / 2, ROOM_X0 - WALL_T, ROOM_X1 + WALL_T, floor, top,
                      (WIN_X0, WIN_X1, floor + WIN_Z0, floor + WIN_Z1), wall_back)
    wall_with_opening('mur_gauche', 'y', ROOM_X0 - WALL_T / 2, FRONT_Y, BACK_Y, floor, top,
                      (SIDE_Y0, SIDE_Y1, floor + WIN_Z0, floor + WIN_Z1), wall_side)
    wall_with_opening('mur_droit', 'y', ROOM_X1 + WALL_T / 2, FRONT_Y, BACK_Y, floor, top, None, wall_side)
    wall_with_opening('mur_avant', 'x', FRONT_Y - WALL_T / 2, ROOM_X0 - WALL_T, ROOM_X1 + WALL_T, floor, top, None, wall_side)
    box('plafond', (ROOM_X1 - ROOM_X0 + 2 * WALL_T, BACK_Y - FRONT_Y + 2 * WALL_T, 0.2),
        ((ROOM_X0 + ROOM_X1) / 2, (FRONT_Y + BACK_Y) / 2, top + 0.1), plaster)
    # Poutres apparentes en acier sous le plafond.
    for y in (0.5, 3.5, 6.5):
        box('poutre', (ROOM_X1 - ROOM_X0, 0.16, 0.3), ((ROOM_X0 + ROOM_X1) / 2, y, top - 0.15), win_steel)

    steel_window('x', BACK_Y + 0.02, WIN_X0, WIN_X1, floor + WIN_Z0, floor + WIN_Z1, win_steel, cols=6, rows=4)
    steel_window('y', ROOM_X0 - 0.02, SIDE_Y0, SIDE_Y1, floor + WIN_Z0, floor + WIN_Z1, win_steel, cols=6, rows=4)
    portal('portail_fond', ((WIN_X0 + WIN_X1) / 2, BACK_Y + WALL_T, floor + (WIN_Z0 + WIN_Z1) / 2),
           (WIN_X1 - WIN_X0, WIN_Z1 - WIN_Z0), (math.radians(-90), 0, 0))
    portal('portail_cote', (ROOM_X0 - WALL_T, (SIDE_Y0 + SIDE_Y1) / 2, floor + (WIN_Z0 + WIN_Z1) / 2),
           (WIN_Z1 - WIN_Z0, SIDE_Y1 - SIDE_Y0), (0, math.radians(90), 0))

    exterieur(BACK_Y + 16.0, floor)
    rug(0.2, desk_y + 0.05, 2.5, 1.7, floor)
    shelving(-4.6, -1.5, BACK_Y - 0.03, floor, oak, steel, rng)
    pallet_stack(2.55, BACK_Y - 1.25, floor, oak, rng)
    snake_plant(-1.05, BACK_Y - 0.55, floor, scale=1.15, seed=3)
    snake_plant(4.25, BACK_Y - 0.6, floor, scale=1.0, seed=9)
    pendant(-0.6, desk_y + 1.4, floor + 2.25, top, win_steel)
    pendant(1.25, desk_y + 1.4, floor + 2.25, top, win_steel)
