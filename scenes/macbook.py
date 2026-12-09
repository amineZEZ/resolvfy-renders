"""Portable du héros dans Blender : un 14 pouces façon MacBook Pro, argent, modélisé à la cote.

Socle à flancs droits et coins arrondis, encoche d'ouverture à l'avant, puits noir
et touches en relief (AZERTY, légendes de mac_textures.py), Touch ID, grilles des
haut-parleurs, grand pavé tactile en verre dans sa rainure, ports sur les flancs,
patins ; capot fin, verre noir bord à bord, dalle aux coins supérieurs arrondis,
bande de l'encoche et objectif de la caméra, charnière sombre.

build(cx, hinge_y, desk_z, tilt, screen_image, strength) -> objet de la dalle.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lib  # noqa: E402
import mac_layout as L  # noqa: E402

TEX = lib.TEX


# ----------------------------------------------------------------------------- géométrie
def _area(pts):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1])) / 2


def _ccw(pts):
    return pts if _area(pts) > 0 else pts[::-1]


def _bm_prism(bm, outline, z0, z1, to_world, uv_of=None, uv_layer=None):
    """Ajoute à bm un prisme : contour 2D (u, v) extrudé de w = z0 à w = z1, puis to_world(u, v, w)."""
    outline = _ccw(outline)
    bot = [bm.verts.new(to_world(u, v, z0)) for u, v in outline]
    top = [bm.verts.new(to_world(u, v, z1)) for u, v in outline]
    faces = [bm.faces.new(bot[::-1]), bm.faces.new(top)]
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        faces.append(bm.faces.new((bot[i], bot[j], top[j], top[i])))
    if uv_of and uv_layer is not None:
        for f in faces:
            for loop in f.loops:
                loop[uv_layer].uv = uv_of(loop.vert.co)
    return faces


def _finish(name, bm, mat, bevel=0.0, segments=3, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = lib.link(bpy.data.objects.new(name, me))
    if isinstance(mat, (list, tuple)):
        for m in mat:
            me.materials.append(m)
    else:
        me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if bevel:
        b = obj.modifiers.new('bevel', 'BEVEL')
        b.width = bevel
        b.segments = segments
        b.limit_method = 'ANGLE'
        b.angle_limit = math.radians(35)
        b.harden_normals = True
    return obj


def prism(name, outline, z0, z1, mat, to_world, bevel=0.0, segments=3, uv_of=None):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap') if uv_of else None
    _bm_prism(bm, outline, z0, z1, to_world, uv_of, uv)
    return _finish(name, bm, mat, bevel, segments)


def flat(name, outline, w, mat, to_world, uv_of=None):
    """Face plane (contour 2D) à la profondeur w, avec UV optionnelles."""
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap') if uv_of else None
    verts = [bm.verts.new(to_world(u, v, w)) for u, v in _ccw(outline)]
    f = bm.faces.new(verts)
    if uv is not None:
        for loop in f.loops:
            loop[uv].uv = uv_of(loop.vert.co)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = lib.link(bpy.data.objects.new(name, me))
    me.materials.append(mat)
    return obj


def circle(n, r, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


# ----------------------------------------------------------------------------- matériaux
def _grain(t, bsdf, scale=2600.0, strength=0.025):
    """Grain microbillé de l'aluminium : bosselage très fin et rugosité qui varie à peine."""
    coord = lib.node(t, 'ShaderNodeTexCoord')
    noise = lib.node(t, 'ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = scale
    noise.inputs['Detail'].default_value = 2.0
    t.links.new(coord.outputs['Object'], noise.inputs['Vector'])
    bump = lib.node(t, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = strength
    bump.inputs['Distance'].default_value = 0.00002
    t.links.new(noise.outputs['Fac'], bump.inputs['Height'])
    t.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    rough = lib.node(t, 'ShaderNodeMapRange')
    rough.inputs['To Min'].default_value = bsdf.inputs['Roughness'].default_value - 0.02
    rough.inputs['To Max'].default_value = bsdf.inputs['Roughness'].default_value + 0.03
    t.links.new(noise.outputs['Fac'], rough.inputs['Value'])
    t.links.new(rough.outputs['Result'], bsdf.inputs['Roughness'])


def aluminium():
    mat, t, b = lib.new_material('mac_alu')
    b.inputs['Base Color'].default_value = lib.srgb('#cfd1d4')
    b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.30
    _grain(t, b)
    return mat


def keycaps(image):
    mat, t, b = lib.new_material('mac_keys')
    img = lib.node(t, 'ShaderNodeTexImage')
    img.image = lib.load_image(image, 'sRGB')
    img.interpolation = 'Cubic'
    uv = lib.node(t, 'ShaderNodeUVMap')
    t.links.new(uv.outputs['UV'], img.inputs['Vector'])
    col, fac, a, c, out = lib.mix_rgb(t)
    a.default_value = lib.srgb('#0d0d0f')
    c.default_value = lib.srgb('#d9dadc')
    t.links.new(img.outputs['Alpha'], fac)
    t.links.new(out, b.inputs['Base Color'])
    r = lib.math_node(t, 'MULTIPLY_ADD', img.outputs['Alpha'], 0.18)
    r.node.inputs[2].default_value = 0.40
    t.links.new(r, b.inputs['Roughness'])
    b.inputs['Specular IOR Level'].default_value = 0.45
    return mat


def screen_material(image_path, strength):
    mat, t, b = lib.new_material('mac_display')
    b.inputs['Base Color'].default_value = (0.0, 0.0, 0.0, 1)
    # Dalle brillante sous verre : reflet léger, l'image reste lisible face au ciel.
    b.inputs['Roughness'].default_value = 0.06
    b.inputs['Specular IOR Level'].default_value = 0.07
    img = lib.node(t, 'ShaderNodeTexImage')
    img.image = lib.load_image(image_path, 'sRGB')
    img.interpolation = 'Cubic'
    img.extension = 'CLIP'  # au-dessus de l'application : bande de l'encoche, noire
    uv = lib.node(t, 'ShaderNodeUVMap')
    t.links.new(uv.outputs['UV'], img.inputs['Vector'])
    t.links.new(img.outputs['Color'], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = strength
    return mat


def grille_material():
    mat, t, b = lib.new_material('mac_grille')
    b.inputs['Base Color'].default_value = lib.srgb('#050506')
    b.inputs['Roughness'].default_value = 0.9
    img = lib.node(t, 'ShaderNodeTexImage')
    img.image = lib.load_image(TEX / 'mac_grille.png', 'sRGB')
    img.interpolation = 'Cubic'
    uv = lib.node(t, 'ShaderNodeUVMap')
    t.links.new(uv.outputs['UV'], img.inputs['Vector'])
    t.links.new(img.outputs['Alpha'], b.inputs['Alpha'])
    return mat


# ----------------------------------------------------------------------------- portable
def build(cx, hinge_y, desk_z, tilt, screen_image, strength):
    alu = aluminium()
    black_glass = lib.simple_material('mac_glass', '#030304', rough=0.03)
    well_mat = lib.simple_material('mac_well', '#070708', rough=0.75)
    touch_mat = lib.simple_material('mac_touchid', '#0b0b0d', rough=0.16)
    pad_mat = lib.simple_material('mac_trackpad', '#c3c5c8', rough=0.34, metal=0.35, coat=0.6)
    next(n for n in pad_mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Coat Roughness'].default_value = 0.22
    port_mat = lib.simple_material('mac_port', '#0b0b0c', rough=0.55)
    rubber = lib.simple_material('mac_feet', '#141415', rough=0.9)
    hinge_mat = lib.simple_material('mac_hinge', '#1c1d1f', rough=0.35, metal=0.6)
    lens_mat = lib.simple_material('mac_lens', '#05070d', rough=0.04)
    ring_mat = lib.simple_material('mac_lens_ring', '#1a1b1e', rough=0.25, metal=0.5)

    cy = hinge_y - L.BASE_D / 2
    z0, z1 = desk_z + L.FEET_H, desk_z + L.BASE_H
    front, back = cy - L.BASE_D / 2, hinge_y

    def xy(u, v, w):  # repère du socle : u, v centrés sur le socle, w = hauteur
        return (cx + u, cy + v, w)

    # --- Socle, creusé : puits du clavier, rainure du pavé, encoche d'ouverture.
    base = prism('mac_base', L.rounded_rect(L.BASE_W, L.BASE_D, L.CORNER_R, seg=14), z0, z1, alu, xy,
                 bevel=0.0011, segments=4)
    well_w, well_d = L.KB_W + 2 * L.WELL_PAD, L.KB_D + 2 * L.WELL_PAD
    well_cy = L.BASE_D / 2 - L.KB_BACK - L.KB_D / 2
    pad_cy = -L.BASE_D / 2 + L.TRACK_FRONT + L.TRACK_D / 2
    bm = bmesh.new()
    _bm_prism(bm, L.rounded_rect(well_w, well_d, 0.0035, seg=8, cy=well_cy), z1 - 0.0007, z1 + 0.01, xy)
    _bm_prism(bm, L.rounded_rect(L.TRACK_W + 0.0007, L.TRACK_D + 0.0007, L.TRACK_R + 0.00035, seg=10, cy=pad_cy),
              z1 - 0.0009, z1 + 0.01, xy)
    # Encoche d'ouverture : creux en arc sur l'arête avant, au milieu.
    r = 0.050

    def scoop(u, v, w):  # cylindre d'axe y : u, v dans le plan xz, w le long de y
        return (cx + u, front + w, z1 + r - 0.0015 + v)
    _bm_prism(bm, circle(48, r), -0.004, 0.0085, scoop)
    cutter = _finish('mac_cutter', bm, port_mat, smooth=False)
    cutter.hide_render = True
    cutter.display_type = 'WIRE'
    lib._boolean(base, cutter)
    try:  # le solveur exact rend un socle vide sur ces découpes : solveur « manifold »
        base.modifiers['cut'].solver = 'MANIFOLD'
    except TypeError:
        base.modifiers['cut'].solver = 'FLOAT'

    prism('mac_well', L.rounded_rect(well_w, well_d, 0.0035, seg=8, cy=well_cy), z1 - 0.0016, z1 - 0.0007, well_mat, xy)

    # --- Touches : UV = position dans la grille, pour les légendes.
    kx0 = cx - L.KB_W / 2
    ky_back = cy + well_cy + L.KB_D / 2

    def kb(u, v, w):  # u, v : repère du clavier (v vers l'avant)
        return (kx0 + u, ky_back - v, w)

    def kb_uv(co):
        return ((co.x - kx0) / L.KB_W, 1.0 - (ky_back - co.y) / L.KB_D)

    bm_keys, bm_touch = bmesh.new(), bmesh.new()
    uv_keys = bm_keys.loops.layers.uv.new('UVMap')
    for k in L.keys():
        poly = L.fillet(k['poly'], L.KEY_R, seg=5)
        target = bm_touch if k['kind'] == 'touch' else bm_keys
        _bm_prism(target, poly, z1 - 0.0009, z1 + 0.0004, kb, kb_uv if target is bm_keys else None,
                  uv_keys if target is bm_keys else None)
    _finish('mac_keys', bm_keys, keycaps(TEX / 'mac_legendes.png'), bevel=0.0003, segments=3)
    _finish('mac_touchid', bm_touch, touch_mat, bevel=0.0003, segments=3)

    # --- Pavé tactile en verre, au ras du dessus.
    prism('mac_trackpad', L.rounded_rect(L.TRACK_W, L.TRACK_D, L.TRACK_R, seg=10, cy=pad_cy), z1 - 0.0012, z1 - 0.00002,
          pad_mat, xy, bevel=0.0003, segments=3)

    # --- Grilles des haut-parleurs, de part et d'autre du clavier.
    gm = grille_material()
    gx = well_w / 2 + (L.BASE_W / 2 - well_w / 2) / 2
    for sx in (-1, 1):
        x0 = sx * gx

        def guv(co, x0=x0):
            return ((co.x - cx - x0) / L.GRILLE_W + 0.5, (co.y - cy - well_cy) / well_d + 0.5)
        flat(f'mac_grille_{sx}', L.rounded_rect(L.GRILLE_W, well_d, 0.0008, seg=3, cx=x0, cy=well_cy), z1 + 0.00003,
             gm, xy, guv)

    # --- Ports sur les flancs (repère v = distance depuis l'avant, w = hauteur).
    zc = (z0 + z1) / 2 + 0.0002
    ports = {
        -1: [(L.BASE_D - 0.030, 0.0128, 0.0033), (L.BASE_D - 0.052, 0.0086, 0.0031), (L.BASE_D - 0.068, 0.0086, 0.0031),
             (0.034, 0.0036, 0.0036)],
        1: [(0.040, 0.0245, 0.0017), (L.BASE_D - 0.066, 0.0086, 0.0031), (L.BASE_D - 0.045, 0.0142, 0.0047)],
    }
    for sx, items in ports.items():
        xs = cx + sx * (L.BASE_W / 2 + 0.00004)
        for i, (yc, pw, ph) in enumerate(items):
            def side(u, v, w, xs=xs):
                return (xs, front + u, v)
            r = ph / 2 if pw - ph < 0.0006 else ph / 2 * 0.9
            flat(f'mac_port_{sx}_{i}', L.rounded_rect(pw, ph, r, seg=6, cx=yc, cy=zc), 0, port_mat, side)

    # --- Patins.
    for sx in (-1, 1):
        for sy in (-1, 1):
            prism('mac_foot', circle(24, 0.0055, sx * (L.BASE_W / 2 - 0.028), sy * (L.BASE_D / 2 - 0.024)),
                  desk_z, z0 + 0.0003, rubber, xy, bevel=0.0004)

    # --- Charnière (fixe), sous le bas du capot.
    def hinge_map(u, v, w):
        return (cx + w, back - 0.0010 + u, z1 - 0.0018 + v)
    prism('mac_hinge', circle(32, 0.0040), -0.126, 0.126, hinge_mat, hinge_map, bevel=0.0008)

    # --- Capot : pivote sur l'arête arrière du dessus. Repère local : x, y = épaisseur (+ vers l'arrière), z.
    pivot = lib.link(bpy.data.objects.new('lid_pivot', None))
    pivot.location = (cx, back, z1)

    def lid_map(u, v, w):
        return (u, w, v)
    parts = [prism('mac_lid', L.rounded_rect(L.BASE_W, L.LID_H, L.CORNER_R, seg=14, cy=L.LID_H / 2), 0.0, L.LID_T, alu,
                   lid_map, bevel=0.0009, segments=4)]
    parts.append(flat('mac_glass', L.rounded_rect(L.BASE_W - 0.0021, L.LID_H - 0.0021, L.CORNER_R - 0.0010, seg=14,
                                                  cy=L.LID_H / 2), -0.00004, black_glass, lid_map))
    disp_cy = L.DISP_BOTTOM + L.DISP_H / 2

    def disp_uv(co):
        return ((co.x + L.DISP_W / 2) / L.DISP_W, (co.z - L.DISP_BOTTOM) / L.APP_H)
    disp = flat('mac_display', L.rounded_rect(L.DISP_W, L.DISP_H, 0.0, seg=8, cy=disp_cy, r_top=0.0030, r_bottom=0.0),
                -0.00008, screen_material(screen_image, strength), lid_map, disp_uv)
    parts.append(disp)
    cam_z = L.LID_H - L.DISP_TOP_MARGIN - L.NOTCH_STRIP / 2
    parts.append(flat('mac_cam_ring', circle(40, 0.0016, 0, cam_z), -0.00011, ring_mat, lid_map))
    parts.append(flat('mac_cam_lens', circle(40, 0.0009, 0, cam_z), -0.00014, lens_mat, lid_map))
    for o in parts:
        o.parent = pivot
    pivot.rotation_euler = (-tilt, 0, 0)
    return disp
