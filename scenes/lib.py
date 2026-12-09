"""Bibliothèque de scènes Resolvfy pour Blender 5.2 (Cycles).

Le colis est modélisé à l'échelle réelle (mètres) : corps à faces légèrement
bombées, arêtes pliées arrondies, fente des rabats, ruban adhésif bleu qui
épouse le carton, impression flexo du logo, étiquette d'expédition. Les
matériaux partent de scans CC0 (ambientCG) et de textures générées.

ASSETS : dossier contenant acg/, tex/ et les HDRI (variable d'environnement
RESOLVFY_ASSETS, sinon ./assets à côté de ce fichier).
"""
import math
import os
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ASSETS = Path(os.environ.get('RESOLVFY_ASSETS', HERE / 'assets'))
TEX = Path(os.environ.get('RESOLVFY_TEX', HERE / 'tex'))


def srgb(h):
    h = h.lstrip('#')
    c = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*lin, 1.0)


# ----------------------------------------------------------------------------- scène
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    return scene


def link(obj, coll=None):
    (coll or bpy.context.scene.collection).objects.link(obj)
    return obj


def node(tree, kind, **props):
    n = tree.nodes.new(kind)
    for k, v in props.items():
        setattr(n, k, v)
    return n


def sock(sockets, name, kind=None):
    for s in sockets:
        if s.name == name and (kind is None or s.type == kind) and getattr(s, 'enabled', True):
            return s
    raise KeyError(name)


def mix_rgb(t, blend='MIX'):
    m = node(t, 'ShaderNodeMix', data_type='RGBA', blend_type=blend)
    return m, sock(m.inputs, 'Factor', 'VALUE'), sock(m.inputs, 'A', 'RGBA'), sock(m.inputs, 'B', 'RGBA'), sock(m.outputs, 'Result', 'RGBA')


def math_node(t, op, a=None, b=None):
    m = node(t, 'ShaderNodeMath', operation=op)
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            m.inputs[i].default_value = v
        else:
            t.links.new(v, m.inputs[i])
    return m.outputs[0]


def new_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    t = mat.node_tree
    bsdf = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    return mat, t, bsdf


def load_image(path, colorspace='sRGB'):
    img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


# ----------------------------------------------------------------------------- matériaux
def kraft_material(seed=0, logo=None, tone=1.0):
    """Carton kraft scanné (ambientCG Cardboard002), projection en boîte.

    logo : dict(face='-Y', center=(x, z), size=m, word=True) pour l'impression flexo.
    """
    mat, t, bsdf = new_material(f'kraft_{seed}')
    L = t.links
    acg = ASSETS / 'acg' / 'Cardboard002'
    coord = node(t, 'ShaderNodeTexCoord')
    mapping = node(t, 'ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (1 / 0.62,) * 3
    rnd = random.Random(seed)
    mapping.inputs['Location'].default_value = (rnd.random(), rnd.random(), rnd.random())
    L.new(coord.outputs['Object'], mapping.inputs['Vector'])

    def tex(suffix, cs):
        n = node(t, 'ShaderNodeTexImage', projection='BOX', projection_blend=0.12)
        n.image = load_image(acg / f'Cardboard002_2K-JPG_{suffix}.jpg', cs)
        L.new(mapping.outputs['Vector'], n.inputs['Vector'])
        return n

    col = tex('Color', 'sRGB')
    rough = tex('Roughness', 'Non-Color')
    nrm = tex('NormalGL', 'Non-Color')

    # Teinte : le scan est un peu jaune ; on le ramène vers un kraft plus brun et plus doux.
    hsv = node(t, 'ShaderNodeHueSaturation')
    hsv.inputs['Hue'].default_value = 0.49
    hsv.inputs['Saturation'].default_value = 0.8
    hsv.inputs['Value'].default_value = 0.93 * tone
    L.new(col.outputs['Color'], hsv.inputs['Color'])

    # Grandes variations de ton (le carton n'est jamais uniforme).
    big = node(t, 'ShaderNodeTexNoise')
    big.inputs['Scale'].default_value = 2.2
    big.inputs['Detail'].default_value = 3.0
    L.new(coord.outputs['Object'], big.inputs['Vector'])
    m1, f1, a1, b1, o1 = mix_rgb(t, 'MULTIPLY')
    f1.default_value = 0.18
    L.new(hsv.outputs['Color'], a1)
    L.new(big.outputs['Color'], b1)

    # Usure des arêtes : les fibres claires apparaissent là où le carton a frotté.
    geo = node(t, 'ShaderNodeNewGeometry')
    ramp = node(t, 'ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.52
    ramp.color_ramp.elements[1].position = 0.62
    L.new(geo.outputs['Pointiness'], ramp.inputs['Fac'])
    grit = node(t, 'ShaderNodeTexNoise')
    grit.inputs['Scale'].default_value = 260.0
    grit.inputs['Detail'].default_value = 6.0
    L.new(coord.outputs['Object'], grit.inputs['Vector'])
    wear = math_node(t, 'MULTIPLY', ramp.outputs['Color'], math_node(t, 'GREATER_THAN', grit.outputs['Fac'], 0.47))
    wear = math_node(t, 'MULTIPLY', wear, 0.55)
    m2, f2, a2, b2, o2 = mix_rgb(t, 'SCREEN')
    L.new(wear, f2)
    L.new(o1, a2)
    b2.default_value = srgb('#d9bf98')
    base = o2

    rough_v = node(t, 'ShaderNodeMapRange')
    rough_v.inputs['To Min'].default_value = 0.74
    rough_v.inputs['To Max'].default_value = 0.9
    L.new(rough.outputs['Color'], rough_v.inputs['Value'])
    rough_out = rough_v.outputs['Result']

    nmap = node(t, 'ShaderNodeNormalMap')
    nmap.inputs['Strength'].default_value = 0.35
    L.new(nrm.outputs['Color'], nmap.inputs['Color'])
    # Fine trame des cannelures (période ~4 mm), à peine visible sous la lumière rasante.
    flute = node(t, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='Z')
    flute.inputs['Scale'].default_value = 1 / 0.0042
    flute.inputs['Distortion'].default_value = 0.0
    L.new(coord.outputs['Object'], flute.inputs['Vector'])
    bump = node(t, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.012
    bump.inputs['Distance'].default_value = 0.0006
    L.new(flute.outputs['Fac'], bump.inputs['Height'])
    L.new(nmap.outputs['Normal'], bump.inputs['Normal'])
    normal_out = bump.outputs['Normal']

    if logo:
        base, rough_out = _flexo_print(t, coord, base, rough_out, logo)

    L.new(base, bsdf.inputs['Base Color'])
    L.new(rough_out, bsdf.inputs['Roughness'])
    L.new(normal_out, bsdf.inputs['Normal'])
    bsdf.inputs['Specular IOR Level'].default_value = 0.32
    bsdf.inputs['Sheen Weight'].default_value = 0.22
    bsdf.inputs['Sheen Roughness'].default_value = 0.6
    bsdf.inputs['Sheen Tint'].default_value = srgb('#e8d2b0')
    return mat


def _flexo_print(t, coord, base, rough, logo):
    """Impression flexo : encre opaque à 90 %, le grain du carton transparaît."""
    L = t.links
    face = logo.get('face', '-Y')
    axis = {'X': 0, 'Y': 1}[face[1]]
    sign = -1 if face[0] == '-' else 1
    cx, cz = logo['center']
    size = logo['size']
    sep = node(t, 'ShaderNodeSeparateXYZ')
    L.new(coord.outputs['Object'], sep.inputs['Vector'])
    # u le long de la face (vu de face, de gauche à droite), v vers le haut.
    horiz = sep.outputs['X'] if axis == 1 else sep.outputs['Y']
    flip = (-1 if sign > 0 else 1) if axis == 1 else (1 if sign > 0 else -1)

    nsep = node(t, 'ShaderNodeSeparateXYZ')
    L.new(coord.outputs['Normal'], nsep.inputs['Vector'])
    on_face = math_node(t, 'GREATER_THAN', math_node(t, 'MULTIPLY', nsep.outputs['XYZ'[axis]], sign), 0.6)

    def decal(path, w, h, dx, dz):
        u = math_node(t, 'ADD', math_node(t, 'DIVIDE', math_node(t, 'MULTIPLY', math_node(t, 'SUBTRACT', horiz, cx + dx * flip), flip), w), 0.5)
        v = math_node(t, 'ADD', math_node(t, 'DIVIDE', math_node(t, 'SUBTRACT', sep.outputs['Z'], cz + dz), h), 0.5)
        comb = node(t, 'ShaderNodeCombineXYZ')
        L.new(u, comb.inputs['X'])
        L.new(v, comb.inputs['Y'])
        img = node(t, 'ShaderNodeTexImage', extension='CLIP', interpolation='Cubic')
        img.image = load_image(path)
        L.new(comb.outputs['Vector'], img.inputs['Vector'])
        return img

    if logo.get('word', True):
        # Logotype du 09/12 : le R du symbole, puis « esolvfy » (un seul R).
        lock = load_image(TEX / 'print_lockup.png')
        lw = size * 2.55
        layers = [decal(TEX / 'print_lockup.png', lw, lw * lock.size[1] / lock.size[0], 0, -size * 0.28)]
    else:
        layers = [decal(TEX / 'print_logo.png', size, size, 0, 0)]

    # Encre irrégulière : quelques manques, comme une vraie impression sur carton.
    spec = node(t, 'ShaderNodeTexNoise')
    spec.inputs['Scale'].default_value = 900.0
    spec.inputs['Detail'].default_value = 2.0
    L.new(coord.outputs['Object'], spec.inputs['Vector'])
    density = node(t, 'ShaderNodeMapRange')
    density.inputs['From Min'].default_value = 0.3
    density.inputs['From Max'].default_value = 0.62
    density.inputs['To Min'].default_value = 0.86
    density.inputs['To Max'].default_value = 0.98
    L.new(spec.outputs['Fac'], density.inputs['Value'])

    out = base
    for img in layers:
        alpha = math_node(t, 'MULTIPLY', math_node(t, 'MULTIPLY', img.outputs['Alpha'], on_face), density.outputs['Result'])
        # La couleur de l'encre, un peu ternie par le carton (multiplication légère).
        tint, tf, ta, tb, to = mix_rgb(t, 'MULTIPLY')
        tf.default_value = 0.22
        L.new(img.outputs['Color'], ta)
        L.new(base, tb)
        m, f, a, b, o = mix_rgb(t)
        L.new(alpha, f)
        L.new(out, a)
        L.new(to, b)
        out = o
        r = node(t, 'ShaderNodeMix', data_type='FLOAT')
        L.new(alpha, r.inputs[0])
        L.new(rough, sock(r.inputs, 'A', 'VALUE'))
        sock(r.inputs, 'B', 'VALUE').default_value = 0.58
        rough = sock(r.outputs, 'Result', 'VALUE')
    return out, rough


def tape_material():
    mat, t, bsdf = new_material('tape')
    L = t.links
    uv = node(t, 'ShaderNodeUVMap')
    img = node(t, 'ShaderNodeTexImage', interpolation='Cubic')
    img.image = load_image(TEX / 'tape.png')
    L.new(uv.outputs['UV'], img.inputs['Vector'])
    L.new(img.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.2
    bsdf.inputs['Coat Weight'].default_value = 0.35
    bsdf.inputs['Coat Roughness'].default_value = 0.08
    bsdf.inputs['Specular IOR Level'].default_value = 0.55
    # Plis et bulles d'air : du bruit étiré dans la longueur du ruban.
    coord = node(t, 'ShaderNodeTexCoord')
    mp = node(t, 'ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (6.0, 90.0, 1.0)
    L.new(uv.outputs['UV'], mp.inputs['Vector'])
    n = node(t, 'ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 1.0
    n.inputs['Detail'].default_value = 4.0
    n.inputs['Roughness'].default_value = 0.6
    L.new(mp.outputs['Vector'], n.inputs['Vector'])
    vor = node(t, 'ShaderNodeTexVoronoi', feature='SMOOTH_F1')
    vor.inputs['Scale'].default_value = 140.0
    L.new(coord.outputs['Object'], vor.inputs['Vector'])
    bubbles = math_node(t, 'MULTIPLY', math_node(t, 'LESS_THAN', vor.outputs['Distance'], 0.18), 0.4)
    h = math_node(t, 'ADD', n.outputs['Fac'], bubbles)
    bump = node(t, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.12
    bump.inputs['Distance'].default_value = 0.0004
    L.new(h, bump.inputs['Height'])
    L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def label_material():
    mat, t, bsdf = new_material('label')
    L = t.links
    uv = node(t, 'ShaderNodeUVMap')
    img = node(t, 'ShaderNodeTexImage', interpolation='Cubic')
    img.image = load_image(TEX / 'label.png')
    L.new(uv.outputs['UV'], img.inputs['Vector'])
    L.new(img.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = 0.42
    bsdf.inputs['Specular IOR Level'].default_value = 0.4
    coord = node(t, 'ShaderNodeTexCoord')
    n = node(t, 'ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 600.0
    n.inputs['Detail'].default_value = 3.0
    L.new(coord.outputs['Object'], n.inputs['Vector'])
    bump = node(t, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.04
    L.new(n.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def simple_material(name, color, rough=0.5, metal=0.0, coat=0.0, transmission=0.0, ior=1.45, emission=None, strength=0.0):
    mat, t, bsdf = new_material(name)
    bsdf.inputs['Base Color'].default_value = srgb(color)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Metallic'].default_value = metal
    bsdf.inputs['Coat Weight'].default_value = coat
    bsdf.inputs['Transmission Weight'].default_value = transmission
    bsdf.inputs['IOR'].default_value = ior
    if emission:
        bsdf.inputs['Emission Color'].default_value = srgb(emission)
        bsdf.inputs['Emission Strength'].default_value = strength
    return mat


# ----------------------------------------------------------------------------- géométrie
def _bulge_cube(name, W, D, H, cuts, side_amp, top_amp, seed):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    half = (W / 2, D / 2, H / 2)
    rnd = random.Random(seed)
    amps = [side_amp * (0.7 + 0.6 * rnd.random()) for _ in range(4)]
    for v in bm.verts:
        p = [v.co[i] * 2 * half[i] for i in range(3)]  # cube unité -> dimensions
        u = [p[i] / half[i] for i in range(3)]
        off = [0.0, 0.0, 0.0]
        # Faces latérales : légèrement bombées vers l'extérieur.
        for axis, k in ((0, 0), (1, 2)):
            if abs(abs(u[axis]) - 1) < 1e-6:
                o1, o2 = [a for a in range(3) if a != axis]
                f = (1 - u[o1] ** 2) * (1 - u[o2] ** 2)
                amp = amps[k + (0 if u[axis] > 0 else 1)]
                off[axis] += math.copysign(amp * f, u[axis])
        # Dessus : il se creuse un peu le long de la fente des rabats.
        if abs(u[2] - 1) < 1e-6:
            f = (1 - u[0] ** 2) * (1 - abs(u[1]) ** 1.6)
            off[2] -= top_amp * f
        v.co = Vector([p[i] + off[i] for i in range(3)])
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, me)
    return obj


def _apply_all(obj):
    deps = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(deps)
    me = bpy.data.meshes.new_from_object(ev, depsgraph=deps)
    me.materials.clear()
    for poly in me.polygons:
        poly.material_index = 0
    old = obj.data
    obj.modifiers.clear()
    obj.data = me
    if old.users == 0:
        bpy.data.meshes.remove(old)
    return obj


def _cutter(name, size, loc):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    obj.scale = size
    obj.location = loc
    link(obj)
    return obj


def _boolean(obj, cutter):
    mod = obj.modifiers.new('cut', 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = cutter
    for solver in ('EXACT', 'MANIFOLD', 'FLOAT'):
        try:
            mod.solver = solver
            break
        except TypeError:
            continue


def _ribbon(name, path_pts, width, step=0.0025, repeat=0.25, flip_v=False, flip_u=True):
    """Ruban : polyligne (dans le plan XZ) extrudée sur la largeur (Y), UV le long du ruban."""
    pts = []
    for a, b in zip(path_pts, path_pts[1:]):
        a, b = Vector(a), Vector(b)
        n = max(1, int((b - a).length / step))
        pts += [a.lerp(b, i / n) for i in range(n)]
    pts.append(Vector(path_pts[-1]))
    lengths = [0.0]
    for a, b in zip(pts, pts[1:]):
        lengths.append(lengths[-1] + (b - a).length)
    across = max(2, int(width / step))
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap')
    grid = []
    for p in pts:
        row = []
        for j in range(across + 1):
            y = -width / 2 + width * j / across
            row.append(bm.verts.new((p.x, y, p.z)))
        grid.append(row)
    for i in range(len(pts) - 1):
        for j in range(across):
            f = bm.faces.new((grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]))
            for loop, (ii, jj) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
                loop[uv].uv = ((1 - jj / across) if flip_u else jj / across, (1 - lengths[ii] / repeat) if flip_v else lengths[ii] / repeat)
            f.smooth = True
    bm.to_mesh(me)
    bm.free()
    return bpy.data.objects.new(name, me)


def make_parcel(W=0.40, D=0.30, H=0.26, name='parcel', seed=1, logo=True, label=None, tape=True,
                location=(0, 0, 0), rotation=0.0, tone=1.0, logo_face='-Y'):
    """Colis posé sur z = 0 (le bas), centré en x, y. Renvoie l'objet parent (vide)."""
    root = bpy.data.objects.new(name, None)
    link(root)

    body = _bulge_cube(f'{name}_body', W, D, H, cuts=28, side_amp=0.0034, top_amp=0.0050, seed=seed)
    link(body)
    bev = body.modifiers.new('bevel', 'BEVEL')
    bev.width = 0.0038
    bev.segments = 5
    bev.limit_method = 'ANGLE'
    bev.angle_limit = math.radians(40)
    bev.profile = 0.5
    _apply_all(body)

    # Copie lisse (sans fentes) : la cible sur laquelle le ruban et l'étiquette se posent.
    smooth = bpy.data.objects.new(f'{name}_smooth', body.data.copy())
    link(smooth)

    # Fente entre les deux grands rabats, et la tranche des rabats au-dessus des petites faces.
    cuts = [
        _cutter('c_seam', (W + 0.02, 0.0016, 0.012), (0, 0, H / 2)),
        _cutter('c_endA', (0.012, D + 0.02, 0.0011), (W / 2, 0, H / 2 - 0.0047)),
        _cutter('c_endB', (0.012, D + 0.02, 0.0011), (-W / 2, 0, H / 2 - 0.0047)),
    ]
    for c in cuts:
        _boolean(body, c)
    _apply_all(body)
    for c in cuts:
        bpy.data.objects.remove(c)

    logo_cfg = None
    if logo:
        size = min(W, H) * 0.34
        if logo_face in ('-Y', '+Y'):
            logo_cfg = dict(face=logo_face, center=(0.0, size * 0.28), size=size)
        else:
            size = min(D, H) * 0.34
            logo_cfg = dict(face=logo_face, center=(0.0, size * 0.28), size=size)
    body.data.materials.append(kraft_material(seed, logo_cfg, tone))

    parts = [body]

    if tape:
        tw = 0.05
        drop = 0.075
        o = 0.0012  # le chemin passe juste au-dessus ; le shrinkwrap le plaque ensuite
        path = [
            (-W / 2 - o, 0, H / 2 - drop),
            (-W / 2 - o, 0, H / 2 + o),
            (W / 2 + o, 0, H / 2 + o),
            (W / 2 + o, 0, H / 2 - drop),
        ]
        rib = _ribbon(f'{name}_tape', path, tw)
        link(rib)
        sw = rib.modifiers.new('wrap', 'SHRINKWRAP')
        sw.target = smooth
        sw.wrap_method = 'NEAREST_SURFACEPOINT'
        sw.wrap_mode = 'OUTSIDE_SURFACE'
        sw.offset = 0.00022
        sol = rib.modifiers.new('thick', 'SOLIDIFY')
        sol.thickness = 0.00012
        sol.offset = 1.0
        _apply_all(rib)
        rib.data.materials.append(tape_material())
        parts.append(rib)

    if label:
        lw, lh = 0.10, 0.15
        lx, ly, rot = label  # position sur le dessus, rotation en degrés
        me = bpy.data.meshes.new(f'{name}_label')
        bm = bmesh.new()
        uvl = bm.loops.layers.uv.new('UVMap')
        nx, ny = 24, 36
        vs = [[bm.verts.new(((i / nx - 0.5) * lw, (j / ny - 0.5) * lh, 0)) for j in range(ny + 1)] for i in range(nx + 1)]
        for i in range(nx):
            for j in range(ny):
                f = bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
                for loop, (ii, jj) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                    loop[uvl].uv = (ii / nx, jj / ny)
        bm.to_mesh(me)
        bm.free()
        lab = bpy.data.objects.new(f'{name}_label', me)
        lab.rotation_euler = (0, 0, math.radians(rot))
        lab.location = (lx, ly, H / 2 + 0.004)
        link(lab)
        sw = lab.modifiers.new('wrap', 'SHRINKWRAP')
        sw.target = smooth
        sw.wrap_method = 'NEAREST_SURFACEPOINT'
        sw.wrap_mode = 'OUTSIDE_SURFACE'
        sw.offset = 0.00015
        sol = lab.modifiers.new('thick', 'SOLIDIFY')
        sol.thickness = 0.00009
        sol.offset = 1.0
        _apply_all(lab)
        lab.data.materials.append(label_material())
        for poly in lab.data.polygons:
            poly.use_smooth = True
        parts.append(lab)

    bpy.data.objects.remove(smooth)
    for p in parts:
        p.parent = root
        p.location.z += H / 2
    root.location = location
    root.rotation_euler = (0, 0, math.radians(rotation))
    return root


# ----------------------------------------------------------------------------- décors
def cyclorama(color='#e9e7e3', rough=0.62, radius=1.6, depth=4.0, back=2.2, height=5.0, width=14.0, name='cyc'):
    """Fond studio sans raccord : sol qui remonte en courbe vers le mur du fond (y = back)."""
    prof = []
    for i in range(24):
        prof.append((-depth + (depth + back - radius) * i / 23, 0.0))
    for i in range(1, 25):
        a = math.pi / 2 * i / 24
        prof.append((back - radius + radius * math.sin(a), radius - radius * math.cos(a)))
    for i in range(1, 12):
        prof.append((back, radius + (height - radius) * i / 11))
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    nx = 2
    rows = [[bm.verts.new((-width / 2 + width * k / nx, y, z)) for k in range(nx + 1)] for y, z in prof]
    for a, b in zip(rows, rows[1:]):
        for k in range(nx):
            f = bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
            f.smooth = True
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    obj = link(bpy.data.objects.new(name, me))
    mat, t, bsdf = new_material(name)
    bsdf.inputs['Base Color'].default_value = srgb(color)
    bsdf.inputs['Roughness'].default_value = rough
    # Papier de fond : un grain très léger, pour que la lumière ne soit pas « numérique ».
    coord = node(t, 'ShaderNodeTexCoord')
    n = node(t, 'ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 300.0
    t.links.new(coord.outputs['Object'], n.inputs['Vector'])
    bump = node(t, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.015
    t.links.new(n.outputs['Fac'], bump.inputs['Height'])
    t.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    obj.data.materials.append(mat)
    return obj


def area_light(name, loc, target, size, power, color='#ffffff', shape='RECTANGLE', size_y=None, spread=180):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = shape
    ld.size = size
    if size_y:
        ld.size_y = size_y
    ld.energy = power
    ld.color = srgb(color)[:3]
    ld.spread = math.radians(spread)
    obj = link(bpy.data.objects.new(name, ld))
    obj.location = loc
    look_at(obj, target)
    return obj


def look_at(obj, target):
    d = Vector(target) - Vector(obj.location)
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def world_hdri(path, strength=1.0, rotation=0.0, visible=True, bg_color=None):
    w = bpy.data.worlds.new('world')
    bpy.context.scene.world = w
    w.use_nodes = True
    t = w.node_tree
    for n in list(t.nodes):
        t.nodes.remove(n)
    out = node(t, 'ShaderNodeOutputWorld')
    bg = node(t, 'ShaderNodeBackground')
    env = node(t, 'ShaderNodeTexEnvironment')
    env.image = load_image(path, 'Linear Rec.709')
    coord = node(t, 'ShaderNodeTexCoord')
    mp = node(t, 'ShaderNodeMapping')
    mp.inputs['Rotation'].default_value = (0, 0, math.radians(rotation))
    t.links.new(coord.outputs['Generated'], mp.inputs['Vector'])
    t.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    t.links.new(env.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength
    if not visible:
        # La lumière vient de l'HDRI, mais la caméra voit une couleur unie.
        lp = node(t, 'ShaderNodeLightPath')
        bg2 = node(t, 'ShaderNodeBackground')
        bg2.inputs['Color'].default_value = srgb(bg_color or '#ffffff')
        mix = node(t, 'ShaderNodeMixShader')
        t.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0])
        t.links.new(bg.outputs['Background'], mix.inputs[1])
        t.links.new(bg2.outputs['Background'], mix.inputs[2])
        t.links.new(mix.outputs[0], out.inputs['Surface'])
    else:
        t.links.new(bg.outputs['Background'], out.inputs['Surface'])
    return w


def camera(loc, target, lens=70, fstop=None, focus=None, sensor=36, shift=(0, 0)):
    cd = bpy.data.cameras.new('cam')
    cd.lens = lens
    cd.sensor_width = sensor
    cd.shift_x, cd.shift_y = shift
    cd.clip_start = 0.05
    cd.clip_end = 100000.0
    obj = link(bpy.data.objects.new('cam', cd))
    obj.location = loc
    look_at(obj, target)
    if fstop:
        cd.dof.use_dof = True
        cd.dof.aperture_fstop = fstop
        cd.dof.focus_distance = focus if focus else (Vector(target) - Vector(loc)).length
    bpy.context.scene.camera = obj
    return obj


# ----------------------------------------------------------------------------- rendu
def render_settings(res=(1600, 1600), samples=256, device='GPU', denoise=True, exposure=0.0, look='AgX - Base Contrast',
                    seed=0, bounces=12, volume_bounces=0, adaptive=True, view='AgX'):
    scene = bpy.context.scene
    r = scene.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y = res
    r.resolution_percentage = 100
    c = scene.cycles
    c.samples = samples
    c.use_adaptive_sampling = adaptive
    c.adaptive_threshold = 0.006
    c.use_denoising = denoise
    try:
        c.denoiser = 'OPENIMAGEDENOISE'
    except TypeError:
        pass
    c.seed = seed
    c.max_bounces = bounces
    c.diffuse_bounces = 6
    c.glossy_bounces = 6
    c.transmission_bounces = 12
    c.volume_bounces = volume_bounces
    c.volume_max_steps = 8192
    c.transparent_max_bounces = 16
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.blur_glossy = 0.5
    c.sample_clamp_indirect = 8.0
    c.film_exposure = 1.0
    device = os.environ.get('RESOLVFY_DEVICE', device)  # serveurs sans carte graphique : CPU
    if device == 'GPU':
        prefs = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
            try:
                prefs.compute_device_type = kind
                prefs.get_devices()
                if any(d.type != 'CPU' for d in prefs.devices):
                    break
            except TypeError:
                continue
        for d in prefs.devices:
            d.use = d.type != 'CPU'
        c.device = 'GPU'
    else:
        c.device = 'CPU'
        r.threads_mode = 'AUTO'
    vs = scene.view_settings
    vs.view_transform = view
    if view == 'AgX':
        try:
            vs.look = look
        except TypeError:
            pass
    vs.exposure = exposure
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_depth = '16'
    r.image_settings.color_mode = 'RGB'
    r.film_transparent = False
    return scene


def render(path):
    bpy.context.scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


# ----------------------------------------------------------------------------- ciel et nuages
def sky_world(sun_elev=8.0, sun_rot=0.0, strength=1.0, air=1.0, dust=1.0, ozone=1.0, altitude=1500.0):
    """Ciel physique (Nishita / multiple diffusion selon la version)."""
    w = bpy.data.worlds.new('sky')
    bpy.context.scene.world = w
    w.use_nodes = True
    t = w.node_tree
    for n in list(t.nodes):
        t.nodes.remove(n)
    out = node(t, 'ShaderNodeOutputWorld')
    bg = node(t, 'ShaderNodeBackground')
    sky = node(t, 'ShaderNodeTexSky')
    for kind in ('MULTIPLE_SCATTERING', 'NISHITA', 'SINGLE_SCATTERING'):
        try:
            sky.sky_type = kind
            break
        except TypeError:
            continue
    sky.sun_elevation = math.radians(sun_elev)
    sky.sun_rotation = math.radians(sun_rot)
    for attr, v in (('altitude', altitude), ('air_density', air), ('dust_density', dust), ('ozone_density', ozone)):
        if hasattr(sky, attr):
            setattr(sky, attr, v)
    if hasattr(sky, 'sun_disc'):
        sky.sun_disc = False  # le soleil est une lampe (ombres nettes, échantillonnage efficace)
    t.links.new(sky.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = strength
    t.links.new(bg.outputs['Background'], out.inputs['Surface'])
    return w, sky


def sun_light(elev, rot, strength=4.0, angle=0.6, color='#ffffff'):
    """Lampe soleil alignée sur le nœud de ciel : azimut rot compté depuis +Y vers +X."""
    ld = bpy.data.lights.new('sun', 'SUN')
    ld.energy = strength
    ld.angle = math.radians(angle)
    ld.color = srgb(color)[:3]
    obj = link(bpy.data.objects.new('sun', ld))
    e, r = math.radians(elev), math.radians(rot)
    to_sun = Vector((math.sin(r) * math.cos(e), math.cos(r) * math.cos(e), math.sin(e)))
    obj.rotation_euler = (-to_sun).to_track_quat('-Z', 'Y').to_euler()
    return obj


def cloud_sea(size=3000.0, height=45.0, z0=0.0, seed=0, density=1.2, coverage=0.5, puff=16.0, name='clouds', aniso=0.78, step_rate=1.0):
    """Mer de nuages : volume procédural dans une dalle mince (x, y : size ; z : height)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me)
    bm.free()
    obj = link(bpy.data.objects.new(name, me))
    obj.scale = (size, size, height)
    obj.location = (0, 0, z0 + height / 2)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    t = mat.node_tree
    for n in list(t.nodes):
        t.nodes.remove(n)
    L = t.links
    out = node(t, 'ShaderNodeOutputMaterial')
    vol = node(t, 'ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value = (1, 1, 1, 1)
    vol.inputs['Anisotropy'].default_value = aniso
    L.new(vol.outputs['Volume'], out.inputs['Volume'])

    geo = node(t, 'ShaderNodeNewGeometry')
    pos = geo.outputs['Position']  # monde, en mètres
    sep = node(t, 'ShaderNodeSeparateXYZ')
    L.new(pos, sep.inputs['Vector'])
    h = math_node(t, 'DIVIDE', math_node(t, 'SUBTRACT', sep.outputs['Z'], z0), height)

    off = node(t, 'ShaderNodeVectorMath', operation='ADD')
    L.new(pos, off.inputs[0])
    rnd = random.Random(seed)
    off.inputs[1].default_value = (rnd.uniform(0, 999), rnd.uniform(0, 999), rnd.uniform(0, 999))
    p = off.outputs['Vector']

    def scaled(s, stretch=(1, 1, 1)):
        m = node(t, 'ShaderNodeVectorMath', operation='MULTIPLY')
        L.new(p, m.inputs[0])
        m.inputs[1].default_value = (stretch[0] / s, stretch[1] / s, stretch[2] / s)
        return m.outputs['Vector']

    # 1. Couverture à grande échelle : des zones plus hautes, des trouées.
    big = node(t, 'ShaderNodeTexNoise')
    big.inputs['Detail'].default_value = 3.0
    big.inputs['Roughness'].default_value = 0.5
    L.new(scaled(puff * 5, (1, 1, 0.4)), big.inputs['Vector'])
    # 2. Les choux-fleurs : cellules de Voronoï lissées, à deux échelles.
    def billow(s, smooth=1.0):
        v = node(t, 'ShaderNodeTexVoronoi', feature='SMOOTH_F1')
        v.inputs['Smoothness'].default_value = smooth
        L.new(scaled(s, (1, 1, 1.7)), v.inputs['Vector'])
        return math_node(t, 'SUBTRACT', 1.0, v.outputs['Distance'])
    b1 = billow(puff)
    b2 = billow(puff * 0.38)
    # 3. Détail fin pour des bords effilochés.
    fine = node(t, 'ShaderNodeTexNoise')
    fine.inputs['Detail'].default_value = 8.0
    fine.inputs['Roughness'].default_value = 0.62
    L.new(scaled(puff * 0.12), fine.inputs['Vector'])

    shape = math_node(t, 'MULTIPLY', big.outputs['Fac'], 1.5)
    shape = math_node(t, 'ADD', shape, math_node(t, 'MULTIPLY', b1, 0.32))
    shape = math_node(t, 'ADD', shape, math_node(t, 'MULTIPLY', b2, 0.12))
    shape = math_node(t, 'ADD', shape, math_node(t, 'MULTIPLY', math_node(t, 'SUBTRACT', fine.outputs['Fac'], 0.5), 0.22))

    # Plus on monte, plus il faut de « forme » pour qu'il y ait du nuage : sommets arrondis.
    thr = math_node(t, 'ADD', 0.62 + (0.5 - coverage) * 0.6, math_node(t, 'MULTIPLY', math_node(t, 'POWER', h, 1.4), 1.2))
    edge = node(t, 'ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
    L.new(math_node(t, 'SUBTRACT', shape, thr), edge.inputs['Value'])
    edge.inputs['From Min'].default_value = 0.0
    edge.inputs['From Max'].default_value = 0.08
    dens = math_node(t, 'MULTIPLY', edge.outputs['Result'], density)
    # Fond plein (jamais de vide sous la mer de nuages), et fondu tout en bas.
    floor = node(t, 'ShaderNodeMapRange')
    L.new(h, floor.inputs['Value'])
    floor.inputs['From Min'].default_value = 0.0
    floor.inputs['From Max'].default_value = 0.25
    floor.inputs['To Min'].default_value = density
    floor.inputs['To Max'].default_value = 0.0
    dens = math_node(t, 'MAXIMUM', dens, floor.outputs['Result'])
    L.new(dens, vol.inputs['Density'])
    mat.cycles.volume_step_rate = step_rate
    obj.data.materials.append(mat)
    return obj


def paper_material(name, image=None, color='#f6f5f1', rough=0.5):
    mat, t, bsdf = new_material(name)
    L = t.links
    if image:
        uv = node(t, 'ShaderNodeUVMap')
        img = node(t, 'ShaderNodeTexImage', interpolation='Cubic')
        img.image = load_image(image)
        L.new(uv.outputs['UV'], img.inputs['Vector'])
        L.new(img.outputs['Color'], bsdf.inputs['Base Color'])
    else:
        bsdf.inputs['Base Color'].default_value = srgb(color)
    bsdf.inputs['Roughness'].default_value = rough
    bsdf.inputs['Specular IOR Level'].default_value = 0.4
    bsdf.inputs['Subsurface Weight'].default_value = 0.08
    bsdf.inputs['Subsurface Radius'].default_value = (0.002, 0.002, 0.002)
    coord = node(t, 'ShaderNodeTexCoord')
    n = node(t, 'ShaderNodeTexNoise')
    n.inputs['Scale'].default_value = 500.0
    n.inputs['Detail'].default_value = 4.0
    L.new(coord.outputs['Object'], n.inputs['Vector'])
    bump = node(t, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.03
    L.new(n.outputs['Fac'], bump.inputs['Height'])
    L.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


FLIP_V, FLIP_U = False, True


def receipt_roll(location=(0, 0, 0), rotation=0.0, width=0.08, radius=0.026, run=0.30, curl=0.035, name='receipt'):
    """Rouleau de ticket thermique, axe selon Y, et la bande qui se déroule vers -X puis se recourbe."""
    root = link(bpy.data.objects.new(name, None))
    # Le rouleau : cylindre plein avec un mandrin.
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=radius, depth=width, location=(0, 0, radius))
    roll = bpy.context.active_object
    roll.name = f'{name}_roll'
    roll.rotation_euler = (math.radians(90), 0, 0)
    bev = roll.modifiers.new('bevel', 'BEVEL')
    bev.width = 0.0012
    bev.segments = 3
    _apply_all(roll)
    for p in roll.data.polygons:
        p.use_smooth = True
    mat, t, bsdf = new_material(f'{name}_roll')
    bsdf.inputs['Base Color'].default_value = srgb('#f4f3ef')
    bsdf.inputs['Roughness'].default_value = 0.55
    # Les spires du papier, visibles sur les tranches.
    coord = node(t, 'ShaderNodeTexCoord')
    wave = node(t, 'ShaderNodeTexWave', wave_type='RINGS', rings_direction='Z')
    wave.inputs['Scale'].default_value = 1 / 0.0011
    wave.inputs['Distortion'].default_value = 0.4
    mp = node(t, 'ShaderNodeMapping')
    t.links.new(coord.outputs['Object'], mp.inputs['Vector'])
    t.links.new(mp.outputs['Vector'], wave.inputs['Vector'])
    bump = node(t, 'ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.06
    t.links.new(wave.outputs['Fac'], bump.inputs['Height'])
    t.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    roll.data.materials.append(mat)
    core = bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.0062, depth=width + 0.0006, location=(0, 0, radius))
    core = bpy.context.active_object
    core.rotation_euler = (math.radians(90), 0, 0)
    core.data.materials.append(simple_material(f'{name}_core', '#9a7b55', rough=0.8))
    # La bande : quitte le rouleau par-dessous, s'étire sur le sol, se recourbe au bout.
    pts = []
    for i in range(10):
        a = math.radians(270 - 90 * i / 9)  # quart de tour sous le rouleau
        pts.append((radius * math.cos(a) * -1, 0, radius + radius * math.sin(a) + 0.0003))
    pts = [(-x, 0, z) for x, _, z in pts][::-1]
    pts = [(0.0, 0, 0.0004)]
    xs = [-(run * i / 30) for i in range(31)]
    pts = [(x, 0, 0.0004) for x in xs]
    for i in range(1, 25):
        a = math.pi * 0.9 * i / 24
        pts.append((-run - curl * math.sin(a), 0, 0.0004 + curl * (1 - math.cos(a))))
    strip = _ribbon(f'{name}_strip', pts, width, step=0.002, repeat=run + curl * 2.9, flip_v=FLIP_V, flip_u=FLIP_U)
    link(strip)
    sol = strip.modifiers.new('thick', 'SOLIDIFY')
    sol.thickness = 0.00007
    _apply_all(strip)
    strip.data.materials.append(paper_material(f'{name}_paper', TEX / 'receipt.png', rough=0.38))
    for o in (roll, core, strip):
        for c in o.users_collection:
            c.objects.unlink(o)
        link(o)
        o.parent = root
    root.location = location
    root.rotation_euler = (0, 0, math.radians(rotation))
    return root
