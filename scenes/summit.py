"""Héros du site, en mouvement : un bureau Resolvfy posé sur un sommet, au-dessus
de la mer de nuages à l'aube. Au défilement, la caméra avance en ligne droite
jusqu'à l'écran de l'ordinateur, qui remplit alors le cadre (le site prend le
relais avec le vrai tableau de bord).

La caméra de départ est exactement celle de la plaque de nuages (scenes.py,
_hero_base) : le premier plan est rendu sur fond transparent, puis posé sur la
plaque. Les nuages sont à des centaines de mètres : l'avancée de 4,7 m ne les
déplace presque pas (on les agrandit de 1 % au montage, et on les floute quand la
mise au point se rapproche).

blender -b -P summit.py -- --out out/f_####.png [--res 1920 1080] [--samples 128]
        [--frames 1 120] [--still N] [--screen tex/ecran.png] [--save-blend f.blend]
"""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Vector, noise

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib  # noqa: E402

ASSETS, TEX = lib.ASSETS, lib.TEX
PH = ASSETS / 'ph'

# --- Caméra : celle de la plaque, qui avance le long de son axe ------------------
SUN_ELEV, SUN_ROT, CAM_Z = 5.0, -68.0, 380.0
PITCH = math.radians(8.0)
LENS = 32.0
AXIS = Vector((0.0, math.cos(PITCH), -math.sin(PITCH)))
C0 = Vector((0.0, 0.0, CAM_Z))
D0, D1 = 5.0, 0.255  # distance à l'écran : au départ, à l'arrivée
SCREEN = C0 + AXIS * D0  # centre de la dalle de l'écran

# --- Ordinateur (format 14 pouces) ---------------------------------------------------
BASE_W, BASE_D, BASE_H = 0.3125, 0.2212, 0.0118
LID_H, LID_T = 0.2204, 0.0058
TILT = math.radians(8.0)  # écran incliné vers l'arrière : face à l'axe de la caméra
LID_C = 0.1102  # du bas du capot au centre de la dalle
HINGE_Y = SCREEN.y - LID_C * math.sin(TILT)
DESK_Z = SCREEN.z - BASE_H - LID_C * math.cos(TILT)  # dessus du bureau
DESK_H = 0.74
GROUND_Z = DESK_Z - DESK_H
DESK = Vector((0.2, HINGE_Y - 0.08, 0.0))  # centre du plateau (x, y)
DESK_W, DESK_D, DESK_T = 1.40, 0.70, 0.032


# ----------------------------------------------------------------------------- relief
def smooth(e0, e1, x):
    t = min(max((x - e0) / (e1 - e0), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def fbm(x, y, octaves=5, seed=0.0):
    v, a, f = 0.0, 0.5, 1.0
    for _ in range(octaves):
        v += a * noise.noise(Vector((x * f + seed, y * f - seed, seed * 0.37)))
        a *= 0.5
        f *= 2.03
    return v


def height(x, y):
    """Sommet : un plateau un peu bosselé autour du bureau, qui plonge vers les nuages."""
    near_desk = 1.0 - smooth(0.9, 2.4, math.hypot(x - DESK.x, (y - DESK.y) * 1.2))
    h = 0.22 * fbm(x / 4.0, y / 4.0, 4, 3.1) + 0.05 * fbm(x * 1.1, y * 1.1, 4, 7.7)
    h *= 1.0 - 0.85 * near_desk
    # Bord du sommet : il passe 1,5 m derrière le bureau, puis le terrain plonge vers les nuages.
    cx, cy = 0.4, 4.6
    ry = 1.95 if y > cy else 4.6
    ex, ey = (x - cx) / 5.2, (y - cy) / ry
    r = math.hypot(ex, ey) + 0.11 * fbm(x / 2.4, y / 2.4, 3, 1.9) + 0.035 * fbm(x * 1.3, y * 1.3, 3, 8.2)
    if r > 0.9:
        k = r - 0.9
        h -= 6.0 * k + 140.0 * k ** 2.0
        h += 1.6 * k * fbm(x * 0.9, y * 0.9, 5, 5.3)  # rochers du rebord
    return GROUND_Z + h


GROUND_Y0 = 1.2  # --dist le recule pour les plans larges


def ground():
    import bmesh

    x0, x1, y0, y1, step = -16.0, 17.0, GROUND_Y0, 24.0, 0.07
    nx, ny = int((x1 - x0) / step), int((y1 - y0) / step)
    bm = bmesh.new()
    verts = []
    for j in range(ny + 1):
        y = y0 + j * step
        row = []
        for i in range(nx + 1):
            x = x0 + i * step
            row.append(bm.verts.new((x, y, height(x, y))))
        verts.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((verts[j][i], verts[j][i + 1], verts[j + 1][i + 1], verts[j + 1][i]))
    me = bpy.data.meshes.new('ground')
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    obj = lib.link(bpy.data.objects.new('ground', me))
    obj.data.materials.append(ground_material())
    return obj


def _tex_set(t, coord, folder, scale, cs_rough='Non-Color'):
    name = folder.name
    mapping = lib.node(t, 'ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (1 / scale, 1 / scale, 1 / scale)
    t.links.new(coord, mapping.inputs['Vector'])
    out = {}
    for key, cs in (('Diffuse', 'sRGB'), ('nor_gl', 'Non-Color'), ('Rough', cs_rough), ('Displacement', 'Non-Color')):
        img = lib.node(t, 'ShaderNodeTexImage')
        img.image = lib.load_image(folder / f'{name}_{key}.jpg', cs)
        t.links.new(mapping.outputs['Vector'], img.inputs['Vector'])
        out[key] = img.outputs['Color']
    return out


def ground_material():
    mat, t, bsdf = lib.new_material('ground')
    geo = lib.node(t, 'ShaderNodeNewGeometry')
    sep = lib.node(t, 'ShaderNodeSeparateXYZ')
    t.links.new(geo.outputs['Position'], sep.inputs['Vector'])
    comb = lib.node(t, 'ShaderNodeCombineXYZ')
    t.links.new(sep.outputs['X'], comb.inputs['X'])
    t.links.new(sep.outputs['Y'], comb.inputs['Y'])
    flat = comb.outputs['Vector']
    grass = _tex_set(t, flat, PH / 'aerial_grass_rock', 3.2)
    rock = _tex_set(t, flat, PH / 'rocky_terrain_02', 2.4)
    # Pente : herbe sur le plat, roche sur les flancs.
    sepn = lib.node(t, 'ShaderNodeSeparateXYZ')
    t.links.new(geo.outputs['Normal'], sepn.inputs['Vector'])
    ramp = lib.node(t, 'ShaderNodeMapRange')
    ramp.inputs['From Min'].default_value = 0.93
    ramp.inputs['From Max'].default_value = 0.78
    t.links.new(sepn.outputs['Z'], ramp.inputs['Value'])
    fac = ramp.outputs['Result']

    m, f, a, b, res = lib.mix_rgb(t)
    t.links.new(fac, f)
    t.links.new(grass['Diffuse'], a)
    t.links.new(rock['Diffuse'], b)
    # Herbe d'aube : un peu désaturée et dorée.
    hsv = lib.node(t, 'ShaderNodeHueSaturation')
    hsv.inputs['Saturation'].default_value = 0.82
    hsv.inputs['Value'].default_value = 0.9
    t.links.new(res, hsv.inputs['Color'])
    t.links.new(hsv.outputs['Color'], bsdf.inputs['Base Color'])

    mr, fr, ar, br, resr = lib.mix_rgb(t)
    t.links.new(fac, fr)
    t.links.new(grass['Rough'], ar)
    t.links.new(rock['Rough'], br)
    t.links.new(resr, bsdf.inputs['Roughness'])

    mn, fn, an, bn, resn = lib.mix_rgb(t)
    t.links.new(fac, fn)
    t.links.new(grass['nor_gl'], an)
    t.links.new(rock['nor_gl'], bn)
    nmap = lib.node(t, 'ShaderNodeNormalMap')
    nmap.inputs['Strength'].default_value = 1.0
    t.links.new(resn, nmap.inputs['Color'])
    md, fd, ad, bd, resd = lib.mix_rgb(t)
    t.links.new(fac, fd)
    t.links.new(grass['Displacement'], ad)
    t.links.new(rock['Displacement'], bd)
    bump = lib.node(t, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.6
    bump.inputs['Distance'].default_value = 0.05
    t.links.new(resd, bump.inputs['Height'])
    t.links.new(nmap.outputs['Normal'], bump.inputs['Normal'])
    t.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def scatter_grass(ground_obj, density=70.0, seed=2):
    """Touffes d'herbe Poly Haven, semées par nœuds de géométrie sur le plat, pas sous le bureau."""
    src = PH / 'grass_medium_01' / 'grass_medium_01_2k.blend'
    with bpy.data.libraries.load(str(src)) as (data_from, data_to):
        data_to.collections = ['grass_medium_01_LOD1']
    coll = data_to.collections[0]
    coll.hide_render = False
    for o in coll.objects:
        o.location = (0, 0, 0)
        o.rotation_euler = (0, 0, 0)
    # Collection hors scène : on ne s'en sert que comme source d'instances.

    ng = bpy.data.node_groups.new('grass_scatter', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    n = ng.nodes
    gin, gout = n.new('NodeGroupInput'), n.new('NodeGroupOutput')

    # Masque : plat (normale z), loin des pieds du bureau, en taches (bruit).
    normal = n.new('GeometryNodeInputNormal')
    sep = n.new('ShaderNodeSeparateXYZ')
    ng.links.new(normal.outputs['Normal'], sep.inputs['Vector'])
    flat = n.new('ShaderNodeMapRange')
    flat.inputs['From Min'].default_value = 0.86
    flat.inputs['From Max'].default_value = 0.97
    ng.links.new(sep.outputs['Z'], flat.inputs['Value'])

    pos = n.new('GeometryNodeInputPosition')
    noise_t = n.new('ShaderNodeTexNoise')
    noise_t.inputs['Scale'].default_value = 0.55
    noise_t.inputs['Detail'].default_value = 3.0
    ng.links.new(pos.outputs['Position'], noise_t.inputs['Vector'])
    patch = n.new('ShaderNodeMapRange')
    patch.inputs['From Min'].default_value = 0.3
    patch.inputs['From Max'].default_value = 0.56
    ng.links.new(noise_t.outputs['Fac'], patch.inputs['Value'])

    dist = n.new('ShaderNodeVectorMath')
    dist.operation = 'DISTANCE'
    dist.inputs[1].default_value = (DESK.x, DESK.y, GROUND_Z)
    ng.links.new(pos.outputs['Position'], dist.inputs[0])
    clear = n.new('ShaderNodeMapRange')
    clear.inputs['From Min'].default_value = 0.32
    clear.inputs['From Max'].default_value = 0.75
    ng.links.new(dist.outputs['Value'], clear.inputs['Value'])

    m1 = n.new('ShaderNodeMath')
    m1.operation = 'MULTIPLY'
    ng.links.new(flat.outputs['Result'], m1.inputs[0])
    ng.links.new(patch.outputs['Result'], m1.inputs[1])
    m2 = n.new('ShaderNodeMath')
    m2.operation = 'MULTIPLY'
    ng.links.new(m1.outputs[0], m2.inputs[0])
    ng.links.new(clear.outputs['Result'], m2.inputs[1])
    dens = n.new('ShaderNodeMath')
    dens.operation = 'MULTIPLY'
    dens.inputs[1].default_value = density
    ng.links.new(m2.outputs[0], dens.inputs[0])

    pts = n.new('GeometryNodeDistributePointsOnFaces')
    pts.distribute_method = 'RANDOM'
    pts.inputs['Seed'].default_value = seed
    ng.links.new(gin.outputs['Geometry'], pts.inputs['Mesh'])
    ng.links.new(dens.outputs[0], pts.inputs['Density'])

    info = n.new('GeometryNodeCollectionInfo')
    info.inputs['Collection'].default_value = coll
    info.inputs['Separate Children'].default_value = True
    info.inputs['Reset Children'].default_value = True

    rot = n.new('FunctionNodeRandomValue')
    rot.data_type = 'FLOAT_VECTOR'
    lib.sock(rot.inputs, 'Min', 'VECTOR').default_value = (-0.08, -0.08, 0.0)
    lib.sock(rot.inputs, 'Max', 'VECTOR').default_value = (0.08, 0.08, math.tau)
    scl = n.new('FunctionNodeRandomValue')
    scl.data_type = 'FLOAT'
    lib.sock(scl.inputs, 'Min', 'VALUE').default_value = 0.55
    lib.sock(scl.inputs, 'Max', 'VALUE').default_value = 1.25

    inst = n.new('GeometryNodeInstanceOnPoints')
    inst.inputs['Pick Instance'].default_value = True
    ng.links.new(pts.outputs['Points'], inst.inputs['Points'])
    ng.links.new(info.outputs['Instances'], inst.inputs['Instance'])
    ng.links.new(lib.sock(rot.outputs, 'Value', 'VECTOR'), inst.inputs['Rotation'])
    ng.links.new(lib.sock(scl.outputs, 'Value', 'VALUE'), inst.inputs['Scale'])

    join = n.new('GeometryNodeJoinGeometry')
    ng.links.new(gin.outputs['Geometry'], join.inputs['Geometry'])
    ng.links.new(inst.outputs['Instances'], join.inputs['Geometry'])
    ng.links.new(join.outputs['Geometry'], gout.inputs['Geometry'])

    mod = ground_obj.modifiers.new('grass', 'NODES')
    mod.node_group = ng
    return mod


# ----------------------------------------------------------------------------- mobilier
def box(name, size, loc, mat, bevel=0.0, segments=3, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        b = o.modifiers.new('bevel', 'BEVEL')
        b.width = bevel
        b.segments = segments
        b.limit_method = 'ANGLE'
    o.data.materials.append(mat)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def oak_material():
    mat, t, bsdf = lib.new_material('oak')
    coord = lib.node(t, 'ShaderNodeTexCoord')
    tex = _tex_set(t, coord.outputs['Object'], PH / 'oak_veneer_01', 0.9)
    for img in [n for n in t.nodes if n.type == 'TEX_IMAGE']:
        img.projection = 'BOX'
        img.projection_blend = 0.2
    t.links.new(tex['Diffuse'], bsdf.inputs['Base Color'])
    t.links.new(tex['Rough'], bsdf.inputs['Roughness'])
    nmap = lib.node(t, 'ShaderNodeNormalMap')
    nmap.inputs['Strength'].default_value = 0.5
    t.links.new(tex['nor_gl'], nmap.inputs['Color'])
    t.links.new(nmap.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Coat Weight'].default_value = 0.25
    bsdf.inputs['Coat Roughness'].default_value = 0.35
    return mat


def desk():
    oak = oak_material()
    steel = lib.simple_material('steel_black', '#1d1e20', rough=0.42, metal=0.85)
    top_z = DESK_Z - DESK_T / 2
    box('desk_top', (DESK_W, DESK_D, DESK_T), (DESK.x, DESK.y, top_z), oak, bevel=0.003)
    leg = 0.032
    for sx in (-1, 1):
        for sy in (-1, 1):
            x = DESK.x + sx * (DESK_W / 2 - 0.06)
            y = DESK.y + sy * (DESK_D / 2 - 0.05)
            g = height(x, y) - 0.02  # un peu enfoncé dans l'herbe
            h = DESK_Z - DESK_T - g
            box('leg', (leg, leg, h), (x, y, g + h / 2), steel, bevel=0.002)
    # Ceinture sous le plateau.
    z = DESK_Z - DESK_T - 0.03
    for sy in (-1, 1):
        box('apron', (DESK_W - 0.12, 0.022, 0.05), (DESK.x, DESK.y + sy * (DESK_D / 2 - 0.05), z), steel, bevel=0.002)
    for sx in (-1, 1):
        box('apron', (0.022, DESK_D - 0.1, 0.05), (DESK.x + sx * (DESK_W / 2 - 0.06), DESK.y, z), steel, bevel=0.002)


def screen_material(image_path, strength):
    mat, t, bsdf = lib.new_material('screen')
    bsdf.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1)
    # Dalle mate antireflet : l'image reste lisible même face au ciel.
    bsdf.inputs['Roughness'].default_value = 0.55
    bsdf.inputs['Specular IOR Level'].default_value = 0.03
    img = lib.node(t, 'ShaderNodeTexImage')
    img.image = lib.load_image(image_path, 'sRGB')
    img.interpolation = 'Cubic'
    uv = lib.node(t, 'ShaderNodeTexCoord')
    t.links.new(uv.outputs['UV'], img.inputs['Vector'])
    t.links.new(img.outputs['Color'], bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value = strength
    return mat


def laptop(screen_image, strength):
    alu = lib.simple_material('alu', '#8f9297', rough=0.34, metal=1.0)
    bezel = lib.simple_material('bezel', '#050506', rough=0.18)
    deck_mat, t, b = lib.new_material('deck')
    img = lib.node(t, 'ShaderNodeTexImage')
    img.image = lib.load_image(TEX / 'clavier.png', 'sRGB')  # textures_summit.py
    uv = lib.node(t, 'ShaderNodeTexCoord')
    t.links.new(uv.outputs['UV'], img.inputs['Vector'])
    t.links.new(img.outputs['Color'], b.inputs['Base Color'])
    t.links.new(img.outputs['Alpha'], b.inputs['Alpha'])
    b.inputs['Roughness'].default_value = 0.55

    cx, cy = SCREEN.x, HINGE_Y - BASE_D / 2
    box('lap_base', (BASE_W, BASE_D, BASE_H), (cx, cy, DESK_Z + BASE_H / 2), alu, bevel=0.0035, segments=4)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(cx, cy, DESK_Z + BASE_H + 0.0002))
    deck = bpy.context.active_object
    deck.name = 'lap_keys'
    deck.scale = (BASE_W - 0.002, BASE_D - 0.002, 1)
    bpy.ops.object.transform_apply(scale=True)
    deck.data.materials.append(deck_mat)

    # Capot : pivote autour de la charnière (bord arrière du socle).
    pivot = lib.link(bpy.data.objects.new('lid_pivot', None))
    pivot.location = (cx, HINGE_Y, DESK_Z + BASE_H)
    lid = box('lap_lid', (BASE_W, LID_T, LID_H), (0, LID_T / 2, LID_H / 2), alu, bevel=0.003, segments=4)
    lid.parent = pivot
    # Dalle : verre noir, puis zone active éclairée (face à la caméra, côté -y).
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -0.0004, LID_H / 2), rotation=(math.radians(90), 0, 0))
    glass = bpy.context.active_object
    glass.name = 'lap_glass'
    glass.scale = (BASE_W - 0.004, LID_H - 0.004, 1)
    bpy.ops.object.transform_apply(scale=True)
    glass.data.materials.append(bezel)
    glass.parent = pivot
    aw, ah = BASE_W - 0.0145, LID_H - 0.0205
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -0.0007, LID_C), rotation=(math.radians(90), 0, 0))
    disp = bpy.context.active_object
    disp.name = 'lap_display'
    disp.scale = (aw, ah, 1)
    bpy.ops.object.transform_apply(scale=True)
    disp.data.materials.append(screen_material(screen_image, strength))
    disp.parent = pivot
    pivot.rotation_euler = (-TILT, 0, 0)
    return disp


def mug(loc):
    ceramic = lib.simple_material('ceramic', '#f1efea', rough=0.22, coat=0.6)
    coffee = lib.simple_material('coffee', '#1a0f08', rough=0.08)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.041, depth=0.094, location=(loc[0], loc[1], DESK_Z + 0.047))
    body = bpy.context.active_object
    body.data.materials.append(ceramic)
    sol = body.modifiers.new('shell', 'SOLIDIFY')
    sol.thickness = 0.004
    bev = body.modifiers.new('bevel', 'BEVEL')
    bev.width = 0.0015
    bev.segments = 3
    # Le dessus du cylindre est retiré : une tasse ouverte, avec du café.
    import bmesh

    bm = bmesh.new()
    bm.from_mesh(body.data)
    top = [f for f in bm.faces if f.normal.z > 0.9]
    bmesh.ops.delete(bm, geom=top, context='FACES')
    bm.to_mesh(body.data)
    bm.free()
    for p in body.data.polygons:
        p.use_smooth = True
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.037, depth=0.002, location=(loc[0], loc[1], DESK_Z + 0.078))
    bpy.context.active_object.data.materials.append(coffee)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.024, minor_radius=0.0055, location=(loc[0] + 0.046, loc[1], DESK_Z + 0.05),
                                     rotation=(math.radians(90), 0, 0))
    h = bpy.context.active_object
    h.data.materials.append(ceramic)
    for p in h.data.polygons:
        p.use_smooth = True


def parcels():
    lib.make_parcel(W=0.30, D=0.22, H=0.18, name='p_desk_a', seed=11, label=(0.03, 0.02, 90),
                    location=(-0.36, DESK.y + 0.03, DESK_Z), rotation=14, logo_face='-Y')
    lib.make_parcel(W=0.22, D=0.17, H=0.12, name='p_desk_b', seed=12, label=None,
                    location=(-0.37, DESK.y + 0.04, DESK_Z + 0.18), rotation=-6)
    for name, w, d, h_, x, y, r, s in [('p_ground_a', 0.44, 0.33, 0.30, 1.22, DESK.y - 0.05, 22, 13),
                                      ('p_ground_b', 0.30, 0.24, 0.20, 1.32, DESK.y - 0.42, -12, 14)]:
        lib.make_parcel(W=w, D=d, H=h_, name=name, seed=s, label=(0.04, 0.03, 90) if s == 13 else None,
                        location=(x, y, height(x, y) - 0.01), rotation=r)


# ----------------------------------------------------------------------------- animation
def ease(t):
    return t * t * t * (t * (6 * t - 15) + 10)


def dist_at(t):
    """Distance à l'écran : progression géométrique (zoom perçu régulier), adoucie aux deux bouts."""
    u = 0.45 * t + 0.55 * ease(t)
    return D0 * (D1 / D0) ** u


def animate(cam, frames):
    f0, f1 = frames
    cd = cam.data
    cd.dof.use_dof = True
    for f in range(f0, f1 + 1):
        t = (f - 1) / 119.0
        d = dist_at(t)
        cam.location = SCREEN - AXIS * d
        cam.keyframe_insert('location', frame=f)
        cd.dof.focus_distance = d
        cd.dof.aperture_fstop = 8.0 * (2.8 / 8.0) ** ease(t)
        cd.dof.keyframe_insert('focus_distance', frame=f)
        cd.dof.keyframe_insert('aperture_fstop', frame=f)
    for fc in (cam.animation_data.action.fcurves if hasattr(cam.animation_data.action, 'fcurves') else []):
        for k in fc.keyframe_points:
            k.interpolation = 'LINEAR'


def build(args):
    lib.reset()
    lib.sky_world(sun_elev=SUN_ELEV, sun_rot=SUN_ROT, strength=1.0)
    lib.sun_light(SUN_ELEV, SUN_ROT, strength=14.0, color='#ffc68f')
    cam = lib.camera(C0, C0 + AXIS * 10, lens=LENS, fstop=8.0, focus=D0)
    g = ground()
    if not args.nograss:
        scatter_grass(g, density=args.grass)
    desk()
    laptop(args.screen, args.screen_strength)
    mug((0.42, DESK.y + 0.06))
    parcels()
    # Rebond de la mer de nuages (invisible) : la lumière froide qui remonte d'en bas.
    bpy.ops.mesh.primitive_plane_add(size=4000, location=(0, 0, GROUND_Z - 70))
    plane = bpy.context.active_object
    plane.data.materials.append(lib.simple_material('bounce', '#e9eef6', rough=1.0))
    plane.visible_camera = False
    return cam


def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument('--out', required=True)
    p.add_argument('--res', nargs=2, type=int, default=(1920, 1080))
    p.add_argument('--samples', type=int, default=128)
    p.add_argument('--frames', nargs=2, type=int, default=(1, 120))
    p.add_argument('--still', type=int)
    p.add_argument('--screen', default=str(TEX / 'ecran.png'))
    p.add_argument('--screen-strength', type=float, default=5.0)
    p.add_argument('--grass', type=float, default=240.0)
    p.add_argument('--nograss', action='store_true')
    p.add_argument('--opaque', action='store_true', help='ciel visible (aperçu), au lieu du fond transparent')
    p.add_argument('--exposure', type=float, default=-1.2)
    p.add_argument('--dist', type=float, help='plan fixe : caméra reculée à D m de l’écran sur le même axe')
    p.add_argument('--save-blend')
    a = p.parse_args(argv)
    if a.dist:
        global GROUND_Y0
        GROUND_Y0 = -8.0
    cam = build(a)
    scene = lib.render_settings(res=tuple(a.res), samples=a.samples, exposure=a.exposure, look='AgX - Base Contrast',
                                volume_bounces=0)
    scene.render.use_persistent_data = True
    scene.render.film_transparent = not a.opaque
    scene.render.image_settings.color_mode = 'RGB' if a.opaque else 'RGBA'
    scene.render.image_settings.color_depth = '8'
    animate(cam, (1, 120))
    if a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=a.save_blend)
    if a.dist:
        cam.animation_data_clear()
        cam.data.animation_data_clear()
        cam.location = SCREEN - AXIS * a.dist
        cam.data.dof.focus_distance = a.dist
        cam.data.dof.aperture_fstop = 8.0
        lib.render(a.out)
    elif a.still:
        scene.frame_set(a.still)
        lib.render(a.out)
    else:
        scene.frame_start, scene.frame_end = a.frames
        scene.render.filepath = a.out
        bpy.ops.render.render(animation=True)


main()
